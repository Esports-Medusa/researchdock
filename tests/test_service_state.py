"""Service projections must not turn old health or cleanup into fictitious state."""
from datetime import datetime,timedelta,timezone
from unittest import TestCase
from api.service_state import representation,operation_view

class Projections(TestCase):
    def setUp(self):
        self.now=datetime.now(timezone.utc)
        self.s=dict(id='s',project_id='example',target='local',cleanup=None,generation=1,desired='RUNNING',revision_id='revision',updated_at=self.now,last_stable_revision='revision',previous_stable_revision=None,current_operation='op',route_enabled=True)
        self.r=dict(id='r',revision_id='revision',held=True,cpu=1,memory_mb=256,observation=dict(generation=1,container=dict(state='RUNNING',exit_code=0),probe=dict(outcome='HTTP_OK')),observation_at=self.now,lease_until=self.now+timedelta(seconds=30),health='HEALTHY',successes=2,failures=0)
        self.op=dict(state='SUCCEEDED')
    def view(self):return representation(self.s,self.r,self.op,self.now)
    def test_dead_observer_does_not_leave_healthy_access(self):
        self.r['observation_at']=self.now-timedelta(seconds=16)
        v=self.view();self.assertEqual(v['effective_state'],'UNKNOWN');self.assertEqual(v['health']['reported_state'],'HEALTHY');self.assertFalse(v['serving']['enabled'])
    def test_late_health_does_not_resurrect_failed_deploy(self):
        self.op['state']='FAILED';v=self.view();self.assertEqual(v['health']['state'],'HEALTHY');self.assertEqual(v['effective_state'],'NOT_READY');self.assertFalse(v['serving']['enabled'])
    def test_cleanup_is_durable_not_a_live_sample(self):
        self.s.update(desired='DELETED',cleanup=dict(generation=1,confirmed_at='earlier'));self.r['held']=False;self.r['lease_until']=self.now-timedelta(days=1)
        v=self.view();self.assertEqual(v['effective_state'],'DELETED');self.assertEqual(v['health']['state'],'NOT_CHECKED');self.assertFalse(v['stale'])
    def test_stop_intent_does_not_falsely_confirm_exit(self):
        self.s['desired']='STOPPED';v=self.view();self.assertEqual(v['effective_state'],'STOPPING');self.assertEqual(v['observed']['container_state'],'RUNNING');self.assertTrue(v['reservation']['held'])

    def test_new_unclaimed_start_does_not_adopt_cleaned_old_observation(self):
        self.r['held']=False;self.s['generation']=2;self.op['state']='PENDING'
        v=self.view();self.assertEqual(v['effective_state'],'PENDING');self.assertEqual(v['health']['state'],'NOT_CHECKED');self.assertFalse(v['serving']['enabled'])

    def test_new_epoch_cannot_make_old_observation_fresh(self):
        self.r['lease_epoch']=1
        v=self.view();self.assertEqual(v['effective_state'],'UNKNOWN');self.assertEqual(v['health']['reported_state'],'HEALTHY');self.assertFalse(v['serving']['enabled'])

    def test_update_intent_never_routes_old_healthy_revision(self):
        self.s.update(generation=2,revision_id='new-revision',route_enabled=False)
        self.op.update(kind='UPDATE',state='PENDING',phase='CLEANING_OLD')
        v=self.view();self.assertEqual(v['effective_state'],'STARTING')
        self.assertEqual(v['observed']['revision_id'],'revision')
        self.assertEqual(v['health']['state'],'UNKNOWN');self.assertFalse(v['serving']['enabled'])

    def test_cleaned_old_runtime_is_not_the_waiting_new_execution(self):
        self.r['held']=False;self.s.update(generation=2,revision_id='new-revision',route_enabled=False)
        self.op.update(kind='UPDATE',state='PENDING',phase='WAITING_CAPACITY')
        v=self.view();self.assertEqual(v['effective_state'],'PENDING')
        self.assertEqual(v['health']['state'],'NOT_CHECKED');self.assertEqual(v['reservation']['cpu'],0)

    def test_rollback_cleanup_does_not_route_current_healthy_source(self):
        self.s.update(generation=2,revision_id='previous-revision',route_enabled=False)
        self.op.update(kind='ROLLBACK',state='RUNNING',phase='CLEANING_OLD')
        v=self.view();self.assertEqual(v['effective_state'],'STARTING')
        self.assertFalse(v['serving']['enabled']);self.assertTrue(v['reservation']['held'])
