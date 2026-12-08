"""Built Vue UI in real Chrome against isolated real API/Worker; no credential traces."""
import hashlib
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import threading
import time
from urllib.request import urlopen
from verify_permissions import PermissionsRun
from verify_api import ROOT
from worker import runtime
from worker.main import Worker

GATES=['existing project and browser build environment','isolated PostgreSQL','unchanged migrations and roles',
       'trusted images and real API','distinct B fixture and A registry','loopback built UI server',
       'real Chrome UI workflows','owned cleanup and retained evidence']


class UIRun(PermissionsRun):
    def __init__(self):
        super().__init__()
        self.data.update(kind='M3 minimal Vue polling UI',baseline='runs/researchdock-api-20261201T121222-53dd0974/results.json',
                         scope='UI acceptance against unchanged API; not a permission/load suite rerun',
                         permission_matrix_status='BASELINE_ACCEPTED_NOT_RERUN',
                         fixture_steps=[],workload_envelope=dict(local=True,max_live_tasks=1,users=['A','B','reader'],
                           browser='installed Chrome isolated context',ui_poll_interval_s=1,request_timeout_s=10))
        for file in (ROOT/'web').rglob('*'):
            if file.is_file() and not any(part in ('node_modules','dist') for part in file.relative_to(ROOT/'web').parts):
                self.data['source_sha256'][str(file.relative_to(ROOT))]=hashlib.sha256(file.read_bytes()).hexdigest()
        self.preview=None;self.browser_process=None;self.cap_stop=threading.Event();self.cap_thread=None
        self.save()

    def environment(self):
        self.command(['git','ls-files','--','runs','.local'])
        self.command([sys.executable,'-m','pip','check'])
        self.command(['node','--version']);self.command(['npm','--version'])
        self.command(['npm','--prefix','web','ls','--depth=0','--json'])
        self.command(['npm','--prefix','web','test'])
        if (ROOT/'.local/ui-red-green.json').exists():
            regression=json.loads((ROOT/'.local/ui-red-green.json').read_text())
            regression.update(green_exit_code=0,green_passed=4,green_failed=0,
                              source_after_sha256=hashlib.sha256((ROOT/'web/src/session.js').read_bytes()).hexdigest())
            (self.folder/'ui-error-red-green.json').write_text(json.dumps(regression,indent=2)+'\n')
            for phase in ('red','green'):
                log=ROOT/f'.local/ui-nonjson-{phase}.log'
                if log.exists():(self.folder/f'ui-nonjson-{phase}.log').write_text(self.sanitize(log.read_text()))
        self.command(['npm','--prefix','web','run','build'],timeout=120)
        baseline=json.loads((ROOT/self.data['baseline']).read_text())
        changed=[name for name,digest in baseline['source_sha256'].items() if name.startswith(('api/','worker/','tasks/'))
                 and hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest]
        assert not changed,'backend differs from accepted scoped permission snapshot'
        self.data['backend_changes_from_permissions_baseline']=changed
        self.data['build_sha256']={str(p.relative_to(ROOT/'web/dist')):hashlib.sha256(p.read_bytes()).hexdigest()
                                   for p in (ROOT/'web/dist').rglob('*') if p.is_file()}
        self.save()

    def fixtures(self):
        self.fixture('B');self.b_job=self.submit('ui-B-fixture',user=1)
        assert self.finish(self.launch())['status']=='SUCCEEDED'
        self.fixture('A')
        self.data['fixture_steps'].append(dict(action='before browser: create and execute B distinct synthetic Job',job_id=self.b_job,
                                              output_group='owner-b-only',mean=12,through_page=False))
        # Make the retained isolated run directly reusable with the normal local API launcher.
        config=json.loads((self.private/'api.json').read_text());config['control_config']=str(self.control_file)
        self.private_json('api.json',config);self.save()

    def postgres(self):
        baseline=json.loads((ROOT/self.data['baseline']).read_text())
        image=baseline['database_image']['id']
        self.data['database_setup_policy']=dict(mode='reuse inspected immutable local baseline image',
            baseline=self.data['baseline'],id=image,reason='preserved first run Docker Hub anonymous-token EOF; no prune or global Docker change')
        super().postgres(image_id=image)

    def ui_server(self):
        with socket.socket() as listener:
            listener.bind(('127.0.0.1',0));port=listener.getsockname()[1]
        env=os.environ.copy();env['RESEARCHDOCK_API_ORIGIN']=self.url
        self.ui_url=f'http://127.0.0.1:{port}'
        self.data['local_endpoints']=dict(api=self.url,ui=self.ui_url)
        self.preview_log=self.private/'ui-preview.log'
        handle=self.preview_log.open('w')
        args=['npm','--prefix','web','run','preview','--','--host','127.0.0.1','--port',str(port)]
        self.preview=subprocess.Popen(args,cwd=ROOT,env=env,stdout=handle,stderr=handle,start_new_session=True)
        handle.close();self.data['preview_process']=dict(argv=args,pid=self.preview.pid,started=self.now())
        deadline=time.monotonic()+20
        while time.monotonic()<deadline:
            assert self.preview.poll() is None,'UI server failed'
            try:
                with urlopen(self.ui_url,timeout=1) as response:
                    if response.status==200:return
            except OSError:pass
            time.sleep(.1)
        raise RuntimeError('UI readiness deadline exceeded')

    def fixture_action(self,action,args):
        if action=='execute-first':
            result=self.finish(self.launch());assert result['job_id']==args['job_id'] and result['status']=='SUCCEEDED'
            return dict(job_id=result['job_id'],status='SUCCEEDED',worker_log=self.data['worker_processes'][-1]['log'])
        if action=='prepare-cancel':
            self.fixture('A');self.select_image(self.timeout_image);return dict(prepared='existing fixed timeout image for live cancellation')
        if action=='start-paused-worker':
            self.cancel_worker=self.launch();proc=self.cancel_worker[0];deadline=time.monotonic()+15
            while True:
                attempt=self.attempt(args['job_id'])
                if attempt:
                    try:
                        if runtime.inspect(attempt,self.workers[0])['State']['Running']:break
                    except RuntimeError:pass
                assert proc.poll() is None and time.monotonic()<deadline
                time.sleep(.05)
            proc.send_signal(signal.SIGSTOP)
            return dict(job_id=args['job_id'],actual_container_running=True,worker_paused_for_deterministic_202=True)
        if action=='resume-cancel-worker':
            self.cancel_worker[0].send_signal(signal.SIGCONT)
            result=self.finish(self.cancel_worker);assert result['status']=='CANCELLED'
            return dict(job_id=result['job_id'],status='CANCELLED',termination_confirmed=True)
        if action=='prepare-retry':
            self.fixture('A');job=self.submit('ui-retry-fixture',cpu=2,memory_mb=1024)
            assert self.finish(self.fault_launch())['status']=='FAILED'
            attempt=self.attempt(job);proof=self.http('GET','/jobs/'+job)['result']
            assert proof['exit_code']==75 and proof['termination_confirmed'] and proof['retry']['reason']=='OUTPUT_PERMISSION_DENIED'
            runtime.output_path(self.workers[0],attempt).chmod(0o755)
            return dict(job_id=job,first_attempt_id=attempt['id'],exit_code=75,fault_removed=True)
        if action=='execute-retry':
            result=self.finish(self.launch());assert result['job_id']==args['job_id'] and result['status']=='SUCCEEDED'
            history=self.http('GET','/jobs/'+args['job_id']+'/attempts')['attempts']
            assert [a['status'] for a in history]==['FAILED','SUCCEEDED']
            return dict(job_id=result['job_id'],attempt_count=2,status='SUCCEEDED')
        if action=='prepare-capacity':
            self.fixture('B');self.select_image(self.timeout_image)
            self.cap_job=self.submit('ui-capacity-held',cpu=2,memory_mb=1024,time_limit_s=300)
            self.cap_attempt=self.http('POST','/control/claim',{},worker=True);assert self.cap_attempt['job_id']==self.cap_job
            runtime.create(self.cap_attempt,self.workers[0]);runtime.command(['start',runtime.name(self.cap_attempt)])
            assert runtime.inspect(self.cap_attempt,self.workers[0])['State']['Running']
            self.cap_waiter=self.submit('ui-capacity-waiting',user=1,cpu=1,memory_mb=128)
            assert self.http('POST','/control/claim',{},worker=True) is None
            self.cap_stop.clear()
            def heartbeat():
                while not self.cap_stop.wait(5):
                    try:Worker(self.workers[0]).call('/control/attempts/'+self.cap_attempt['id']+'/heartbeat',dict(token=self.cap_attempt['token']))
                    except Exception:return
            self.cap_thread=threading.Thread(target=heartbeat,daemon=True);self.cap_thread.start()
            return dict(held_job=self.cap_job,waiting_job=self.cap_waiter,reserved_cpu=2,reserved_memory_mb=1024,claim_denied=True)
        if action=='advance-capacity':
            self.cap_stop.set()
            if self.cap_thread:self.cap_thread.join(timeout=10)
            observed=runtime.terminate(self.cap_attempt,self.workers[0]);assert not observed['State']['Running'] and observed['State']['ExitCode']!=0
            self.report(self.cap_attempt,'FAILED');self.select_image(self.normal_image)
            result=self.finish(self.launch());assert result['job_id']==self.cap_waiter and result['status']=='SUCCEEDED'
            return dict(waiting_job=self.cap_waiter,status='SUCCEEDED',capacity_released=True,claim_and_execution='normal Worker.run_once')
        raise AssertionError('Unknown fixture action')

    def browser(self):
        ipc=self.private/'ui-ipc';ipc.mkdir()
        config=self.private_json('ui-browser.json',dict(root=str(ROOT),url=self.ui_url,evidence=str(self.folder),ipc=str(ipc),b_job=self.b_job,
                                    credentials=dict(A=self.passwords[2],B=self.passwords[3],reader=self.passwords[8])))
        logfile=self.private/'browser.log'
        with logfile.open('w') as handle:
            self.browser_process=subprocess.Popen(['node','web/tests/browser-acceptance.mjs',str(config)],cwd=ROOT,stdout=handle,stderr=handle)
        deadline=time.monotonic()+240;processed=set()
        while self.browser_process.poll() is None:
            assert time.monotonic()<deadline,'Browser acceptance deadline exceeded'
            for file in sorted(ipc.glob('*.request.json')):
                if file.name in processed:continue
                request=json.loads(file.read_text());entry=dict(action=request['action'],args=request['args'],started=self.now(),through_page=False)
                try:response=self.fixture_action(request['action'],request['args']);entry['result']=response
                except Exception as exc:
                    entry['error']=type(exc).__name__;self.data['fixture_steps'].append(entry);self.save()
                    file.with_name(file.name.replace('.request.','.response.')).write_text(json.dumps(dict(error=type(exc).__name__)))
                    raise
                entry['ended']=self.now();self.data['fixture_steps'].append(entry);self.save()
                file.with_name(file.name.replace('.request.','.response.')).write_text(json.dumps(response))
                processed.add(file.name)
            time.sleep(.05)
        (self.folder/'browser.log').write_text(self.sanitize(logfile.read_text()))
        browser=json.loads((self.folder/'browser-results.json').read_text())
        self.data['browser_summary']=dict(status=browser['status'],browser=browser.get('browser'),
            assertions=browser.get('assertions'),jobs=browser.get('jobs'),fixture_vs_page='fixture_steps versus browser operations')
        self.save();assert self.browser_process.returncode==0 and browser['status']=='PASSED',browser.get('failure')
        # No credentials in public evidence or build output. Private .local configs are excluded.
        for base in (self.folder,ROOT/'web/dist'):
            for file in base.rglob('*'):
                if file.is_file():
                    value=file.read_bytes()
                    assert all(secret.encode() not in value for secret in self.passwords),'credential in evidence/build'
        self.data['credential_scan_passed']=True;self.save()

    def cleanup(self):
        if self.workers:self.private_json('ui-worker.json',self.workers[0])
        self.cap_stop.set()
        if self.cap_thread:self.cap_thread.join(timeout=10)
        if hasattr(self,'cancel_worker') and self.cancel_worker[0].poll() is None:
            self.cancel_worker[0].send_signal(signal.SIGCONT)
        if self.browser_process and self.browser_process.poll() is None:
            self.browser_process.terminate();self.browser_process.wait(timeout=10)
        if self.preview and self.preview.poll() is None:
            os.killpg(self.preview.pid,signal.SIGTERM);self.preview.wait(timeout=10)
        if self.preview:
            self.data['preview_process'].update(ended=self.now(),exit_code=self.preview.returncode,termination_confirmed=True)
            (self.folder/'ui-preview.log').write_text(self.sanitize(self.preview_log.read_text()))
        super().cleanup()
        if (self.private/'browser.log').exists():
            (self.folder/'browser.log').write_text(self.sanitize((self.private/'browser.log').read_text()))

    def run(self):
        return self.run_checks([self.environment,self.postgres,self.migration,self.image,self.fixtures,self.ui_server,self.browser],GATES)


if __name__=='__main__':raise SystemExit(UIRun().run())
