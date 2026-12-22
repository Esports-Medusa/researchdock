"""Focused regressions for image naming and failure evidence; no Docker/DB needed."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from verify_worker import WorkerRun


class VerifierTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.runner = WorkerRun.__new__(WorkerRun)
        self.runner.name = 'researchdock-api-20261108T101805-434e7c3e'
        self.runner.folder = self.runner.private = Path(self.temp.name)
        self.runner.passwords = ['synthetic-secret-for-redaction']
        self.runner.api_process = None
        self.runner.db_created = True
        self.runner.data = dict(commands=[], checks=[])

    def test_cleanup_preserves_completed_time_and_records_new_observation(self):
        completed = Mock(returncode=0)
        completed.poll.return_value = 0
        live = Mock(returncode=-15)
        live.poll.return_value = None
        old = dict(ended='original-end', exit_code=0)
        new = {}
        self.runner.processes = [(completed, old, None), (live, new, None)]
        with patch('verify_api.Run.cleanup'), patch.object(self.runner, 'command', return_value=(0, '', '')):
            self.runner.cleanup()
        self.assertEqual(old['ended'], 'original-end')
        self.assertEqual(old['exit_code'], 0)
        self.assertIn('cleanup_observed_at', old)
        self.assertIn('ended', new)
        self.assertEqual(new['exit_code'], -15)
        completed.terminate.assert_not_called()
        live.terminate.assert_called_once()
        live.wait.assert_called_once_with(timeout=10)

    def test_actual_build_paths_use_lowercase_repository(self):
        for mode in ('statistics', 'exit', 'corrupt', 'timeout'):
            with self.subTest(mode=mode), patch.object(self.runner, 'command', side_effect=RuntimeError('stop before Docker')) as command:
                with self.assertRaisesRegex(RuntimeError, 'stop before Docker'):
                    if mode == 'statistics':
                        self.runner.image()
                    else:
                        self.runner.fault_image(mode)
                args = command.call_args.args[0]
                flag = '--tag' if mode == 'statistics' else '-t'
                tag = args[args.index(flag) + 1]
                self.assertEqual(tag, self.runner.name.lower() + '-' + mode)
                self.assertRegex(tag, r'^[a-z0-9]+(?:-[a-z0-9]+)*$')

    def test_command_failure_and_cleanup_keep_distinct_evidence(self):
        secret = self.runner.passwords[0]
        def failed_build():
            (self.runner.folder / '0001.stderr.txt').write_text('invalid tag; ' + secret)
            self.runner.data['commands'].append(dict(argv=['docker', 'build'], exit_code=1,
                                                  stdout='0001.stdout.txt', stderr='0001.stderr.txt'))
            raise AssertionError('command 1: expected 0, got 1')
        output = io.StringIO()
        with redirect_stdout(output), self.assertRaises(AssertionError):
            self.runner.check('image preparation', failed_build)
        with redirect_stdout(output), self.assertRaisesRegex(RuntimeError, 'cleanup failed'):
            self.runner.check('cleanup', lambda: (_ for _ in ()).throw(RuntimeError('cleanup failed ' + secret)))
        result = json.loads((self.runner.folder / 'results.json').read_text())
        first = result['first_failure']
        self.assertEqual(first['stage'], 'image preparation')
        self.assertEqual(first['command']['exit_code'], 1)
        self.assertEqual(result['checks'][-1]['failure_detail']['stage'], 'cleanup')
        self.assertNotIn('command', result['checks'][-1]['failure_detail'])
        self.assertTrue(all(c['status'] == 'FAILED_OR_BLOCKED' for c in result['checks']))
        self.assertIn('0001.stderr.txt', output.getvalue())
        self.assertNotIn(secret, output.getvalue() + json.dumps(result))
        for log in self.runner.folder.glob('*.traceback.txt'):
            self.assertNotIn(secret, log.read_text())

    def test_python_failure_points_to_process_log_without_old_command(self):
        self.runner.api_process = object()
        self.runner.generation = 1
        self.runner.data['commands'] = [dict(exit_code=1)]  # Earlier expected failure must not be blamed.
        with redirect_stdout(io.StringIO()), self.assertRaises(RuntimeError):
            self.runner.check('API startup', lambda: (_ for _ in ()).throw(RuntimeError('API startup failed')))
        first = self.runner.data['first_failure']
        self.assertEqual(first['exception_type'], 'RuntimeError')
        self.assertEqual(first['process_logs'], ['api-1.log'])
        self.assertNotIn('command', first)


if __name__ == '__main__':
    unittest.main()
