"""Bounded retry policy and real task error classification boundaries."""
import contextlib
import importlib.util
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from api.retry import eligible, POLICY, MARKER

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('retry_statistics', ROOT / 'tasks/statistics/stats_cli.py')
task = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task)


class RetryPolicyTests(unittest.TestCase):
    def test_history_route_is_registered_once(self):
        from fastapi import FastAPI
        from api.retry import install
        app = FastAPI()
        install(app, lambda: 'owner', {}, lambda: None, lambda conn: None)
        self.assertEqual(sum(route.path == '/jobs/{job_id}/attempts' for route in app.routes), 1)

    def test_only_first_verified_specific_failure_is_eligible(self):
        request = dict(template='statistics', version='v1', environment='local')
        result = dict(termination_confirmed=True, exit_code=75,
                      retry=dict(policy=POLICY, reason='OUTPUT_PERMISSION_DENIED', exit_code=75))
        self.assertTrue(eligible(request, 'FAILED', 1, result))
        for status in ('UNKNOWN', 'CANCELLED', 'TIMED_OUT', 'SUCCEEDED'):
            self.assertFalse(eligible(request, status, 1, result))
        self.assertFalse(eligible(request, 'FAILED', 2, result))
        self.assertFalse(eligible(request, 'FAILED', 1, dict(result, reconciliation_event_id=1)))
        self.assertFalse(eligible(request, 'FAILED', 1, dict(result, retry=None)))
        self.assertFalse(eligible(request, 'FAILED', 1, dict(result, exit_code=1)))

    def test_output_permission_failure_has_dedicated_exit_and_marker(self):
        with tempfile.TemporaryDirectory() as folder:
            valid = ROOT / 'tests/fixtures/statistics/valid.csv'
            self.assertTrue(valid.is_file(), 'missing required statistics fixture: valid.csv')
            args = ['statistics', '--input', str(valid),
                    '--output-dir', folder]
            error = io.StringIO()
            with (patch.object(sys, 'argv', args), patch.object(task.tempfile, 'NamedTemporaryFile',
                                                             side_effect=PermissionError('synthetic output denial')) as denied,
                    contextlib.redirect_stderr(error)):
                self.assertEqual(task.main(), 75)
            denied.assert_called_once()
            self.assertIn(MARKER, error.getvalue().splitlines())
            self.assertEqual(list(Path(folder).iterdir()), [])

    def test_input_permission_failure_is_not_retryable(self):
        with tempfile.TemporaryDirectory() as folder:
            args = ['statistics', '--input', 'unused', '--output-dir', folder]
            error = io.StringIO()
            with (patch.object(sys, 'argv', args), patch.object(task, 'summaries', side_effect=PermissionError('input denial')) as denied,
                    contextlib.redirect_stderr(error)):
                self.assertEqual(task.main(), 1)
            denied.assert_called_once()
            self.assertIn("input denial", error.getvalue())
            self.assertNotIn(MARKER, error.getvalue())
