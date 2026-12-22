"""Built Service Vue view in installed Chrome with real API/agent/Engine fixtures."""
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from uuid import UUID
from urllib.request import urlopen
from urllib.error import HTTPError
from verify_service_update_failure import FailedUpdateRun
from verify_service import BODY
from verify_ui import UIRun
from verify_api import ROOT, DOCKER
from service_agent import runtime
import psycopg


class ServiceUIRun(FailedUpdateRun):
    ui_server=UIRun.ui_server

    def __init__(self):
        super().__init__();self.preview=None;self.browser_process=None
        self.data.update(kind='M3S minimum Service Vue polling UI',fixture_steps=[],
            scope='real Chrome owner Service controls and accepted ROLLBACK failure display;not load or demo')
        for p in (ROOT/'web').rglob('*'):
            if p.is_file() and not any(x in ('node_modules','dist') for x in p.relative_to(ROOT/'web').parts):
                self.data['source_sha256'][str(p.relative_to(ROOT))]=hashlib.sha256(p.read_bytes()).hexdigest()
        self.save()

    def environment(self):
        super().environment()
        for args in (['node','--version'],['npm','--version'],['npm','--prefix','web','ls','--depth=0','--json'],
                     ['npm','--prefix','web','test'],['npm','--prefix','web','run','build']):
            self.command(args,timeout=120)
        self.data['build_sha256']={str(p.relative_to(ROOT/'web/dist')):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (ROOT/'web/dist').rglob('*') if p.is_file()};self.save()

    def fixtures(self):
        created=self.api('POST','/services',dict(BODY,configuration=dict(message='service-b')),role='B',key='ui-b-seed',expected=202)
        sid=created['service_id'];self.b_service=sid
        a=self.api('POST','/service-control/sync',dict(leases=[]),role='agent')['assignments'][0]
        self.agent_config['initial_assignments']=[a];self.private_json('service-agent.json',self.agent_config);self.launch_agent()
        self.wait(lambda:self.api('GET',f'/services/{sid}',role='B')['serving']['enabled'],'B seed actual health')
        self.api('POST',f'/services/{sid}/stop',{},role='B',key='ui-b-seed-stop',expected=202)
        self.wait(lambda:self.api('GET',f'/services/{sid}',role='B')['effective_state']=='STOPPED','B seed exact cleanup')
        self.stop_agent();self.agent_config.pop('initial_assignments',None);self.private_json('service-agent.json',self.agent_config)
        self.data['fixture_steps'].append(dict(action='seed B distinct stopped Service and complete logs through API',
            service_id=sid,through_page=False,resources_released=True));self.save()

    def fixture_action(self,action,args):
        if action=='boot-page-deploy':
            self.sid=args['service_id'];self.deploy=args['operation_id']
            a=self.api('POST','/service-control/sync',dict(leases=[]),role='agent')['assignments'][0]
            assert a['service_id']==self.sid
            self.old=a;self.agent_config['initial_assignments']=[a]
            self.private_json('service-agent.json',self.agent_config);self.launch_agent();self.ready(self.sid)
            return dict(service_id=self.sid,agent_started=True,container_id=runtime.inspect(a,self.agent_config)['container_id'])
        if action=='v2-ready':
            self.update=args['operation_id']
            self.wait(lambda:self.view(self.sid)['desired']['version']=='v2' and self.view(self.sid)['serving']['enabled'],'page update actual v2 health')
            row=self.db_runtime(self.sid);self.v2_id=str(row['id']);self.v2_cid=row['container_id']
            self.before_rollback_chain=self.stable_chain()
            self.before_histories=self.api('GET',f'/services/{self.sid}/operations')['operations']
            return dict(service_id=self.sid,v2_runtime_id=self.v2_id,stable_chain=self.before_rollback_chain)
        if action=='prepare-rollback-gate':
            self.after_gate=self.gate(self.v2_id,'after_cleanup')
            return dict(prepared='exact v2 after-cleanup gate;no state or lease edit')
        if action=='arm-restored-failure':
            self.rollback=args['operation_id']
            self.wait(lambda:Path(str(self.after_gate)+'.reached').exists(),'page rollback v2 cleanup')
            self.wait(lambda:self.db_runtime(self.sid)['id']!=UUID(self.v2_id),'normal restored allocation')
            row=self.db_runtime(self.sid);self.restored_id=str(row['id'])
            self.first_gate=self.gate(self.restored_id,'before_probe_1');self.release_gate(self.after_gate)
            self.wait(lambda:Path(str(self.first_gate)+'.reached').exists(),'new restored runtime before first probe')
            target=self.before_rollback_chain['previous_stable_revision']
            self.restored=dict(self.old,runtime_id=self.restored_id,revision_id=str(row['revision_id']),
                runtime_generation=row['generation'],image=row['image_id'],version='v1',container_id=None,configuration=target['configuration'])
            url=runtime.proxy_url(self.restored,self.agent_config)
            self.wait(lambda:self.raw_health(url),'actual restored root ready')
            self.restored_cid=runtime.inspect(self.restored,self.agent_config)['container_id']
            self.command(DOCKER+['kill','--signal','SIGUSR1',self.restored_cid])
            def health503():
                try:
                    with urlopen(url+'/healthz',timeout=1):return False
                except HTTPError as error:return error.code==503 and json.load(error)==dict(ok=False,revision='v1')
            self.wait(health503,'actual restored-v1 health503 established')
            self.data['ui_identity']=dict(service_id=self.sid,deploy_operation_id=self.deploy,
                update_operation_id=self.update,rollback_operation_id=self.rollback,
                restored_runtime_id=self.restored_id,restored_container_id=self.restored_cid,
                restored_generation=row['generation'],b_service_id=self.b_service)
            self.save();return dict(runtime_id=self.restored_id,container_id=self.restored_cid,health_fixture=503,
                                    first_agent_probe_still_held=True)
        if action=='release-failed-probes':
            self.release_gate(self.first_gate);return dict(released='probe gate only;natural deadline unchanged')
        if action=='restore-health-after-failure':
            ops=self.api('GET',f'/services/{self.sid}/operations')['operations'];op=next(x for x in ops if x['id']==self.rollback)
            assert op['state']=='FAILED' and op['reason']=='ROLLBACK_FAILED'
            self.failed_rollback=op
            assert self.stable_chain()==self.before_rollback_chain
            self.command(DOCKER+['kill','--signal','SIGUSR2',self.restored_cid])
            return dict(rollback_id=self.rollback,already_failed=True,signal='SIGUSR2',same_container_id=self.restored_cid)
        if action=='arm-stop':
            self.stop_gate=self.gate(self.restored_id,'before_cleanup');return dict(prepared='before actual cleanup')
        if action=='assert-stop-pending':
            self.stop_id=args['operation_id']
            self.wait(lambda:Path(str(self.stop_gate)+'.reached').exists(),'page STOP dispatched')
            assert self.view(self.sid)['reservation']['held']
            assert runtime.inspect(self.restored,self.agent_config)['state']=='RUNNING'
            return dict(stop_id=self.stop_id,reservation_held=True,actual_container_running=True)
        if action=='release-stop':
            self.release_gate(self.stop_gate)
            self.wait(lambda:self.view(self.sid)['effective_state']=='STOPPED','page STOP exact confirmed cleanup')
            assert self.stable_chain()==self.before_rollback_chain
            return dict(service_id=self.sid,confirmed='STOPPED',held=False)
        if action=='collect':
            with psycopg.connect(self.admin_dsn,row_factory=psycopg.rows.dict_row) as c:
                events=c.execute('SELECT id,event,at,runtime_id,operation_id,generation,evidence FROM researchdock.service_events WHERE service_id=%s ORDER BY id',(self.sid,)).fetchall()
                held=c.execute('SELECT count(*) AS n FROM researchdock.service_runtimes WHERE held').fetchone()['n']
            failed=next(x for x in events if x['event']=='ROLLBACK_FAILED')
            late=[x for x in events if x['event']=='OBSERVED' and str(x['runtime_id'])==self.restored_id and x['id']>failed['id'] and x['evidence']['probe'].get('http_status')==200]
            assert len(late)>=2 and late[-1]['evidence']['successes']>=2 and held==0
            ops=self.api('GET',f'/services/{self.sid}/operations')['operations']
            assert next(x for x in ops if x['id']==self.rollback)==self.failed_rollback
            release=[x for x in events if x['event']=='RELEASED' and str(x['runtime_id'])==self.restored_id]
            assert len(release)==1 and str(release[0]['operation_id'])==self.stop_id
            assert self.stable_chain()==self.before_rollback_chain
            self.data.update(ui_service_events=json.loads(json.dumps(events,default=str)),ui_final_held=held,
                             ui_failed_rollback=self.failed_rollback,ui_stable_chain=self.before_rollback_chain);self.save()
            return dict(held=held,failed_rollback_unchanged=True,late_health_reports=len(late),stop_release_once=True)
        raise AssertionError('unknown Service UI fixture')

    def browser(self):
        ipc=self.private/'service-ui-ipc';ipc.mkdir()
        config=self.private_json('service-ui-browser.json',dict(url=self.ui_url,evidence=str(self.folder),ipc=str(ipc),
            b_service=self.b_service,credentials=dict(A=self.passwords[2],B=self.passwords[3])))
        log=self.private/'service-browser.log'
        with log.open('w') as handle:
            self.browser_process=subprocess.Popen(['node','web/tests/service-browser.mjs',str(config)],cwd=ROOT,stdout=handle,stderr=handle)
        deadline=time.monotonic()+300;seen=set()
        while self.browser_process.poll() is None:
            assert time.monotonic()<deadline,'Service browser deadline exceeded'
            for file in sorted(ipc.glob('*.request.json')):
                if file.name in seen:continue
                request=json.loads(file.read_text());entry=dict(action=request['action'],args=request['args'],started=self.now(),through_page=False)
                try:value=self.fixture_action(request['action'],request['args']);entry['result']=value
                except Exception as error:
                    entry['error']=type(error).__name__;self.data['fixture_steps'].append(entry);self.save()
                    file.with_name(file.name.replace('.request.','.response.')).write_text(json.dumps(dict(error=type(error).__name__)))
                    raise
                entry['ended']=self.now();self.data['fixture_steps'].append(entry);self.save()
                file.with_name(file.name.replace('.request.','.response.')).write_text(json.dumps(value));seen.add(file.name)
            time.sleep(.05)
        (self.folder/'service-browser.log').write_text(self.sanitize(log.read_text()))
        result=json.loads((self.folder/'service-browser-results.json').read_text())
        self.data['browser_summary']=dict(status=result['status'],assertions=result['assertions'],browser=result.get('browser'));self.save()
        assert self.browser_process.returncode==0 and result['status']=='PASSED',result.get('failure')
        for base in (self.folder,ROOT/'web/dist'):
            for p in base.rglob('*'):
                if p.is_file():assert all(s.encode() not in p.read_bytes() for s in self.passwords),'credential in evidence/build'
        self.data['credential_scan_passed']=True;self.save()

    def stop_browser(self):
        if self.browser_process and self.browser_process.poll() is None:
            self.browser_process.terminate()
            try:
                self.browser_process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.browser_process.kill()
                self.browser_process.wait(timeout=5)
        log = self.private / 'service-browser.log'
        if log.exists():
            (self.folder / log.name).write_text(self.sanitize(log.read_text()))

    def stop_preview(self):
        if self.preview and self.preview.poll() is None:
            os.killpg(self.preview.pid, signal.SIGTERM)
            try:
                self.preview.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(self.preview.pid, signal.SIGKILL)
                self.preview.wait(timeout=5)
        if self.preview:
            self.data['preview_process'].update(ended=self.now(), exit_code=self.preview.returncode)
            (self.folder / 'ui-preview.log').write_text(self.sanitize(self.preview_log.read_text()))

    def cleanup(self):
        # Attempt every owned cleanup even if another process or log fails.
        with ExitStack() as stack:
            stack.callback(super().cleanup)
            stack.callback(self.stop_preview)
            stack.callback(self.stop_browser)

    def run(self):
        return self.run_checks([self.environment,self.postgres,self.migration,self.image,self.fixtures,self.ui_server,self.browser],
            ['browser build and Service units','isolated PostgreSQL','existing schema restricted roles','fixed Service images and real API',
             'B distinct stopped Service fixture','loopback built Vue preview','real Chrome Service controls rollback failure isolation','owned cleanup evidence retention'])


if __name__=='__main__':raise SystemExit(ServiceUIRun().run())
