"""Ownership tokens must stay out of persistent verification evidence."""
import json
from pathlib import Path
import sys
import tempfile
import threading
from http.client import RemoteDisconnected
from unittest.mock import patch
from unittest import TestCase
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from verify_service import ServiceRun

class ServiceEvidence(TestCase):
    def test_claim_tokens_redacted_in_json_and_failure_representation(self):
        run=ServiceRun.__new__(ServiceRun);run.passwords=[]
        value={'assignments':[{'runtime_id':'public-id','lease_token':'private-ownership-value'}]}
        for text in (json.dumps(value),repr(value)):
            clean=run.sanitize(text)
            self.assertNotIn('private-ownership-value',clean)
            self.assertIn('public-id',clean)
            self.assertIn('<redacted>',clean)

    def test_lost_response_keeps_original_trace_and_error_without_replay(self):
        with tempfile.TemporaryDirectory() as directory:
            run=ServiceRun.__new__(ServiceRun)
            run.passwords=['synthetic-private-credential-'+str(i) for i in range(10)]
            run.folder=Path(directory);run.record_lock=threading.RLock();run.serial=0
            run.url='http://127.0.0.1:1';run.data={'service_http':[]}
            with patch('verify_service.urlopen',side_effect=RemoteDisconnected('lost response')) as request:
                with self.assertRaises(RemoteDisconnected):run.api('GET','/services/example')
            self.assertEqual(request.call_count,1)
            rows=[json.loads(line) for line in (run.folder/'service-diagnostics.jsonl').read_text().splitlines()]
            self.assertEqual([row['event'] for row in rows],['client_request_start','client_request_error'])
            self.assertEqual(rows[0]['trace_id'],rows[1]['trace_id'])
            self.assertEqual(run.data['service_http'][0]['trace_id'],rows[0]['trace_id'])
            self.assertIsNone(run.data['service_http'][0]['status'])
            self.assertFalse(any(secret in (run.folder/'service-diagnostics.jsonl').read_text() for secret in run.passwords))
