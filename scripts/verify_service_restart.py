"""Real process loss, pinned inventory and fenced observation resumption."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
from pathlib import Path
import time
from uuid import uuid4
import psycopg
from verify_api import ROOT,DOCKER
from verify_service import ServiceRun,BODY
from service_agent import runtime

GATES=['source and unit checks','isolated cached PostgreSQL','additive audited recovery migration',
       'immutable v1 image and authenticated API','same live container new process new health and exact release',
       'offline exit observed then explicit cleanup','same-session replay and competing recovery',
       'different new sessions race with one recovery winner','candidate changed by owner stop is not adopted','final owned cleanup']

class RestartRun(ServiceRun):
    def __init__(self):
        super().__init__()
        self.data.update(kind='M3S bounded agent restart inventory',restart_cases=[],restart_timeline=[],restart_events={})
        self.save()

    def mark_restart(self,label,sid):
        v=self.view(sid);self.data['restart_timeline'].append(dict(label=label,at=self.now(),service_id=sid,response=v));self.save();return v

    def fresh_healthy(self,name):
        accepted,a,_=self.fresh(name);sid=accepted['service_id'];self.ready(sid)
        r=self.db_runtime(sid);a.update(container_id=r['container_id'])
        assert r['image_id']==self.control['services']['image'] and r['deployment_id']==self.name
        old_pid=self.agent.pid;self.mark_restart('healthy before agent process termination',sid)
        return sid,accepted,a,old_pid

    def expire(self,sid,a):
        self.stop_agent(kill=True)
        old=self.mark_restart('persisted sample after old process exit',sid)
        self.wait(lambda:self.view(sid)['stale'],'natural15s observation stale',timeout=20)
        stale=self.mark_restart('UNKNOWN stale with retained reservation',sid)
        assert stale['effective_state']=='UNKNOWN' and stale['reservation']['held']
        assert stale['observed']['received_at']==old['observed']['received_at']
        self.wait(lambda:self.lease_expired(sid),'natural30s lease expiry',timeout=20)
        return old

    def launch_new(self):
        self.agent_config.pop('initial_assignments',None)
        self.private_json('service-agent.json',self.agent_config);self.launch_agent()

    def stale_report(self,a,sid):
        before=self.db_runtime(sid)
        stale=dict(runtime_id=a['runtime_id'],lease_token=a['lease_token'],lease_epoch=a.get('lease_epoch',0),
            operation_id=a['operation_id'],generation=a['generation'],sequence=before['sequence']+100,
            kind='observation',payload={})
        self.api('POST','/service-control/report',stale,role='agent',expected=409)
        reply=self.api('POST','/service-control/sync',dict(leases=[dict(runtime_id=a['runtime_id'],lease_token=a['lease_token'],lease_epoch=a.get('lease_epoch',0))]),role='agent')
        assert not reply['assignments']
        after=self.db_runtime(sid);assert after['lease_token']==before['lease_token'] and after['lease_epoch']==before['lease_epoch']

    def events(self,sid):
        with psycopg.connect(self.admin_dsn,row_factory=psycopg.rows.dict_row) as c:
            rows=c.execute('SELECT id,event,at,runtime_id,operation_id,generation,evidence FROM researchdock.service_events WHERE service_id=%s ORDER BY id',(sid,)).fetchall()
        return json.loads(json.dumps(rows,default=str))

    def resumed_stop(self,sid,a,old_pid,accepted,path):
        job=self.http('POST','/jobs',dict(template='statistics',version='v1',dataset_id='synthetic-v1',parameters={},environment='local',cpu=2,memory_mb=256,time_limit_s=60),user=1,key=path+'-blocked-job',expected=201)['id']
        assert self.http('POST','/control/claim',{},worker=True) is None
        gate=self.gate(a['runtime_id'],'before_cleanup')
        stop=self.api('POST',f'/services/{sid}/stop',{},key=path+'-stop',expected=202)
        self.wait(lambda:Path(str(gate)+'.reached').exists(),'recovered STOP held')
        assert self.mark_restart('STOP accepted reservation held before proof',sid)['reservation']['held']
        self.api('GET',f'/services/{sid}/http',expected=503)
        self.release_gate(gate);self.wait(lambda:self.view(sid)['effective_state']=='STOPPED','exact recovered cleanup')
        outcome=self.finish(self.launch());assert outcome['job_id']==job and outcome['status']=='SUCCEEDED'
        with psycopg.connect(self.admin_dsn,row_factory=psycopg.rows.dict_row) as c:
            rows=c.execute('SELECT * FROM researchdock.service_runtimes WHERE service_id=%s',(sid,)).fetchall()
            recoveries=c.execute('SELECT count(*) FROM researchdock.service_recoveries WHERE runtime_id=%s',(a['runtime_id'],)).fetchone()['count']
            claim=c.execute('SELECT started_at FROM researchdock.attempts WHERE job_id=%s',(job,)).fetchone()['started_at']
        assert len(rows)==1 and rows[0]['lease_epoch']==1 and not rows[0]['held'] and recoveries==1
        events=self.events(sid);release=next(e for e in events if e['event']=='RELEASED')
        assert claim.isoformat()>=release['at'].replace(' ','T')
        assert len([e for e in events if e['event']=='COMMAND_INTENT' and e['evidence']['action'] in ('CREATE','START')])==2
        since=datetime.fromisoformat(self.agent_entries[-1]['started'])
        commands=[json.loads(line) for line in (self.folder/'service-docker.jsonl').read_text().splitlines()]
        after_restart=[c for c in commands if datetime.fromisoformat(c['started'])>=since]
        assert not any(c['argv'][3] in ('create','start') or c['argv'][3:5]==['network','create'] for c in after_restart)
        self.data['restart_events'][path]=events
        self.data['restart_cases'].append(dict(path=path,service_id=sid,deploy_operation_id=accepted['operation_id'],runtime_id=a['runtime_id'],container_id=a['container_id'],old_agent_pid=old_pid,new_agent_pid=self.agent.pid,stop_operation_id=stop['operation_id'],job_id=job,job_claimed_at=claim.isoformat(),release_event_at=release['at'],runtime_count=1,recoveries=1,final_held=False,no_create_or_start_after_restart=True))
        self.stop_agent();self.save()

    def running_recovery(self):
        sid,accepted,a,old_pid=self.fresh_healthy('restart-running')
        # A fresh claimant cannot steal a still-live lease.
        self.api('POST','/service-control/recover',dict(runtime_id=a['runtime_id'],lease_epoch=0,session_id=str(uuid4())),role='agent',expected=409)
        previous=self.expire(sid,a)
        assert runtime.inspect(a,self.agent_config)['state']=='RUNNING'
        first=self.gate(a['runtime_id'],'before_probe_1');second=self.gate(a['runtime_id'],'before_probe_2')
        self.launch_new();assert self.agent.pid!=old_pid
        self.wait(lambda:Path(str(first)+'.reached').exists(),'adopt before first new probe')
        adopted=self.mark_restart('adoption alone is not fresh health',sid)
        assert adopted['stale'] and adopted['observed']['received_at']==previous['observed']['received_at'] and not adopted['serving']['enabled']
        self.release_gate(first);self.wait(lambda:Path(str(second)+'.reached').exists(),'first new epoch probe received')
        one=self.mark_restart('one new epoch probe still not healthy',sid)
        assert one['health']['consecutive_successes']==1 and one['health']['state']=='PROBING' and not one['serving']['enabled']
        self.release_gate(second);self.ready(sid)
        restored=self.mark_restart('two new epoch probes on same original container',sid)
        assert restored['observed']['received_at']!=previous['observed']['received_at']
        assert runtime.inspect(a,self.agent_config)['container_id']==a['container_id']
        ops=self.api('GET',f'/services/{sid}/operations')['operations'];assert len(ops)==1 and ops[0]['id']==accepted['operation_id'] and ops[0]['state']=='SUCCEEDED'
        self.stale_report(a,sid)
        self.resumed_stop(sid,a,old_pid,accepted,'running')

    def exited_recovery(self):
        sid,accepted,a,old_pid=self.fresh_healthy('restart-exited')
        self.stop_agent(kill=True)
        self.command(DOCKER+['kill','--signal','SIGTERM',runtime.name(a)])
        observed=runtime.inspect(a,self.agent_config);assert observed['state']=='EXITED' and observed['exit_code']==0
        self.wait(lambda:self.lease_expired(sid),'expired lease while original container exits',timeout=35)
        unknown=self.mark_restart('offline exit not yet known to API',sid);assert unknown['effective_state']=='UNKNOWN'
        self.launch_new();assert self.agent.pid!=old_pid
        self.wait(lambda:self.view(sid)['effective_state']=='EXITED','new actual EXITED observation')
        exited=self.mark_restart('new agent confirms exit but not resource cleanup',sid)
        assert exited['reservation']['held'] and exited['desired']['state']=='RUNNING' and exited['cleanup'] is None
        ops=self.api('GET',f'/services/{sid}/operations')['operations'];assert ops[0]['state']=='SUCCEEDED' and len(ops)==1
        self.resumed_stop(sid,a,old_pid,accepted,'exited')

    def repeat_and_compete(self):
        sid,accepted,a,pid=self.fresh_healthy('restart-repeated');self.expire(sid,a)
        session=str(uuid4());body=dict(runtime_id=a['runtime_id'],lease_epoch=0,session_id=session)
        with ThreadPoolExecutor(max_workers=2) as pool:
            values=list(pool.map(lambda _:self.api('POST','/service-control/recover',body,role='agent'),range(2)))
        assert values[0]['recovery_id']==values[1]['recovery_id'] and sum(v['applied'] for v in values)==1
        claimed=values[0]['assignment'];assert claimed['lease_epoch']==1
        self.api('POST','/service-control/recover',dict(body,session_id=str(uuid4())),role='agent',expected=409)
        self.stale_report(a,sid)
        # Two distinct sessions competed with one winner;same-session replay does not mint another epoch.
        self.agent_config['initial_assignments']=[claimed];self.private_json('service-agent.json',self.agent_config)
        self.launch_agent()
        # Explicit adopted bootstrap for this API race fixture,not the two real-start paths.
        # Agent treats recovered assignments as observation-only.
        self.ready(sid)
        self.finish_stop(sid,'stop-replayed')
        self.data['restart_cases'].append(dict(path='duplicate-recovery',service_id=sid,recovery_id=values[0]['recovery_id'],applied_once=True));self.save()

    def competing_sessions(self):
        sid,accepted,a,pid=self.fresh_healthy('restart-competing-sessions');self.expire(sid,a)
        bodies=[dict(runtime_id=a['runtime_id'],lease_epoch=0,session_id=str(uuid4())) for _ in range(2)]
        with ThreadPoolExecutor(max_workers=2) as pool:
            values=list(pool.map(lambda body:self.api('POST','/service-control/recover',body,role='agent',expected=(200,409)),bodies))
        winners=[v for v in values if v.get('applied')]
        assert len(winners)==1 and len([v for v in values if 'detail' in v])==1
        claimed=winners[0]['assignment'];self.agent_config['initial_assignments']=[claimed]
        self.private_json('service-agent.json',self.agent_config);self.launch_agent();self.ready(sid)
        with psycopg.connect(self.admin_dsn) as c:
            assert c.execute('SELECT count(*) FROM researchdock.service_recoveries WHERE runtime_id=%s',(a['runtime_id'],)).fetchone()[0]==1
        self.finish_stop(sid,'stop-competing-recovery')
        self.data['restart_cases'].append(dict(path='different-session-race',service_id=sid,winning_recovery_id=winners[0]['recovery_id'],one_winner=True));self.save()

    def changed_candidate(self):
        sid,accepted,a,pid=self.fresh_healthy('restart-racing-stop');self.expire(sid,a)
        self.control['services']['recovery_fixture_dir']=str(self.fixture_dir)
        self.stop_api();self.private_json('control.json',self.control);self.start_api()
        gate=self.gate(a['runtime_id'],'after_inspect')
        body=dict(runtime_id=a['runtime_id'],lease_epoch=0,session_id=str(uuid4()))
        with ThreadPoolExecutor(max_workers=1) as pool:
            future=pool.submit(self.api,'POST','/service-control/recover',body,role='agent',expected=409)
            self.wait(lambda:Path(str(gate)+'.reached').exists(),'candidate external inspection boundary')
            self.api('POST',f'/services/{sid}/stop',{},key='owner-stop-during-recovery',expected=202)
            self.release_gate(gate);future.result(timeout=15)
        row=self.db_runtime(sid);assert row['held'] and row['lease_epoch']==0
        self.data['intentional_unknown']=dict(service_id=sid,runtime_id=a['runtime_id'],reason='owner STOP invalidates completed-deploy recovery;pending offline cleanup deferred',held_cpu=1,held_memory_mb=256)
        self.data['restart_cases'].append(dict(path='candidate-race',service_id=sid,rejected_after_owner_stop=True,held=True));self.save()

    def run(self):
        return self.run_checks([self.environment,self.postgres,self.migration,self.image,self.running_recovery,self.exited_recovery,self.repeat_and_compete,self.competing_sessions,self.changed_candidate],GATES)

if __name__=='__main__':raise SystemExit(RestartRun().run())
