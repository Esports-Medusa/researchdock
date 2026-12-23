"""Persistent Service observer with bounded explicit process-start reconciliation."""
import argparse
from http.client import HTTPException
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from uuid import uuid4
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from service_agent import runtime

class Agent:
    def __init__(self, config):
        self.config = config
        self.assignments = {a['runtime_id']: a for a in config.get('initial_assignments', [])}
        self.sequences = {}
        self.created = {key for key,a in self.assignments.items() if a.get('recovered')}
        self.uncertain = set()
        self.pending_cleanup = {}
        self.probes = {}
        self.last_log_capture = {}
        self.stopping = False
        self.session_id = str(uuid4())

    def event(self, event_name, **fields):
        if self.config.get('evidence_log'):
            with Path(self.config['evidence_log']).open('a') as out:
                out.write(json.dumps(dict(at=runtime.now(), event=event_name, **fields)) + '\n')
        elif event_name in ('inventory_error','inventory_no_expired_candidates','cleanup_report_deferred',
                            'cleanup_authority_changed'):
            print(json.dumps(dict(event=event_name, **fields)), file=sys.stderr, flush=True)

    def call(self, path, body):
        request = Request(self.config['url'] + path, data=json.dumps(body).encode(),
                          headers={'Authorization': 'Bearer ' + self.config['token'], 'Content-Type': 'application/json'})
        with urlopen(request, timeout=10) as response:
            return json.load(response)

    def sync(self):
        leases = [dict(runtime_id=k, lease_token=a['lease_token'],lease_epoch=a.get('lease_epoch',0)) for k, a in self.assignments.items()]
        result = self.call('/service-control/sync', {'leases': leases})
        self.assignments = {a['runtime_id']: a for a in result['assignments']}
        for key in self.pending_cleanup.keys() - self.assignments.keys():
            del self.pending_cleanup[key]
        return list(self.assignments.values())

    def report(self, a, kind, payload):
        key = a['runtime_id']; self.sequences[key] = self.sequences.get(key, 0) + 1
        body = dict(runtime_id=key, lease_token=a['lease_token'], operation_id=a['operation_id'],
                    generation=a['generation'], sequence=self.sequences[key], kind=kind, payload=payload,lease_epoch=a.get('lease_epoch',0))
        self.event('report', runtime_id=key, service_id=a['service_id'], operation_id=a['operation_id'],
                   generation=a['generation'], sequence=body['sequence'], kind=kind, payload=payload,lease_epoch=a.get('lease_epoch',0),session_id=self.session_id)
        return self.call('/service-control/report', body)

    def gate(self, a, name):
        folder = self.config.get('fixture_dir')
        if not folder: return
        prefix = Path(folder) / (a['runtime_id'] + '.' + name)
        if not prefix.with_suffix(prefix.suffix + '.hold').exists(): return
        Path(str(prefix) + '.reached').write_text(runtime.now())
        while Path(str(prefix) + '.hold').exists() and not Path(str(prefix) + '.release').exists() and not self.stopping:
            time.sleep(.1)
            if time.monotonic() - getattr(self, 'last_sync', 0) > 2:
                self.sync(); self.last_sync = time.monotonic()

    def command(self, a, action, work):
        self.report(a, 'command', dict(phase='INTENT', action=action, outcome='OK'))
        try:
            result = work()
        except Exception:
            self.uncertain.add(a['runtime_id'])
            self.report(a, 'command', dict(phase='COMPLETED', action=action, outcome='UNKNOWN'))
            raise
        if action == 'CLEANUP':
            # Keep the proof before any post-removal HTTP request can lose its response.
            self.pending_cleanup[a['runtime_id']] = (self.cleanup_identity(a), [
                ('command', dict(phase='COMPLETED', action=action, outcome='OK')),
                ('command', dict(phase='DRAINED', action=action, outcome='OK')),
                ('cleanup', result),
            ])
            return result
        completion = dict(phase='COMPLETED', action=action, outcome='OK')
        if action == 'CREATE':
            completion['container_id'] = result
        try:
            self.report(a, 'command', completion)
        except HTTPError as error:
            if error.code != 409 or action == 'CREATE':
                # A rejected CREATE cannot establish a safe target for later commands.
                raise
            self.sync()
        return result

    @staticmethod
    def cleanup_identity(a):
        return (a['runtime_id'], a['operation_id'], a['generation'], a['lease_token'], a.get('lease_epoch', 0))

    def flush_cleanup(self, a, *, first=False):
        key = a['runtime_id']
        identity, reports = self.pending_cleanup[key]
        if identity != self.cleanup_identity(a):
            del self.pending_cleanup[key]
            self.uncertain.add(key)
            self.event('cleanup_authority_changed', runtime_id=key, operation_id=a['operation_id'])
            raise RuntimeError('Cleanup authority changed')
        while reports:
            kind, payload = reports[0]
            if first and kind == 'cleanup' and runtime.fixture_flag(a, self.config, 'drop_cleanup_report'):
                self.event('cleanup_report_deferred', runtime_id=key, operation_id=a['operation_id'])
                self.gate(a, 'after_cleanup_deferred')
                return
            try:
                self.report(a, kind, payload)
            except (OSError, ValueError, HTTPException) as exc:
                self.event('cleanup_report_deferred', runtime_id=key, operation_id=a['operation_id'],
                           error_type=type(exc).__name__, status=getattr(exc, 'code', None))
                return
            reports.pop(0)
        del self.pending_cleanup[key]
        self.created.discard(key)
        self.gate(a, 'after_cleanup')

    def try_capture_logs(self, a, complete=False, force=False):
        key = a['runtime_id']
        current = time.monotonic()
        if not (force or complete) and current - self.last_log_capture.get(key, float('-inf')) < 5:
            return None
        self.last_log_capture[key] = current
        try:
            return runtime.logs(a, self.config, complete=complete)
        except Exception:
            return dict(error='LOG_CAPTURE_UNAVAILABLE')

    def exit_report(self, a, observed):
        snapshot = self.try_capture_logs(a, complete=True, force=True)
        self.report(a, 'observation', dict(container=observed,
            probe=dict(outcome='NOT_CHECKED', http_status=None, checked_at=None), logs=snapshot))
        self.report(a, 'exit', dict(container_id=observed['container_id']))

    def cycle(self, a):
        key = a['runtime_id']
        if a['operation_type'] in ('STOP', 'DELETE') or (a['operation_type'] in ('UPDATE','ROLLBACK') and a.get('operation_phase')=='CLEANING_OLD'):
            if a['operation_state'] != 'RUNNING':
                return
            if key in self.pending_cleanup:
                return self.flush_cleanup(a)
            self.gate(a, 'before_cleanup')
            current = self.assignments.get(key)
            if not current or current['operation_state'] != 'RUNNING' or self.cleanup_identity(current) != self.cleanup_identity(a):
                return
            if key in self.uncertain:
                raise RuntimeError('Unresolved external command')
            # All previous IO in this single-threaded agent has returned.
            self.report(a, 'command', dict(phase='DRAINED', action='CLEANUP', outcome='OK'))
            try:
                observed = runtime.inspect(a, self.config)
                self.report(a, 'observation', dict(container=observed,
                    probe=dict(outcome='NOT_CHECKED', http_status=None, checked_at=None),
                    logs=self.try_capture_logs(a, complete=observed['state'] == 'EXITED', force=True)))
            except (OSError, RuntimeError, ValueError):
                raise
            self.command(a, 'CLEANUP', lambda: runtime.cleanup(a, self.config, lambda obs: self.exit_report(a, obs)))
            return self.flush_cleanup(a, first=True)
        if key in self.uncertain:
            raise RuntimeError('Prior command outcome remains uncertain')
        if key not in self.created:
            self.uncertain.add(key)
            cid = self.command(a, 'CREATE', lambda: runtime.create(a, self.config))
            self.created.add(key)
            self.uncertain.discard(key)
            self.event('created', runtime_id=key, container_id=cid)
            self.gate(a, 'before_start'); self.sync()
            current = self.assignments.get(key)
            if not current or current['generation'] != a['generation']: return
            if current['operation_state'] != 'RUNNING':
                return
            a = current
            try:
                target = runtime.start_target(a, self.config, cid)
            except (ValueError, RuntimeError, OSError, subprocess.TimeoutExpired):
                self.uncertain.add(key)
                self.event('startup_identity_changed', runtime_id=key)
                raise
            self.command(a, 'START', lambda: runtime.command(['start', target]))
        count = self.probes.get(key, 0) + 1
        self.gate(a, 'before_probe_' + str(count))
        current = self.assignments.get(key)
        if not current or current['generation'] != a['generation']: return
        if runtime.fixture_flag(a, self.config, 'fail_inspect'):
            raise RuntimeError('Private unavailable inspection fixture')
        observed = runtime.inspect(a, self.config)
        probe = (runtime.probe(a, self.config) if observed['state'] == 'RUNNING' else
                 dict(outcome='UNKNOWN', http_status=None, checked_at=None, reason='CONTAINER_EXITED'))
        self.probes[key] = count
        logs = self.try_capture_logs(a, complete=observed['state'] == 'EXITED')
        self.report(a, 'observation', dict(container=observed, probe=probe, logs=logs))

    def reconcile_startup(self):
        # One explicit process-start inventory, not a periodic takeover/relaunch loop.
        if self.assignments:return
        candidates = self.call('/service-control/inventory',{})['candidates']
        if not candidates:
            self.event('inventory_no_expired_candidates',
                       next_step='If replacing a lost agent, confirm lease expiry and restart for a new inventory.')
        for candidate in candidates:
            try:
                recovered=self.call('/service-control/recover',dict(runtime_id=candidate['runtime_id'],
                    lease_epoch=candidate['lease_epoch'],session_id=self.session_id))
                a=recovered['assignment'];key=a['runtime_id']
                self.assignments[key]=a;self.created.add(key);self.sequences[key]=0
                self.event('adopted',runtime_id=key,service_id=a['service_id'],lease_epoch=a['lease_epoch'],
                           session_id=self.session_id,recovery_id=recovered['recovery_id'])
            except HTTPError as error:
                self.event('recovery_rejected',runtime_id=candidate['runtime_id'],status=error.code)

    def run(self):
        try:self.reconcile_startup()
        except Exception as error:
            self.event('inventory_error',error_type=type(error).__name__,
                       next_step='Check control access and restart for a new inventory.')
        while not self.stopping:
            started = time.monotonic()
            try:
                assignments = self.sync()
                for a in assignments:
                    try: self.cycle(a)
                    except HTTPError as error:
                        self.event('control_error', status=error.code, runtime_id=a['runtime_id'])
                    except Exception as error:
                        self.event('runtime_error', error_type=type(error).__name__, runtime_id=a['runtime_id'])
                        try:
                            self.report(a, 'observation', dict(container=dict(state='UNKNOWN', container_id=None,
                                exit_code=None, sampled_at=runtime.now(), reason='OBSERVATION_UNAVAILABLE'),
                                probe=dict(outcome='UNKNOWN', http_status=None, checked_at=None)))
                        except Exception: pass
            except Exception as error:
                self.event('sync_error', error_type=type(error).__name__)
            while not self.stopping and time.monotonic() - started < 2: time.sleep(.1)


def main():
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('--config', type=Path, required=True)
    args = parser.parse_args(); config = json.loads(args.config.read_text())
    if config.get('execution_log'):
        os.environ['RESEARCHDOCK_SERVICE_EXECUTION_LOG'] = config['execution_log']
    agent = Agent(config)
    for sig in (signal.SIGTERM, signal.SIGINT): signal.signal(sig, lambda *_: setattr(agent, 'stopping', True))
    agent.run()
if __name__ == '__main__': main()
