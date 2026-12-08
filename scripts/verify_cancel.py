"""Bounded real PostgreSQL/Docker cancellation races; only owned temporary resources."""
from concurrent.futures import ThreadPoolExecutor
import json
import signal
import threading
import time
import sys
from unittest.mock import patch
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from verify_worker import WorkerRun, BODY
from worker import runtime
from worker.main import Worker

GATES = ['project dependencies', 'review regression tests', 'isolated PostgreSQL', 'migration and roles', 'image and API',
         'normal completion and readback regression', 'queued cancellation and claim race',
         'running cancellation confirms exit', 'completion and cancellation races',
         'failed and timed-out terminal regression', 'late natural exit and delayed start', 'unconfirmed cancellation retains capacity',
         'owned cleanup and persistent outputs']


class CancelRun(WorkerRun):
    def __init__(self):
        super().__init__()
        self.data['kind'] = 'cancellation'
        self.data['workload_envelope'] = dict(target='local desktop-linux arm64',
                                             node_job_cpu=2, node_job_memory_mb=1024,
                                             maximum_live_tasks=1, concurrent_race_requests=2,
                                             cases='one queued race, three completion orders, one running cancellation, one uncertain attempt',
                                             purpose='correctness only; no load/scale claim')
        self.save()

    def cancel(self, job, user=0, expected=(200, 202)):
        headers = {} if user is None else {'Authorization': 'Bearer ' + self.passwords[2 + user]}
        try:
            with urlopen(Request(self.url + '/jobs/' + job + '/cancel', data=b'', headers=headers, method='POST'), timeout=15) as response:
                status, value = response.status, json.load(response)
        except HTTPError as exc:
            status, value = exc.code, json.load(exc)
        self.data.setdefault('cancel_checks', []).append(dict(job_id=job, status=status, response=value))
        self.save()
        assert status in expected, (status, value)
        return value

    def fault_image(self, mode):
        cached = self.data.get('test_only_fault_images', {}).get(mode)
        if cached:
            self.select_image(cached)
        else:
            super().fault_image(mode)

    def reserved(self):
        import psycopg
        with psycopg.connect(self.admin_dsn) as conn:
            return conn.execute("SELECT count(*) FROM researchdock.attempts WHERE state IN ('RUNNING','UNKNOWN')").fetchone()[0]

    def attempt(self, job):
        import psycopg
        with psycopg.connect(self.admin_dsn) as conn:
            row = conn.execute('SELECT a.id,a.token,j.request FROM researchdock.attempts a JOIN researchdock.jobs j ON j.id=a.job_id WHERE j.id=%s', (job,)).fetchone()
        if row is None:
            return None
        return dict(id=str(row[0]), token=str(row[1]), job_id=job, request=row[2])

    def report(self, attempt, state, expected=200):
        return self.http('POST', '/control/attempts/' + attempt['id'] + '/report',
                         dict(token=attempt['token'], status=state), worker=True, expected=expected)

    def success_regression(self):
        import psycopg
        self.success()
        job, _ = self.completed
        self.cancel(job, expected=(409,))
        assert self.http('POST', '/jobs', BODY, key='worker-success')['id'] == job
        self.http('POST', '/jobs', dict(BODY, cpu=2), key='worker-success', expected=409)
        result = self.http('GET', '/jobs/' + job + '/artifacts/summary.json')
        assert result['groups'][0]['mean'] == 2.0
        self.http('GET', '/jobs/' + job + '/artifacts/summary.json', user=1, expected=404)
        # Ordinary Worker.run_once first claim, distinct from a retry or manual claim.
        with psycopg.connect(self.admin_dsn) as conn:
            attempts = conn.execute('SELECT id,attempt_no,state FROM researchdock.attempts WHERE job_id=%s',
                                    (job,)).fetchall()
            reserved = conn.execute("SELECT COALESCE(sum(cpu),0),COALESCE(sum(memory_mb),0) "
                                    "FROM researchdock.attempts WHERE state IN ('RUNNING','UNKNOWN')").fetchone()
            retry_count = conn.execute("SELECT count(*) FROM researchdock.attempt_events e "
                                       "JOIN researchdock.attempts a ON a.id=e.attempt_id "
                                       "WHERE a.job_id=%s AND e.event='RETRY_REQUESTED'", (job,)).fetchone()[0]
        assert len(attempts) == 1 and attempts[0][1:] == (1, 'SUCCEEDED')
        assert reserved == (0, 0) and retry_count == 0
        self.data['normal_first_attempt'] = dict(job_id=job, attempt_id=str(attempts[0][0]),
                                                attempt_no=1, status='SUCCEEDED', retry_requests=0,
                                                entrypoint='python -m worker.main; Worker.run_once',
                                                owner_download_passed=True, reserved_cpu=0,
                                                reserved_memory_mb=0)
        self.save()
        with psycopg.connect(self.admin_dsn, autocommit=True) as conn:
            try:
                conn.execute("UPDATE researchdock.jobs SET status='FAILED' WHERE id=%s", (job,))
            except psycopg.errors.CheckViolation:
                self.data['new_transition_guard_terminal_immutability'] = 'PASSED'
            else:
                raise AssertionError('migration 003 allowed a terminal rewrite')

    def queued(self):
        job = self.submit('cancel-queued')
        self.cancel(job, user=1, expected=(404,))
        self.cancel(job, user=None, expected=(401,))
        self.http('POST', '/jobs/' + job + '/cancel', {}, worker=True, expected=401)
        self.query(job, 'QUEUED')
        assert self.cancel(job, expected=(200,))['status'] == 'CANCELLED'
        self.cancel(job, expected=(200,))
        replay = self.http('POST', '/jobs', BODY, key='cancel-queued')
        assert replay['id'] == job and replay['status'] == 'CANCELLED'
        assert self.http('POST', '/control/claim', {}, worker=True) is None
        assert self.attempt(job) is None
        self.http('GET', '/jobs/' + job + '/artifacts/summary.json', expected=409)
        raced = self.submit('cancel-claim-race')
        gate = threading.Barrier(2)
        def claim():
            gate.wait(timeout=5)
            return self.http('POST', '/control/claim', {}, worker=True)
        def cancel():
            gate.wait(timeout=5)
            return self.cancel(raced)
        with ThreadPoolExecutor(max_workers=2) as pool:
            claimant, canceller = pool.submit(claim), pool.submit(cancel)
            attempt, outcome = claimant.result(timeout=20), canceller.result(timeout=20)
        if attempt:
            assert attempt['job_id'] == raced and outcome['status'] == 'CANCEL_REQUESTED'
            assert Worker(self.workers[0]).execute(attempt) == 'CANCELLED'
        else:
            assert outcome['status'] == 'CANCELLED' and self.attempt(raced) is None
        self.query(raced, 'CANCELLED')
        assert self.reserved() == 0

    def running(self):
        self.fault_image('timeout')
        job = self.submit('cancel-running', time_limit_s=30)
        launched = self.launch()
        process = launched[0]
        deadline = time.monotonic() + 15
        while True:
            attempt = self.attempt(job)
            if attempt:
                try:
                    if runtime.inspect(attempt, self.workers[0])['State']['Running']:
                        break
                except RuntimeError:
                    pass
            assert process.poll() is None and time.monotonic() < deadline
            time.sleep(0.1)
        # Pause only this owned Worker so the live-container rejection is deterministic.
        process.send_signal(signal.SIGSTOP)
        try:
            self.cancel(job, user=1, expected=(404,))
            assert self.cancel(job, expected=(202,))['status'] == 'CANCEL_REQUESTED'
            self.cancel(job, expected=(202,))
            self.report(attempt, 'CANCELLED', expected=409)
            self.query(job, 'CANCEL_REQUESTED')
            assert self.reserved() == 1
        finally:
            process.send_signal(signal.SIGCONT)
        outcome = self.finish(launched)
        assert outcome['status'] == 'CANCELLED'
        assert not runtime.inspect(attempt, self.workers[0])['State']['Running']
        assert self.query(job, 'CANCELLED')['result']['termination_confirmed']
        assert self.reserved() == 0
        self.cancel(job, expected=(200,))
        self.report(attempt, 'SUCCEEDED', expected=409)
        self.http('GET', '/jobs/' + job + '/artifacts/summary.json', expected=409)
        self.select_image(self.normal_image)

    def completion_races(self):
        for order in ('cancel-first', 'complete-first', 'concurrent'):
            job = self.submit(order)
            attempt = self.http('POST', '/control/claim', {}, worker=True)
            runtime.create(attempt, self.workers[0])
            runtime.command(['start', runtime.name(attempt)])
            deadline = time.monotonic() + 10
            while runtime.inspect(attempt, self.workers[0])['State']['Running']:
                assert time.monotonic() < deadline
                time.sleep(0.1)
            if order == 'cancel-first':
                self.cancel(job, expected=(202,))
                result = self.report(attempt, 'SUCCEEDED')
                assert result['status'] == 'CANCELLED'
            elif order == 'complete-first':
                result = self.report(attempt, 'SUCCEEDED')
                assert result['status'] == 'SUCCEEDED'
                self.cancel(job, expected=(409,))
            else:
                gate = threading.Barrier(2)
                def complete():
                    gate.wait(timeout=5)
                    return self.report(attempt, 'SUCCEEDED')
                def cancel():
                    gate.wait(timeout=5)
                    return self.cancel(job, expected=(202, 409))
                with ThreadPoolExecutor(max_workers=2) as pool:
                    one, two = pool.submit(complete), pool.submit(cancel)
                    result, cancel_result = one.result(timeout=20), two.result(timeout=20)
                assert ((result['status'] == 'SUCCEEDED' and cancel_result['status'] == 'SUCCEEDED')
                        or (result['status'] == 'CANCELLED' and cancel_result['status'] == 'CANCEL_REQUESTED'))
            final = self.query(job, result['status'])
            if result['status'] == 'CANCELLED':
                assert 'artifacts' not in final['result']
            self.report(attempt, 'SUCCEEDED', expected=409)
            assert self.reserved() == 0

    def terminal_regressions(self):
        self.fault_image('exit')
        job = self.submit('failure-regression')
        assert self.finish(self.launch())['status'] == 'FAILED'
        self.query(job, 'FAILED')
        self.cancel(job, expected=(409,))
        self.select_image(self.normal_image)
        self.timeout()  # Report/heartbeat changed: this existing bounded regression is affected.

    def uncertain(self):
        import psycopg
        self.fault_image('timeout')
        job = self.submit('unconfirmed')
        attempt = self.http('POST', '/control/claim', {}, worker=True)
        runtime.create(attempt, self.workers[0])
        runtime.command(['start', runtime.name(attempt)])
        self.cancel(job, expected=(202,))
        self.report(attempt, 'CANCELLED', expected=409)
        assert runtime.inspect(attempt, self.workers[0])['State']['Running']
        # Isolated DB-clock fault injection represents a Worker losing contact while
        # cancellation is pending; the old container is still demonstrably running.
        with psycopg.connect(self.admin_dsn) as conn:
            conn.execute("UPDATE researchdock.attempts SET lease_until=clock_timestamp()-interval '1 second' WHERE id=%s", (attempt['id'],))
        self.query(job, 'UNKNOWN')
        assert runtime.inspect(attempt, self.workers[0])['State']['Running']
        self.cancel(job, expected=(409,))
        self.report(attempt, 'CANCELLED', expected=409)
        assert self.reserved() == 1
        self.submit('capacity-remains-quarantined', cpu=2)
        assert self.http('POST', '/control/claim', {}, worker=True) is None
        self.data['unknown_capacity_retained_while_container_running'] = True
        # Only final owned cleanup stops this container; no reconciliation/retry is implied.

    def run(self):
        return self.run_checks([self.dependencies, self.review_regressions, self.postgres, self.migration, self.image,
                                self.success_regression, self.queued, self.running,
                                self.completion_races, self.terminal_regressions, self.late_exit, self.uncertain], GATES)

    def review_regressions(self):
        for pattern in ('test_deadlines.py', 'test_worker_verifier.py'):
            self.command([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', pattern])

    def late_exit(self):
        from tasks.statistics.validate_output import validate_output
        self.fault_image('late')
        for mode in ('delayed-start-response', 'server-success-guard'):
            job = self.submit('review-' + mode, time_limit_s=1)
            attempt = self.http('POST', '/control/claim', {}, worker=True)
            assert attempt['job_id'] == job
            original = runtime.command

            def delayed(args, *positional, **keywords):
                response = original(args, *positional, **keywords)
                if args[0] == 'start':
                    # Test-side delay: real container keeps running independently.
                    time.sleep(3)
                return response

            if mode == 'delayed-start-response':
                with patch.object(runtime, 'command', side_effect=delayed):
                    assert Worker(self.workers[0]).execute(attempt) == 'TIMED_OUT'
            else:
                runtime.create(attempt, self.workers[0])
                delayed(['start', runtime.name(attempt)])
                assert self.report(attempt, 'SUCCEEDED')['status'] == 'TIMED_OUT'
            observed = runtime.inspect(attempt, self.workers[0])
            assert not observed['State']['Running'] and observed['State']['ExitCode'] == 0
            assert runtime.deadline_exceeded(observed, 1)
            assert validate_output(runtime.output_path(self.workers[0], attempt), 0)
            result = self.query(job, 'TIMED_OUT')['result']
            assert result['termination_confirmed'] and 'artifacts' not in result
            assert self.reserved() == 0
            self.data.setdefault('deadline_boundary_checks', []).append(dict(
                mode=mode, status='TIMED_OUT', exit_code=0, valid_outputs=True,
                termination_confirmed=True, injected_start_response_delay_s=3))
            self.save()
        self.select_image(self.normal_image)


if __name__ == '__main__':
    raise SystemExit(CancelRun().run())
