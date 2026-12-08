"""Evidence math and credential-safe failure capture for the frozen load test."""
import http.client
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.request import Request
from load_analysis import execution_curve, reservation_peaks
from load_http import traced_open


class LoadEvidenceTests(unittest.TestCase):
    def test_exact_intervals_and_half_open_boundary(self):
        a = dict(started_at='2026-11-30T00:00:00.000000001Z', finished_at='2026-11-30T00:00:02Z')
        b = dict(started_at='2026-11-30T00:00:01Z', finished_at='2026-11-30T00:00:03Z')
        self.assertEqual(execution_curve({'a':a,'b':b})[1], 2)
        b['started_at'] = a['finished_at']
        self.assertEqual(execution_curve({'a':a,'b':b})[1], 1)

    def test_unknown_is_charged_and_bad_aggregate_rejected(self):
        row = dict(seq=1, charged=1, cpu=1, memory_mb=256,
                   holdings=[dict(id='a', state='UNKNOWN', cpu=1, memory_mb=256, owner='user-a')])
        self.assertEqual(reservation_peaks([row], dict(cpu=2,memory_mb=512,user_limit=2))['cpu'], 1)
        with self.assertRaises(AssertionError):
            reservation_peaks([dict(row, cpu=0)], dict(cpu=2,memory_mb=512,user_limit=2))

    def test_disconnect_keeps_request_identity_and_redacts_credentials(self):
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / 'http.jsonl'
            req = Request('http://127.0.0.1:1234/jobs', data=b'{}',
                          headers={'Authorization':'Bearer synthetic-secret'}, method='POST')
            with patch('load_http.urlopen', side_effect=http.client.RemoteDisconnected('synthetic-secret disconnected')):
                with self.assertRaises(http.client.RemoteDisconnected):
                    with traced_open(req, 1, log, {'submission':'logical-1'}):
                        pass
            values = [json.loads(line) for line in log.read_text().splitlines()]
            self.assertEqual(values[0]['trace_id'], values[1]['trace_id'])
            self.assertEqual(values[1]['method'], 'POST')
            self.assertEqual(values[1]['route'], '/jobs')
            self.assertEqual(values[1]['exception_type'], 'RemoteDisconnected')
            self.assertNotIn('synthetic-secret', log.read_text())
