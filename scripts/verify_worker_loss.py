"""Real isolated Worker loss and natural lease expiry, not host/node recovery."""
import time
import psycopg

from verify_reconcile import ReconcileRun, GATES
from worker import runtime


class WorkerLossRun(ReconcileRun):
    def __init__(self):
        super().__init__()
        self.data['kind'] = 'real owned Worker loss and natural lease expiry'
        self.data['baseline'] = 'runs/researchdock-api-20261130T154310-c00492af/results.json'
        self.data['workload_envelope'].update(worker_processes_killed=1,
                                               lease_expiry='natural DB clock; no lease UPDATE',
                                               purpose='bounded process-loss correctness; not physical node recovery')
        self.save()

    def quarantine(self):
        self.held_job = self.submit('held', cpu=2, memory_mb=1024, time_limit_s=300)
        process, entry, log = self.launch()
        deadline = time.monotonic() + 15
        while True:
            self.held = self.attempt(self.held_job)
            if self.held:
                try:
                    observed = runtime.inspect(self.held, self.workers[0])
                    if observed['State']['Running']:
                        break
                except RuntimeError:
                    pass
            assert process.poll() is None and time.monotonic() < deadline
            time.sleep(0.1)
        self.container_id = observed['Id']
        self.queued_job = self.submit('waiting', user=1)
        assert self.http('POST', '/control/claim', {}, worker=True) is None
        assert self.snapshot('running-before-Worker-loss')['reserved_cpu'] == 2
        # Only this verifier-owned process. Its independent container remains live.
        process.kill()
        assert process.wait(timeout=10) == -9
        entry.update(exit_code=-9, ended=self.now(), expected_fault='owned Worker SIGKILL')
        with psycopg.connect(self.admin_dsn) as conn:
            lease = conn.execute('SELECT lease_until FROM researchdock.attempts WHERE id=%s',
                                 (self.held['id'],)).fetchone()[0]
        self.data['worker_loss'] = dict(worker_log=log.name, expected_worker_exit=-9,
                                        attempt_id=self.held['id'],
                                        last_lease_until=lease.isoformat(),
                                        lease_modified_by_verifier=False, statuses=[])
        deadline = time.monotonic() + 55
        while True:
            value = self.http('GET', '/jobs/' + self.held_job)
            if not self.data['worker_loss']['statuses'] or self.data['worker_loss']['statuses'][-1] != value['status']:
                self.data['worker_loss']['statuses'].append(value['status'])
            if value['status'] == 'UNKNOWN':
                break
            assert value['status'] == 'RUNNING' and time.monotonic() < deadline
            time.sleep(1)
        assert runtime.inspect(self.held, self.workers[0])['State']['Running']
        assert self.http('POST', '/control/claim', {}, worker=True) is None
        state = self.snapshot('naturally-expired-UNKNOWN-retained')
        assert state['attempt_state'] == 'UNKNOWN' and state['reserved_cpu'] == 2
        assert state['reserved_memory_mb'] == 1024 and state['queued_state'] == 'QUEUED'
        with psycopg.connect(self.admin_dsn) as conn:
            final_lease, expired = conn.execute('SELECT lease_until,lease_until <= clock_timestamp() '
                                                'FROM researchdock.attempts WHERE id=%s',
                                                (self.held['id'],)).fetchone()
            assert final_lease == lease and expired
            assert conn.execute("SELECT count(*) FROM researchdock.attempt_events WHERE attempt_id=%s "
                                "AND event='lease expired'", (self.held['id'],)).fetchone()[0] == 1
        self.data['worker_loss'].update(container_still_running_after_expiry=True,
                                        expired_lease_unchanged=True, unknown_observed_at=self.now())
        self.save()

    def current_fencing(self):
        # competition() left a nonexecuting reservation blocking the FIFO head.
        self.http('POST', '/control/attempts/' + self.held['id'] + '/heartbeat',
                  {'token': self.held['token']}, worker=True, user=1, expected=409)
        deadline = time.monotonic() + 55
        while self.http('GET', '/jobs/' + self.held['job_id'])['status'] != 'UNKNOWN':
            assert time.monotonic() < deadline
            time.sleep(1)
        self.report(self.held, 'SUCCEEDED', expected=409)
        self.http('POST', '/control/attempts/' + self.held['id'] + '/heartbeat',
                  {'token': self.held['token']}, worker=True, expected=409)
        assert self.http('POST', '/control/claim', {}, worker=True) is None
        job, _ = self.completed
        with psycopg.connect(self.admin_dsn, autocommit=True) as conn:
            try:
                conn.execute("UPDATE researchdock.jobs SET status='FAILED' WHERE id=%s", (job,))
            except psycopg.errors.CheckViolation:
                self.data['database_terminal_immutability'] = 'PASSED'
            else:
                raise AssertionError('database allowed terminal rewrite')
        self.data['current_admission_fencing'] = dict(foreign_and_expired_reports_rejected=True,
                                                     FIFO_user_and_capacity_gates_passed=True,
                                                     expiry='natural; no lease UPDATE')
        self.save()

    def run(self):
        # Reuse only the affected admission gate, not the whole old M2 suite.
        return self.run_checks([self.dependencies_and_tests, self.postgres, self.migration, self.image,
                                self.quarantine, self.retain, self.release, self.successor,
                                self.competition, self.current_fencing],
                               GATES[:-1] + ['current atomic FIFO user and capacity admission',
                                             'current foreign and naturally expired fencing', GATES[-1]])


if __name__ == '__main__':
    raise SystemExit(WorkerLossRun().run())
