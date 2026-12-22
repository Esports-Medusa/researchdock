"""Real two-user/scoped-admin object checks; missing product routes stay explicit gaps."""
from contextlib import redirect_stderr
import csv
from datetime import datetime
import hashlib
import importlib.metadata
import io
import json
import os
from pathlib import Path
import platform
import secrets
import signal
import socket
import subprocess
import sys
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from uuid import uuid4
from verify_retry import RetryRun
from verify_api import ROOT, DOCKER
sys.path.insert(0,str(ROOT/'tests'))
from load_http import traced_open
from worker import runtime

LOAD='runs/researchdock-load-batch-20261130T214843-3127cba3/frozen.json'
CANCEL='runs/researchdock-api-20261130T164127-70425ba5/results.json'
PERMISSIONS='runs/researchdock-api-20261201T004014-7a93ab09/results.json'
GATES=['existing environment and frozen source attribution','isolated PostgreSQL','existing roles and distinct scoped admin',
       'trusted cached images and traced real API','route inventory and explicit missing capabilities',
       'two owners distinct results and bidirectional content isolation','eligible queued cancellation identity controls',
       'live running cancellation identity controls','eligible ADR-012 retry identity controls',
       'eligible UNKNOWN reconciliation and Worker-only controls','complete owner-list reconciliation',
       'scheduler read authority and strict projections','node capacity and live queue-reason transitions',
       'user quota and strict FIFO queue-reason transitions','owned cleanup and evidence retention']


class PermissionsRun(RetryRun):
    def __init__(self):
        super().__init__()
        self.passwords.extend(secrets.token_urlsafe(32) for _ in range(2))
        self.data.update(kind='M3 two ordinary users and scoped-admin permissions',
                         baseline=PERMISSIONS,fault_image_baseline=CANCEL,
                         scope='Complete M3 object permission matrix, including separate scheduling reads',
                         permission_matrix_status='INCOMPLETE',permission_http_checks=[],permission_cells=[],state_proofs=[],
                         product_gaps=[])
        self.data['workload_envelope']=dict(node_cpu=2,node_memory_mb=1024,user_limit=1,max_live_jobs=1,
                                            identities=['user-a','user-b','reconciliation-admin','scheduling-reader'],
                                            fixture_scope='Distinct trusted synthetic registry fixtures per API generation; never caller-selected input/image')
        self.owners={};self.fixture_index=0
        self.expected_jobs={'A':{},'B':{}}
        self.data['list_submissions']=[]
        self.data['owner_list_checks']=[]
        self.data['contract_sha256']={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in
            ('api/README.md','api/READBACK.md','api/CANCELLATION.md','api/RETRY.md','api/RECONCILIATION.md','api/SCHEDULING_READ.md','worker/README.md','docs/PLAN.md','docs/DECISIONS.md')}
        self.save()

    def environment(self):
        self.command(['git','ls-files','--','runs','.local'])
        self.command([sys.executable,'-m','pip','check'])
        self.command([sys.executable,'-m','unittest','discover','-s','tests','-p','test_scheduling.py'])
        self.data['dependencies']={n:importlib.metadata.version(n) for n in ('fastapi','pydantic','psycopg','uvicorn')}
        _,head,_=self.command(['git','rev-parse','HEAD']);self.data['git_head']=head.strip()
        _,engine,_=self.command(DOCKER+['info','--format','{{.NCPU}} {{.MemTotal}} {{.ServerVersion}}'])
        self.data['machine']=dict(os=platform.system(),release=platform.release(),architecture=platform.machine(),engine=engine.strip())
        baseline=json.loads((ROOT/LOAD).read_text())
        changed=[name for name,digest in baseline['source_sha256'].items() if name.startswith(('api/','worker/','tasks/'))
                 and hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest]
        assert set(changed)<= {'api/main.py','api/control.py'}, 'unexpected production baseline change'
        self.data['production_changes_from_load_baseline']=changed
        self.data['production_change_scope']='Prior owner list plus scoped scheduling reads; claim uses the identical shared admission predicate and reservation SQL'
        self.save()

    def migration(self):
        import psycopg
        super().migration()
        with psycopg.connect(self.admin_dsn) as conn:
            conn.execute("INSERT INTO researchdock.principals(id) VALUES ('reconciliation-admin')")
            conn.execute("INSERT INTO researchdock.principals(id) VALUES ('scheduling-reader')")

    def start_api(self):
        if self.listener is None:
            self.listener=socket.socket();self.listener.bind(('127.0.0.1',0));self.listener.listen(128)
            self.url=f'http://127.0.0.1:{self.listener.getsockname()[1]}'
        env=os.environ.copy()
        env.update(PYTHONDONTWRITEBYTECODE='1',RESEARCHDOCK_DATABASE_URL=self.app_dsn,
                   RESEARCHDOCK_DEV_TOKENS=json.dumps({self.passwords[2]:'user-a',self.passwords[3]:'user-b'}))
        self.generation=getattr(self,'generation',0)+1
        self.api_log_path=self.private/f'api-{self.generation}.log'
        self.api_log=self.api_log_path.open('w');os.chmod(self.api_log_path,0o600)
        args=[sys.executable,'-m','uvicorn','load_api:create_app','--app-dir','tests','--factory',
              '--fd',str(self.listener.fileno()),'--no-access-log']
        self.api_process=subprocess.Popen(args,cwd=ROOT,env=env,pass_fds=(self.listener.fileno(),),stdout=self.api_log,stderr=self.api_log)
        self.data.setdefault('api_processes',[]).append(dict(argv=args,pid=self.api_process.pid,started=self.now(),generation=self.generation))
        self.save();deadline=time.monotonic()+20
        while time.monotonic()<deadline:
            assert self.api_process.poll() is None,'API startup failed'
            try:urlopen(self.url+'/jobs/00000000-0000-0000-0000-000000000000',timeout=1)
            except HTTPError as exc:
                if exc.code==401:return
            except (URLError,TimeoutError):pass
            time.sleep(.05)
        raise RuntimeError('API readiness deadline exceeded')

    def image(self):
        frozen=json.loads((ROOT/LOAD).read_text());image=frozen['image']
        _,out,_=self.command(DOCKER+['image','inspect',image,'--format','{{.Id}} {{.Os}}/{{.Architecture}} {{.Config.User}}'])
        assert out.strip()==image+' linux/arm64 10001:10001'
        self.normal_image=image
        self.data['statistics_image']=dict(id=image,platform='linux/arm64',user='10001:10001',provenance=LOAD)
        self.timeout_image=json.loads((ROOT/CANCEL).read_text())['test_only_fault_images']['timeout']
        previous=json.loads((ROOT/CANCEL).read_text())
        assert previous['source_sha256']['tests/worker_fault.py']==hashlib.sha256((ROOT/'tests/worker_fault.py').read_bytes()).hexdigest()
        self.command(DOCKER+['image','inspect',self.timeout_image,'--format','{{.Id}}'])
        self.configure_execution(image)

    def configure_execution(self, image):
        dataset=self.private/'initial.csv';dataset.write_text('group,value\nowner-a-only,2\nowner-a-only,4\n');dataset.chmod(0o444)
        self.execution=dict(image=image,deployment=self.name,node='local',artifacts=str((self.folder/'artifacts').resolve()),
                            dataset=str(dataset.resolve()),dataset_sha256=hashlib.sha256(dataset.read_bytes()).hexdigest())
        self.control=dict(self.execution,database_url=self.control_dsn,worker_tokens={self.passwords[5]:'worker-a',self.passwords[6]:'worker-b'},
                          reconciliation_admin_tokens={self.passwords[7]:'reconciliation-admin'},
                          scheduling_read_tokens={self.passwords[8]:'scheduling-reader'})
        self.control_file=self.private_json('control.json',self.control)
        os.environ['RESEARCHDOCK_CONTROL_CONFIG']=str(self.control_file)
        os.environ['RESEARCHDOCK_EXECUTION_LOG']=str(self.folder/'control-docker.jsonl')
        self.start_api()
        self.workers=[dict(self.execution,url=self.url,token=self.passwords[n]) for n in (5,6)]
        self.save()

    def request(self,method,path,role='A',body=None,expected=200,key=None,cell=None):
        number=len(self.data['permission_http_checks'])+1;identity=f'permission-{number:03}'
        index={'A':2,'B':3,'admin':7,'reader':8,'worker':5,'invalid':None,None:None}[role]
        headers={'Content-Type':'application/json'}
        if role=='invalid':headers['Authorization']='Bearer invalid-synthetic-credential'
        elif index is not None:headers['Authorization']='Bearer '+self.passwords[index]
        if key:headers['Idempotency-Key']=key
        req=Request(self.url+path,data=None if body is None else json.dumps(body).encode(),headers=headers,method=method)
        at=self.now();response_headers={}
        try:
            with traced_open(req,40,self.folder/'permission-http.jsonl',dict(check_id=identity,role=role,cell=cell)) as response:
                status=response.status;content=response.read();response_headers=dict(response.headers)
        except HTTPError as exc:
            status=exc.code;content=exc.read();response_headers=dict(exc.headers)
        suffix='.csv' if path.endswith('.csv') else '.json'
        filename=identity+'.response'+suffix
        (self.folder/filename).write_text(self.sanitize(content.decode()))
        record=dict(check_id=identity,at=at,ended=self.now(),role=role,method=method,path=path,status=status,expected=expected,
                    response=filename,response_sha256=hashlib.sha256(content).hexdigest(),api_log=f'api-{self.generation}.log',cell=cell)
        self.data['permission_http_checks'].append(record)
        if cell:self.data['permission_cells'].append(dict(operation=cell,role=role,check_id=identity,conclusion='PASSED' if status==expected else 'FAILED'))
        self.save()
        assert all(secret.encode() not in content for secret in self.passwords),'credential in API response'
        assert status==expected,(identity,role,path,status,expected,content[:180])
        if status in (401,403,404):
            expected_body={401:{'detail':'authentication required'},403:{'detail':'reconciliation administrator required'},404:{'detail':'job not found'}}[status]
            if path.startswith('/control/') and status==401:expected_body={'detail':'worker authentication required'}
            if (path=='/admin/nodes' or '/queue-reason' in path) and status==403:
                expected_body={'detail':'scheduling read permission required'}
            assert json.loads(content)==expected_body,(identity,content[:180])
        return content,response_headers

    def remember_submission(self,owner,key,body,value):
        assert set(value)=={'id','status','request'} and value['request']==body
        if value['id'] not in self.expected_jobs[owner]:
            self.expected_jobs[owner][value['id']]=body.copy()
            self.data['list_submissions'].append(dict(owner=owner,idempotency_key=key,job_id=value['id'],request=body))
            self.save()

    def value(self,method,path,role='A',body=None,**kwargs):
        value=json.loads(self.request(method,path,role=role,body=body,**kwargs)[0])
        if method=='POST' and path=='/jobs' and role in ('A','B') and kwargs.get('expected',200) in (200,201):
            self.remember_submission(role,kwargs.get('key'),body,value)
        return value

    def http(self,method,path,body=None,user=0,expected=200,key=None,worker=False):
        value=super().http(method,path,body,user=user,expected=expected,key=key,worker=worker)
        if method=='POST' and path=='/jobs' and not worker and expected in (200,201):
            self.remember_submission('A' if user==0 else 'B',key,body,value)
        return value

    def check_lists(self,phase):
        import psycopg
        assert not set(self.expected_jobs['A']) & set(self.expected_jobs['B'])
        for owner in ('A','B'):
            value=self.value('GET','/jobs',role=owner,cell='owner Job list')
            assert set(value)=={'jobs'} and isinstance(value['jobs'],list)
            actual=[item['id'] for item in value['jobs']]
            expected=list(self.expected_jobs[owner])
            assert len(actual)==len(set(actual)) and set(actual)==set(expected),(owner,phase,expected,actual)
            with psycopg.connect(self.admin_dsn) as conn:
                # Ordering/status oracle uses only client-observed IDs, never the API's owner predicate.
                ordered=conn.execute('SELECT id,status FROM researchdock.jobs WHERE id=ANY(%s::uuid[]) '
                                     'ORDER BY created_at ASC,id ASC',(expected,)).fetchall()
            assert actual==[str(row[0]) for row in ordered]
            states={str(row[0]):row[1] for row in ordered}
            for item in value['jobs']:
                assert set(item)=={'id','status','request'}
                assert item['request']==self.expected_jobs[owner][item['id']]
                assert item['status']==states[item['id']]
            self.data['owner_list_checks'].append(dict(phase=phase,owner=owner,expected_job_ids=expected,
                actual_job_ids=actual,other_owner_job_ids_visible=sorted(set(actual)&set(self.expected_jobs['B' if owner=='A' else 'A'])),
                check_id=self.data['permission_http_checks'][-1]['check_id'],order='created_at ASC,id ASC',conclusion='PASSED'))
            self.save()

    def snapshot(self,job,label):
        import psycopg
        with psycopg.connect(self.admin_dsn) as conn:
            state=conn.execute('SELECT status,current_attempt FROM researchdock.jobs WHERE id=%s',(job,)).fetchone()
            attempts=conn.execute('SELECT id,attempt_no,state FROM researchdock.attempts WHERE job_id=%s ORDER BY attempt_no',(job,)).fetchall()
            charged=conn.execute("SELECT COALESCE(sum(cpu),0),COALESCE(sum(memory_mb),0) FROM researchdock.attempts WHERE state IN ('RUNNING','UNKNOWN')").fetchone()
            events=conn.execute("SELECT e.event,e.actor,e.from_state,e.to_state FROM researchdock.attempt_events e JOIN researchdock.attempts a ON a.id=e.attempt_id WHERE a.job_id=%s AND e.event IN ('RETRY_REQUESTED','RECONCILED','CANCEL_REQUESTED') ORDER BY e.id",(job,)).fetchall()
        result=dict(job_id=job,status=state[0],current_attempt=str(state[1]) if state[1] else None,
                    attempts=[dict(id=str(a[0]),attempt_no=a[1],state=a[2]) for a in attempts],attempt_count=len(attempts),
                    reserved_cpu=int(charged[0]),reserved_memory_mb=int(charged[1]),
                    audits=[dict(event=e[0],actor=e[1],from_state=e[2],to_state=e[3]) for e in events])
        self.data['state_proofs'].append(dict(label=label,**result));self.save()
        return result

    def fixture(self,owner,invalid=False):
        self.stop_api();self.fixture_index+=1
        marker='owner-'+owner.lower()+'-only'
        data='group,value\n'+(marker+',INVALID_'+owner+'_LOG_MARKER\n' if invalid else
                               (marker+',2\n'+marker+',4\n' if owner=='A' else marker+',10\n'+marker+',14\n'))
        file=self.private/f'fixture-{self.fixture_index}.csv';file.write_text(data);file.chmod(0o444)
        for config in [self.control]+self.workers:
            config.update(image=self.normal_image,dataset=str(file.resolve()),dataset_sha256=hashlib.sha256(file.read_bytes()).hexdigest())
        self.private_json('control.json',self.control);self.start_api()
        self.data.setdefault('registry_fixtures',[]).append(dict(generation=self.generation,owner=owner,invalid=invalid,
                                                              sha256=hashlib.sha256(file.read_bytes()).hexdigest(),content=data))
        self.save()

    def inventory(self):
        schema=self.value('GET','/openapi.json',role=None)
        paths=schema['paths'];self.data['route_inventory']={p:sorted(v) for p,v in paths.items()}
        assert set(paths['/jobs'])=={'get','post'}
        assert {p for p in paths if p.startswith('/admin/')}=={'/admin/nodes','/admin/jobs/{job_id}/queue-reason','/admin/attempts/{attempt_id}/reconcile'}
        self.check_lists('empty-before-any-job')
        for role in (None,'invalid','admin','worker','reader'):
            self.value('GET','/jobs',role=role,expected=401,cell='owner Job list')
        for query in ('user_id=user-b','owner=user-a','limit=1','offset=1'):
            self.value('GET','/jobs?'+query,role='A',expected=422,cell='unsupported list selector')
        self.value('GET','/jobs?user_id=user-a',role='B',expected=422,cell='unsupported list selector')
        self.data['list_isolation_conclusion']='Empty A/B lists and authentication passed; populated/final reconciliation follows'
        self.save()

    def read_object(self,job,owner,groups=None,log_marker=None):
        path='/jobs/'+job;other='B' if owner=='A' else 'A'
        details=self.value('GET',path,role=owner,cell='job detail')
        assert details['id']==job
        logs=self.value('GET',path+'/logs',role=owner,cell='job logs')
        assert logs['job_id']==job and logs['attempt_id']==str(details['result']['attempt_id']) and logs['state']=='complete'
        disk=self.folder/'artifacts-logs'/job/logs['attempt_id']/'execution.json'
        assert logs['text']==json.loads(disk.read_bytes())['text']
        if log_marker:assert log_marker in logs['text']
        history=self.value('GET',path+'/attempts',role=owner,cell='attempt history')
        assert history['id']==job and history['attempts'][-1]['id']==logs['attempt_id']
        for suffix in ('','/logs','/attempts'):
            for role,expected in ((other,404),('admin',401),('reader',401),(None,401),('invalid',401),('worker',401)):
                self.value('GET',path+suffix,role=role,expected=expected,cell={'':'job detail','/logs':'job logs','/attempts':'attempt history'}[suffix])
        for name in ('summary.json','summary.csv'):
            route=path+'/artifacts/'+name
            if groups is None:self.value('GET',route,role=owner,expected=409,cell='result download (failed state)')
            else:
                content,headers=self.request('GET',route,role=owner,cell='result '+name)
                disk_content=(self.folder/'artifacts'/job/logs['attempt_id']/name).read_bytes()
                assert content==disk_content
                if name.endswith('.json'):assert json.loads(content)==dict(groups=groups)
                else:
                    rows=list(csv.DictReader(io.StringIO(content.decode())))
                    assert [dict(group=r['group'],count=int(r['count']),**{k:float(r[k]) for k in ('mean','min','max')}) for r in rows]==groups
                self.data.setdefault('download_proofs',[]).append(dict(job_id=job,owner=owner,file=name,sha256=hashlib.sha256(content).hexdigest(),groups=groups))
            for role,expected in ((other,404),('admin',401),('reader',401),(None,401),('worker',401)):
                self.value('GET',route,role=role,expected=expected,cell='result '+name)
        self.save()

    def two_owners(self):
        from verify_worker import BODY
        self.value('POST','/jobs',role='admin',body=BODY,key='admin-not-an-owner',expected=401,cell='submit own job')
        self.value('POST','/jobs',role='reader',body=BODY,key='reader-not-an-owner',expected=401,cell='submit own job')
        for owner in ('A','B'):
            user=0 if owner=='A' else 1
            self.fixture(owner)
            # Same key across independent users must still identify different owned objects.
            body=dict(template='statistics',version='v1',dataset_id='synthetic-v1',parameters={},environment='local',cpu=1,memory_mb=256,time_limit_s=60)
            job=self.value('POST','/jobs',role=owner,body=body,key='same-key-two-owners',expected=201,cell='submit own job')['id']
            outcome=self.finish(self.launch());assert outcome['job_id']==job and outcome['status']=='SUCCEEDED'
            groups=[dict(group='owner-'+owner.lower()+'-only',count=2,mean=3.0 if owner=='A' else 12.0,min=2.0 if owner=='A' else 10.0,max=4.0 if owner=='A' else 14.0)]
            self.owners[owner]=dict(job_id=job,groups=groups)
            self.read_object(job,owner,groups)
            self.fixture(owner,invalid=True)
            failed=self.value('POST','/jobs',role=owner,body=body,key='real-failed-logs-'+owner,expected=201,cell='submit own job')['id']
            outcome=self.finish(self.launch());assert outcome['job_id']==failed and outcome['status']=='FAILED'
            self.read_object(failed,owner,log_marker='INVALID_'+owner+'_LOG_MARKER')
        assert self.owners['A']['job_id']!=self.owners['B']['job_id']
        # Recheck A while the server's active registry is B: no cross-object/cache substitution.
        self.read_object(self.owners['A']['job_id'],'A',self.owners['A']['groups'])
        self.data['owner_objects']=self.owners
        self.check_lists('distinct-owner-fixtures')
        self.save()

    def queued_permissions(self):
        for owner in ('A','B'):
            user=0 if owner=='A' else 1;other='B' if owner=='A' else 'A'
            job=self.submit('queued-permission-'+owner,user=user)
            before=self.snapshot(job,'queued-'+owner+'-before-denials')
            assert before['status']=='QUEUED' and before['attempt_count']==0 and before['reserved_cpu']==0
            for role,expected in ((other,404),('admin',401),('reader',401)):
                self.value('POST','/jobs/'+job+'/cancel',role=role,body={},expected=expected,cell='queued cancellation')
                assert self.snapshot(job,'queued-'+owner+'-after-denial-'+role)==before
            assert self.value('POST','/jobs/'+job+'/cancel',role=owner,body={},cell='queued cancellation')['status']=='CANCELLED'
            after=self.snapshot(job,'queued-'+owner+'-owner-cancelled')
            assert after['status']=='CANCELLED' and after['attempt_count']==0 and after['reserved_cpu']==0

    def running_permissions(self):
        self.select_image(self.timeout_image)
        job=self.submit('running-permission',cpu=2,memory_mb=1024,time_limit_s=300)
        launched=self.launch();proc=launched[0];deadline=time.monotonic()+20
        while True:
            attempt=self.attempt(job)
            if attempt:
                try:
                    if runtime.inspect(attempt,self.workers[0])['State']['Running']:break
                except RuntimeError:pass
            assert proc.poll() is None and time.monotonic()<deadline,'running task was not observed'
            time.sleep(.05)
        proc.send_signal(signal.SIGSTOP)
        try:
            before=self.snapshot(job,'running-before-denials')
            assert before['status']=='RUNNING' and before['attempt_count']==1 and before['reserved_cpu']==2
            for role,expected in (('B',404),('admin',401),('reader',401)):
                self.value('POST','/jobs/'+job+'/cancel',role=role,body={},expected=expected,cell='running cancellation')
                assert self.snapshot(job,'running-after-denial-'+role)==before
            for operation,body in (('/control/claim',{}),('/control/attempts/'+attempt['id']+'/heartbeat',dict(token=attempt['token'])),
                                   ('/control/attempts/'+attempt['id']+'/report',dict(token=attempt['token'],status='FAILED'))):
                for role in ('A','B','admin','reader'):
                    self.value('POST',operation,role=role,body=body,expected=401,cell='Worker-only '+operation.rsplit('/',1)[-1])
                    assert self.snapshot(job,'control-denied-'+role+'-'+operation.rsplit('/',1)[-1])==before
            self.value('POST','/jobs/'+job+'/cancel',role='A',body={},expected=202,cell='running cancellation')
            pending=self.snapshot(job,'owner-cancel-intent-retains-reservation')
            assert pending['status']=='CANCEL_REQUESTED' and pending['attempt_count']==1 and pending['reserved_cpu']==2
        finally:proc.send_signal(signal.SIGCONT)
        assert self.finish(launched)['status']=='CANCELLED'
        after=self.snapshot(job,'worker-confirms-cancelled-exit')
        assert after['status']=='CANCELLED' and after['reserved_cpu']==0
        assert not runtime.inspect(attempt,self.workers[0])['State']['Running']
        self.select_image(self.normal_image)

    def retry_permissions(self):
        self.fixture('A')
        self.fixture('A')
        job=self.submit('eligible-retry-permission',cpu=2,memory_mb=1024)
        first_outcome=self.finish(self.fault_launch());assert first_outcome['status']=='FAILED'
        attempt=self.attempt(job)
        published=self.http('GET','/jobs/'+job)['result']
        assert published['exit_code']==75 and published['termination_confirmed'] and published['retry']['reason']=='OUTPUT_PERMISSION_DENIED'
        assert not runtime.inspect(attempt,self.workers[0])['State']['Running']
        runtime.output_path(self.workers[0],attempt).chmod(0o755)
        before=self.snapshot(job,'eligible-retry-fault-removed-before-denials')
        assert before['status']=='FAILED' and before['attempt_count']==1 and before['reserved_cpu']==0
        for role,expected in (('B',404),('admin',401),('reader',401)):
            self.value('POST','/jobs/'+job+'/retry',role=role,body=dict(previous_attempt_id=attempt['id']),expected=expected,cell='eligible manual retry')
            assert self.snapshot(job,'eligible-retry-after-denial-'+role)==before
        reply=self.value('POST','/jobs/'+job+'/retry',role='A',body=dict(previous_attempt_id=attempt['id']),cell='eligible manual retry')
        assert reply['applied']
        queued=self.snapshot(job,'owner-retry-queued-no-new-reservation')
        assert queued['status']=='QUEUED' and queued['attempt_count']==1 and queued['reserved_cpu']==0
        assert queued['audits']==[dict(event='RETRY_REQUESTED',actor='user-a',from_state='FAILED',to_state='QUEUED')]
        second=self.finish(self.launch());assert second['status']=='SUCCEEDED' and second['attempt_id']!=attempt['id']
        final=self.snapshot(job,'owner-retry-second-success')
        assert final['status']=='SUCCEEDED' and final['attempt_count']==2 and final['reserved_cpu']==0
        assert [a['state'] for a in final['attempts']]==['FAILED','SUCCEEDED']
        self.read_object(job,'A',self.owners['A']['groups'])
        self.data['eligible_retry']=dict(job_id=job,first_attempt=attempt['id'],second_attempt=second['attempt_id'],failure_proof=published['retry'])
        self.save()

    def reconciliation_permissions(self):
        self.select_image(self.timeout_image)
        job=self.submit('eligible-UNKNOWN-permission',cpu=2,memory_mb=1024,time_limit_s=300)
        attempt=self.http('POST','/control/claim',{},worker=True)
        assert attempt['job_id']==job
        runtime.create(attempt,self.workers[0]);runtime.command(['start',runtime.name(attempt)])
        self.report(attempt,'UNKNOWN')
        observed=runtime.terminate(attempt,self.workers[0])
        assert not observed['State']['Running'] and observed['State']['ExitCode']!=0
        body=dict(container_id=observed['Id']);path='/admin/attempts/'+attempt['id']+'/reconcile'
        before=self.snapshot(job,'eligible-stopped-UNKNOWN-before-denials')
        assert before['status']=='UNKNOWN' and before['attempt_count']==1 and before['reserved_cpu']==2
        for role in ('A','B','worker',None,'reader'):
            self.value('POST',path,role=role,body=body,expected=403,cell='eligible UNKNOWN reconciliation')
            assert self.snapshot(job,'UNKNOWN-after-denial-'+str(role))==before
        reply=self.value('POST',path,role='admin',body=body,cell='eligible UNKNOWN reconciliation')
        assert reply['applied'] and reply['status']=='FAILED' and reply['actor']=='reconciliation-admin'
        after=self.snapshot(job,'admin-confirmed-reconciliation-release')
        assert after['status']=='FAILED' and after['attempt_count']==1 and after['reserved_cpu']==0
        assert after['audits']==[dict(event='RECONCILED',actor='reconciliation-admin',from_state='UNKNOWN',to_state='FAILED')]
        self.data['admin_identity_proof']=dict(route=path,actor=reply['actor'],event_id=reply['event_id'],attempt_id=attempt['id'],job_id=job)
        self.select_image(self.normal_image)
        import psycopg
        with psycopg.connect(self.admin_dsn) as conn:
            queued=conn.execute("SELECT count(*) FROM researchdock.jobs WHERE status IN ('QUEUED','RUNNING','CANCEL_REQUESTED','UNKNOWN')").fetchone()[0]
            active=conn.execute("SELECT count(*),COALESCE(sum(cpu),0),COALESCE(sum(memory_mb),0) FROM researchdock.attempts WHERE state IN ('RUNNING','UNKNOWN')").fetchone()
        assert queued==0 and active==(0,0,0)
        self.data['final_occupancy']=dict(unresolved_jobs=queued,active_attempts=active[0],cpu=active[1],memory_mb=active[2])
        self.save()

    def database_digest(self):
        import psycopg
        with psycopg.connect(self.admin_dsn) as conn:
            values=[conn.execute(query).fetchall() for query in (
                'SELECT id,cpu,memory_mb,user_limit,heartbeat_at FROM researchdock.nodes ORDER BY id',
                'SELECT id,status,current_attempt FROM researchdock.jobs ORDER BY id',
                'SELECT id,state,lease_until FROM researchdock.attempts ORDER BY id',
                'SELECT count(*) FROM researchdock.attempt_events')]
        return hashlib.sha256(json.dumps(values,default=str).encode()).hexdigest()

    def node_read(self):
        value=self.value('GET','/admin/nodes',role='reader',cell='scheduler node read')
        assert set(value)=={'observed_at','nodes'} and len(value['nodes'])==1
        node=value['nodes'][0]
        assert set(node)=={'id','environment','heartbeat_at','contact_state','cpu_budget','memory_mb_budget','user_limit','reserved_cpu','reserved_memory_mb'}
        assert node['id']=='local' and node['environment']=='local'
        assert (node['cpu_budget'],node['memory_mb_budget'],node['user_limit'])==(2,1024,1)
        assert node['contact_state'] in ('RECENT_HEARTBEAT','STALE_HEARTBEAT','UNKNOWN')
        return value

    def reason_read(self,job,reason,blocker=None):
        value=self.value('GET','/admin/jobs/'+job+'/queue-reason',role='reader',cell='scheduler queue diagnosis')
        assert set(value)=={'observed_at','job_id','job_status','node_id','reason','blocking_job_id'}
        assert value['job_id']==job and value['reason']==reason and value['blocking_job_id']==blocker,value
        assert value['node_id']=='local'
        if reason=='NOT_QUEUED':assert value['job_status']!='QUEUED'
        else:assert value['job_status']=='QUEUED'
        return value

    def read_checkpoint(self,label,job,reason,cpu,memory,blocker=None):
        before=self.database_digest()
        node=self.node_read();diagnosis=self.reason_read(job,reason,blocker)
        after=self.database_digest()
        assert before==after,'read endpoint modified scheduling state'
        assert (node['nodes'][0]['reserved_cpu'],node['nodes'][0]['reserved_memory_mb'])==(cpu,memory)
        self.data.setdefault('scheduling_read_timeline',[]).append(dict(label=label,node=node,diagnosis=diagnosis,
            before_db_sha256=before,after_db_sha256=after,read_only=True))
        self.save()

    def scheduler_authority(self):
        job=self.owners['A']['job_id'];before=self.database_digest()
        self.read_checkpoint('terminal-job-current-not-queued',job,'NOT_QUEUED',0,0)
        for path in ('/admin/nodes','/admin/jobs/'+job+'/queue-reason'):
            for role in ('A','B','worker','admin',None,'invalid'):
                self.value('GET',path,role=role,expected=403,cell='scheduler read scope separation')
            self.value('GET',path+'?path=ignored',role='reader',expected=422,cell='scheduler unsupported query')
        self.value('GET','/admin/jobs/'+str(uuid4())+'/queue-reason',role='reader',expected=404,cell='scheduler missing Job')
        self.value('GET','/admin/jobs/not-a-uuid/queue-reason',role='reader',expected=422,cell='scheduler malformed Job')
        assert before==self.database_digest()
        self.data['scheduler_read_authority']='reader200; A/B/Worker/reconcile/no/invalid403; strict projection; no writes'
        self.save()

    def start_held(self,key,cpu,memory):
        self.select_image(self.timeout_image)
        job=self.submit(key,cpu=cpu,memory_mb=memory,time_limit_s=300)
        attempt=self.http('POST','/control/claim',{},worker=True)
        assert attempt['job_id']==job
        runtime.create(attempt,self.workers[0]);runtime.command(['start',runtime.name(attempt)])
        assert runtime.inspect(attempt,self.workers[0])['State']['Running']
        return job,attempt

    def release_held(self,attempt):
        observed=runtime.terminate(attempt,self.workers[0])
        assert not observed['State']['Running'] and observed['State']['ExitCode']!=0
        self.report(attempt,'FAILED')

    def execute_claimed(self,attempt,log_name):
        from worker.main import Worker
        with (self.folder/log_name).open('w') as log,redirect_stderr(log):
            assert Worker(self.workers[0]).execute(attempt)=='SUCCEEDED'

    def capacity_reads(self):
        self.fixture('B')
        held_job,held=self.start_held('scheduler-capacity-holder',2,1024)
        waiting=self.submit('scheduler-capacity-waiter',user=1,cpu=1,memory_mb=128)
        self.read_checkpoint('capacity-full-before-first-denied-claim',waiting,'NODE_CAPACITY',2,1024)
        assert self.http('POST','/control/claim',{},worker=True) is None
        self.read_checkpoint('same-current-capacity-after-denied-claim',waiting,'NODE_CAPACITY',2,1024)
        self.release_held(held)
        self.read_checkpoint('release-without-another-claim-clears-reason',waiting,'ELIGIBLE',0,0)
        self.select_image(self.normal_image)
        following=self.http('POST','/control/claim',{},worker=True)
        assert following['job_id']==waiting
        self.read_checkpoint('claimed-is-no-longer-queued',waiting,'NOT_QUEUED',1,128)
        self.execute_claimed(following,'scheduler-capacity-following-worker.log')
        self.read_checkpoint('completed-current-condition',waiting,'NOT_QUEUED',0,0)
        self.data['capacity_reason_case']=dict(held_job=held_job,waiting_job=waiting,holder_user='A',waiter_user='B',
            claim_while_full=None,reason_before_any_failed_claim='NODE_CAPACITY',after_release='ELIGIBLE',after_claim='NOT_QUEUED')
        self.save()

    def quota_fifo_reads(self):
        self.fixture('A')
        held_job,held=self.start_held('scheduler-quota-holder',1,128)
        waiting=self.submit('scheduler-quota-head',cpu=1,memory_mb=128)
        younger=self.submit('scheduler-other-owner-younger',user=1,cpu=1,memory_mb=128)
        self.read_checkpoint('quota-only-with-node-headroom',waiting,'USER_LIMIT',1,128)
        self.read_checkpoint('younger-owner-cannot-bypass-head',younger,'FIFO_WAIT',1,128,waiting)
        assert self.http('POST','/control/claim',{},worker=True) is None
        self.release_held(held)
        self.read_checkpoint('quota-released-before-claim',waiting,'ELIGIBLE',0,0)
        self.read_checkpoint('FIFO-position-still-explains-younger',younger,'FIFO_WAIT',0,0,waiting)
        self.select_image(self.normal_image)
        head=self.http('POST','/control/claim',{},worker=True)
        assert head['job_id']==waiting
        self.read_checkpoint('head-claimed-other-owner-now-eligible',younger,'ELIGIBLE',1,128)
        second=self.http('POST','/control/claim',{},worker=True)
        assert second['job_id']==younger
        self.execute_claimed(head,'scheduler-quota-head-worker.log')
        self.execute_claimed(second,'scheduler-quota-younger-worker.log')
        self.read_checkpoint('quota-FIFO-scenario-drained',younger,'NOT_QUEUED',0,0)
        self.check_lists('final-after-scheduling-reads')
        import psycopg
        with psycopg.connect(self.admin_dsn) as conn:
            jobs=conn.execute("SELECT count(*) FROM researchdock.jobs WHERE status IN ('QUEUED','RUNNING','CANCEL_REQUESTED','UNKNOWN')").fetchone()[0]
            active=conn.execute("SELECT count(*),COALESCE(sum(cpu),0),COALESCE(sum(memory_mb),0) FROM researchdock.attempts WHERE state IN ('RUNNING','UNKNOWN')").fetchone()
        assert jobs==0 and active==(0,0,0)
        self.data['final_occupancy']=dict(unresolved_jobs=jobs,active_attempts=active[0],cpu=active[1],memory_mb=active[2])
        self.data['quota_fifo_reason_case']=dict(held_job=held_job,waiting_job=waiting,younger_job=younger,
            node_headroom_sufficient=True,quota_reason='USER_LIMIT',younger_reason='FIFO_WAIT',claim_denied=True)
        self.data['permission_matrix_status']='PASSED'
        self.save()

    def run(self):
        return self.run_checks([self.environment,self.postgres,self.migration,self.image,self.inventory,self.two_owners,
                                self.queued_permissions,self.running_permissions,self.retry_permissions,self.reconciliation_permissions,
                                lambda:self.check_lists('final-after-cancel-retry-reconcile'),self.scheduler_authority,
                                self.capacity_reads,self.quota_fifo_reads],GATES)


if __name__=='__main__':
    raise SystemExit(PermissionsRun().run())
