"""Fresh local M3 same-Job demo; reuse accepted setup/UI/Worker and own cleanup."""
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import subprocess
import threading
import time
from verify_ui import UIRun
from verify_api import ROOT, DOCKER
from worker import runtime
from worker.main import Worker

GATES=['existing toolchain and built UI','new isolated PostgreSQL','fresh principals roles and migrations',
       'trusted existing images and API','independent dataset and full-capacity fixture',
       'new loopback UI instance','same-Job real Chrome stage demo','owned cleanup and old UI evidence preserved']
UI_BASELINE='researchdock-api-20261201T141351-c8a43f8f'


def tree_digest(folder):
    hashes={str(p.relative_to(folder)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.rglob('*')) if p.is_file()}
    return dict(files=len(hashes),sha256=hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest())


class DemoRun(UIRun):
    def postgres(self):
        # Historical retained runs exhaust Engine's automatic address pools.
        # Explicit IPAM affects only the newly created demo network.
        _, listing, _ = self.command(DOCKER+['network','ls','--format','{{.ID}}'])
        _, raw, _ = self.command(DOCKER+['network','inspect']+listing.split())
        used=[ipaddress.ip_network(c['Subnet']) for n in json.loads(raw)
              for c in (n.get('IPAM',{}).get('Config') or []) if c.get('Subnet')]
        self.demo_subnet=next(str(candidate) for index in range(256)
            if not any((candidate:=ipaddress.ip_network(f'10.203.{index}.0/28')).overlaps(n) for n in used if n.version==4))
        self.data['demo_network_policy']=dict(subnet=self.demo_subnet,scope='new owned network only; no deletion or global change')
        super().postgres()

    def command(self,args,**kwargs):
        if getattr(self,'demo_subnet',None) and args[:len(DOCKER)+2]==DOCKER+['network','create']:
            args=args[:-1]+['--subnet',self.demo_subnet,args[-1]]
        return super().command(args,**kwargs)

    def __init__(self):
        super().__init__()
        self.data.update(kind='M3 integrated local same-Job demo',baseline='runs/'+UI_BASELINE+'/results.json',
                         scope='fresh configuration/data; same A page Job through capacity, diagnosis and first Worker execution',
                         original_ui_evidence=tree_digest(ROOT/'runs'/UI_BASELINE),fixture_steps=[],demo_job_id=None)
        self.data['workload_envelope']=dict(target='local desktop-linux ARM64',node_cpu=2,node_memory_mb=1024,
            user_limit=1,holder_owner='B',demo_owner='A',max_live_task_containers=1,
            holder_time_limit_s=300,demo_time_limit_s=60,worker_semantics='one claim and exit; explicit new invocation after release')
        self.save()

    def fixtures(self):
        self.stop_api()
        dataset=self.private/'independent-demo.csv'
        content='group,value\nm3-demo,2\nm3-demo,6\nm3-demo,10\n'
        dataset.write_text(content);dataset.chmod(0o444)
        digest=hashlib.sha256(dataset.read_bytes()).hexdigest()
        for config in [self.control]+self.workers:
            config.update(dataset=str(dataset.resolve()),dataset_sha256=digest,image=self.timeout_image)
        self.private_json('control.json',self.control);self.start_api()
        api=json.loads((self.private/'api.json').read_text());api['control_config']=str(self.control_file)
        self.private_json('api.json',api)
        self.private_json('demo-worker.json',self.workers[0])
        self.cap_job=self.submit('demo-B-capacity-holder',user=1,cpu=2,memory_mb=1024,time_limit_s=300)
        self.cap_attempt=self.http('POST','/control/claim',{},worker=True)
        assert self.cap_attempt['job_id']==self.cap_job
        runtime.create(self.cap_attempt,self.workers[0]);runtime.command(['start',runtime.name(self.cap_attempt)])
        assert runtime.inspect(self.cap_attempt,self.workers[0])['State']['Running']
        self.cap_stop.clear()
        def heartbeat():
            while not self.cap_stop.wait(5):
                try:Worker(self.workers[0]).call('/control/attempts/'+self.cap_attempt['id']+'/heartbeat',dict(token=self.cap_attempt['token']))
                except Exception:return
        self.cap_thread=threading.Thread(target=heartbeat,daemon=True);self.cap_thread.start()
        self.data['independent_dataset']=dict(file='independent-demo.csv',sha256=digest,synthetic_content=content,
            expected=dict(groups=[dict(group='m3-demo',count=3,mean=6.0,min=2.0,max=10.0)]))
        self.data['fixture_steps'].append(dict(action='fresh B-owned live capacity fixture before page submit',
            holder_job=self.cap_job,reserved_cpu=2,reserved_memory_mb=1024,holder_owner='B',through_page=False))
        self.data['configuration_generation']=dict(fresh_run_id=self.name,new_database=self.name,
            private_config_root='.local/api-dev/'+self.name,old_ui_evidence_unchanged=True)
        self.save()

    def fixture_action(self,action,args):
        if action=='blocked-worker':
            job=args['job_id'];self.data['demo_job_id']=job
            result=self.finish(self.launch());assert result['status']=='IDLE'
            import psycopg
            with psycopg.connect(self.admin_dsn) as conn:
                row=conn.execute('SELECT user_id,status,current_attempt FROM researchdock.jobs WHERE id=%s',(job,)).fetchone()
                attempts=conn.execute('SELECT count(*) FROM researchdock.attempts WHERE job_id=%s',(job,)).fetchone()[0]
            assert row==('user-a','QUEUED',None) and attempts==0
            return dict(job_id=job,worker_status='IDLE',attempt_count=0,queued=True,
                        restart_worker_after_release=True,worker_log=self.data['worker_processes'][-1]['log'])
        if action=='release-holder':
            assert args['job_id']==self.data['demo_job_id']
            self.cap_stop.set();self.cap_thread.join(timeout=10)
            observed=runtime.terminate(self.cap_attempt,self.workers[0]);assert not observed['State']['Running']
            self.report(self.cap_attempt,'FAILED')
            self.select_image(self.normal_image);self.private_json('demo-worker.json',self.workers[0])
            import psycopg
            with psycopg.connect(self.admin_dsn) as conn:
                reserved=conn.execute("SELECT count(*) FROM researchdock.attempts WHERE state IN ('RUNNING','UNKNOWN')").fetchone()[0]
                attempts=conn.execute('SELECT count(*) FROM researchdock.attempts WHERE job_id=%s',(args['job_id'],)).fetchone()[0]
            assert reserved==attempts==0
            return dict(job_id=args['job_id'],holder_exit_confirmed=True,holder_exit_code=observed['State']['ExitCode'],
                        reservation_released=True,attempt_count=0,worker_not_automatically_restarted=True)
        if action=='execute-one-job':
            assert args['job_id']==self.data['demo_job_id']
            result=self.finish(self.launch());assert result['job_id']==args['job_id'] and result['status']=='SUCCEEDED'
            import psycopg
            with psycopg.connect(self.admin_dsn) as conn:
                attempts=conn.execute('SELECT id,attempt_no,state FROM researchdock.attempts WHERE job_id=%s',(result['job_id'],)).fetchall()
                unresolved=conn.execute("SELECT count(*) FROM researchdock.jobs WHERE status IN ('QUEUED','RUNNING','CANCEL_REQUESTED','UNKNOWN')").fetchone()[0]
                reserved=conn.execute("SELECT count(*),COALESCE(sum(cpu),0),COALESCE(sum(memory_mb),0) FROM researchdock.attempts WHERE state IN ('RUNNING','UNKNOWN')").fetchone()
            assert len(attempts)==1 and attempts[0][1:]==(1,'SUCCEEDED') and unresolved==0 and reserved==(0,0,0)
            self.data['same_job_first_execution']=dict(job_id=result['job_id'],attempt_id=str(attempts[0][0]),
                attempt_no=1,status='SUCCEEDED',final_unresolved_jobs=0,final_reserved_cpu=0,final_reserved_memory_mb=0,
                worker_entry='python -m worker.main; Worker.run_once',worker_log=self.data['worker_processes'][-1]['log'])
            self.save()
            return self.data['same_job_first_execution']
        raise AssertionError('Unknown demo fixture action')

    def browser(self):
        ipc=self.private/'demo-ipc';ipc.mkdir()
        config=self.private_json('demo-browser.json',dict(root=str(ROOT),url=self.ui_url,evidence=str(self.folder),ipc=str(ipc),
            credentials=dict(A=self.passwords[2],reader=self.passwords[8]),expected=self.data['independent_dataset']['expected']))
        logfile=self.private/'demo-browser.log'
        with logfile.open('w') as handle:
            self.browser_process=subprocess.Popen(['node','web/tests/demo-m3.mjs',str(config)],cwd=ROOT,stdout=handle,stderr=handle)
        self.data['demo_browser_process']=dict(pid=self.browser_process.pid,started=self.now(),entry='node web/tests/demo-m3.mjs <private-config>')
        deadline=time.monotonic()+180;processed=set()
        while self.browser_process.poll() is None:
            assert time.monotonic()<deadline,'Demo browser deadline exceeded'
            for file in sorted(ipc.glob('*.request.json')):
                if file.name in processed:continue
                request=json.loads(file.read_text());entry=dict(action=request['action'],args=request['args'],started=self.now(),through_page=False)
                try:response=self.fixture_action(request['action'],request['args']);entry['result']=response
                except Exception as exc:
                    entry['error']=type(exc).__name__;self.data['fixture_steps'].append(entry);self.save()
                    file.with_name(file.name.replace('.request.','.response.')).write_text(json.dumps(dict(error=type(exc).__name__)))
                    raise
                entry['ended']=self.now();self.data['fixture_steps'].append(entry);self.save()
                file.with_name(file.name.replace('.request.','.response.')).write_text(json.dumps(response));processed.add(file.name)
            time.sleep(.05)
        (self.folder/'demo-browser.log').write_text(self.sanitize(logfile.read_text()))
        result=json.loads((self.folder/'demo-browser-results.json').read_text())
        self.data['demo_browser_process'].update(ended=self.now(),exit_code=self.browser_process.returncode)
        self.data['demo_browser_summary']=dict(status=result['status'],browser=result.get('browser'),assertions=result.get('assertions'),job_id=result.get('job_id'))
        self.save();assert self.browser_process.returncode==0 and result['status']=='PASSED',result.get('failure')
        assert result['job_id']==self.data['demo_job_id']
        for file in self.folder.rglob('*'):
            if file.is_file():assert all(secret.encode() not in file.read_bytes() for secret in self.passwords)
        self.data['credential_scan_passed']=True;self.save()

    def cleanup(self):
        super().cleanup()
        if self.workers:self.private_json('demo-worker.json',self.workers[0])
        if (self.private/'demo-browser.log').exists():(self.folder/'demo-browser.log').write_text(self.sanitize((self.private/'demo-browser.log').read_text()))
        after=tree_digest(ROOT/'runs'/UI_BASELINE)
        assert after==self.data['original_ui_evidence'],'old UI evidence changed'
        self.data['original_ui_evidence_after']=after;self.data['old_ui_evidence_preserved']=True
        self.save()

    def run(self):
        return self.run_checks([self.environment,self.postgres,self.migration,self.image,self.fixtures,self.ui_server,self.browser],GATES)


if __name__=='__main__':raise SystemExit(DemoRun().run())
