"""Run one isolated Service name-reuse fault. Teardown is not reconciliation."""
import argparse
import json
from pathlib import Path
import re

if not __debug__:
    raise SystemExit("Service identity checks require Python assertions enabled")

import psycopg
from verify_api import DOCKER
from verify_service import ServiceRun
from verifier_safety import stop_owned_container
from service_agent import runtime


LABEL = "researchdock.identity-sentinel"


class IdentityRun(ServiceRun):
    def __init__(self, mode):
        super().__init__()
        self.mode = mode
        self.sentinel = None
        self.sentinel_attempted = False
        self.data.update(kind="Service identity fault: " + mode,
                         scope="one v1 runtime, live lease, intentional held reservation",
                         identity_checks=[])
        self.save()

    def created(self, cid, name, label):
        assert re.fullmatch("[0-9a-f]{64}", cid)
        fmt = '{{.Id}} {{.Name}} {{index .Config.Labels "' + label + '"}} {{.State.Status}}'
        _, out, _ = self.command(DOCKER + ["container", "inspect", "--format", fmt, cid])
        assert out.split() == [cid, "/" + name, self.name, "created"]
        self.data["identity_checks"].append(dict(id=cid, name=name, state="created", at=self.now()))
        self.save()

    def replace_name(self):
        self.sentinel_attempted = True
        _, out, _ = self.command(DOCKER + [
            "create", "--pull=never", "--network", "none", "--name", self.original_name,
            "--label", LABEL + "=" + self.name, self.data["service_image"]["id"]])
        cid = out.strip()
        assert re.fullmatch("[0-9a-f]{64}", cid) and cid != self.original_id
        self.sentinel = cid
        self.data["sentinel_id"] = cid
        self.created(cid, self.original_name, LABEL)

    def remove_sentinel(self):
        cid = self.sentinel
        if cid is None:
            # A timed-out create can leave a real object without returning its ID.
            _, ids, _ = self.command(DOCKER + [
                "ps", "-a", "--no-trunc", "--filter", "name=^/" + self.original_name + "$",
                "--filter", "label=" + LABEL + "=" + self.name, "--format", "{{.ID}}"])
            cid = ids.strip()
            if not cid:
                return
            if not re.fullmatch("[0-9a-f]{64}", cid) or cid == self.original_id:
                raise RuntimeError("Ambiguous replacement fixture identity")
        stop_owned_container(self.command, DOCKER, cid, LABEL, self.name, remove=True)
        self.sentinel = None
        self.absent(cid)
        self.sentinel_attempted = False
        self.data["sentinel_removed"] = True
        self.save()

    def absent(self, cid):
        _, out, _ = self.command(DOCKER + ["ps", "-a", "--no-trunc", "--filter",
                                           "id=" + cid, "--format", "{{.ID}}"])
        assert not out.strip()

    def _cleanup_workloads(self):
        self.stop_agent()
        try:
            if self.sentinel_attempted:
                self.remove_sentinel()
        finally:
            super()._cleanup_workloads()
        if "identity_events" in self.data:
            assert self.data["final_service_held"] == 1

    def agent_events(self):
        log = self.folder / "agent-events.jsonl"
        # A writer may still be appending the last record during a poll.
        lines = log.read_text().split("\n")[:-1]
        return [row for row in map(json.loads, lines)
                if row.get("runtime_id") == self.rid]

    def ledger(self):
        with psycopg.connect(self.admin_dsn, row_factory=psycopg.rows.dict_row) as db:
            db.execute("SET TRANSACTION READ ONLY")
            row = db.execute("""
                SELECT o.state, o.reason, o.deadline, r.lease_until, r.held, r.container_id,
                       r.released_at, clock_timestamp() AS now
                FROM researchdock.service_operations o
                JOIN researchdock.service_runtimes r ON o.service_id=r.service_id
                WHERE o.id=%s AND r.id=%s
            """, (self.op, self.rid)).fetchone()
        assert row["held"] and row["released_at"] is None and row["container_id"] == self.original_id
        assert row["lease_until"] > row["now"]
        return row

    def closed_route(self):
        view = self.view(self.sid)
        assert view["reservation"]["held"] and not view["serving"]["enabled"] and not view["cleanup"]
        self.api("GET", f"/services/{self.sid}/http", expected=503)
        op = self.api("GET", f"/services/{self.sid}/operations")["operations"][-1]
        assert op["id"] == self.op and op["state"] != "SUCCEEDED"
        return op

    def prepare(self):
        gate = "before_start" if self.mode == "start" else "before_probe_1"
        accepted, self.a, self.hold = self.fresh("identity-" + self.mode, gate)
        self.sid, self.op = accepted["service_id"], accepted["operation_id"]
        self.rid = self.a["runtime_id"]
        self.original_name = runtime.name(self.a)
        self.original_id = self.db_runtime(self.sid)["container_id"]
        assert re.fullmatch("[0-9a-f]{64}", self.original_id)
        self.a["container_id"] = self.original_id
        initial = runtime.inspect(self.a, self.agent_config)
        assert initial["state"] == ("CREATED" if self.mode == "start" else "RUNNING")
        self.data.update(original_container_id=self.original_id, runtime_id=self.rid)
        self.save()

    def startup(self):
        renamed = self.original_name + "-original"
        self.created(self.original_id, self.original_name, "researchdock.deployment")
        self.command(DOCKER + ["rename", self.original_id, renamed])
        self.replace_name()
        self.release_gate(self.hold)
        self.data["startup_rejection"] = self.wait(
            lambda: next((e["event"] for e in self.agent_events()
                          if e["event"] == "startup_identity_changed"), None),
            "identity mismatch must reach the agent")
        first = self.ledger()
        self.wait(lambda: self.ledger()["lease_until"] > first["lease_until"], "another live sync")
        self.closed_route()
        self.stop_agent()
        self.created(self.original_id, renamed, "researchdock.deployment")
        self.created(self.sentinel, self.original_name, LABEL)
        self.ledger()
        self.remove_sentinel()

    def rejected_proof(self):
        url = runtime.proxy_url(self.a, self.agent_config)
        self.wait(lambda: self.raw_health(url), "healthy v1")
        self.release_gate(self.hold)
        self.ready(self.sid)
        self.api("GET", f"/services/{self.sid}/http")
        (self.fixture_dir / (self.rid + ".drop_cleanup_report")).touch()
        gate = self.gate(self.rid, "after_cleanup_deferred")
        self.op = self.api("POST", f"/services/{self.sid}/stop", {}, key="reject-proof",
                           expected=202)["operation_id"]
        self.wait(lambda: Path(str(gate) + ".reached").exists(), "removed before proof")
        self.absent(self.original_id)
        self.replace_name()
        self.release_gate(gate)

        def rejections():
            return [e for e in self.agent_events() if e["event"] == "cleanup_report_deferred"
                    and e["operation_id"] == self.op and e.get("status") == 409]

        self.wait(lambda: len(rejections()) >= 2, "repeated live API rejection", timeout=15)
        before = self.ledger()
        assert before["state"] == "RUNNING" and before["now"] < before["deadline"]
        assert self.closed_route()["state"] == "RUNNING"
        self.wait(lambda: self.ledger()["state"] == "UNKNOWN", "natural cleanup deadline", timeout=22)
        expired = self.ledger()
        assert expired["reason"] == "OBSERVATION_UNAVAILABLE" and expired["now"] >= expired["deadline"]
        assert expired["lease_until"] > before["lease_until"]
        self.wait(lambda: self.ledger()["lease_until"] > expired["lease_until"], "post-deadline sync")
        self.created(self.sentinel, self.original_name, LABEL)
        self.stop_agent()
        self.remove_sentinel()
        # Even after the obstruction disappears, the expired proof has no release authority.
        reports = [e for e in self.agent_events() if e["event"] == "report"
                   and e["operation_id"] == self.op and e["kind"] == "cleanup"]
        assert len(reports) >= 2 and all(e["payload"] == reports[0]["payload"] for e in reports)
        body = dict(runtime_id=self.rid, operation_id=self.op, lease_token=self.a["lease_token"],
                    lease_epoch=self.a["lease_epoch"], sequence=reports[-1]["sequence"] + 1,
                    generation=reports[-1]["generation"], kind="cleanup", payload=reports[-1]["payload"])
        refused = self.api("POST", "/service-control/report", body, role="agent", expected=409)
        assert refused["detail"]["code"] == "CLEANUP_NOT_ACTIVE"
        op = self.closed_route()
        assert op["state"] == self.ledger()["state"] == "UNKNOWN" and op["reason"] == expired["reason"]
        self.data.update(proof_rejections=len(rejections()), cleanup_deadline=expired["deadline"].isoformat(),
                         lease_before=before["lease_until"].isoformat(), lease_after=expired["lease_until"].isoformat())
        self.save()

    def audit(self):
        with psycopg.connect(self.admin_dsn, row_factory=psycopg.rows.dict_row) as db:
            db.execute("SET TRANSACTION READ ONLY")
            events = db.execute("""
                SELECT id,event,at::text,evidence->>'action' AS action FROM researchdock.service_events
                WHERE operation_id=%s OR runtime_id=%s ORDER BY id
            """, (self.op, self.rid)).fetchall()
        self.data["identity_events"] = events
        self.save()
        names = [e["event"] for e in events]
        assert "RELEASED" not in names
        commands = [json.loads(line)["argv"][len(DOCKER):]
                    for line in (self.folder / "service-docker.jsonl").read_text().splitlines()]
        assert sum(c[0] == "create" for c in commands) == 1
        if self.mode == "start":
            assert not any(c[0] in ("start", "stop", "rm", "logs") for c in commands)
            assert not any(e["event"] == "COMMAND_INTENT" and e["action"] == "START" for e in events)
        else:
            assert [c[-1] for c in commands if c[0] == "start"] == [self.original_id]
            assert all(c[-1] == self.original_id for c in commands if c[0] == "logs")
            assert names.count("CLEANUP_DEADLINE_EXPIRED") == names.count("EXIT_VERIFIED") == 1
            for verb in ("stop", "rm"):
                assert [c[-1] for c in commands if c[0] == verb] == [self.original_id]
            assert sum(c[:2] == ["network", "rm"] for c in commands) == 1

    def run(self):
        case = self.startup if self.mode == "start" else self.rejected_proof
        return self.run_checks(
            [self.environment, self.postgres, self.migration, self.image, self.prepare, case, self.audit],
            ["adapter checks", "isolated PostgreSQL", "restricted roles", "v1 image and API",
             "pinned original runtime", "same-name replacement during " + self.mode,
             "command and reservation audit", "owned teardown with held reservation"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("start", "cleanup"))
    raise SystemExit(IdentityRun(parser.parse_args().mode).run())
