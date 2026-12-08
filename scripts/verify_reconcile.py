"""One real UNKNOWN quarantine-to-release scenario, with isolated failure evidence."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
import secrets
import shlex
import shutil
import sys
import threading
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from verify_cancel import CancelRun
from verify_api import DOCKER, ROOT
from worker import runtime

BASELINE = 'runs/researchdock-api-20261126T135349-a2615ff6/results.json'
GATES = ['project dependencies and evidence tests', 'isolated PostgreSQL', 'migration and permissions',
         'registered images and API', 'UNKNOWN retains last capacity',
         'ordinary-user denial and unverifiable evidence retain capacity',
         'atomic concurrent reconciliation releases capacity once',
         'late Worker fenced and queued task claimable', 'owned cleanup and evidence retention']


class ReconcileRun(CancelRun):
    def __init__(self):
        super().__init__()
        self.data['kind'] = 'manual UNKNOWN reconciliation'
        self.data['baseline'] = BASELINE
        self.passwords.append(secrets.token_urlsafe(32))
        self.record_lock = threading.Lock()
        self.data['workload_envelope'] = dict(target='local desktop-linux arm64', node_cpu=2,
                                             node_memory_mb=1024, live_tasks_max=1,
                                             held_jobs=1, queued_jobs=1, concurrent_admin_requests=2,
                                             purpose='bounded correctness; no load claim')

    def dependencies_and_tests(self):
        self.dependencies()
        for pattern in ('test_reconciliation.py', 'test_deadlines.py', 'test_worker_verifier.py'):
            self.command([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', pattern])

    def migration(self):
        import psycopg
        super().migration()
        with psycopg.connect(self.admin_dsn) as conn:
            conn.execute("INSERT INTO researchdock.principals(id) VALUES ('reconciliation-admin')")
        with psycopg.connect(self.app_dsn) as conn:
            try:
                conn.execute("INSERT INTO researchdock.attempt_events(event) VALUES ('unauthorized')")
            except psycopg.errors.InsufficientPrivilege:
                self.data['ordinary_db_cannot_write_audit'] = True
            else:
                raise AssertionError('submission role can forge audit')

    def start_api(self):
        previous = os.environ.get('PATH', '')
        if getattr(self, 'unreachable', False):
            os.environ['PATH'] = str(self.private / 'unreachable-bin') + os.pathsep + previous
        try:
            super().start_api()
        finally:
            os.environ['PATH'] = previous

    def image(self):
        super().image()
        self.control['reconciliation_admin_tokens'] = {self.passwords[7]: 'reconciliation-admin'}
        self.stop_api()
        self.private_json('control.json', self.control)
        self.start_api()
        # Reuse the accepted immutable test-only image if present; build only if absent.
        baseline = json.loads((ROOT / BASELINE).read_text())
        image_id = baseline['test_only_fault_images']['timeout']
        code, _, _ = self.command(DOCKER + ['image', 'inspect', image_id, '--format', '{{.Id}}'], expected=None)
        if code == 0:
            self.data['test_only_fault_images'] = {'timeout': image_id}
            self.select_image(image_id)
        else:
            self.fault_image('timeout')
        self.data['held_image'] = self.control['image']
        wrapper = self.private / 'unreachable-bin'
        wrapper.mkdir()
        docker = shutil.which('docker')
        assert docker
        # Only this API generation sees this test-side unreachable Engine socket.
        (wrapper / 'docker').write_text('#!/bin/sh\nshift 2\nexec ' + shlex.quote(docker)
                                        + ' --host ' + shlex.quote('unix://' + str(self.private / 'absent.sock'))
                                        + ' "$@"\n')
        (wrapper / 'docker').chmod(0o700)
        self.save()

    def reconcile(self, expected=200, token=None, container_id=None):
        headers = {'Content-Type': 'application/json'}
        if token is not None:
            headers['Authorization'] = 'Bearer ' + token
        body = dict(container_id=container_id or self.container_id)
        req = Request(self.url + '/admin/attempts/' + self.held['id'] + '/reconcile',
                      data=json.dumps(body).encode(), headers=headers, method='POST')
        try:
            with urlopen(req, timeout=40) as response:
                status, value = response.status, json.load(response)
        except HTTPError as exc:
            status, value = exc.code, json.load(exc)
        with self.record_lock:
            self.data.setdefault('reconciliation_checks', []).append(dict(status=status, expected=expected, response=value))
            self.save()
        assert status == expected, (status, value)
        return value

    def snapshot(self, label):
        import psycopg
        with psycopg.connect(self.admin_dsn) as conn:
            a = conn.execute('SELECT state,cpu,memory_mb FROM researchdock.attempts WHERE id=%s',
                             (self.held['id'],)).fetchone()
            used = conn.execute("SELECT COALESCE(sum(cpu),0),COALESCE(sum(memory_mb),0) "
                                "FROM researchdock.attempts WHERE state IN ('RUNNING','UNKNOWN')").fetchone()
            events = conn.execute("SELECT count(*) FROM researchdock.attempt_events "
                                  "WHERE attempt_id=%s AND event='RECONCILED'", (self.held['id'],)).fetchone()[0]
            queued = conn.execute('SELECT status FROM researchdock.jobs WHERE id=%s', (self.queued_job,)).fetchone()[0]
        item = dict(label=label, attempt_id=self.held['id'], attempt_state=a[0],
                    reserved_cpu=int(used[0]), reserved_memory_mb=int(used[1]),
                    reconciliation_count=events, queued_job=self.queued_job, queued_state=queued)
        self.data.setdefault('capacity_chain', []).append(item)
        self.save()
        return item

    def quarantine(self):
        import psycopg
        self.held_job = self.submit('held', cpu=2, memory_mb=1024, time_limit_s=300)
        self.held = self.http('POST', '/control/claim', {}, worker=True)
        assert self.held['job_id'] == self.held_job
        runtime.create(self.held, self.workers[0])
        runtime.command(['start', runtime.name(self.held)])
        observed = runtime.inspect(self.held, self.workers[0])
        assert observed['State']['Running']
        self.container_id = observed['Id']
        self.queued_job = self.submit('waiting', user=1)
        with psycopg.connect(self.admin_dsn) as conn:
            conn.execute("UPDATE researchdock.attempts SET lease_until=clock_timestamp()-interval '1 second' WHERE id=%s",
                         (self.held['id'],))
        self.query(self.held_job, 'UNKNOWN')
        assert self.http('POST', '/control/claim', {}, worker=True) is None
        assert self.snapshot('quarantined')['reserved_cpu'] == 2
        # No unaudited UNKNOWN transition, even through the trusted DB role.
        with psycopg.connect(self.control_dsn) as conn:
            try:
                conn.execute("UPDATE researchdock.attempts SET state='FAILED',finished_at=clock_timestamp() WHERE id=%s",
                             (self.held['id'],))
            except psycopg.errors.CheckViolation:
                self.data['unaudited_resolution_rejected'] = True
            else:
                raise AssertionError('UNKNOWN was released without audit')

    def retain(self):
        for token in (None, self.passwords[2], self.passwords[3], self.passwords[5]):
            self.reconcile(expected=403, token=token)
        self.reconcile(expected=409, token=self.passwords[7])
        self.reconcile(expected=409, token=self.passwords[7], container_id='0' * 64)
        self.stop_api()
        self.unreachable = True
        self.start_api()
        try:
            self.reconcile(expected=503, token=self.passwords[7])
        finally:
            self.stop_api()
            self.unreachable = False
            self.start_api()
        assert runtime.inspect(self.held, self.workers[0])['State']['Running']
        assert self.http('POST', '/control/claim', {}, worker=True) is None
        item = self.snapshot('live-unreachable-mismatch-retained')
        assert item['attempt_state'] == 'UNKNOWN' and item['reserved_cpu'] == 2
        assert item['reconciliation_count'] == 0 and item['queued_state'] == 'QUEUED'

    def release(self):
        import psycopg
        # Operator/test action, not the reconcile endpoint: explicitly stop this owned container.
        observed = runtime.terminate(self.held, self.workers[0])
        assert not observed['State']['Running'] and observed['State']['ExitCode'] != 0
        assert self.snapshot('exit-observed-still-quarantined')['reserved_cpu'] == 2
        # Fail after attempt/audit writes to prove the entire final transaction rolls back.
        with psycopg.connect(self.admin_dsn) as conn:
            conn.execute("CREATE FUNCTION researchdock.test_reconciliation_abort() RETURNS trigger "
                         "LANGUAGE plpgsql AS $$ BEGIN IF OLD.status='UNKNOWN' THEN "
                         "RAISE EXCEPTION 'synthetic final publication failure'; END IF; RETURN NEW; END; $$")
            conn.execute("CREATE TRIGGER test_reconciliation_abort AFTER UPDATE ON researchdock.jobs "
                         "FOR EACH ROW EXECUTE FUNCTION researchdock.test_reconciliation_abort()")
        try:
            self.reconcile(expected=503, token=self.passwords[7])
        finally:
            with psycopg.connect(self.admin_dsn) as conn:
                conn.execute('DROP TRIGGER test_reconciliation_abort ON researchdock.jobs')
                conn.execute('DROP FUNCTION researchdock.test_reconciliation_abort()')
        rolled_back = self.snapshot('synthetic-publication-failure-rolled-back')
        assert rolled_back['attempt_state'] == 'UNKNOWN' and rolled_back['reserved_cpu'] == 2
        assert rolled_back['reconciliation_count'] == 0
        self.data['atomic_publication_rollback'] = True
        gate = threading.Barrier(2)
        def resolve():
            gate.wait(timeout=5)
            return self.reconcile(token=self.passwords[7])
        with ThreadPoolExecutor(max_workers=2) as pool:
            one, two = pool.submit(resolve), pool.submit(resolve)
            responses = [one.result(timeout=45), two.result(timeout=45)]
        assert sorted(r['applied'] for r in responses) == [False, True]
        assert len({r['event_id'] for r in responses}) == 1
        assert all(r['status'] == 'FAILED' for r in responses)
        repeated = self.reconcile(token=self.passwords[7])
        assert not repeated['applied'] and repeated['event_id'] == responses[0]['event_id']
        item = self.snapshot('resolved-and-released')
        assert item['attempt_state'] == 'FAILED' and item['reserved_cpu'] == 0
        assert item['reserved_memory_mb'] == 0 and item['reconciliation_count'] == 1
        with psycopg.connect(self.admin_dsn) as conn:
            row = conn.execute("SELECT actor,evidence,from_state,to_state,at FROM researchdock.attempt_events "
                               "WHERE attempt_id=%s AND event='RECONCILED'", (self.held['id'],)).fetchone()
            assert row[0] == 'reconciliation-admin' and row[2:4] == ('UNKNOWN', 'FAILED')
            assert row[1]['container_id'] == self.container_id and row[1]['termination_confirmed']
            self.data['committed_reconciliation'] = dict(actor=row[0], evidence=row[1],
                                                       from_state=row[2], to_state=row[3], at=row[4].isoformat())
        with psycopg.connect(self.control_dsn) as conn:
            try:
                conn.execute("UPDATE researchdock.attempt_events SET evidence='{}'::jsonb "
                             "WHERE attempt_id=%s AND event='RECONCILED'",
                             (self.held['id'],))
            except psycopg.errors.CheckViolation:
                self.data['audit_append_only'] = True
            else:
                raise AssertionError('audit update allowed')
        with psycopg.connect(self.control_dsn) as conn:
            try:
                conn.execute("DELETE FROM researchdock.attempt_events WHERE attempt_id=%s AND event='RECONCILED'",
                             (self.held['id'],))
            except psycopg.errors.InsufficientPrivilege:
                self.data['audit_delete_privilege_absent'] = True
            else:
                raise AssertionError('control role gained audit delete permission')
        self.save()

    def successor(self):
        self.report(self.held, 'SUCCEEDED', expected=409)
        self.report(self.held, 'UNKNOWN', expected=409)
        self.http('POST', '/control/attempts/' + self.held['id'] + '/heartbeat',
                  {'token': self.held['token']}, worker=True, expected=409)
        self.query(self.held_job, 'FAILED')
        self.http('POST', '/jobs/' + self.held_job + '/retry',
                  {'previous_attempt_id': self.held['id']}, expected=409)
        self.select_image(self.normal_image)
        following = self.http('POST', '/control/claim', {}, worker=True)
        assert following['job_id'] == self.queued_job and following['id'] != self.held['id']
        self.snapshot('successor-claimed')
        from worker.main import Worker
        assert Worker(self.workers[0]).execute(following) == 'SUCCEEDED'
        self.query(self.queued_job, 'SUCCEEDED', user=1)
        self.completed = (self.queued_job, following['id'])
        self.data['successor_attempt_id'] = following['id']
        self.save()

    def run(self):
        return self.run_checks([self.dependencies_and_tests, self.postgres, self.migration, self.image,
                                self.quarantine, self.retain, self.release, self.successor], GATES)


if __name__ == '__main__':
    raise SystemExit(ReconcileRun().run())
