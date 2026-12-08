"""Outcome evidence boundaries for explicit UNKNOWN reconciliation."""
from unittest import TestCase
from unittest.mock import patch
from api.reconciliation import classify


class ReconciliationEvidenceTests(TestCase):
    def observed(self, exit_code=17, running=False, duration=1):
        return dict(Id='a' * 64, Image='sha256:' + 'b' * 64, RestartCount=0,
                    HostConfig={'RestartPolicy': {'Name': 'no'}},
                    State=dict(Running=running, Status='running' if running else 'exited',
                               ExitCode=exit_code, StartedAt='2026-11-26T00:00:00Z',
                               FinishedAt=f'2026-11-26T00:00:{duration:02d}Z'))

    def classify(self, observed, cancelled=False):
        return classify(observed, dict(id='attempt', job_id='job', request={'time_limit_s': 30}),
                        {'artifacts': '/unused'}, cancelled)

    def test_live_or_restarting_container_is_not_exit_evidence(self):
        with self.assertRaises(ValueError):
            self.classify(self.observed(running=True))
        observed = self.observed()
        observed['HostConfig']['RestartPolicy']['Name'] = 'always'
        with self.assertRaises(ValueError):
            self.classify(observed)

    def test_cancel_intent_precedes_timeout_and_discards_success(self):
        with patch('api.reconciliation.validate_output') as validate:
            status, result = self.classify(self.observed(0, duration=31), cancelled=True)
        self.assertEqual(status, 'CANCELLED')
        self.assertNotIn('artifacts', result)
        validate.assert_not_called()

    def test_late_natural_success_is_timeout(self):
        self.assertEqual(self.classify(self.observed(0, duration=31))[0], 'TIMED_OUT')

    def test_nonzero_confirmed_exit_is_failed(self):
        self.assertEqual(self.classify(self.observed())[0], 'FAILED')

    def test_exit_zero_requires_valid_attempt_artifacts(self):
        with patch('api.reconciliation.validate_output', side_effect=ValueError('missing artifacts')):
            with self.assertRaises(ValueError):
                self.classify(self.observed(0))
        with patch('api.reconciliation.validate_output', return_value={'summary.json': 'digest'}):
            status, result = self.classify(self.observed(0))
        self.assertEqual(status, 'SUCCEEDED')
        self.assertIn('artifacts', result)
