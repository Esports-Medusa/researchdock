"""Execute one claimed job; repeat by starting another process, never retry attempts."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import threading
import time
import sys
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.parse import urlsplit

from tasks.statistics.validate_output import validate_output
from worker import runtime


class Worker:
    def __init__(self, config):
        self.config = config
        endpoint = urlsplit(config['url'])
        if endpoint.scheme != 'http' or endpoint.hostname != '127.0.0.1' or endpoint.username:
            raise ValueError('local loopback control API required')

    def call(self, path, body=None):
        request = Request(self.config['url'] + path, data=json.dumps(body or {}).encode(),
                          headers={'Authorization': 'Bearer ' + self.config['token'],
                                   'Content-Type': 'application/json'}, method='POST')
        try:
            with urlopen(request, timeout=10) as response:
                result = json.load(response)
                print(json.dumps(dict(control_path=path, status=response.status)), file=sys.stderr, flush=True)
                return result
        except HTTPError as exc:
            # Server errors contain only controlled error codes/stages, never ownership tokens.
            error = json.load(exc)
            print(json.dumps(dict(control_path=path, status=exc.code, detail=error.get('detail'))), file=sys.stderr, flush=True)
            raise

    def execute(self, attempt):
        stop, lost = threading.Event(), threading.Event()
        cancelled = threading.Event()
        path = '/control/attempts/' + attempt['id']

        def heartbeat():
            while not stop.wait(5):
                try:
                    reply = self.call(path + '/heartbeat', {'token': attempt['token']})
                    if reply.get('cancel_requested'):
                        cancelled.set()
                except Exception:
                    lost.set()
                    return

        thread = threading.Thread(target=heartbeat, daemon=True)
        thread.start()
        state = 'UNKNOWN'
        try:
            if attempt['image'] != self.config['image'] or attempt['dataset_id'] != 'synthetic-v1':
                raise ValueError('unregistered execution definition')
            digest = hashlib.sha256(Path(self.config['dataset']).read_bytes()).hexdigest()
            if digest != self.config['dataset_sha256'] or digest != attempt['dataset_sha256']:
                raise ValueError('registered dataset changed')
            runtime.create(attempt, self.config)
            # Fence immediately before launch. A lost response never triggers another create/start.
            reply = self.call(path + '/heartbeat', {'token': attempt['token']})
            if reply.get('cancel_requested'):
                cancelled.set()
            runtime.command(['start', runtime.name(attempt)])
            while True:
                observation = runtime.inspect(attempt, self.config)
                if not observation['State']['Running']:
                    if runtime.deadline_exceeded(observation, attempt['request']['time_limit_s']):
                        state = 'TIMED_OUT'
                    break
                if lost.is_set():
                    runtime.terminate(attempt, self.config)
                    raise RuntimeError('lease heartbeat lost')
                if cancelled.is_set():
                    observation = runtime.terminate(attempt, self.config)
                    state = 'CANCELLED'
                    break
                if runtime.deadline_exceeded(observation, attempt['request']['time_limit_s']):
                    observation = runtime.terminate(attempt, self.config)
                    state = 'TIMED_OUT'
                    break
                time.sleep(0.1)
            runtime.capture_log(attempt, self.config)
            if state not in ('TIMED_OUT', 'CANCELLED'):
                state = 'FAILED'
                try:
                    validate_output(runtime.output_path(self.config, attempt), observation['State']['ExitCode'])
                    state = 'SUCCEEDED'
                except (ValueError, OSError, csv.Error, OverflowError):
                    pass
            if lost.is_set():
                state = 'UNKNOWN'
            reply = self.call(path + '/report', {'token': attempt['token'], 'status': state})
            return reply['status']
        except Exception:
            # Uncertain launch/report: retain the owned container and reservation for reconciliation.
            try:
                runtime.terminate(attempt, self.config)
            except Exception:
                pass
            try:
                self.call(path + '/report', {'token': attempt['token'], 'status': 'UNKNOWN'})
            except Exception:
                pass  # Lease expiration remains authoritative if the API is unreachable.
            raise
        finally:
            stop.set()
            thread.join(timeout=11)

    def run_once(self):
        attempt = self.call('/control/claim')
        if attempt is None:
            return {'status': 'IDLE'}
        return {'job_id': attempt['job_id'], 'attempt_id': attempt['id'], 'status': self.execute(attempt)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True, type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(Worker(json.loads(args.config.read_text())).run_once()), flush=True)
    except Exception as exc:
        # Do not print authenticated URLs/configuration or untrusted exception strings.
        print(json.dumps({'status': 'UNRESOLVED', 'error_type': type(exc).__name__}), flush=True)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
