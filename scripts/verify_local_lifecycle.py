"""Exercise one local Service across real failures, restarts and cleanup.

Only the private process fixture gates control timing. PostgreSQL time, leases,
probe thresholds, owner authorization and workload state are never overridden.
"""
import json
from pathlib import Path
import socket
import time

if not __debug__:
    raise SystemExit("Lifecycle verification requires Python assertions enabled")

import psycopg
from verify_api import DOCKER
from verify_service_update import UPDATE
from verify_service_update_failure import FailedUpdateRun
from service_agent import runtime


class LifecycleRun(FailedUpdateRun):
    def __init__(self):
        super().__init__()
        self.data.update(kind="local lifecycle regression",
                         scope="one Service, two revisions, explicit operator recovery",
                         diagnostics=[], failure_history=[])
        self.save()

    def rows(self, sql, *parameters):
        with psycopg.connect(self.admin_dsn, row_factory=psycopg.rows.dict_row) as db:
            db.execute("SET TRANSACTION READ ONLY")
            return db.execute(sql, parameters).fetchall()

    def action(self, name, key):
        body = UPDATE if name == "update" else {}
        result = self.api("POST", f"/services/{self.sid}/{name}", body, key=key, expected=202)
        assert result["applied"] and result["service_id"] == self.sid
        return result

    def reached(self, gate):
        self.wait(lambda: Path(str(gate) + ".reached").is_file(), gate.name)

    def current(self):
        return self.db_runtime(self.sid)

    def adapter(self):
        row = self.current()
        return dict(self.original, runtime_id=str(row["id"]), revision_id=str(row["revision_id"]),
                    image=row["image_id"], container_id=row["container_id"],
                    runtime_generation=row["generation"])

    def chain(self, last, previous):
        expected = dict(last_stable_revision=last, previous_stable_revision=previous)
        assert self.stable_chain() == expected, "stable revision/image/configuration mismatch"
        view = self.view(self.sid)
        assert view["last_stable_revision_id"] == last["id"]
        assert view["previous_stable_revision_id"] == (previous and previous["id"])

    def gap(self):
        accepted, self.original, first = self.fresh("initial", "before_probe_1")
        self.sid = accepted["service_id"]
        rid = self.original["runtime_id"]
        hold = self.gate(rid, "before_probe_3")
        one = self.gate(rid, "before_probe_4")
        two = self.gate(rid, "before_probe_5")
        url = runtime.proxy_url(self.original, self.agent_config)
        self.wait(lambda: self.raw_health(url), "initial v1 root")
        self.release_gate(first)
        self.reached(hold)
        before = self.current()
        self.point("healthy before observation gap", self.sid, 200, "v1")
        self.v1 = self.stable_chain()["last_stable_revision"]
        assert self.v1["id"] == self.original["revision_id"]
        self.chain(self.v1, None)
        time.sleep(16)
        stale, _ = self.point("live lease without fresh observations", self.sid, 503, None)
        assert stale["stale"] and stale["effective_state"] == "UNKNOWN" and stale["reservation"]["held"]
        self.release_gate(hold)
        self.reached(one)
        after = self.current()
        elapsed = (after["observation_at"] - before["observation_at"]).total_seconds()
        assert 15 < elapsed < 30 and after["lease_until"] > after["observation_at"]
        assert all(after[k] == before[k] for k in ("id", "container_id", "lease_token", "lease_epoch"))
        self.data["observation_gap_s"] = elapsed
        view, _ = self.point("one fresh success", self.sid, 503, None)
        assert view["health"]["state"] == "PROBING" and view["health"]["consecutive_successes"] == 1
        assert not view["serving"]["enabled"]
        self.release_gate(one)
        self.reached(two)
        view, _ = self.point("second fresh success", self.sid, 200, "v1")
        assert view["health"]["consecutive_successes"] == 2 and view["serving"]["enabled"]
        self.release_gate(two)

    def launch_with_diagnostic(self, expected, url):
        log = self.folder / (expected + ".jsonl")
        config = dict(self.agent_config, url=url, evidence_log=str(log))
        self.private_json("service-agent.json", config)
        self.launch_agent()

        def find_event():
            if log.exists():
                return next((e for e in map(json.loads, log.read_text().splitlines())
                             if e["event"] == expected), None)

        event = self.wait(find_event, expected, timeout=10)
        assert event["next_step"]
        self.data["diagnostics"].append(event)
        self.save()

    def early_restart(self):
        self.stop_agent(kill=True)
        self.agent_config.pop("initial_assignments")
        old = self.current()
        # Keep a non-listening ephemeral loopback port reserved for this process.
        with socket.socket() as unavailable:
            unavailable.bind(("127.0.0.1", 0))
            self.launch_with_diagnostic("inventory_error", f"http://127.0.0.1:{unavailable.getsockname()[1]}")
            self.stop_agent()
        self.launch_with_diagnostic("inventory_no_expired_candidates", self.url)
        assert self.rows("SELECT clock_timestamp() < %s AS live", old["lease_until"])[0]["live"]
        self.wait(lambda: self.rows("SELECT clock_timestamp() > %s + interval '2 seconds' AS expired",
                                    old["lease_until"])[0]["expired"], "natural expiry", timeout=38)
        view, _ = self.point("early agent has no takeover authority", self.sid, 503, None)
        assert view["effective_state"] == "UNKNOWN" and view["reservation"]["held"]
        assert self.current()["lease_epoch"] == old["lease_epoch"]
        self.stop_agent()
        self.private_json("service-agent.json", self.agent_config)
        self.launch_agent()
        self.ready(self.sid)
        new = self.current()
        assert new["id"] == old["id"] and new["container_id"] == old["container_id"]
        assert new["lease_epoch"] == old["lease_epoch"] + 1 and new["lease_token"] != old["lease_token"]
        assert self.counts(self.sid) == (1, 1, 1)
        self.point("explicit fresh process after expiry", self.sid, 200, "v1")

    def failed_switch(self, action, target):
        prior = self.stable_chain()
        source = self.current()
        # Hold the old cycle while normal sync admits its replacement.
        old_gate = self.gate(str(source["id"]), "after_cleanup")
        accepted = self.action(action, "fail-" + action)
        self.reached(old_gate)
        self.wait(lambda: self.current()["id"] != source["id"], "replacement admitted")
        replacement = self.current()
        rid = str(replacement["id"])
        assert replacement["held"] and str(replacement["revision_id"]) == accepted["desired"]["revision_id"]
        hold = self.gate(rid, "before_probe_1")
        self.release_gate(old_gate)
        self.reached(hold)
        a = dict(self.adapter(), version=target)
        self.wait(lambda: runtime.probe(a, self.agent_config)["outcome"] == "HTTP_OK", "healthy precondition")
        actual = runtime.inspect(a, self.agent_config)
        self.command(DOCKER + ["kill", "--signal", "SIGUSR1", actual["container_id"]])
        self.wait(lambda: runtime.probe(a, self.agent_config)["http_status"] == 503, "induced health failure")
        self.release_gate(hold)
        self.wait(lambda: self.rows("SELECT state FROM researchdock.service_operations WHERE id=%s",
                                    accepted["operation_id"])[0]["state"] == "FAILED",
                  "natural startup deadline", timeout=42)
        view, ops = self.point("failed " + action, self.sid, 503, None)
        assert ops[-1]["id"] == accepted["operation_id"] and ops[-1]["state"] == "FAILED"
        assert ops[-1]["reason"] == ("ROLLBACK_FAILED" if action == "rollback" else "HEALTH_CHECK_FAILED")
        assert view["reservation"]["held"] and view["health"]["consecutive_failures"] >= 2
        assert self.stable_chain() == prior
        self.data["failure_history"].append(ops[-1])
        return accepted["desired"]["revision_id"]

    def restart(self, label, last, previous):
        prior = self.stable_chain()
        old = self.current()
        self.action("stop", "stop-" + label)
        self.wait(lambda: self.view(self.sid)["effective_state"] == "STOPPED", "owner STOP")
        assert not self.current()["held"] and self.stable_chain() == prior
        response = self.action("start", "start-" + label)
        assert response["desired"]["revision_id"] == last["id"]
        self.ready(self.sid)
        view, ops = self.point(label, self.sid, 200, last["version"])
        assert ops[-1]["id"] == response["operation_id"] and ops[-1]["state"] == "SUCCEEDED"
        assert view["observed"]["revision_id"] == last["id"]
        now = self.current()
        assert now["id"] != old["id"] and now["container_id"] != old["container_id"]
        self.chain(last, previous)

    def update_restart(self):
        revision = self.failed_switch("update", "v2")
        self.v2 = dict(id=revision, version="v2", configuration=UPDATE["configuration"],
                       image_id=self.control["services"]["images"]["v2"])
        self.restart("after-update", self.v2, self.v1)
        self.restart("same-revision", self.v2, self.v1)

    def rollback_restart(self):
        revision = self.failed_switch("rollback", "v1")
        assert revision == self.v1["id"]
        self.restart("after-rollback", self.v1, self.v2)
        result = self.action("rollback", "rollback-again")
        assert result["desired"]["revision_id"] == self.v2["id"]
        self.ready(self.sid)
        _, ops = self.point("previous stable v2 served", self.sid, 200, "v2")
        assert ops[-1]["id"] == result["operation_id"] and ops[-1]["state"] == "SUCCEEDED"
        assert all(failure in ops for failure in self.data["failure_history"])
        self.chain(self.v2, self.v1)

    def deadline(self):
        self.final_adapter = self.adapter()
        rid = self.final_adapter["runtime_id"]
        hold = self.gate(rid, "before_cleanup")
        stop = self.action("stop", "deadline")
        self.reached(hold)
        time.sleep(16)
        self.release_gate(hold)
        self.wait(lambda: self.rows("SELECT state FROM researchdock.service_operations WHERE id=%s",
                                    stop["operation_id"])[0]["state"] == "FAILED", "STOP deadline")
        time.sleep(3)  # Allow a further normal agent cycle to expose destructive replay.
        view, ops = self.point("expired STOP without cleanup", self.sid, 503, None)
        assert ops[-1]["reason"] == "STOP_NOT_CONFIRMED" and view["reservation"]["held"]
        assert runtime.inspect(self.final_adapter, self.agent_config)["state"] == "RUNNING"
        assert not self.rows("SELECT id FROM researchdock.service_events WHERE operation_id=%s "
                             "AND event IN ('COMMAND_INTENT','EXIT_VERIFIED','RELEASED')", stop["operation_id"])
        self.failed_stop = ops[-1]

    def lost_report(self):
        rid = self.final_adapter["runtime_id"]
        (self.fixture_dir / (rid + ".drop_cleanup_report")).touch()
        hold = self.gate(rid, "after_cleanup_deferred")
        stop = self.action("stop", "explicit-retry")
        self.reached(hold)
        events = map(json.loads, (self.folder / "agent-events.jsonl").read_text().splitlines())
        assert any(e["event"] == "cleanup_report_deferred" and e["runtime_id"] == rid
                   and e["operation_id"] == stop["operation_id"] for e in events)
        for args in (["ps", "-a", "--filter", "name=^/" + runtime.name(self.final_adapter) + "$"],
                     ["network", "ls", "--filter", "name=^" + runtime.network(self.final_adapter) + "$"]):
            _, inventory, _ = self.command(DOCKER + args + ["--format", "{{.ID}}"])
            assert not inventory.strip()
        view, _ = self.point("removed, proof not yet published", self.sid, 503, None)
        assert view["reservation"]["held"] and self.current()["held"]
        self.release_gate(hold)
        self.wait(lambda: self.view(self.sid)["effective_state"] == "STOPPED", "proof redelivery")
        view, ops = self.point("one audited release", self.sid, 503, None)
        assert not view["reservation"]["held"] and self.failed_stop in ops
        assert ops[-1]["id"] == stop["operation_id"] and ops[-1]["state"] == "SUCCEEDED"
        events = self.rows("SELECT id,event,evidence FROM researchdock.service_events "
                           "WHERE runtime_id=%s AND operation_id=%s ORDER BY id", rid, stop["operation_id"])
        for name in ("COMMAND_INTENT", "EXIT_VERIFIED", "RELEASED"):
            assert sum(e["event"] == name for e in events) == 1
        exit_event = next(e for e in events if e["event"] == "EXIT_VERIFIED")
        release = next(e for e in events if e["event"] == "RELEASED")
        assert exit_event["id"] < release["id"]
        assert release["evidence"]["exit"]["container_id"] == self.final_adapter["container_id"]
        assert any(e["event"] == "COMMAND_DRAINED" and exit_event["id"] < e["id"] < release["id"]
                   for e in events)
        self.data["cleanup_events"] = events
        self.save()

    def run(self):
        steps = [
            ("environment and adapter units", self.environment),
            ("isolated PostgreSQL", self.postgres),
            ("migrations and allocation ledger", self.migration),
            ("fixed v1/v2 images and API", self.image),
            ("live lease stale gap requires two fresh probes", self.gap),
            ("unavailable inventory, early restart and explicit adoption", self.early_restart),
            ("failed UPDATE and same-revision restarts", self.update_restart),
            ("failed ROLLBACK, restart and rollback again", self.rollback_restart),
            ("expired STOP cannot remove runtime", self.deadline),
            ("lost cleanup proof and single release", self.lost_report),
        ]
        return self.run_checks([step for _, step in steps], [label for label, _ in steps] + ["owned cleanup"])


if __name__ == "__main__":
    raise SystemExit(LifecycleRun().run())
