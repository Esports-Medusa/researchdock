"""New isolated PostgreSQL/Docker run; preserve earlier API/M1 acceptance evidence."""
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
import traceback
import uuid
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from verify_api import Run, ROOT, DOCKER
from verifier_safety import stop_owned_container

GATES = ['project dependency environment', 'verifier failure-reporting regression', 'isolated real PostgreSQL',
         'attempt migration and separated roles', 'immutable ARM64 statistics image',
         'independent Worker success and owner lookup', 'nonzero exit and invalid artifacts',
         'confirmed timeout', 'atomic competition and FIFO reservations',
         'expired and duplicate report fencing', 'owned cleanup and retained evidence']
BODY = dict(template='statistics', version='v1', dataset_id='synthetic-v1', parameters={},
            environment='local', cpu=1, memory_mb=128, time_limit_s=30)
BASE = 'python@sha256:a5a7017efc5969e00ae2b91c8eb0631049a569652aa4ffc4501769049ae45c72'


class WorkerRun(Run):
    def __init__(self):
        super().__init__()
        self.data['kind'] = 'worker-loop'
        self.processes = []
        self.workers = []
        self.passwords.extend(secrets.token_urlsafe(32) for _ in range(3))
        for directory in ('worker', 'tasks/statistics', 'scripts', 'tests'):
            for file in sorted((ROOT / directory).rglob('*')):
                if file.suffix in ('.py', '.sh', '.csv') or file.name in ('Dockerfile', '.dockerignore'):
                    self.data['source_sha256'][str(file.relative_to(ROOT))] = hashlib.sha256(file.read_bytes()).hexdigest()
        self.save()

    def image_tag(self, suffix):
        # The run ID contains an uppercase ISO date separator; Docker repository names cannot.
        return (self.name + '-' + suffix).lower()

    def check(self, name, operation):
        command_count = len(self.data['commands'])
        try:
            return super().check(name, operation)
        except Exception as exc:
            filename = f"failure-{len(self.data['checks']):02d}.traceback.txt"
            # Never capture frame locals (DSNs, bearer/attempt tokens or private configs).
            stack = ''.join(traceback.TracebackException.from_exception(exc, capture_locals=False).format())
            (self.folder / filename).write_text(self.sanitize(stack))
            detail = dict(stage=name, exception_type=type(exc).__name__,
                          message=self.sanitize(str(exc)), traceback=filename)
            commands = self.data['commands']
            if len(commands) > command_count and str(exc).startswith(f'command {len(commands)}:'):
                command = commands[-1]
                detail['command'] = dict(number=len(commands), **command)
                stderr = (self.folder / command['stderr']).read_text()
                detail['stderr_tail'] = self.sanitize(stderr[-2000:])
            detail['process_logs'] = ([f"api-{self.generation}.log"] if self.api_process is not None else [])
            detail['process_logs'] += [entry['log'] for entry in self.data.get('worker_processes', [])]
            self.data['checks'][-1]['failure_detail'] = detail
            # Cleanup diagnostics must not replace the original failure.
            self.data.setdefault('first_failure', detail)
            self.save()
            print(self.sanitize(f"FAILED [{name}]: {type(exc).__name__}: {exc}"), flush=True)
            print(f"Traceback: runs/{self.name}/{filename}", flush=True)
            if 'command' in detail:
                command = detail['command']
                print(f"Command {command['number']} exit={command['exit_code']}; stderr: runs/{self.name}/{command['stderr']}", flush=True)
                print(detail['stderr_tail'].strip(), flush=True)
            for log in detail['process_logs']:
                print(f"Process log (retained after cleanup): runs/{self.name}/{log}", flush=True)
            raise

    def verifier_regression(self):
        self.command([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests',
                      '-p', 'test_worker_verifier.py'])

    def migration(self):
        super().migration()
        import psycopg
        from psycopg import sql
        from psycopg.conninfo import conninfo_to_dict, make_conninfo
        args = conninfo_to_dict(self.admin_dsn)
        args.update(user='researchdock_control', password=self.passwords[4])
        self.control_dsn = make_conninfo(**args)
        with psycopg.connect(self.admin_dsn) as conn:
            conn.execute(sql.SQL('CREATE ROLE researchdock_control LOGIN PASSWORD {} NOSUPERUSER NOCREATEDB NOCREATEROLE').format(sql.Literal(self.passwords[4])))
            conn.execute('GRANT CONNECT ON DATABASE researchdock TO researchdock_control')
            conn.execute('GRANT USAGE ON SCHEMA researchdock TO researchdock_control')
            conn.execute('GRANT SELECT,UPDATE ON researchdock.jobs TO researchdock_control')
            conn.execute('GRANT SELECT,INSERT,UPDATE ON researchdock.attempts,researchdock.nodes,researchdock.attempt_events TO researchdock_control')
            conn.execute('GRANT SELECT ON researchdock.service_runtimes TO researchdock_control')
            conn.execute('GRANT USAGE ON ALL SEQUENCES IN SCHEMA researchdock TO researchdock_control')
            conn.execute("INSERT INTO researchdock.nodes(id,cpu,memory_mb,user_limit) VALUES ('local',2,1024,1)")
        with psycopg.connect(self.app_dsn) as conn:
            try:
                conn.execute("UPDATE researchdock.jobs SET status='RUNNING'")
            except psycopg.errors.InsufficientPrivilege:
                pass
            else:
                raise AssertionError('submission role gained mutation permission')
        self.data['control_role'] = 'researchdock_control'

    def private_json(self, name, value):
        file = self.private / name
        with file.open('w') as handle:
            os.chmod(file, 0o600)
            json.dump(value, handle)
        return file

    def image(self):
        # Reuse M1's recorded base digest; resolve and record the built immutable image.
        tag = self.image_tag('statistics')
        self.command(DOCKER + ['build', '--platform', 'linux/arm64', '--build-arg', 'BASE_IMAGE=' + BASE,
                              '--tag', tag, 'tasks/statistics'], timeout=600)
        _, out, _ = self.command(DOCKER + ['image', 'inspect', tag, '--format', '{{.Id}} {{.Os}}/{{.Architecture}} {{.Config.User}}'])
        image_id, platform, user = out.strip().split()
        assert platform == 'linux/arm64' and user == '10001:10001'
        self.normal_image = image_id
        self.data['statistics_image'] = dict(base=BASE, id=image_id, platform=platform, user=user)
        dataset = self.private / 'synthetic.csv'
        dataset.write_text('group,value\nalpha,1\nalpha,3\nbeta,10\n')
        dataset.chmod(0o444)
        self.execution = dict(image=image_id, deployment=self.name, node='local',
                              artifacts=str((self.folder / 'artifacts').resolve()),
                              dataset=str(dataset.resolve()), dataset_sha256=hashlib.sha256(dataset.read_bytes()).hexdigest())
        self.data['dataset_sha256'] = self.execution['dataset_sha256']
        self.control = dict(self.execution, database_url=self.control_dsn,
                            worker_tokens={self.passwords[5]: 'worker-a', self.passwords[6]: 'worker-b'})
        self.control_file = self.private_json('control.json', self.control)
        os.environ['RESEARCHDOCK_CONTROL_CONFIG'] = str(self.control_file)
        os.environ['RESEARCHDOCK_EXECUTION_LOG'] = str(self.folder / 'control-docker.jsonl')
        self.start_api()
        self.workers = [dict(self.execution, url=self.url, token=self.passwords[n]) for n in (5, 6)]
        api_config = json.loads((self.private / 'api.json').read_text())
        api_config['control_config'] = str(self.control_file)
        self.private_json('api.json', api_config)
        self.save()

    def http(self, method, path, body=None, user=0, expected=200, key=None, worker=False):
        token = self.passwords[(5 if worker else 2) + user]
        headers = {'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'}
        if key:
            headers['Idempotency-Key'] = key
        req = Request(self.url + path, data=None if body is None else json.dumps(body).encode(), headers=headers, method=method)
        try:
            with urlopen(req, timeout=40) as response:
                status, value = response.status, json.load(response)
        except HTTPError as exc:
            status, value = exc.code, json.load(exc)
        # Never log claim ownership tokens or request authorization.
        self.data.setdefault('http_checks', []).append(dict(method=method, path=path, status=status, expected=expected))
        self.save()
        assert status == expected, (path, status, value)
        return value

    def submit(self, key, user=0, **changes):
        return self.http('POST', '/jobs', dict(BODY, **changes), user=user, expected=201, key=key)['id']

    def launch(self, index=0, gate=None):
        identifier = uuid.uuid4().hex
        config = self.private_json(f'worker-{identifier}.json', self.workers[index])
        log = self.folder / f'worker-{identifier}.log'
        env = os.environ.copy()
        # Worker has no DB credentials/config; authenticate only to the control API.
        for key in ('RESEARCHDOCK_CONTROL_CONFIG', 'RESEARCHDOCK_DATABASE_URL', 'RESEARCHDOCK_DEV_TOKENS'):
            env.pop(key, None)
        env['RESEARCHDOCK_EXECUTION_LOG'] = str(log.with_suffix('.docker.jsonl'))
        args = [sys.executable, '-m', 'worker.main', '--config', str(config)]
        if gate is not None:
            args = [sys.executable, 'tests/worker_race_entry.py', str(config),
                    str(self.private / f'ready-{index}'), str(gate)]
        with log.open('w') as handle:
            process = subprocess.Popen(args, cwd=ROOT, env=env, stdout=handle, stderr=handle)
        entry = dict(argv=args, pid=process.pid, started=self.now(), log=log.name)
        self.processes.append((process, entry, log))
        self.data.setdefault('worker_processes', []).append(entry)
        self.save()
        return process, entry, log

    def finish(self, running):
        process, entry, log = running
        code = process.wait(timeout=100)
        entry.update(exit_code=code, ended=self.now())
        self.save()
        assert code == 0, log.name
        return json.loads(log.read_text().strip().splitlines()[-1])

    def query(self, job, state, user=0):
        result = self.http('GET', '/jobs/' + job, user=user)
        assert result['status'] == state, result
        self.http('GET', '/jobs/' + job, user=1-user, expected=404)
        self.data.setdefault('observed_jobs', []).append(result)
        self.save()
        return result

    def success(self):
        cloud = self.submit('cloud-stays-queued', environment='cloud')
        job = self.submit('worker-success')
        result = self.finish(self.launch())
        assert result['job_id'] == job and result['status'] == 'SUCCEEDED'
        observed = self.query(job, 'SUCCEEDED')['result']
        assert observed['termination_confirmed'] and observed['exit_code'] == 0 and observed['artifacts']
        output = self.folder / 'artifacts' / job / result['attempt_id']
        data = json.loads((output / 'summary.json').read_text())
        assert data['groups'] == [dict(group='alpha', count=2, mean=2.0, min=1.0, max=3.0),
                                  dict(group='beta', count=1, mean=10.0, min=10.0, max=10.0)]
        self.completed = (job, result['attempt_id'])
        self.query(cloud, 'QUEUED')

    def select_image(self, image):
        self.stop_api()
        self.control['image'] = image
        self.private_json('control.json', self.control)
        for config in self.workers:
            config['image'] = image
        self.start_api()

    def fault_image(self, mode):
        context = self.private / ('fault-' + mode)
        context.mkdir()
        (context / 'fault.py').write_bytes((ROOT / 'tests/worker_fault.py').read_bytes())
        (context / 'stats_cli.py').write_bytes((ROOT / 'tasks/statistics/stats_cli.py').read_bytes())
        (context / 'Dockerfile').write_text('FROM ' + getattr(self, 'fault_base', BASE) + '\nCOPY fault.py stats_cli.py /app/\nUSER 10001:10001\nENTRYPOINT ["python","/app/fault.py","' + mode + '"]\n')
        tag = self.image_tag(mode)
        self.command(DOCKER + ['build', '--platform', 'linux/arm64', '-t', tag, context], timeout=600)
        _, out, _ = self.command(DOCKER + ['image', 'inspect', tag, '--format', '{{.Id}}'])
        image_id = out.strip()
        self.data.setdefault('test_only_fault_images', {})[mode] = image_id
        self.select_image(image_id)

    def failure_cases(self):
        for mode, expected_exit in [('exit', 17), ('corrupt', 0)]:
            self.fault_image(mode)
            job = self.submit('fault-' + mode)
            result = self.finish(self.launch())
            assert result['status'] == 'FAILED'
            assert self.query(job, 'FAILED')['result']['exit_code'] == expected_exit
            # Exercise the server's evidence rejection while the lease is still current.
            from worker import runtime
            guarded_job = self.submit('server-guard-' + mode)
            attempt = self.http('POST', '/control/claim', {}, worker=True)
            assert attempt['job_id'] == guarded_job
            runtime.create(attempt, self.workers[0])
            runtime.command(['start', runtime.name(attempt)])
            deadline = time.monotonic() + 10
            while runtime.inspect(attempt, self.workers[0])['State']['Running']:
                assert time.monotonic() < deadline
                time.sleep(0.1)
            path = '/control/attempts/' + attempt['id'] + '/report'
            self.http('POST', path, dict(token=attempt['token'], status='SUCCEEDED'), worker=True, expected=409)
            self.query(guarded_job, 'RUNNING')
            self.http('POST', path, dict(token=attempt['token'], status='FAILED'), worker=True)
            self.query(guarded_job, 'FAILED')
        self.select_image(self.normal_image)

    def timeout(self):
        import psycopg
        self.fault_image('timeout')
        # Cross the five-second heartbeat interval before enforcing the deadline.
        job = self.submit('timeout', time_limit_s=6)
        result = self.finish(self.launch())
        assert result['status'] == 'TIMED_OUT'
        observed = self.query(job, 'TIMED_OUT')['result']
        assert observed['termination_confirmed'] and observed['exit_code'] != 0
        with psycopg.connect(self.admin_dsn) as conn:
            duration = conn.execute('SELECT extract(epoch FROM lease_until-started_at) FROM researchdock.attempts WHERE job_id=%s', (job,)).fetchone()[0]
            assert duration > 34, 'periodic Worker heartbeat did not extend its lease'
            self.data['periodic_heartbeat_lease_seconds_from_start'] = float(duration)
        self.select_image(self.normal_image)

    def competition(self):
        import psycopg
        job = self.submit('competition')
        gate = self.private / 'race-start'
        launches = [self.launch(index, gate) for index in (0, 1)]
        deadline = time.monotonic() + 15
        while not all((self.private / f'ready-{index}').exists() for index in (0, 1)):
            assert time.monotonic() < deadline, 'Worker start barrier not reached'
            time.sleep(0.05)
        gate.touch(exist_ok=False)
        outcomes = [self.finish(process) for process in launches]
        assert sorted(x['status'] for x in outcomes) == ['IDLE', 'SUCCEEDED']
        self.query(job, 'SUCCEEDED')
        with psycopg.connect(self.admin_dsn) as conn:
            assert conn.execute('SELECT count(*) FROM researchdock.attempts WHERE job_id=%s', (job,)).fetchone()[0] == 1
        # Separate owner-concurrency check while CPU and memory remain available.
        self.submit('user-reserved')
        user_held = self.http('POST', '/control/claim', {}, worker=True)
        self.submit('same-user-head')
        self.submit('other-user-younger', user=1)
        assert self.http('POST', '/control/claim', {}, user=1, worker=True) is None
        from worker.main import Worker
        assert Worker(self.workers[0]).execute(user_held) == 'SUCCEEDED'
        assert self.finish(self.launch())['status'] == 'SUCCEEDED'
        assert self.finish(self.launch(1))['status'] == 'SUCCEEDED'
        # Hold a reservation without executing; blocked FIFO head cannot be bypassed.
        self.submit('reserved')
        held = self.http('POST', '/control/claim', {}, worker=True)
        head = self.submit('blocked-head', user=1, cpu=2)
        self.submit('younger', user=1)
        assert self.http('POST', '/control/claim', {}, user=1, worker=True) is None
        self.query(head, 'QUEUED', user=1)
        self.held = held
        with psycopg.connect(self.admin_dsn) as conn:
            used = conn.execute("SELECT sum(cpu),sum(memory_mb) FROM researchdock.attempts WHERE state IN ('RUNNING','UNKNOWN')").fetchone()
            assert used == (1, 128)
            self.data['reserved_capacity'] = dict(cpu=int(used[0]), memory_mb=int(used[1]))

    def fencing(self):
        import psycopg
        job, attempt_id = self.completed
        with psycopg.connect(self.admin_dsn) as conn:
            token = str(conn.execute('SELECT token FROM researchdock.attempts WHERE id=%s', (attempt_id,)).fetchone()[0])
        path = '/control/attempts/' + attempt_id
        self.http('POST', path + '/report', dict(token=token, status='SUCCEEDED'), worker=True, expected=409)
        held = self.held
        path = '/control/attempts/' + held['id']
        self.http('POST', path + '/heartbeat', dict(token=held['token']), user=1, worker=True, expected=409)
        with psycopg.connect(self.admin_dsn) as conn:
            conn.execute("UPDATE researchdock.attempts SET lease_until=clock_timestamp()-interval '1 second' WHERE id=%s", (held['id'],))
        self.http('POST', path + '/report', dict(token=held['token'], status='SUCCEEDED'), worker=True, expected=409)
        self.http('POST', path + '/heartbeat', dict(token=held['token']), worker=True, expected=409)
        self.query(held['job_id'], 'UNKNOWN')
        assert self.http('POST', '/control/claim', {}, worker=True) is None
        self.http('POST', '/control/claim', {}, expected=401)
        with psycopg.connect(self.admin_dsn) as conn:
            assert conn.execute("SELECT count(*) FROM researchdock.attempt_events WHERE event LIKE 'rejected%%'").fetchone()[0] >= 4
        self.query(job, 'SUCCEEDED')
        with psycopg.connect(self.admin_dsn, autocommit=True) as conn:
            try:
                conn.execute("UPDATE researchdock.jobs SET status='FAILED' WHERE id=%s", (job,))
            except psycopg.errors.CheckViolation:
                self.data['database_terminal_immutability'] = 'PASSED'
            else:
                raise AssertionError('database allowed terminal rewrite')

    def cleanup(self):
        try:
            if self.db_created:
                self._cleanup_workloads()
        finally:
            # A workload ownership failure must not strand the API and database.
            super().cleanup()

    def _cleanup_workloads(self):
        for process, entry, log in self.processes:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
            entry.setdefault('exit_code', process.returncode)
            entry.setdefault('ended', self.now())
            entry['cleanup_observed_at'] = self.now()
        # Only this run's labeled task containers; preserve artifacts and database.
        _, ids, _ = self.command(DOCKER + ['ps', '-a', '--no-trunc', '--filter',
                                          'label=researchdock.deployment=' + self.name, '--format', '{{.ID}}'])
        for identity in ids.split():
            stop_owned_container(self.command, DOCKER, identity, 'researchdock.deployment', self.name, remove=True)
        if hasattr(self, 'completed'):
            from tasks.statistics.validate_output import validate_output
            job, attempt = self.completed
            assert validate_output(self.folder / 'artifacts' / job / attempt, 0)
            self.data['success_artifacts_after_container_removal'] = True

    def run(self):
        operations = [self.dependencies, self.verifier_regression, self.postgres, self.migration, self.image,
                      self.success, self.failure_cases, self.timeout, self.competition, self.fencing]
        return self.run_checks(operations, GATES)

    def run_checks(self, operations, gates):
        try:
            assert len(operations) == len(gates) - 1
            for gate, operation in zip(gates, operations):
                self.check(gate, operation)
        except BaseException as exc:
            self.data['failure'] = self.sanitize(f'{type(exc).__name__}: {exc}')
        finally:
            try:
                self.check(gates[-1], self.cleanup)
            except Exception:
                pass
            seen = {c['name'] for c in self.data['checks']}
            self.data['checks'].extend(dict(name=g, status='NOT_RUN', reason='earlier prerequisite failed') for g in gates if g not in seen)
            drift = [name for name, digest in self.data['source_sha256'].items()
                     if not (ROOT / name).is_file() or hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest]
            self.data['source_changed_during_run'] = drift
            if drift:
                self.data.setdefault('failure', 'source changed during verification')
            passed = 'failure' not in self.data and all(c['status'] == 'PASSED' for c in self.data['checks'])
            self.data.update(status='PASSED' if passed else 'FAILED_OR_BLOCKED', ended=self.now())
            self.save()
        print(f"{self.data['status']}: runs/{self.name}/results.json")
        return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(WorkerRun().run())
