"""Fast controls for startup, Service promotion, evidence age and cleanup replay."""
from datetime import datetime, timedelta, timezone
from http.client import RemoteDisconnected
import json
import os
from unittest import TestCase
from unittest.mock import patch

from api.main import create_app
from api.service_state import stable_chain, next_health
from service_agent.main import Agent
from service_agent import runtime


class Credentials(TestCase):
    def test_api_startup_requires_disjoint_user_and_worker_tokens(self):
        users = {'a' * 32: 'first', 'b' * 32: 'second'}
        config = dict(image='sha256:' + '0' * 64, worker_tokens={'a' * 32: 'worker'})
        with patch.dict(os.environ, RESEARCHDOCK_DATABASE_URL='unused',
                        RESEARCHDOCK_DEV_TOKENS=json.dumps(users),
                        RESEARCHDOCK_CONTROL_CONFIG='synthetic'), patch('pathlib.Path.read_text') as read:
            read.return_value = json.dumps(config)
            with self.assertRaisesRegex(ValueError, 'independent worker credentials'):
                create_app()
            config['worker_tokens'] = {'w' * 32: 'worker'}
            read.return_value = json.dumps(config)
            self.assertIn('/control/claim', {route.path for route in create_app().routes})


class Promotion(TestCase):
    def test_start_after_failed_switch_then_rollback(self):
        for target, last, previous in [('v2', 'v1', None), ('v1', 'v2', 'v1')]:
            with self.subTest(target=target):
                service = dict(revision_id=target, last_stable_revision=last, previous_stable_revision=previous)
                self.assertEqual(stable_chain(service), (target, last))
                service.update(last_stable_revision=target, previous_stable_revision=last)
                self.assertEqual(stable_chain(service), (target, last))  # Same-revision START.
                service['revision_id'] = last
                self.assertEqual(stable_chain(service), (last, target))

    def test_gap_breaks_streak_within_live_lease(self):
        now = datetime.now(timezone.utc)
        row = dict(observation=dict(generation=2, lease_epoch=1), lease_epoch=1,
                   lease_until=now + timedelta(seconds=1), health='HEALTHY', successes=4, failures=0)
        for age in (16, 29, -1):
            row['observation_at'] = now - timedelta(seconds=age)
            self.assertEqual(next_health(row, 2, now, 'RUNNING', 'HTTP_OK'), ('PROBING', 1, 0))
        row.update(observation_at=now - timedelta(seconds=15), successes=1, health='PROBING')
        self.assertEqual(next_health(row, 2, now, 'RUNNING', 'HTTP_OK'), ('HEALTHY', 2, 0))
        self.assertEqual(next_health(row, 3, now, 'RUNNING', 'HTTP_OK'), ('PROBING', 1, 0))
        row['lease_epoch'] = 2
        self.assertEqual(next_health(row, 2, now, 'RUNNING', 'HTTP_OK'), ('PROBING', 1, 0))


class Cleanup(TestCase):
    def setUp(self):
        self.a = dict(runtime_id='r', operation_id='o', service_id='s', generation=1,
                      lease_token='synthetic', operation_type='STOP', operation_state='RUNNING')
        self.agent = Agent(dict(initial_assignments=[self.a]))

    def test_terminal_or_missing_assignment_never_starts_cleanup(self):
        with patch.object(self.agent, 'report') as report, patch.object(runtime, 'cleanup') as cleanup:
            for kind in ('STOP', 'DELETE', 'UPDATE', 'ROLLBACK'):
                for state in ('UNKNOWN', 'FAILED', 'SUCCEEDED', 'PENDING'):
                    self.agent.cycle(dict(self.a, operation_type=kind, operation_phase='CLEANING_OLD',
                                          operation_state=state))
            self.agent.assignments.clear()
            self.agent.cycle(self.a)
            report.assert_not_called()
            cleanup.assert_not_called()

    def test_lost_completion_drain_or_proof_resends_without_repeating_docker(self):
        for lost in ('COMPLETED', 'DRAINED', 'cleanup'):
            with self.subTest(lost=lost):
                attempts = []
                proof = dict(removed=True)

                def report(assignment, kind, payload):
                    phase = payload.get('phase', kind)
                    attempts.append(phase)
                    if phase == lost and attempts.count(phase) == 1:
                        raise RemoteDisconnected('synthetic loss')

                with patch.object(self.agent, 'report', side_effect=report), patch.object(self.agent, 'event'), \
                     patch.object(runtime, 'cleanup', return_value=proof) as cleanup:
                    self.agent.command(self.a, 'CLEANUP', cleanup)
                    self.agent.flush_cleanup(self.a, first=True)
                    self.assertIn('r', self.agent.pending_cleanup)
                    self.agent.cycle(self.a)
                    self.assertNotIn('r', self.agent.pending_cleanup)
                    cleanup.assert_called_once()
                    self.assertEqual(attempts.count(lost), 2)
                    self.assertEqual(attempts[-1], 'cleanup')

    def test_pending_proof_cannot_move_to_another_authority(self):
        for change in (dict(operation_id='other'), dict(generation=2), dict(lease_token='other'),
                       dict(lease_epoch=1)):
            with self.subTest(change=list(change)), patch.object(self.agent, 'report') as report, \
                 patch.object(self.agent, 'event') as event:
                self.agent.uncertain.clear()
                self.agent.command(self.a, 'CLEANUP', lambda: dict(removed=True))
                report.reset_mock()
                with self.assertRaisesRegex(RuntimeError, 'authority changed'):
                    self.agent.cycle(dict(self.a, **change))
                report.assert_not_called()
                self.assertIn('r', self.agent.uncertain)
                self.assertEqual(event.call_args.args[0], 'cleanup_authority_changed')

    def test_startup_inventory_diagnostics_do_not_retry_or_adopt(self):
        for result, event in ((dict(candidates=[]), 'inventory_no_expired_candidates'),
                              (OSError('unavailable'), 'inventory_error')):
            with patch.object(self.agent, 'call', side_effect=[result]) as call, patch.object(self.agent, 'event') as log:
                self.agent.stopping = True
                self.agent.assignments.clear()
                self.agent.run()
                call.assert_called_once_with('/service-control/inventory', {})
                self.assertEqual(log.call_args.args[0], event)
                self.assertFalse(self.agent.assignments)


class NetworkInventory(TestCase):
    def test_projected_subnets_and_no_ipv4(self):
        for listing, expected in (('', 0), ('fd00::/64', 0), ('10.204.0.0/24\nfd00::/64', 1)):
            with patch.object(runtime, 'command', side_effect=['id', listing]) as command:
                self.assertEqual(runtime.available_subnet(), f'10.204.{expected}.0/28')
                args = command.call_args.args[0]
                self.assertEqual(args[:3], ['network', 'inspect', '--format'])
                self.assertIn('.Subnet', args[3])
                self.assertNotIn('json .', args[3])


class ContainerIdentity(TestCase):
    def test_start_requires_created_state_and_matching_full_pin(self):
        identity = 'a' * 64
        with patch.object(runtime, 'inspect', return_value=dict(state='CREATED')) as inspect:
            for pin in (None, identity[:12], 'b' * 64):
                with self.assertRaises(ValueError):
                    runtime.start_target(dict(container_id=pin), {}, identity)
            inspect.assert_not_called()
            self.assertEqual(runtime.start_target(dict(container_id=identity), {}, identity), identity)
            inspect.return_value = dict(state='RUNNING')
            with self.assertRaises(ValueError):
                runtime.start_target(dict(container_id=identity), {}, identity)

    def test_logs_require_a_pin_and_never_resolve_a_name(self):
        with patch.object(runtime, 'command', return_value='ok') as command:
            with self.assertRaises(ValueError):
                runtime.logs({}, {})
            command.assert_not_called()
            runtime.logs(dict(container_id='a' * 64), {})
            command.assert_called_once_with(['logs', '--tail', '200', 'a' * 64], timeout=8)

    def test_creation_proof_pins_the_returned_id_before_inspection(self):
        identity = 'a' * 64
        with patch.object(runtime, 'inspect', return_value=dict(state='CREATED')) as inspect:
            for pin in (None, identity[:12]):
                with self.assertRaises(ValueError):
                    runtime.verify_creation({}, {}, pin)
            with self.assertRaises(ValueError):
                runtime.verify_creation(dict(container_id='b' * 64), {}, identity)
            inspect.assert_not_called()
            runtime.verify_creation({}, {}, identity)
            inspect.assert_called_once_with(dict(container_id=identity), {})

    def test_rejected_create_cannot_start_observe_or_clean_a_replacement(self):
        from urllib.error import HTTPError
        assignment = dict(runtime_id='r', operation_type='DEPLOY', operation_state='RUNNING', operation_id='op', generation=1, lease_token='synthetic')
        agent = Agent(dict(initial_assignments=[assignment]))
        rejected = HTTPError('http://localhost', 409, 'rejected', None, None)
        with patch.object(agent, 'report', side_effect=[None, rejected]) as report, \
             patch.object(runtime, 'create', return_value='a' * 64) as create, \
             patch.object(runtime, 'command') as command:
            with self.assertRaises(HTTPError):
                agent.cycle(assignment)
            self.assertEqual(report.call_args.args[2]['container_id'], 'a' * 64)
            self.assertIn('r', agent.uncertain)
            for kind in ('DEPLOY', 'STOP'):
                with self.assertRaisesRegex(RuntimeError, 'uncertain|Unresolved'):
                    agent.cycle(dict(assignment, operation_type=kind, operation_id='op',
                                     generation=1, lease_token='synthetic'))
            create.assert_called_once()
            command.assert_not_called()
