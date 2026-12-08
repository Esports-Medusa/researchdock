"""Admission boundaries and fail-closed scoped-read configuration."""
import os
from unittest import TestCase
from unittest.mock import patch
from api.scheduling import admission_reason
from api.scheduling_read import validate_credentials


class AdmissionTests(TestCase):
    def test_equal_capacity_is_eligible(self):
        self.assertEqual(admission_reason(dict(cpu=1,memory_mb=128),(2,1024,1),(1,896,0)),'ELIGIBLE')

    def test_cpu_and_memory_each_reject(self):
        for used in ((2,0,0),(0,1024,0)):
            self.assertEqual(admission_reason(dict(cpu=1,memory_mb=128),(2,1024,1),used),'NODE_CAPACITY')

    def test_user_limit_without_resource_pressure(self):
        self.assertEqual(admission_reason(dict(cpu=1,memory_mb=128),(2,1024,1),(1,128,1)),'USER_LIMIT')

    def test_capacity_precedes_quota_only_in_explanation(self):
        self.assertEqual(admission_reason(dict(cpu=1,memory_mb=128),(2,1024,1),(2,1024,1)),'NODE_CAPACITY')


class ReadCredentialTests(TestCase):
    def test_empty_grant_is_disabled_and_independent_grant_accepted(self):
        with patch.dict(os.environ,RESEARCHDOCK_DEV_TOKENS='{}'):
            self.assertEqual(validate_credentials(dict(worker_tokens={})),{})
            key='r'*32
            self.assertEqual(validate_credentials(dict(worker_tokens={},scheduling_read_tokens={key:'reader'})),{key:'reader'})

    def test_each_other_identity_scope_must_be_distinct(self):
        key='x'*32
        for ordinary,worker,reconcile in ((True,False,False),(False,True,False),(False,False,True)):
            with patch.dict(os.environ,RESEARCHDOCK_DEV_TOKENS='{"'+key+'":"user-a"}' if ordinary else '{}'):
                with self.assertRaises(ValueError):
                    validate_credentials(dict(worker_tokens={key:'w'} if worker else {},
                        reconciliation_admin_tokens={key:'admin'} if reconcile else {},scheduling_read_tokens={key:'reader'}))

    def test_malformed_grant_rejected(self):
        with patch.dict(os.environ,RESEARCHDOCK_DEV_TOKENS='{}'):
            for credentials in ([],{'short':'reader'},{'x'*32:''},{'非'*32:'reader'}):
                with self.assertRaises(ValueError):
                    validate_credentials(dict(worker_tokens={},scheduling_read_tokens=credentials))
