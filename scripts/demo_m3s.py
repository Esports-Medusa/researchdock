"""Fresh M3S core demo: browser Service controls plus explicit Job API fixtures."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
from urllib.request import Request,urlopen
import psycopg
from verify_service_ui import ServiceUIRun
from verify_api import ROOT,DOCKER
from service_agent import runtime

class DemoRun(ServiceUIRun):
    def __init__(self):
        super().__init__()
        self.data.update(kind='M3S core local demo',scope='real Service page + explicit API Job/Worker fixtures;no optional recovery demo')
        self.b_service='not-seeded'
        self.save()

    def fixtures(self):
        self.private_json('demo-worker.json',self.workers[0])
        if 'initial_assignments' in self.agent_config:
            raise RuntimeError('demo requires an unseeded agent')
        with psycopg.connect(self.admin_dsn) as conn:
            counts = conn.execute("SELECT (SELECT count(*) FROM researchdock.services), "
                                  "(SELECT count(*) FROM researchdock.jobs), "
                                  "(SELECT count(*) FROM researchdock.service_runtimes)").fetchone()
        _, initial, _ = self.command(DOCKER + ['ps', '-a', '--filter',
                                  'label=researchdock.deployment=' + self.name, '--format', '{{.Names}}'])
        if counts != (0, 0, 0) or initial.strip():
            raise RuntimeError('demo requires empty tables and deployment inventory')
        self.data['demo_initial_owned_container_names'] = initial.splitlines()
        self.data['demo_initial_conditions'] = dict(services=counts[0], jobs=counts[1], runtimes=counts[2])
        self.launch_agent()
        self.data['agent_bootstrap'] = 'normal inventory and sync, no preassigned work'
        self.save()

    def fixture_action(self,action,args):
        if action=='boot-page-deploy':
            self.sid = args['service_id']
            self.deploy = args['operation_id']
            self.ready(self.sid)
            row = self.db_runtime(self.sid)
            if not row['held'] or not row['container_id']:
                raise AssertionError('no active runtime after autonomous claim')
            self.assignment = dict(runtime_id=str(row['id']), service_id=self.sid,
                revision_id=str(row['revision_id']), runtime_generation=row['generation'],
                deployment=row['deployment_id'], image=row['image_id'], container_id=row['container_id'],
                cpu=row['cpu'], memory_mb=row['memory_mb'])
            actual = runtime.inspect(self.assignment, self.agent_config)
            return dict(service_id=self.sid, agent_started=True, container_id=actual['container_id'])
        if action=='mixed-jobs':
            self.jobs=[self.submit('demo-small',cpu=1,memory_mb=256,time_limit_s=60),self.submit('demo-waiting',cpu=2,memory_mb=256,time_limit_s=60)]
            small=self.finish(self.launch());assert small['job_id']==self.jobs[0] and small['status']=='SUCCEEDED'
            assert self.http('POST','/control/claim',{},worker=True) is None
            why=self.api('GET',f'/admin/jobs/{self.jobs[1]}/queue-reason',role='reader');assert why['reason']=='NODE_CAPACITY'
            self.stop_gate=self.gate(self.assignment['runtime_id'],'before_cleanup')
            return dict(through_page=False,submitted_jobs=self.jobs,small_status='SUCCEEDED',waiting_reason=why,submission='real owner API',execution='real independent Worker')
        if action=='assert-stop-pending':
            self.stop_id=args['operation_id'];self.wait(lambda:Path(str(self.stop_gate)+'.reached').exists(),'STOP gate')
            view=self.view(self.sid);assert view['reservation']['held'] and view['desired']['state']=='STOPPED'
            assert runtime.inspect(self.assignment,self.agent_config)['state']=='RUNNING'
            return dict(held=True,container_running=True,stop_id=self.stop_id)
        if action=='release-stop':
            self.release_gate(self.stop_gate);self.wait(lambda:self.view(self.sid)['effective_state']=='STOPPED','STOP proof')
            result=self.finish(self.launch());assert result['job_id']==self.jobs[1] and result['status']=='SUCCEEDED'
            outputs=[]
            for jid in self.jobs:
                view=self.http('GET','/jobs/'+jid);assert view['status']=='SUCCEEDED' and view['result']['termination_confirmed']
                for name in ('summary.json','summary.csv'):
                    with urlopen(Request(self.url+f'/jobs/{jid}/artifacts/{name}',headers={'Authorization':'Bearer '+self.passwords[2]}),timeout=15) as response:raw=response.read();assert response.status==200
                    assert hashlib.sha256(raw).hexdigest()==view['result']['artifacts'][name]
                    if name.endswith('.json'):assert json.loads(raw)['groups']==[dict(group='owner-a-only',count=2,mean=3,min=2,max=4)]
                    outputs.append(dict(job_id=jid,name=name,sha256=hashlib.sha256(raw).hexdigest()))
            self.data['demo_artifacts']=outputs;self.save()
            return dict(held=False,waiting_status='SUCCEEDED',downloaded_artifacts=outputs,through_page=False)
        if action=='collect':
            with psycopg.connect(self.admin_dsn,row_factory=psycopg.rows.dict_row) as c:
                events=c.execute('SELECT id,event,at,runtime_id,operation_id,evidence FROM researchdock.service_events WHERE service_id=%s ORDER BY id',(self.sid,)).fetchall()
                curve=c.execute('SELECT * FROM researchdock.service_update_curve ORDER BY seq').fetchall()
                attempts=c.execute('SELECT job_id,started_at,state FROM researchdock.attempts ORDER BY started_at').fetchall()
                held=c.execute('SELECT count(*) AS n FROM researchdock.service_runtimes WHERE held').fetchone()['n']
            released=next(v for v in events if v['event']=='RELEASED')
            assert len(attempts)==2 and all(v['state']=='SUCCEEDED' for v in attempts) and attempts[1]['started_at']>=released['at']
            assert held==0 and curve[-1]['cpu']==curve[-1]['memory_mb']==0
            assert max(v['cpu'] for v in curve)==2 and max(v['memory_mb'] for v in curve)==512
            self.data.update(demo_events=json.loads(json.dumps(events,default=str)),demo_curve=json.loads(json.dumps(curve,default=str)),demo_final_held=held)
            _,owned,_=self.command(DOCKER+['ps','-a','--filter','label=researchdock.deployment='+self.name,'--format','{{.Names}}'])
            assert runtime.name(self.assignment) not in owned.splitlines()
            _,nets,_=self.command(DOCKER+['network','ls','--filter','label=researchdock.deployment='+self.name,'--format','{{.Name}}'])
            assert runtime.network(self.assignment) not in nets.splitlines()
            self.data['demo_pre_teardown_owned_inventory']=dict(containers=owned.splitlines(),networks=nets.splitlines(),service_resources_absent=True)
            self.save();return dict(held=0,final_cpu=0,final_memory_mb=0,release_before_waiting_claim=True)
        raise AssertionError('unknown demo fixture')

    def browser(self):
        ipc=self.private/'service-ui-ipc';ipc.mkdir()
        config=self.private_json('service-ui-browser.json',dict(url=self.ui_url,evidence=str(self.folder),ipc=str(ipc),
            b_service=self.b_service,credentials=dict(A=self.passwords[2],B=self.passwords[3])))
        log=self.private/'service-browser.log'
        with log.open('w') as handle:
            self.browser_process=subprocess.Popen(['node','web/tests/service-demo.mjs',str(config)],cwd=ROOT,stdout=handle,stderr=handle)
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
        if (self.browser_process.returncode or result['status'] != 'PASSED' or result['page_errors']
                or len(result['assertions']) != 5 or any(a['status'] != 'PASSED' for a in result['assertions'])):
            raise AssertionError('incomplete or failed browser demo')
        for base in (self.folder,ROOT/'web/dist'):
            for p in base.rglob('*'):
                if p.is_file():assert all(s.encode() not in p.read_bytes() for s in self.passwords),'credential in evidence/build'
        self.data['credential_scan_passed']=True;self.save()

    def cleanup(self):
        super().cleanup()
        if not self.db_created:
            return
        _,raw,_=self.command(DOCKER+['ps','--filter','label=researchdock.deployment='+self.name,'--format','{{.ID}}'])
        assert not raw.strip(),'owned active container after teardown'
        self.data['demo_teardown_no_active_owned_containers']=True;self.save()

    def run(self):
        return self.run_checks([self.environment,self.postgres,self.migration,self.image,self.fixtures,self.ui_server,self.browser],['toolchain build units','isolated PostgreSQL','roles migrations','trusted images API','fresh demo inventory','loopback UI','real Chrome core demo','owned cleanup'])

if __name__=='__main__':raise SystemExit(DemoRun().run())
