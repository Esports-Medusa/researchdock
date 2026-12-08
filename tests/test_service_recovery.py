"""Recovery proof must distinguish completed startup from uncertain external IO."""
from datetime import datetime,timedelta,timezone
from unittest import TestCase
from api.service_recovery import verified_commands,rejection

class ProofTests(TestCase):
    def ledger(self):
        return [dict(event='COMMAND_'+phase,evidence=dict(action=action,outcome='OK'))
                for action in ('CREATE','START') for phase in ('INTENT','COMPLETED')]
    def test_completed_startup_is_quiescent_despite_drained_flag(self):
        self.assertTrue(verified_commands(self.ledger()))
    def test_missing_completion_duplicate_and_unknown_all_refuse(self):
        events=self.ledger()
        self.assertFalse(verified_commands(events[:-1]))
        self.assertFalse(verified_commands(events+events[-2:]))
        events[-1]['evidence']['outcome']='UNKNOWN';self.assertFalse(verified_commands(events))
    def test_unrelated_cleanup_not_treated_as_completed_deploy(self):
        events=self.ledger()+[dict(event='COMMAND_DRAINED',evidence=dict(action='CLEANUP',outcome='OK'))]
        self.assertFalse(verified_commands(events))
    def test_active_lease_and_legacy_identity_never_adopt(self):
        now=datetime.now(timezone.utc);s=dict(desired='RUNNING');op=dict(kind='DEPLOY',state='SUCCEEDED')
        r=dict(held=True,lease_until=now+timedelta(seconds=1))
        self.assertEqual(rejection(s,r,op,self.ledger(),now,'d','i'),'LEASE_STILL_ACTIVE')
        r['lease_until']=now-timedelta(seconds=1)
        self.assertEqual(rejection(s,r,op,self.ledger(),now,'d','i'),'LEGACY_RUNTIME_UNPINNED')
