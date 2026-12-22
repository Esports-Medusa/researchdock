"""Fixed Service/Job mixed workload; real API, Engine and committed DB ledger."""
from contextlib import ExitStack
import csv
from datetime import datetime
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import re
import sys
import threading
import time
from urllib.request import Request, urlopen
import psycopg
from psycopg.rows import dict_row
from verify_api import ROOT, DOCKER
from verify_service import ServiceRun, BODY
from verifier_safety import owned_container, stop_owned_container
from service_agent import runtime

SENTINEL_LABEL = 'researchdock.load-sentinel'
P=json.loads((ROOT/'tests/m3s_load_protocol.json').read_text())

class LoadRun(ServiceRun):
    def __init__(self,index):
        super().__init__();self.sampler=None;self.sentinel=None;self.sentinel_id=None
        self.data.update(kind='M3S fixed mixed Service workload',round=index,protocol=P,submissions=[],load_http=[])
        for name in ('tests/m3s_load_protocol.json','tests/service_update_ledger.sql'):
            self.data['source_sha256'][name]=hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
        self.save()

    def environment(self):
        super().environment()
        _,raw,_=self.command(DOCKER+['info','--format','{{.NCPU}} {{.MemTotal}} {{.ServerVersion}}'])
        cpu,mem,version=raw.split()
        _,hm,_=self.command(['sysctl','-n','hw.memsize'])
        self.data['machine']=dict(host_cpus=os.cpu_count(),host_memory_bytes=int(hm),architecture=platform.machine(),engine_cpus=int(cpu),engine_memory_bytes=int(mem),engine_version=version)
        assert int(cpu)>=2 and int(mem)>=2048*1024**2
        self.save()

    def migration(self):
        super().migration()
        with psycopg.connect(self.admin_dsn) as c:c.execute((ROOT/'tests/service_update_ledger.sql').read_text())

    def rows(self,sql,args=()):
        with psycopg.connect(self.admin_dsn,row_factory=dict_row) as c:return c.execute(sql,args).fetchall()

    def sample(self,phase,status):
        start=time.monotonic();record=dict(phase=phase,started=self.now(),status=None)
        path = f'/services/{self.sid}/http'
        with self.record_lock:
            offset = len(self.data['service_http'])
        try:
            value = self.api('GET', path, expected=status)
            if status==200:assert value==dict(service='http-example',revision='v1',message='service-a')
            else:assert value['detail']['code']=='SERVICE_NOT_READY'
        except Exception as exc:
            record['error']=type(exc).__name__;raise
        finally:
            record['duration_s']=time.monotonic()-start
            with self.record_lock:
                traces = [v for v in self.data['service_http'][offset:] if v['path'] == path]
                if len(traces) == 1:
                    record.update(status=traces[0]['status'], trace_id=traces[0]['trace_id'])
                else:
                    record.setdefault('error', 'AmbiguousSampleTrace')
                self.data['load_http'].append(record)
                self.save()

    def sentinel_alive(self):
        identity, running = owned_container(self.command, DOCKER, self.sentinel_id, SENTINEL_LABEL, self.name)
        if not running:
            raise RuntimeError('load sentinel is not running')
        return identity

    def setup_service(self):
        self.sentinel = self.image_tag('load-sentinel')
        _, created, _ = self.command(DOCKER + ['run', '-d', '--name', self.sentinel, '--label',
            SENTINEL_LABEL + '=' + self.name, '--network', 'none', '--cpus', '0.1', '--memory', '32m',
            '--entrypoint', 'python', self.normal_image, '-c', 'import time; time.sleep(300)'])
        if not re.fullmatch('[0-9a-f]{64}', created.strip()):
            raise RuntimeError('missing immutable load sentinel ID')
        self.sentinel_id = created.strip()
        self.data['load_sentinel_id'] = self.sentinel_alive()
        start=time.monotonic()
        accepted=self.api('POST','/services',BODY,key='load-service',expected=202);self.sid=accepted['service_id']
        self.data['submissions'].append(dict(kind='Service',key='load-service',id=self.sid,operation_id=accepted['operation_id']))
        self.assignment,gate=self.boot(self.sid,'before_probe_1')
        self.sample('startup',503);self.release_gate(gate);self.ready(self.sid)
        self.data['ready_s']=time.monotonic()-start
        self.data['running_identity']=runtime.inspect(self.assignment,self.agent_config)
        self.data['normal_service_holding']=self.view(self.sid)['reservation'];assert self.data['normal_service_holding']==dict(held=True,cpu=1,memory_mb=256)
        self.data['sampler_errors']=[]
        def stream():
            try:
                for _ in range(P['http']['ready_200']):
                    at=time.monotonic();self.sample('ready',200)
                    time.sleep(max(0,P['http']['ready_interval_s']-(time.monotonic()-at)))
            except Exception as exc:self.data['sampler_errors'].append(type(exc).__name__)
        self.sampler_started=time.monotonic();self.sampler=threading.Thread(target=stream);self.sampler.start()

    def jobs_and_boundary(self):
        self.jobs=[]
        for spec in P['jobs']:
            jid=self.submit('load-'+spec['logical_id'],user=1,cpu=spec['cpu'],memory_mb=spec['memory_mb'],time_limit_s=60)
            self.jobs.append(jid);self.data['submissions'].append(dict(kind='Job',key='load-'+spec['logical_id'],id=jid,cpu=spec['cpu'],memory_mb=spec['memory_mb']))
        self.save()
        result=self.finish(self.launch());assert result['job_id']==self.jobs[0] and result['status']=='SUCCEEDED'
        assert self.http('POST','/control/claim',{},worker=True) is None
        why=self.api('GET',f'/admin/jobs/{self.jobs[1]}/queue-reason',role='reader');assert why['reason']=='NODE_CAPACITY'
        assert self.rows('SELECT status,current_attempt FROM researchdock.jobs WHERE id=%s',(self.jobs[1],))==[dict(status='QUEUED',current_attempt=None)]
        self.data['capacity_denial']=why
        assert self.sampler.is_alive(),'small Job must complete inside ready sampling window'
        self.data['small_completed_within_sampling']=True
        _,stats,_=self.command(DOCKER+['stats','--no-stream','--format','{{.Name}} {{.CPUPerc}} {{.MemUsage}}',self.sentinel_id,self.data['running_identity']['container_id']])
        self.data['docker_resource_sample']=stats.strip();self.sampler.join(timeout=30);assert not self.sampler.is_alive() and not self.data['sampler_errors']
        assert len([v for v in self.data['load_http'] if v['phase']=='ready'])==100
        self.save()

    def stop_and_drain(self):
        gate=self.gate(self.assignment['runtime_id'],'before_cleanup')
        start=time.monotonic();reply=self.api('POST',f'/services/{self.sid}/stop',{},key='load-stop',expected=202)
        self.data['stop_accept_s']=time.monotonic()-start
        self.data['submissions'].append(dict(kind='STOP',key='load-stop',id=reply['operation_id'],service_id=self.sid))
        self.wait(lambda:Path(str(gate)+'.reached').exists(),'STOP cleanup gate')
        view=self.view(self.sid);assert view['reservation']['held'] and view['desired']['state']=='STOPPED'
        self.data['pending_stop']=view;self.sample('stop_pending',503)
        self.release_gate(gate);self.wait(lambda:self.view(self.sid)['effective_state']=='STOPPED','confirmed Service STOP')
        self.data['stop_s']=time.monotonic()-start;self.data['stopped_service']=self.view(self.sid)
        assert not self.data['stopped_service']['reservation']['held']
        self.sentinel_alive()
        self.data['sentinel_survived_stop']=True
        for _ in range(5):self.sample('stopped',503)
        self.stop_agent()
        result=self.finish(self.launch());assert result['job_id']==self.jobs[1] and result['status']=='SUCCEEDED'

    def audit(self):
        services=self.rows('SELECT id FROM researchdock.services');ops=self.rows('SELECT id,kind,state FROM researchdock.service_operations ORDER BY accepted_at,id')
        runtimes=self.rows('SELECT id,held FROM researchdock.service_runtimes')
        jobs=self.rows('SELECT id,created_at,status,current_attempt FROM researchdock.jobs ORDER BY created_at,id')
        attempts=self.rows('SELECT id,job_id,state,started_at,finished_at FROM researchdock.attempts ORDER BY started_at,id')
        assert [str(v['id']) for v in services]==[self.sid]
        assert {str(v['id']) for v in ops}=={v.get('operation_id',v['id']) for v in self.data['submissions'] if v['kind'] in ('Service','STOP')}
        assert [v['kind'] for v in ops]==['DEPLOY','STOP'] and all(v['state']=='SUCCEEDED' for v in ops)
        assert len(runtimes)==1 and str(runtimes[0]['id'])==self.assignment['runtime_id'] and not runtimes[0]['held']
        assert [str(v['id']) for v in jobs]==self.jobs and all(v['status']=='SUCCEEDED' for v in jobs)
        assert len(attempts)==2 and {str(v['job_id']) for v in attempts}==set(self.jobs)
        assert {v['id'] for v in self.api('GET','/services')['services']}=={self.sid}
        assert {v['id'] for v in self.api('GET',f'/services/{self.sid}/operations')['operations']}=={str(v['id']) for v in ops}
        assert {v['id'] for v in self.http('GET','/jobs',user=1)['jobs']}==set(self.jobs)
        assert self.rows("SELECT count(*) AS n FROM researchdock.attempts WHERE state IN ('RUNNING','UNKNOWN')")[0]['n']==0
        assert self.rows("SELECT count(*) AS n FROM researchdock.jobs WHERE status NOT IN ('SUCCEEDED','FAILED','TIMED_OUT','CANCELLED')")[0]['n']==0
        assert self.rows('SELECT cpu,memory_mb,user_limit FROM researchdock.nodes WHERE id=%s',('local',))==[dict(cpu=2,memory_mb=1024,user_limit=1)]
        artifacts=[];timings=[]
        expected=[dict(group='owner-a-only',count=2,mean=3.0,min=2.0,max=4.0)]
        for job,attempt in zip(jobs,attempts):
            assert job['current_attempt']==attempt['id'] and attempt['state']=='SUCCEEDED'
            jid=str(job['id']);aid=str(attempt['id'])
            owner_view=self.http('GET','/jobs/'+jid,user=1);assert owner_view['status']=='SUCCEEDED' and owner_view['result']['termination_confirmed']
            assert set(owner_view['result']['artifacts'])=={'summary.json','summary.csv'}
            folder=self.folder/'artifacts'/jid/aid
            data=json.loads((folder/'summary.json').read_text());assert data['groups']==expected
            parsed=list(csv.DictReader(io.StringIO((folder/'summary.csv').read_text())));assert len(parsed)==1 and parsed[0]['group']=='owner-a-only' and all(float(parsed[0][k])==v for k,v in dict(count=2,mean=3,min=2,max=4).items())
            for name in ('summary.json','summary.csv'):
                with urlopen(Request(self.url+f'/jobs/{jid}/artifacts/{name}',headers={'Authorization':'Bearer '+self.passwords[3]}),timeout=15) as res:raw=res.read();assert res.status==200
                assert raw==(folder/name).read_bytes()
                assert hashlib.sha256(raw).hexdigest()==owner_view['result']['artifacts'][name]
                artifacts.append(dict(job_id=jid,attempt_id=aid,name=name,sha256=hashlib.sha256(raw).hexdigest()))
            _,raw,_=self.command(DOCKER+['inspect','researchdock-attempt-'+aid,'--format','{{json .State}}'])
            state=json.loads(raw);assert not state['Running'] and state['ExitCode']==0
            timings.append(dict(job_id=jid,queue_s=(attempt['started_at']-job['created_at']).total_seconds(),attempt_s=(attempt['finished_at']-attempt['started_at']).total_seconds(),container_s=(datetime.fromisoformat(state['FinishedAt'].replace('Z','+00:00'))-datetime.fromisoformat(state['StartedAt'].replace('Z','+00:00'))).total_seconds()))
        ledger=self.rows('SELECT * FROM researchdock.service_update_curve ORDER BY seq')
        events=self.rows('SELECT id,event,at,runtime_id,operation_id,evidence FROM researchdock.service_events ORDER BY id')
        release=next(v for v in events if v['event']=='RELEASED')
        assert attempts[1]['started_at']>=release['at']
        exit_event=next(v for v in events if v['event']=='EXIT_VERIFIED')
        assert exit_event['id']<release['id'] and any(v['event']=='COMMAND_DRAINED' and exit_event['id']<v['id']<release['id'] for v in events)
        assert self.data['stopped_service']['cleanup']['evidence_id'] and release['evidence']['cleanup']
        assert [v for v in ledger if v['source'].startswith('service_runtimes')][-1]['cpu']==0
        self.data['stop_release_order']=dict(exit_event_id=exit_event['id'],release_event_id=release['id'],waiting_claim_at=str(attempts[1]['started_at']),release_at=str(release['at']))
        peak=dict(cpu=max(v['cpu'] for v in ledger),memory_mb=max(v['memory_mb'] for v in ledger),services=max(v['held_services'] for v in ledger))
        assert peak==dict(cpu=2,memory_mb=512,services=1) and ledger[-1]['cpu']==ledger[-1]['memory_mb']==0
        for name,value in [('reservation-ledger.json',ledger),('service-events.json',events),('reconciled-records.json',dict(services=services,operations=ops,runtimes=runtimes,jobs=jobs,attempts=attempts))]:
            (self.folder/name).write_text(self.sanitize(json.dumps(value,default=str,indent=2))+'\n')
        samples = self.data['load_http']
        summary = dict(ok200=sum(v['status'] == 200 for v in samples),
                       expected503=sum(v['status'] == 503 for v in samples),
                       unexpected_errors=sum('error' in v or v['status'] not in (200, 503) for v in samples),
                       max_latency_s=max((v['duration_s'] for v in samples), default=None))
        self.data.update(reconciled=dict(services=len(services), operations=len(ops), runtimes=len(runtimes),
                                         jobs=len(jobs), attempts=len(attempts), artifacts=len(artifacts)),
                         peak_reserved=peak, final_reserved=dict(cpu=ledger[-1]['cpu'], memory_mb=ledger[-1]['memory_mb']),
                         artifacts=artifacts, job_timings=timings, http_summary=summary)
        self.save()
        assert len(samples) == 107 and summary['ok200'] == 100 and summary['expected503'] == 7
        assert summary['unexpected_errors'] == 0 and len({v['trace_id'] for v in samples}) == len(samples)

    def stop_sampler(self):
        if self.sampler:
            self.sampler.join(timeout=30)
            if self.sampler.is_alive():
                raise RuntimeError('HTTP sampler still active')

    def remove_sentinel(self):
        if not self.sentinel:
            return
        identity = self.sentinel_id
        if identity is None:
            # Docker may have created the fixture even if run failed to return its ID.
            _, ids, _ = self.command(DOCKER + ['ps', '-a', '--no-trunc', '--filter',
                'name=^/' + self.sentinel + '$', '--filter', 'label=' + SENTINEL_LABEL + '=' + self.name,
                '--format', '{{.ID}}'])
            if not ids.strip():
                return
            if not re.fullmatch('[0-9a-f]{64}', ids.strip()):
                raise RuntimeError('ambiguous load sentinel identity')
            identity = ids.strip()
        stop_owned_container(self.command, DOCKER, identity, SENTINEL_LABEL, self.name, remove=True)
        _, raw, _ = self.command(DOCKER + ['ps', '-a', '--filter', 'id=' + identity, '--format', '{{.ID}}'])
        if raw.strip():
            raise RuntimeError('sentinel cleanup not confirmed')
        self.data['sentinel_removed'] = True

    def cleanup(self):
        with ExitStack() as stack:
            stack.callback(super().cleanup)
            stack.callback(self.remove_sentinel)
            stack.callback(self.stop_sampler)

    def run(self):
        return self.run_checks([self.environment,self.postgres,self.migration,self.image,self.setup_service,self.jobs_and_boundary,self.stop_and_drain,self.audit],['environment','PostgreSQL','schema ledger','images API','ready Service HTTP stream','mixed Jobs and capacity denial','owner STOP release and drain','complete reconciliation','owned cleanup'])

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--round',type=int,choices=(1,2,3),required=True);args=p.parse_args()
    raise SystemExit(LoadRun(args.round).run())
