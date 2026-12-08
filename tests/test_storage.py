"""Filesystem boundary tests; reject links, special files and oversized snapshots."""
import os
from pathlib import Path
import tempfile
import unittest
from worker.storage import snapshot, publish_log, attempt_path, LOG_LIMIT


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.folder = self.root / 'files'
        self.folder.mkdir()
        (self.folder / 'value').write_bytes(b'valid')

    def test_bounded_snapshot_and_special_files(self):
        self.assertEqual(snapshot(self.folder, {'value'}, 5), {'value': b'valid'})
        with self.assertRaises(ValueError):
            snapshot(self.folder, {'value'}, 4)
        (self.folder / 'value').unlink()
        os.mkfifo(self.folder / 'value')
        with self.assertRaises(ValueError):
            snapshot(self.folder, {'value'}, 5)

    def test_parent_file_and_hardlink_rejection(self):
        outside = self.root / 'outside'
        outside.write_text('private sentinel')
        (self.folder / 'value').unlink()
        (self.folder / 'value').symlink_to(outside)
        with self.assertRaises(OSError):
            snapshot(self.folder, {'value'}, 100)
        (self.folder / 'value').unlink()
        os.link(outside, self.folder / 'value')
        with self.assertRaises(ValueError):
            snapshot(self.folder, {'value'}, 100)
        alias = self.root / 'alias'
        alias.symlink_to(self.folder, target_is_directory=True)
        with self.assertRaises(OSError):
            snapshot(alias, {'value'}, 100)

    def test_log_size_redaction_and_atomic_record(self):
        import json
        config = dict(artifacts=str(self.root / 'artifacts'), token='secret-marker')
        attempt = dict(job_id='00000000-0000-0000-0000-000000000001', id='00000000-0000-0000-0000-000000000002')
        publish_log(config, attempt, 'secret-marker' + 'x' * LOG_LIMIT)
        path = attempt_path(config, attempt['job_id'], attempt['id'], logs=True)
        value = json.loads((path / 'execution.json').read_text())
        self.assertNotIn('secret-marker', value['text'])
        self.assertLessEqual(len(value['text'].encode()), LOG_LIMIT)
        self.assertTrue(value['truncated'])
        self.assertFalse(value['complete'])
        self.assertEqual([p.name for p in path.iterdir()], ['execution.json'])
