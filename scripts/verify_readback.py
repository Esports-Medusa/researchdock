"""Focused real-task log/download acceptance; reuse isolated setup and owned cleanup."""
import hashlib
import json
import sys
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from verify_worker import WorkerRun, BODY
from worker.storage import attempt_path, LOG_LIMIT

GATES = ['project dependencies', 'readback and affected helper regressions',
         'isolated real PostgreSQL', 'migrations and separated roles', 'task image and API startup',
         'real successful task', 'owner readback and submission regressions',
         'artifact integrity and filesystem boundaries', 'bounded log availability',
         'real failed-task diagnostic logs', 'owned cleanup and persistence']


class ReadbackRun(WorkerRun):
    def __init__(self):
        super().__init__()
        self.data['kind'] = 'readback'
        self.save()

    def regressions(self):
        for pattern in ('test_artifacts.py', 'test_storage.py', 'test_worker_verifier.py'):
            self.command([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', pattern])

    def get(self, path, expected=200, user=0):
        headers = {} if user is None else {'Authorization': 'Bearer ' + self.passwords[2 + user]}
        try:
            with urlopen(Request(self.url + path, headers=headers), timeout=15) as response:
                status, data, response_headers = response.status, response.read(), {k.lower(): v for k, v in response.headers.items()}
        except HTTPError as exc:
            status, data, response_headers = exc.code, exc.read(), {k.lower(): v for k, v in exc.headers.items()}
        self.data.setdefault('read_checks', []).append(dict(path=path, status=status, expected=expected,
                                                           bytes=len(data), sha256=hashlib.sha256(data).hexdigest()))
        self.save()
        assert status == expected, (path, status, data[:200])
        assert b'<PRIVATE-SENTINEL>' not in data
        assert all(secret.encode() not in data for secret in self.passwords)
        return data, response_headers

    def readers(self):
        job, attempt = self.completed
        self.job_path = '/jobs/' + job
        self.output = attempt_path(self.control, job, attempt)
        self.log = attempt_path(self.control, job, attempt, logs=True) / 'execution.json'
        self.data['persisted_log_sha256'] = hashlib.sha256(self.log.read_bytes()).hexdigest()
        self.saved = {p.name: p.read_bytes() for p in self.output.iterdir()}
        for name in ('summary.json', 'summary.csv'):
            path = self.job_path + '/artifacts/' + name
            data, headers = self.get(path)
            assert data == self.saved[name]
            assert headers['content-disposition'] == f'attachment; filename="{name}"'
            self.get(path, 404, user=1)
            self.get(path, 401, user=None)
        data, _ = self.get(self.job_path + '/logs')
        assert json.loads(data)['state'] == 'complete'
        assert json.loads(data)['text'] == json.loads(self.log.read_bytes())['text']
        self.get(self.job_path + '/logs', 404, user=1)
        self.get(self.job_path + '/logs', 401, user=None)
        for suffix in ('../secret', '%2e%2e%2fsecret', '%252e%252e%252fsecret', '%2Fetc%2Fpasswd', 'summary.json%5c..', '_SUCCESS.json'):
            self.get(self.job_path + '/artifacts/' + suffix, 404)
        self.get(self.job_path + '/logs?path=/etc/passwd', 422)
        self.get(self.job_path + '/artifacts/summary.json?attempt=other', 422)
        self.get('/jobs/00000000-0000-0000-0000-000000000000/logs', 404)
        replay = self.http('POST', '/jobs', BODY, key='worker-success')
        assert replay['id'] == job
        self.http('POST', '/jobs', dict(BODY, time_limit_s=31), key='worker-success', expected=409)
        self.http('POST', '/jobs', dict(BODY, user_id='user-b'), key='spoof', expected=422)
        # Cloud jobs stay queued and cannot masquerade as results.
        queued = self.submit('read-queued', environment='cloud')
        self.get('/jobs/' + queued + '/logs', 409)
        self.get('/jobs/' + queued + '/artifacts/summary.json', 409)

    def artifacts(self):
        path = self.job_path + '/artifacts/summary.json'
        target = self.output / 'summary.json'
        try:
            target.unlink()
            self.get(path, 409)
            target.write_bytes(b'{broken')
            self.get(path, 409)
            # Even a self-consistent replacement must match the committed DB hashes.
            summary = json.loads(self.saved['summary.json'])
            summary['groups'][0]['mean'] = 2.5
            changed = {'summary.json': json.dumps(summary).encode(),
                       'summary.csv': self.saved['summary.csv'].replace(b'2.0', b'2.5')}
            changed['_SUCCESS.json'] = json.dumps(dict(schema_version=1, sha256={n: hashlib.sha256(v).hexdigest() for n, v in changed.items()})).encode()
            from tasks.statistics.validate_output import validate_data
            validate_data(changed, 0)
            for name, data in changed.items():
                (self.output / name).write_bytes(data)
            self.get(path, 409)
        finally:
            for name, data in self.saved.items():
                (self.output / name).write_bytes(data)
        outside = self.private / 'sentinel'
        outside.write_text('<PRIVATE-SENTINEL>')
        target.unlink()
        target.symlink_to(outside)
        try:
            self.get(path, 409)
        finally:
            target.unlink()
            target.write_bytes(self.saved['summary.json'])
        moved = self.output.with_name(self.output.name + '-held')
        self.output.rename(moved)
        self.output.symlink_to(moved, target_is_directory=True)
        try:
            self.get(path, 409)
        finally:
            self.output.unlink()
            moved.rename(self.output)
        assert self.get(path)[0] == self.saved['summary.json']

    def logs(self):
        path = self.job_path + '/logs'
        saved = self.log.read_bytes()
        try:
            self.log.unlink()
            self.get(path, 404)
            self.log.write_bytes(b'{partial')
            self.get(path, 409)
            self.log.unlink()
            self.log.symlink_to(self.private / 'sentinel')
            self.get(path, 409)
            self.log.unlink()
            value = json.loads(saved)
            value.update(text='x' * LOG_LIMIT, complete=False, truncated=True)
            self.log.write_text(json.dumps(value))
            actual = json.loads(self.get(path)[0])
            assert actual['state'] == 'truncated' and len(actual['text'].encode()) == LOG_LIMIT
            value.update(text='capture incomplete', complete=False, truncated=False)
            self.log.write_text(json.dumps(value))
            assert json.loads(self.get(path)[0])['state'] == 'incomplete'
            value['text'] = 'x' * (LOG_LIMIT + 1)
            self.log.write_text(json.dumps(value))
            self.get(path, 409)
        finally:
            if self.log.is_symlink():
                self.log.unlink()
            self.log.write_bytes(saved)

    def failed_logs(self):
        # Isolated deployment fixture: same real statistics CLI, deliberately invalid CSV.
        bad = self.private / 'invalid-synthetic.csv'
        bad.write_text('group,value\nalpha,not-a-number\n')
        self.stop_api()
        for config in [self.control] + self.workers:
            config.update(dataset=str(bad.resolve()), dataset_sha256=hashlib.sha256(bad.read_bytes()).hexdigest())
        self.private_json('control.json', self.control)
        self.start_api()
        job = self.submit('real-invalid-input')
        result = self.finish(self.launch())
        assert result['status'] == 'FAILED'
        self.query(job, 'FAILED')
        value = json.loads(self.get('/jobs/' + job + '/logs')[0])
        assert value['state'] == 'complete' and value['text'].strip()
        disk = attempt_path(self.control, job, result['attempt_id'], logs=True) / 'execution.json'
        assert value['text'] == json.loads(disk.read_bytes())['text']
        self.get('/jobs/' + job + '/logs', 404, user=1)
        self.get('/jobs/' + job + '/artifacts/summary.json', 409)

    def cleanup(self):
        super().cleanup()
        if hasattr(self, 'log'):
            assert self.log.is_file(), 'task log did not survive container removal'
            assert hashlib.sha256(self.log.read_bytes()).hexdigest() == self.data['persisted_log_sha256']
            self.data['log_retained_after_container_removal'] = True

    def run(self):
        return self.run_checks([self.dependencies, self.regressions, self.postgres, self.migration,
                                self.image, self.success, self.readers, self.artifacts,
                                self.logs, self.failed_logs], GATES)


if __name__ == '__main__':
    raise SystemExit(ReadbackRun().run())
