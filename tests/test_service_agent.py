"""Meaningful adapter guards without touching the Docker engine."""
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from service_agent import runtime

class CleanupGuards(unittest.TestCase):
    def setUp(self):
        self.a = dict(runtime_id='runtime',service_id='service',revision_id='revision',deployment='local',runtime_generation=1)
        self.proof = dict(container_ids=['cid'],network_names=[runtime.network(self.a)],
            exit_observations=[dict(container_id='cid',state='EXITED',identity=runtime.labels(self.a))])
    def test_false_empty_proof_never_releases(self):
        with self.assertRaises(ValueError): runtime.verify_cleanup(self.a,{}, {})
    def test_wrong_identity_rejected_before_inventory(self):
        self.proof['exit_observations'][0]['identity']['researchdock.service']='foreign'
        with patch.object(runtime,'command') as cmd:
            with self.assertRaises(ValueError): runtime.verify_cleanup(self.a,self.proof,{})
            cmd.assert_not_called()
    def test_successful_inventory_required(self):
        with patch.object(runtime,'command',side_effect=RuntimeError('unreachable')):
            with self.assertRaises(RuntimeError): runtime.verify_cleanup(self.a,self.proof,{})
    def test_remaining_exact_container_rejected(self):
        with patch.object(runtime,'command',return_value='cid researchdock-service-runtime\n'):
            with self.assertRaises(ValueError): runtime.verify_cleanup(self.a,self.proof,{})
    def test_absence_verified_by_both_inventories(self):
        with patch.object(runtime,'command',side_effect=['foreign unrelated\n','bridge\n']):
            self.assertEqual(runtime.verify_cleanup(self.a,self.proof,{}),self.proof)
class PrivateFixtures(unittest.TestCase):
    def test_no_private_configuration_has_no_fault(self):
        self.assertFalse(runtime.fixture_flag({'runtime_id':'r'}, {}, 'fail_logs'))
    def test_log_fault_is_scoped_to_exact_runtime(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, 'r.fail_logs').touch()
            with patch.object(runtime, 'command') as command:
                with self.assertRaises(RuntimeError): runtime.logs({'runtime_id':'r'}, {'fixture_dir':folder})
                command.assert_not_called()
            self.assertFalse(runtime.fixture_flag({'runtime_id':'other'}, {'fixture_dir':folder}, 'fail_logs'))

if __name__=='__main__': unittest.main()
