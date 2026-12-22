"""Failure-injection checks for the project task, not a candidate evaluator."""
import contextlib
import io
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
VALID = ROOT / "tests/fixtures/statistics/valid.csv"
spec = importlib.util.spec_from_file_location("statistics_task", ROOT / "tasks/statistics/stats_cli.py")
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)


class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(VALID.is_file(), "missing required statistics fixture: valid.csv")

    def test_valid_fixture_reaches_commit(self):
        with tempfile.TemporaryDirectory() as folder:
            args = ["stats_cli", "--input", str(VALID), "--output-dir", folder]
            with patch.object(sys, "argv", args):
                self.assertEqual(task.main(), 0)
            self.assertEqual({p.name for p in Path(folder).iterdir()},
                             {"summary.json", "summary.csv", "_SUCCESS.json"})

    def test_partial_publication_rolls_back(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)
            original = os.link
            calls = 0

            def fail_second(source, target):
                nonlocal calls
                calls += 1
                if calls == 2:
                    raise OSError("synthetic second-publication failure")
                original(source, target)

            args = ["stats_cli", "--input", str(VALID), "--output-dir", str(output)]
            error = io.StringIO()
            with (patch.object(sys, "argv", args), patch.object(task.os, "link", fail_second),
                  contextlib.redirect_stderr(error)):
                self.assertEqual(task.main(), 1)
            self.assertEqual(calls, 2)
            self.assertIn("synthetic second-publication failure", error.getvalue())
            self.assertEqual(list(output.iterdir()), [])

    def test_cleanup_failure_cannot_report_success(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)
            original = Path.unlink

            def fail_pending(path, *args, **kwargs):
                if path.name.startswith(".pending-"):
                    raise PermissionError("synthetic cleanup failure")
                return original(path, *args, **kwargs)

            args = ["stats_cli", "--input", str(VALID), "--output-dir", str(output)]
            error = io.StringIO()
            with (patch.object(sys, "argv", args), patch.object(Path, "unlink", fail_pending),
                  contextlib.redirect_stderr(error)):
                self.assertEqual(task.main(), 1)
            self.assertIn("cleanup failed: synthetic cleanup failure", error.getvalue())
            self.assertTrue((output / "summary.csv").is_file())
            self.assertTrue((output / "summary.json").is_file())
            self.assertFalse((output / "_SUCCESS.json").exists())

    def test_partial_outputs_are_not_success(self):
        verifier_spec = importlib.util.spec_from_file_location("local_verifier", ROOT / "scripts/verify_local.py")
        verifier = importlib.util.module_from_spec(verifier_spec)
        verifier_spec.loader.exec_module(verifier)
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)
            (output / "summary.json").write_text('{"groups": []}\n')
            with self.assertRaises(AssertionError):
                verifier.Verification.validate(None, output)


class PullRetryTests(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("pull_verifier", ROOT / "scripts/verify_local.py")
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        self.verifier = self.module.Verification.__new__(self.module.Verification)
        self.verifier.record = {}
        self.verifier.commands = []
        self.verifier.save = Mock()
        self.eof = (1, "", 'failed to fetch oauth token: Post "https://auth.docker.io/token": EOF\n')

    def test_token_eof_retry_then_success_retains_failure(self):
        self.verifier.command = Mock(side_effect=[self.eof, (0, "pulled", "")])
        with patch.object(self.module.time, "sleep") as sleep:
            self.verifier.pull_base()
        sleep.assert_called_once_with(2)
        self.assertEqual([a["exit_code"] for a in self.verifier.record["base_pull_attempts"]], [1, 0])
        self.assertEqual(self.verifier.command.call_count, 2)

    def test_persistent_token_eof_fails_after_three_attempts(self):
        self.verifier.command = Mock(return_value=self.eof)
        with patch.object(self.module.time, "sleep") as sleep:
            with self.assertRaises(AssertionError):
                self.verifier.pull_base()
        self.assertEqual(self.verifier.command.call_count, 3)
        self.assertEqual([c.args[0] for c in sleep.call_args_list], [2, 4])
        self.assertEqual(len(self.verifier.record["base_pull_attempts"]), 3)

    def test_other_failures_are_not_retried_or_accepted(self):
        for failure in [(1, "", "unauthorized"), (1, "", "manifest unknown"),
                        (None, "", "CLI timeout"), (1, "", "Cannot connect to daemon")]:
            with self.subTest(failure=failure):
                self.verifier.command = Mock(return_value=failure)
                with patch.object(self.module.time, "sleep") as sleep:
                    with self.assertRaises(AssertionError):
                        self.verifier.pull_base()
                self.verifier.command.assert_called_once()
                sleep.assert_not_called()


if __name__ == "__main__":
    unittest.main()
