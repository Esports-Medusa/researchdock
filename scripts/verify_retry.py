"""Real fixed-template two-attempt acceptance; no automatic retry or recovery."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stderr
import hashlib
import json
import os
import subprocess
import sys
import threading
from uuid import uuid4

from verify_cancel import CancelRun
from verify_api import ROOT
from worker import runtime
from worker.main import Worker

GATES = ['dependencies and affected unit tests', 'isolated PostgreSQL', 'bounded attempt migration',
         'registered statistics image and API', 'first permission failure and confirmed exit',
         'concurrent retry and claim then successful second attempt',
         'second failure exhausts limit', 'UNKNOWN cancelled and permanent failures denied',
         'owned cleanup and persistent evidence']


class RetryRun(CancelRun):
    def __init__(self):
        super().__init__()
        self.data['kind'] = 'one manual statistics retry'
        self.data['baseline'] = 'runs/researchdock-api-20261126T152759-fa22fa54/results.json'
        self.data['workload_envelope'] = dict(node_cpu=2, node_memory_mb=1024,
                                             max_live_containers=1, max_attempts_per_job=2,
                                             concurrent_requests=2, cases='success, exhaustion, exclusions')
        self.record_lock = threading.Lock()

    def dependencies_and_tests(self):
        self.dependencies()
        for pattern in ('test_retry.py', 'test_statistics.py', 'test_deadlines.py', 'test_reconciliation.py'):
            self.command([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', pattern])

    def fault_launch(self, mode='permission'):
        identifier = uuid4().hex
        config = self.private_json('worker-' + identifier + '.json', self.workers[0])
        log = self.folder / ('worker-' + identifier + '.log')
        env = os.environ.copy()
        for key in ('RESEARCHDOCK_CONTROL_CONFIG', 'RESEARCHDOCK_DATABASE_URL', 'RESEARCHDOCK_DEV_TOKENS'):
            env.pop(key, None)
        env['RESEARCHDOCK_EXECUTION_LOG'] = str(log.with_suffix('.docker.jsonl'))
        args = [sys.executable, 'tests/retry_fault_entry.py', str(config), mode]
        with log.open('w') as handle:
            process = subprocess.Popen(args, cwd=ROOT, env=env, stdout=handle, stderr=handle)
        entry = dict(argv=args, pid=process.pid, started=self.now(), log=log.name)
        self.processes.append((process, entry, log))
        self.data.setdefault('worker_processes', []).append(entry)
        self.save()
        return process, entry, log

    def trace(self, job, label):
        import psycopg
        history = self.http('GET', '/jobs/' + job + '/attempts')
        with psycopg.connect(self.admin_dsn) as conn:
            cpu, memory = conn.execute("SELECT COALESCE(sum(cpu),0),COALESCE(sum(memory_mb),0) "
                                       "FROM researchdock.attempts WHERE state IN ('RUNNING','UNKNOWN')").fetchone()
            state = conn.execute('SELECT status,current_attempt FROM researchdock.jobs WHERE id=%s', (job,)).fetchone()
        self.data.setdefault('timeline', []).append(dict(job_id=job, label=label, status=state[0],
                                                        current_attempt=str(state[1]) if state[1] else None,
                                                        reserved_cpu=int(cpu), reserved_memory_mb=int(memory),
                                                        attempts=history['attempts']))
        self.save()
        return history['attempts']

    def retry(self, job, previous, user=0, expected=200):
        return self.http('POST', '/jobs/' + job + '/retry', {'previous_attempt_id': previous},
                         user=user, expected=expected)

    def first_failure(self):
        self.job = self.submit('retry-success', cpu=2, memory_mb=1024)
        outcome = self.finish(self.fault_launch())
        assert outcome['status'] == 'FAILED' and outcome['job_id'] == self.job
        self.first = self.attempt(self.job)
        result = self.query(self.job, 'FAILED')['result']
        assert result['exit_code'] == 75 and result['termination_confirmed']
        assert result['retry']['reason'] == 'OUTPUT_PERMISSION_DENIED'
        stopped = runtime.inspect(self.first, self.workers[0])
        assert not stopped['State']['Running']
        self.first_output = runtime.output_path(self.workers[0], self.first)
        self.first_output.chmod(0o755)  # Remove only this verifier's directory-permission fault.
        assert list(self.first_output.iterdir()) == []
        self.first_log = self.folder / 'artifacts-logs' / self.job / self.first['id'] / 'execution.json'
        self.log_hash = hashlib.sha256(self.first_log.read_bytes()).hexdigest()
        self.trace(self.job, 'first-failed-stopped-and-fault-removed')
        self.retry(self.job, self.first['id'], user=1, expected=404)
        self.http('GET', '/jobs/' + self.job + '/attempts', user=1, expected=404)

    def concurrent_success(self):
        gate = threading.Barrier(2)
        def request_retry():
            gate.wait(timeout=5)
            return self.retry(self.job, self.first['id'])
        with ThreadPoolExecutor(max_workers=2) as pool:
            one, two = pool.submit(request_retry), pool.submit(request_retry)
            replies = [one.result(timeout=40), two.result(timeout=40)]
        assert sorted(r['applied'] for r in replies) == [False, True]
        assert len({r['event_id'] for r in replies}) == 1
        assert not self.retry(self.job, self.first['id'])['applied']
        history = self.trace(self.job, 'retry-queued-no-capacity')
        assert len(history) == 1
        self.http('GET', '/jobs/' + self.job + '/artifacts/summary.json', expected=409)
        gate = threading.Barrier(2)
        def claim():
            gate.wait(timeout=5)
            return self.http('POST', '/control/claim', {}, worker=True)
        with ThreadPoolExecutor(max_workers=2) as pool:
            one, two = pool.submit(claim), pool.submit(claim)
            claims = [one.result(timeout=40), two.result(timeout=40)]
        assert sum(c is not None for c in claims) == 1
        second = next(c for c in claims if c)
        assert second['job_id'] == self.job and second['id'] != self.first['id']
        assert second['token'] != self.first['token']
        history = self.trace(self.job, 'second-claimed-single-reservation')
        assert [a['status'] for a in history] == ['FAILED', 'RUNNING']
        assert self.data['timeline'][-1]['reserved_cpu'] == 2
        with (self.folder / 'second-worker.log').open('w') as log, redirect_stderr(log):
            assert Worker(self.workers[0]).execute(second) == 'SUCCEEDED'
        result = self.query(self.job, 'SUCCEEDED')['result']
        assert result['attempt_id'] == second['id']
        downloaded = self.http('GET', '/jobs/' + self.job + '/artifacts/summary.json')
        assert downloaded['groups'][0]['mean'] == 2.0
        self.http('GET', '/jobs/' + self.job + '/artifacts/summary.json', user=1, expected=404)
        assert runtime.output_path(self.workers[0], second) != self.first_output
        assert self.first_output.exists() and list(self.first_output.iterdir()) == []
        assert hashlib.sha256(self.first_log.read_bytes()).hexdigest() == self.log_hash
        self.report(self.first, 'SUCCEEDED', expected=409)
        self.report(self.first, 'UNKNOWN', expected=409)
        self.http('POST', '/control/attempts/' + self.first['id'] + '/heartbeat',
                  {'token': self.first['token']}, worker=True, expected=409)
        history = self.trace(self.job, 'second-succeeded-old-reports-rejected')
        assert [a['status'] for a in history] == ['FAILED', 'SUCCEEDED']
        assert [a['attempt_no'] for a in history] == [1, 2]
        assert history[0]['result']['retry']['exit_code'] == 75
        self.completed = (self.job, second['id'])
        self.data['first_log_preserved_sha256'] = self.log_hash
        self.data['success_job'] = self.job
        self.save()

    def exhausted(self):
        job = self.submit('retry-exhausted', cpu=2, memory_mb=1024)
        assert self.finish(self.fault_launch())['status'] == 'FAILED'
        first = self.attempt(job)
        self.retry(job, first['id'])
        assert self.finish(self.fault_launch())['status'] == 'FAILED'
        history = self.trace(job, 'second-failed-exhausted')
        assert len(history) == 2 and all(a['status'] == 'FAILED' for a in history)
        self.retry(job, history[1]['id'], expected=409)
        assert not self.retry(job, first['id'])['applied']
        assert self.http('POST', '/control/claim', {}, worker=True) is None
        assert len(self.trace(job, 'no-third-attempt')) == 2

    def exclusions(self):
        job = self.submit('nonretryable')
        assert self.finish(self.fault_launch('nonretry'))['status'] == 'FAILED'
        previous = self.attempt(job)
        assert self.query(job, 'FAILED')['result'].get('retry') is None
        self.retry(job, previous['id'], expected=409)
        self.trace(job, 'permanent-failure-denied')
        cancelled = self.submit('cancelled')
        self.cancel(cancelled, expected=(200,))
        self.retry(cancelled, str(uuid4()), expected=409)
        unknown = self.submit('unknown-quarantine', cpu=2, memory_mb=1024)
        attempt = self.http('POST', '/control/claim', {}, worker=True)
        assert attempt['job_id'] == unknown
        self.report(attempt, 'UNKNOWN')
        self.retry(unknown, attempt['id'], expected=409)
        assert self.http('POST', '/control/claim', {}, worker=True) is None
        self.trace(unknown, 'UNKNOWN-denied-and-capacity-retained')

    def run(self):
        return self.run_checks([self.dependencies_and_tests, self.postgres, self.migration, self.image,
                                self.first_failure, self.concurrent_success, self.exhausted, self.exclusions], GATES)


if __name__ == '__main__':
    raise SystemExit(RetryRun().run())
