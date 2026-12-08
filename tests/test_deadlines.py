"""Execution timestamps, not CLI completion or polling order, define deadlines."""
from datetime import datetime, timezone
import unittest
from unittest.mock import patch
from worker.runtime import deadline_exceeded


class DeadlineTests(unittest.TestCase):
    def test_host_clock_ahead_does_not_kill_short_normal_task(self):
        running = {'State': {'Running': True,
                            'StartedAt': '2026-11-10T19:26:07.795445Z',
                            'FinishedAt': '0001-01-01T00:00:00Z'},
                   'ObservedAt': '2026-11-10T19:26:07.900000Z'}
        with patch('worker.runtime.datetime') as clock:
            clock.fromisoformat.side_effect = datetime.fromisoformat
            clock.now.return_value = datetime(2026, 11, 10, 19, 26, 55, 736299,
                                              tzinfo=timezone.utc)
            self.assertFalse(deadline_exceeded(running, 30),
                             'host/engine clock offset must not trigger termination')
            stopped = {'State': dict(running['State'], Running=False, ExitCode=0,
                                    FinishedAt='2026-11-10T19:26:07.967457Z')}
            self.assertFalse(deadline_exceeded(stopped, 30))

    def observation(self, running=False, finished='2026-11-11T00:00:02Z'):
        return {'State': {'Running': running, 'StartedAt': '2026-11-11T00:00:00Z',
                          'FinishedAt': finished, 'ExitCode': 0},
                'ObservedAt': '2026-11-11T00:00:02Z'}

    def test_late_natural_success_is_timeout(self):
        self.assertTrue(deadline_exceeded(self.observation(), 1))

    def test_delayed_start_response_counts_already_elapsed_time(self):
        self.assertTrue(deadline_exceeded(self.observation(True), 1))

    def test_late_observation_does_not_change_timely_exit(self):
        self.assertFalse(deadline_exceeded(self.observation(finished='2026-11-11T00:00:00.5Z'), 1))

    def test_missing_start_is_not_completion_evidence(self):
        observation = self.observation()
        observation['State']['StartedAt'] = '0001-01-01T00:00:00Z'
        with self.assertRaises(ValueError):
            deadline_exceeded(observation, 1)

    def test_running_deadline_boundary_uses_engine_sample(self):
        observation = self.observation(True)
        self.assertTrue(deadline_exceeded(observation, 2))
        self.assertFalse(deadline_exceeded(observation, 3))

    def test_running_missing_or_backwards_engine_clock_is_not_evidence(self):
        observation = self.observation(True)
        observation['ObservedAt'] = '2026-11-10T23:59:59Z'
        with self.assertRaises(ValueError):
            deadline_exceeded(observation, 1)
        del observation['ObservedAt']
        with self.assertRaises(KeyError):
            deadline_exceeded(observation, 1)
