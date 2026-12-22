"""Real isolated local Service acceptance; preserve first failures and all earlier runs."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import secrets
import re
import signal
import subprocess
import sys
import threading
import time
from http.client import HTTPException
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from uuid import uuid4
import psycopg

from verify_permissions import PermissionsRun
from verify_api import Run, ROOT, DOCKER
from local_images import BASE, POSTGRES, resolve, build
from verifier_safety import used_ipv4_networks
from service_cases import ServiceCases
from service_agent import runtime

BODY=dict(template='http-example',version='v1',project_id='example',environment='test',target='local',cpu=1,memory_mb=256,configuration=dict(message='service-a'))
GATES=['source environment and adapter checks','isolated cached PostgreSQL','additive schema and restricted roles',
       'trusted images and Service control API','same Service deploy health ongoing access and stop with queued Job',
       'two owners capabilities concurrent idempotency and conflict controls',
       'explicit new runtime delete tombstone durable cleanup',
       'superseded startup command drain and stale report fencing',
       'bounded log failure Engine uncertainty and identity checks',
       'startup deadline late health cannot revive deployment',
       'unexpected exit0 and unrelated Job cleanup isolation',
       'Job blocks Service under shared node budget',
       'observer interruption and natural lease expiry quarantine',
       'owned cleanup and retained evidence']


class ServiceRun(ServiceCases,PermissionsRun):
    def __init__(self):
        super().__init__();self.passwords.append(secrets.token_urlsafe(32));self.agent=None;self.agent_entries=[];self.fixture_dir=self.private/'gates';self.fixture_dir.mkdir()
        self.record_lock=threading.RLock();self.serial=0
        self.data.update(kind='M3S first real Service vertical slice',service_http=[],service_cases=[],service_timeline=[],scope='fixed local v1; no update rollback UI or full agent restart inventory',agent_processes=self.agent_entries)
        for key in ('baseline', 'fault_image_baseline'):
            self.data.pop(key, None)
        for base in ('service_agent','services/http_example'):
            for f in (ROOT/base).rglob('*'):
                if f.is_file() and '__pycache__' not in f.parts:self.data['source_sha256'][str(f.relative_to(ROOT))]=hashlib.sha256(f.read_bytes()).hexdigest()
        self.save()

    def diagnostic(self, event, **fields):
        record=dict(at=self.now(),monotonic_s=time.monotonic(),pid=os.getpid(),event=event,**fields)
        with self.record_lock:
            with (self.folder/'service-diagnostics.jsonl').open('a') as handle:
                handle.write(self.sanitize(json.dumps(record))+'\n')

    def sanitize(self,value):
        clean=super().sanitize(value)
        return re.sub(r"(['\"]lease_token['\"]\s*:\s*['\"])[^'\"]+",r'\1<redacted>',clean)

    def command(self,args,**kwargs):
        if getattr(self,'db_subnet',None) and args[:len(DOCKER)+2]==DOCKER+['network','create']:
            args=args[:-1]+['--subnet',self.db_subnet,args[-1]]
        return super().command(args,**kwargs)

    def environment(self):
        if (ROOT / '.git').exists():
            _, tracked, _ = self.command(['git','ls-files','--','runs','.local'])
            if set(tracked.splitlines()) - {'runs/README.md'}:
                raise RuntimeError('raw evidence or private paths tracked')
        self.data['source_mode'] = 'checkout' if (ROOT / '.git').exists() else 'export'
        _, endpoint, _ = self.command(['docker','context','inspect','desktop-linux','--format',
                                       '{{.Endpoints.docker.Host}}'], private=True)
        if not endpoint.startswith('unix://'):
            raise RuntimeError('local Docker Unix endpoint required')
        self.command([sys.executable,'-m','pip','check'])
        self.command([sys.executable,'-m','unittest','discover','-s','tests','-p','test_service*.py'])
        self.command(DOCKER+['info','--format','{{.NCPU}} {{.MemTotal}} {{.ServerVersion}}'])
        self.data['workload_envelope']=dict(node_cpu=2,node_memory_mb=1024,service_cpu=1,service_memory_mb=256,service_instances=1,probe_interval_s=2,probe_timeout_s=1,health_successes=2,health_failures=2,startup_s=30,freshness_s=15,lease_s=30,stop_grace_s=5,cleanup_deadline_s=15,identities=['A','B','agent','worker','reader','reconciler'])
        self.save()

    def postgres(self):
        used = used_ipv4_networks(self.command, DOCKER)
        pool = (ipaddress.ip_network(f'10.205.{i}.0/28') for i in range(256))
        self.db_subnet = next((str(net) for net in pool if not any(net.overlaps(n) for n in used)), None)
        if not self.db_subnet:
            raise RuntimeError('no free isolated database subnet')
        Run.postgres(self, image_id=resolve(self, POSTGRES))

    def migration(self):
        super().migration()
        with psycopg.connect(self.admin_dsn) as conn:
            conn.execute('GRANT SELECT,INSERT,UPDATE ON researchdock.services,researchdock.service_operations,researchdock.service_runtimes,researchdock.service_requests,researchdock.service_events,researchdock.service_recoveries TO researchdock_control')
            conn.execute('GRANT SELECT,INSERT ON researchdock.service_revisions TO researchdock_control')
            conn.execute('GRANT USAGE ON ALL SEQUENCES IN SCHEMA researchdock TO researchdock_control')

    def image(self):
        self.fault_base = self.image_tag('cached-python-base')
        self.command(DOCKER + ['tag', resolve(self, BASE), self.fault_base])
        stats = build(self, 'statistics', 'tasks/statistics')
        self.data['statistics_image'] = stats
        self.normal_image = stats['id']
        self.configure_execution(self.normal_image)
        self.stop_api()
        self.data['service_image'] = build(self, 'http-v1', 'services/http_example')
        image = self.data['service_image']['id']
        self.control['services']=dict(image=image,members={'example':['user-a','user-b']},agent_tokens={self.passwords[9]:'service-agent'})
        self.private_json('control.json',self.control)
        api_config=json.loads((self.private/'api.json').read_text());api_config['control_config']=str(self.control_file)
        self.private_json('api.json',api_config);self.start_api()
        self.agent_config=dict(url=self.url,token=self.passwords[9],deployment=self.name,image=image,fixture_dir=str(self.fixture_dir),evidence_log=str(self.folder/'agent-events.jsonl'),execution_log=str(self.folder/'service-docker.jsonl'))
        self.agent_file=self.private_json('service-agent.json',self.agent_config)
        self.save()

    def api(self,method,path,body=None,role='A',key=None,expected=200):
        ix={'A':2,'B':3,'agent':9,'worker':5,'reader':8,'reconciler':7,None:None}[role]
        headers={'Content-Type':'application/json'}
        if ix is not None:headers['Authorization']='Bearer '+self.passwords[ix]
        if key:headers['Idempotency-Key']=key
        with self.record_lock:self.serial+=1;serial=self.serial
        identity=f'service-{serial:04d}';headers['X-ResearchDock-Trace']=identity
        req=Request(self.url+path,data=None if body is None else json.dumps(body).encode(),headers=headers,method=method)
        start=self.now();started=time.monotonic()
        common=dict(trace_id=identity,role=role,method=method,path=path)
        self.diagnostic('client_request_start',**common)
        try:
            try:
                with urlopen(req,timeout=15) as res:status=res.status;raw=res.read()
            except HTTPError as exc:status=exc.code;raw=exc.read()
        except Exception as exc:
            self.diagnostic('client_request_error',**common,exception_type=type(exc).__name__,
                            exception_message=str(exc),duration_s=time.monotonic()-started)
            record=dict(common,started=start,ended=self.now(),status=None,
                        exception_type=type(exc).__name__,exception_message=str(exc))
            with self.record_lock:self.data['service_http'].append(record);self.save()
            raise
        self.diagnostic('client_response_read',**common,status=status,body_bytes=len(raw),
                        duration_s=time.monotonic()-started)
        value=json.loads(raw)
        assert not any(v.encode() in raw for v in self.passwords)
        record=dict(trace_id=identity,started=start,ended=self.now(),role=role,method=method,path=path,status=status,expected=expected,response=value)
        with self.record_lock:self.data['service_http'].append(record);self.save()
        assert (status in expected if isinstance(expected,(tuple,list)) else status==expected),(path,status,expected,value)
        return value

    def wait(self,fn,message,timeout=30):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            value=fn()
            if value:return value
            if self.agent is not None:assert self.agent.poll() is None,'agent exited'
            time.sleep(.15)
        raise AssertionError(message)

    def launch_agent(self):
        logfile=self.folder/f'agent-{len(self.agent_entries)+1}.log';handle=logfile.open('w')
        env=os.environ.copy();env['RESEARCHDOCK_SERVICE_EXECUTION_LOG']=str(self.folder/'service-docker.jsonl')
        self.agent=subprocess.Popen([sys.executable,'-m','service_agent.main','--config',str(self.agent_file)],cwd=ROOT,stdout=handle,stderr=handle,env=env);handle.close()
        self.agent_entries.append(dict(pid=self.agent.pid,started=self.now(),log=logfile.name,argv=[sys.executable,'-m','service_agent.main','--config',str(self.agent_file)]));self.save()

    def stop_agent(self,kill=False):
        if self.agent and self.agent.poll() is None:
            self.agent.kill() if kill else self.agent.terminate();self.agent.wait(timeout=15)
            self.agent_entries[-1].update(ended=self.now(),exit_code=self.agent.returncode)
            self.save()
        self.agent=None

    def db_runtime(self,service):
        with psycopg.connect(self.admin_dsn,row_factory=psycopg.rows.dict_row) as c:
            return c.execute('SELECT * FROM researchdock.service_runtimes WHERE service_id=%s ORDER BY held DESC,released_at DESC NULLS FIRST LIMIT 1',(service,)).fetchone()

    def gate(self,runtime_id,name):
        p=self.fixture_dir/(str(runtime_id)+'.'+name)
        Path(str(p)+'.hold').write_text('deterministic verifier gate')
        return p

    def release_gate(self,p):Path(str(p)+'.release').write_text(self.now())

    def view(self,sid):return self.api('GET','/services/'+sid)

    def mark(self,label,sid):
        view=self.view(sid);self.data['service_timeline'].append(dict(at=self.now(),label=label,service_id=sid,response=view));self.save();return view

    def case(self,name,work):
        start=self.now();work();self.data['service_cases'].append(dict(name=name,status='PASSED',started=start,ended=self.now()));self.save()

    def lifecycle(self):
        accepted=self.api('POST','/services',BODY,key='first-deploy',expected=202);sid=accepted['service_id'];op=accepted['operation_id']
        self.data['primary_service']=dict(service_id=sid,deploy_operation_id=op);self.save()
        # Claim before launching the agent, so probe gates exist before any IO.
        claimed=self.api('POST','/service-control/sync',dict(leases=[]),role='agent')['assignments'][0]
        first=self.gate(claimed['runtime_id'],'before_probe_1');second=self.gate(claimed['runtime_id'],'before_probe_2')
        # Give the fresh agent the API-issued lease via an explicit bootstrap fixture.
        self.agent_config['initial_assignments']=[claimed];self.private_json('service-agent.json',self.agent_config)
        self.launch_agent()
        self.wait(lambda:Path(str(first)+'.reached').exists(),'first probe gate')
        url=runtime.proxy_url(claimed,self.agent_config)
        self.wait(lambda:self.raw_health(url),'fixed HTTP server ready')
        self.release_gate(first)
        self.wait(lambda:Path(str(second)+'.reached').exists(),'second probe gate')
        one=self.mark('one valid probe: not deployed',sid)
        assert one['health']['consecutive_successes']==1 and one['effective_state']=='STARTING'
        ops=self.api('GET',f'/services/{sid}/operations');assert ops['operations'][0]['state']=='RUNNING'
        self.api('GET',f'/services/{sid}/http',expected=503)
        self.release_gate(second)
        self.wait(lambda:self.view(sid)['serving']['enabled'],'two probe readiness')
        healthy=self.mark('two valid probes: deployment succeeded',sid)
        result=self.api('GET',f'/services/{sid}/http');assert result==dict(service='http-example',revision='v1',message='service-a')
        logs=self.api('GET',f'/services/{sid}/logs');assert logs['runtime_id']==claimed['runtime_id'] and '/healthz' in logs['text']
        self.data['primary_service'].update(runtime_id=claimed['runtime_id'],container_id=runtime.inspect(claimed,self.agent_config)['container_id'])
        self.command(DOCKER+['kill','--signal','SIGUSR1',runtime.name(claimed)])
        self.wait(lambda:self.view(sid)['health']['state']=='UNHEALTHY','ongoing failed health')
        bad=self.mark('same running container unhealthy after successful deploy',sid)
        assert bad['observed']['container_state']=='RUNNING'
        assert self.api('GET',f'/services/{sid}/operations')['operations'][0]['state']=='SUCCEEDED'
        self.api('GET',f'/services/{sid}/http',expected=503)
        self.command(DOCKER+['kill','--signal','SIGUSR2',runtime.name(claimed)])
        self.wait(lambda:self.view(sid)['serving']['enabled'],'two success recovery')
        self.mark('current health recovered; historical deploy unchanged',sid)
        queued=self.http('POST','/jobs',dict(template='statistics',version='v1',dataset_id='synthetic-v1',parameters={},environment='local',cpu=2,memory_mb=256,time_limit_s=60),key='service-capacity-waiter',user=1,expected=201)['id']
        assert self.http('POST','/control/claim',{},worker=True) is None
        nodes=self.api('GET','/admin/nodes',role='reader');assert nodes['nodes'][0]['reserved_cpu']==1
        reason=self.api('GET',f'/admin/jobs/{queued}/queue-reason',role='reader');assert reason['reason']=='NODE_CAPACITY'
        stopgate=self.gate(claimed['runtime_id'],'before_cleanup')
        stopped=self.api('POST',f'/services/{sid}/stop',{},key='stop-primary',expected=202)
        self.wait(lambda:Path(str(stopgate)+'.reached').exists(),'stop bypasses queued Job')
        pending=self.mark('stop accepted and dispatched; reservation held',sid)
        assert pending['reservation']['held'] and pending['desired']['state']=='STOPPED'
        self.api('GET',f'/services/{sid}/http',expected=503)
        self.release_gate(stopgate)
        try:
            self.wait(lambda:self.view(sid)['effective_state']=='STOPPED','confirmed owned cleanup',timeout=30)
        except (OSError,HTTPException):
            # Separate diagnostic reads never turn the original failed request into a pass.
            for path in (f'/services/{sid}',f'/services/{sid}/operations'):
                try:
                    value=self.api('GET',path)
                    self.data.setdefault('stop_error_followup',[]).append(dict(
                        at=self.now(),path=path,response=value,original_request_still_failed=True))
                except Exception as exc:
                    self.data.setdefault('stop_error_followup',[]).append(dict(
                        at=self.now(),path=path,exception_type=type(exc).__name__))
                self.save()
            raise
        released=self.mark('cleanup confirmed; exact capacity released',sid)
        assert not released['reservation']['held']
        self.api('GET',f'/services/{sid}/http',expected=503)
        finished=self.finish(self.launch());assert finished['job_id']==queued and finished['status']=='SUCCEEDED'
        self.data['primary_service'].update(stop_operation_id=stopped['operation_id'],queued_job_id=queued,queued_job_status='SUCCEEDED')
        with psycopg.connect(self.admin_dsn,row_factory=psycopg.rows.dict_row) as c:
            events=c.execute('SELECT id,event,generation,at,evidence FROM researchdock.service_events WHERE service_id=%s ORDER BY id',(sid,)).fetchall()
            claim=c.execute('SELECT started_at FROM researchdock.attempts WHERE job_id=%s',(queued,)).fetchone()['started_at']
        release=next(e for e in events if e['event']=='RELEASED');assert claim>=release['at']
        self.data['ordered_primary_events']=json.loads(json.dumps(events,default=str));self.data['queued_job_claimed_at']=claim.isoformat()
        self.data['service_cases'].append(dict(name='same Service complete vertical lifecycle',status='PASSED'))
        self.save()

    def raw_health(self,url):
        try:
            with urlopen(url,timeout=1) as r:return json.load(r).get('revision')=='v1'
        except OSError:return False

    def _cleanup_workloads(self):
        self.stop_agent()
        super()._cleanup_workloads()
        # Only empty networks for this deployment. DB quarantine remains untouched.
        selector = ['--filter', 'label=researchdock.deployment=' + self.name, '--format', '{{.ID}}']
        _, raw, _ = self.command(DOCKER + ['network', 'ls', '--no-trunc'] + selector)
        for nid in raw.split():
            fmt = '{{.Id}} {{index .Labels "researchdock.deployment"}} {{len .Containers}}'
            _, proof, _ = self.command(DOCKER + ['network','inspect','--format',fmt,nid])
            if not re.fullmatch('[0-9a-f]{64}', nid) or proof.split() != [nid,self.name,'0']:
                raise RuntimeError('unverified or occupied Service network')
            self.command(DOCKER + ['network','rm',nid])
        if hasattr(self,'admin_dsn'):
            with psycopg.connect(self.admin_dsn) as c:
                try:
                    self.data['final_service_held']=c.execute('SELECT count(*) FROM researchdock.service_runtimes WHERE held').fetchone()[0]
                except psycopg.errors.UndefinedTable:pass

    def cleanup(self):
        super().cleanup()
        for f in self.folder.rglob('*'):
            if f.is_file():assert all(p.encode() not in f.read_bytes() for p in self.passwords),'credential in evidence'

    def run(self):
        return self.run_checks([self.environment,self.postgres,self.migration,self.image,self.lifecycle,self.auth_idempotency,self.start_delete_durable,self.superseded_start,self.log_and_engine_uncertainty,self.late_health,self.unexpected_exit_and_sentinel,self.job_blocks_service,self.observer_loss],GATES)


if __name__=='__main__':raise SystemExit(ServiceRun().run())
