"""Negative controls for local verification. No Engine or database required."""
import copy
import ipaddress
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from unittest import TestCase
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import audit_m3s_evidence as audit
import verify_local
import local_images
from verifier_safety import stop_owned_container, used_ipv4_networks
from verify_api import Run, DOCKER
from verify_worker import WorkerRun


ID = "a" * 64
OWNER = "synthetic-run"


def inspected(owner=OWNER, identity=ID, state="false exited"):
    return 0, f"{identity} {owner} {state}\n", ""


class VerifierSafetyTests(TestCase):
    def test_optimized_processes_exit_before_creating_any_resources(self):
        entries = ("verify_local.py", "verify_api.py", "verify_worker.py", "audit_m3s_evidence.py")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            scripts = root / "scripts"
            scripts.mkdir()
            for name in (*entries, "verifier_safety.py"):
                shutil.copyfile(ROOT / "scripts" / name, scripts / name)
            for entry in entries:
                with self.subTest(entry=entry):
                    result = subprocess.run([sys.executable, "-B", "-O", str(scripts / entry)],
                                            env={"PATH": ""}, cwd=root, capture_output=True, text=True, timeout=10)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("requires Python assertions", result.stderr)
                    self.assertEqual(list(root.iterdir()), [scripts])

    def test_missing_fixture_fails_before_run_creation(self):
        with tempfile.TemporaryDirectory() as folder:
            empty = Path(folder)
            with patch.object(verify_local, "FIXTURES", empty), patch.object(verify_local, "RUN", empty / "run"):
                with self.assertRaisesRegex(RuntimeError, "valid.csv"):
                    verify_local.Verification()
            self.assertEqual(list(empty.iterdir()), [])

    def test_ambiguous_database_start_never_stops_another_owner(self):
        run = Run.__new__(Run)
        run.api_process = run.listener = run.db_id = None
        run.name, run.db_created, run.data = OWNER, True, {}
        run.command = Mock(side_effect=[(0, ID, ""), inspected(owner="foreign", state="true running")])
        with self.assertRaisesRegex(RuntimeError, "ownership"):
            run.cleanup()
        self.assertEqual(run.command.call_count, 2)
        self.assertEqual(run.command.call_args.args[0][len(DOCKER):len(DOCKER) + 2], ["container", "inspect"])

    def test_label_filtered_worker_cleanup_still_checks_owner(self):
        run = WorkerRun.__new__(WorkerRun)
        run.name, run.processes, run.db_created = OWNER, [], True
        run.command = Mock(side_effect=[(0, ID, ""), inspected(owner="foreign")])
        with patch.object(Run, "cleanup") as base, self.assertRaisesRegex(RuntimeError, "ownership"):
            run.cleanup()
        base.assert_called_once_with()
        self.assertEqual(run.command.call_count, 2)

    def test_failed_preflight_cannot_request_workload_cleanup(self):
        run = WorkerRun.__new__(WorkerRun)
        run.db_created = False
        run.api_process = run.listener = None
        run.data, run.name, run.command = {}, OWNER, Mock()
        run._cleanup_workloads = Mock()
        run.cleanup()
        run.command.assert_not_called()
        run._cleanup_workloads.assert_not_called()

    def test_uncertain_or_changed_identity_never_permits_removal(self):
        for reply in (inspected(identity="b" * 64), inspected(owner="foreign"),
                      inspected(state="true running"), inspected(state="false restarting")):
            with self.subTest(reply=reply):
                command = Mock(side_effect=[inspected(state="true running"), (0, "", ""), reply])
                with self.assertRaises(RuntimeError):
                    stop_owned_container(command, DOCKER, ID, "researchdock.run", OWNER, remove=True)
                self.assertEqual(command.call_count, 3)
                self.assertNotIn("rm", [call.args[0][len(DOCKER)] for call in command.call_args_list])

    def test_stop_and_remove_use_inspected_id_and_confirm_exit(self):
        command = Mock(side_effect=[inspected(state="true running"), (0, "", ""), inspected(), (0, "", "")])
        self.assertEqual(stop_owned_container(command, DOCKER, "name", "researchdock.run", OWNER,
                                              remove=True), ID)
        calls = [call.args[0][len(DOCKER):] for call in command.call_args_list]
        self.assertEqual(calls[1], ["stop", "--time", "2", ID])
        self.assertEqual(calls[2][-1], ID)
        self.assertEqual(calls[3], ["rm", ID])

    def test_network_inventory_requests_only_subnets_and_suppresses_output(self):
        command = Mock(side_effect=[(0, "a" * 12, ""), (0, '"10.205.0.0/28"\n"::1/128"\n', "")])
        self.assertEqual(used_ipv4_networks(command, DOCKER), [ipaddress.ip_network("10.205.0.0/28")])
        self.assertTrue(all(call.kwargs["private"] for call in command.call_args_list))
        args = command.call_args.args[0]
        self.assertIn(".IPAM.Config", args[args.index("--format") + 1])


class ImageInputs(TestCase):
    def test_only_missing_registered_digest_triggers_pull_and_recheck(self):
        run = Mock(data={})
        ref = local_images.POSTGRES
        identity = "sha256:" + ID
        response = (0, f'{identity} linux/arm64 {json.dumps([ref])}', "")
        run.command.side_effect = [(1, "", "Error: No such image"), (0, "", ""), response]
        self.assertEqual(local_images.resolve(run, ref), identity)
        requests = [call.args[0] for call in run.command.call_args_list]
        self.assertEqual(requests[0], requests[2])
        self.assertEqual(requests[1], DOCKER + ["pull", "--platform", "linux/arm64", ref])
        self.assertEqual(run.data["base_images"][ref]["id"], identity)

    def test_ambiguous_engine_failure_or_untrusted_image_is_not_repaired_by_pull(self):
        for response in [(1, "", "permission denied"), (0, f"sha256:{ID} linux/arm64 []", ""),
                         (0, f'sha256:{ID} linux/amd64 ["{local_images.BASE}"]', "")]:
            run = Mock(data={})
            run.command.return_value = response
            with self.assertRaises(RuntimeError):
                local_images.resolve(run, local_images.BASE)
            self.assertEqual(run.command.call_count, 1)
        with self.assertRaises(ValueError):
            local_images.resolve(run, "python:latest")
        self.assertEqual(run.command.call_count, 1)


class EvidenceTests(TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.baseline = dict(run=OWNER, counts={"PASSED": 1}, command_count=1)
        self.record = dict(run_id=OWNER, status="PASSED", source_changed_during_run=[],
                           source_sha256={"sample.py": "0" * 64},
                           checks=[dict(name="gate", status="PASSED")],
                           commands=[dict(argv=["synthetic"], exit_code=0, stdout="0001.stdout.txt",
                                          stderr="0001.stderr.txt")])
        for channel in ("stdout", "stderr"):
            (self.root / f"0001.{channel}.txt").touch()

    def test_incomplete_or_drifted_records_are_rejected(self):
        audit.validate_run(self.root, self.record, self.baseline)
        for key, value in (("checks", []), ("commands", []), ("source_sha256", {}),
                           ("source_changed_during_run", ["sample.py"]), ("run_id", "other"),
                           ("checks", [{"name": "gate", "status": "UNKNOWN"}])):
            with self.subTest(key=key), self.assertRaises(ValueError):
                audit.validate_run(self.root, dict(self.record, **{key: value}), self.baseline)
        modified = copy.deepcopy(self.record)
        modified["commands"][0]["exit_code"] = 1
        with self.assertRaises(ValueError):
            audit.validate_run(self.root, modified, self.baseline)
        (self.root / "0001.stderr.txt").unlink()
        with self.assertRaisesRegex(ValueError, "missing"):
            audit.validate_run(self.root, self.record, self.baseline)

    def test_truncated_source_inventory_fails_frozen_digest(self):
        raw = json.dumps(self.record).encode()
        expected = audit.digest(raw)
        path = self.root / "results.json"
        path.write_bytes(raw)
        self.assertEqual(audit.frozen_json(self.root, path.name, expected), self.record)
        path.write_text(json.dumps(dict(self.record, source_sha256={})))
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            audit.frozen_json(self.root, path.name, expected)
