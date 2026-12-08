"""Accepted ROLLBACK with real restored-v1 startup503,natural failure and STOP."""
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen
from verify_service_rollback import RollbackRun
import psycopg
from service_agent import runtime
from verify_api import DOCKER


class FailedRollbackRun(RollbackRun):
    def __init__(self):
        super().__init__()
        self.data.update(kind='M3S accepted ROLLBACK restored-v1 startup health failure',
                         scope='actual ROLLBACK FAILED;not NO_PREVIOUS_STABLE or UPDATE failure',
                         restored_health_fixture=[])
        self.save()

    def current_rollback(self):
        ops=self.api('GET',f'/services/{self.sid}/operations')['operations']
        assert ops[:2]==self.before_histories
        assert self.stable_chain()==self.before_rollback_chain
        return next(op for op in ops if op['id']==self.rollback)

    def direct_restored_health(self,status):
        try:
            with urlopen(self.restored_url+'/healthz',timeout=1) as r:code=r.status;value=json.load(r)
        except HTTPError as error:code=error.code;value=json.load(error)
        if code!=status:return False
        assert value==dict(ok=status==200,revision='v1')
        self.data['restored_health_fixture'].append(dict(at=self.now(),runtime_id=self.restored_id,
            container_id=self.restored_cid,route='/healthz',status=code,body=value,
            purpose='direct container fixture;accepted agent reports are separate evidence'))
        self.save();return True

    def fail_restored_start(self):
        self.prepare_restored()
        with urlopen(self.restored_url,timeout=1) as r:root=json.load(r)
        assert root==dict(service='http-example',revision='v1',message='service-a')
        self.data['restored_root_before_fault']=root;self.save()
        self.command(DOCKER+['kill','--signal','SIGUSR1',runtime.name(self.restored_adapter)])
        self.wait(lambda:self.direct_restored_health(503),'real restored v1 health503 before probe1')
        self.release_gate(self.restored_first)
        self.wait(lambda:Path(str(self.restored_second)+'.reached').exists(),'first failed restored-v1 report received')
        view,ops=self.point('first restored v1 health503;ROLLBACK not terminal',self.sid,503,None)
        assert view['observed']['runtime_id']==self.restored_id and view['observed']['version']=='v1'
        assert view['health']['http_status']==503 and view['health']['consecutive_failures']==1
        assert self.current_rollback()['state']=='RUNNING'
        self.release_gate(self.restored_second)
        self.wait(lambda:self.view(self.sid)['health']['consecutive_failures']>=2,'two real restored-v1 failures')
        view,ops=self.point('two restored v1 health503;natural startup window remains',self.sid,503,None)
        assert view['health']['state']=='UNHEALTHY' and self.current_rollback()['state']=='RUNNING'
        self.wait(lambda:self.current_rollback()['state']=='FAILED','natural ROLLBACK startup deadline',timeout=40)
        view,_=self.point('accepted ROLLBACK FAILED,restored v1 still running and held',self.sid,503,None)
        self.failed_rollback=self.current_rollback()
        assert self.failed_rollback['type']=='ROLLBACK' and self.failed_rollback['reason']=='ROLLBACK_FAILED'
        assert self.failed_rollback['completed_at'] and self.failed_rollback['revision_id']==self.v1_saved['id']
        assert view['effective_state']=='NOT_READY' and view['reservation']['held']
        assert view['desired']['version']==view['observed']['version']=='v1'
        observed=runtime.inspect(self.restored_adapter,self.agent_config)
        assert observed['container_id']==self.restored_cid and observed['state']=='RUNNING'
        assert self.counts(self.sid)==(3,3,1)
        self.wait(lambda:self.direct_restored_health(503),'same restored container remains503 at terminal')
        self.data['failed_rollback']=self.failed_rollback
        self.data['failed_restored_container']=observed
        self.replay_failed('original key after FAILED');self.save()

    def replay_failed(self,label):
        before=self.counts(self.sid)
        replay=self.api('POST',f'/services/{self.sid}/rollback',{},key='explicit-rollback',expected=202)
        assert replay['operation_id']==self.rollback and not replay['applied']
        assert replay['desired']['revision_id']==self.v1_saved['id'] and self.counts(self.sid)==before==(3,3,1)
        assert self.current_rollback()==self.failed_rollback
        self.data.setdefault('failed_rollback_replays',[]).append(dict(label=label,before=before,
            after=self.counts(self.sid),operation_id=replay['operation_id'],selected_revision=replay['desired']['revision_id']))
        self.save()

    def late_restored_health(self):
        self.command(DOCKER+['kill','--signal','SIGUSR2',runtime.name(self.restored_adapter)])
        self.wait(lambda:self.direct_restored_health(200),'same failed restored v1 health returns200')
        self.wait(lambda:self.view(self.sid)['health']['consecutive_successes']>=2,'late actual v1 reports accepted')
        view,_=self.point('late restored v1 health200 cannot revive ROLLBACK',self.sid,503,None)
        assert view['health']['state']=='HEALTHY' and view['health']['http_status']==200
        assert view['effective_state']=='NOT_READY' and not view['serving']['enabled'] and view['reservation']['held']
        assert self.current_rollback()==self.failed_rollback
        self.replay_failed('original key after late real health');self.stale_v2()

    def stop_failed_restored(self):
        gate=self.gate(self.restored_id,'before_cleanup')
        stop=self.api('POST',f'/services/{self.sid}/stop',{},key='stop-failed-rollback-v1',expected=202)
        self.wait(lambda:Path(str(gate)+'.reached').exists(),'explicit STOP before failed rollback resource cleanup')
        view,_=self.point('STOP accepted,failed ROLLBACK unchanged,capacity held',self.sid,503,None)
        assert view['reservation']['held'] and runtime.inspect(self.restored_adapter,self.agent_config)['state']=='RUNNING'
        self.release_gate(gate)
        self.wait(lambda:self.view(self.sid)['effective_state']=='STOPPED','failed restored-v1 exact cleanup release')
        view,_=self.point('STOP complete,failed ROLLBACK history and stable chain retained',self.sid,503,None)
        assert not view['reservation']['held'] and self.current_rollback()==self.failed_rollback
        with psycopg.connect(self.admin_dsn,row_factory=psycopg.rows.dict_row) as c:
            events=c.execute('SELECT id,event,at,runtime_id,operation_id,evidence FROM researchdock.service_events WHERE service_id=%s ORDER BY id',(self.sid,)).fetchall()
            times=c.execute('SELECT deadline,launch_claimed_at,completed_at FROM researchdock.service_operations WHERE id=%s',(self.rollback,)).fetchone()
            curve=c.execute('SELECT * FROM researchdock.service_update_curve ORDER BY seq').fetchall()
            rows=c.execute('SELECT id,revision_id,image_id,container_id,held,released_at FROM researchdock.service_runtimes WHERE service_id=%s ORDER BY generation',(self.sid,)).fetchall()
        failed=[e for e in events if e['event']=='ROLLBACK_FAILED']
        assert len(failed)==1 and str(failed[0]['runtime_id'])==self.restored_id and str(failed[0]['operation_id'])==self.rollback
        assert times['completed_at']>=times['deadline']
        assert not any(e['event']=='ROLLBACK_SUCCEEDED' for e in events)
        probes=[e for e in events if e['event']=='OBSERVED' and str(e['runtime_id'])==self.restored_id]
        pre=[e for e in probes if e['id']<failed[0]['id']]
        assert len(pre)>=2 and all(e['evidence']['probe']['http_status']==503 for e in pre)
        trigger=next(e for e in probes if e['id']>failed[0]['id'])
        assert trigger['evidence']['probe']['http_status']==503
        late=[e for e in probes if e['id']>failed[0]['id'] and e['evidence']['probe'].get('http_status')==200]
        assert len(late)>=2 and late[-1]['evidence']['successes']>=2
        exited=next(e for e in events if e['event']=='EXIT_VERIFIED' and str(e['runtime_id'])==self.restored_id)
        releases=[e for e in events if e['event']=='RELEASED' and str(e['runtime_id'])==self.restored_id]
        assert len(releases)==1 and failed[0]['id']<late[0]['id']<exited['id']<releases[0]['id']
        assert str(releases[0]['operation_id'])==stop['operation_id']
        assert releases[0]['evidence']['exit']['container_id']==self.restored_cid
        assert len(rows)==3 and all(not row['held'] for row in rows)
        assert max(row['held_services'] for row in curve)==1 and max(row['cpu'] for row in curve)<=2
        assert curve[-1]['cpu']==curve[-1]['memory_mb']==0
        self.data.update(rollback_failure_events=events,rollback_failure_deadline=times,rollback_runtimes=rows,
            stop_operation_id=stop['operation_id'],stable_chain_after_failed_rollback=self.stable_chain(),
            restored_agent_probes=[dict(event_id=e['id'],received_event_at=e['at'],runtime_id=e['runtime_id'],
                probe=e['evidence']['probe'],health=e['evidence']['health'],successes=e['evidence']['successes']) for e in probes],
            capacity_curve='resource-curve.json',rollback_failure_start='healthy v2,stable(v2,v1),accepted ROLLBACK to v1')
        self.data=json.loads(json.dumps(self.data,default=str))
        (self.folder/'resource-curve.json').write_text(json.dumps(curve,default=str,indent=2)+'\n');self.save()

    def run(self):
        return self.run_checks([self.environment,self.postgres,self.migration,self.image,self.prepare,
            self.healthy_v2,self.accept_rollback,self.fail_restored_start,self.late_restored_health,self.stop_failed_restored],
            ['source adapter units','isolated PostgreSQL','rollback schema allocation ledger','fixed images real API',
             'healthy original v1 saved','healthy v2 previous-stable chain','owner ROLLBACK accepted frozen target',
             'restored v1 real503 natural ROLLBACK FAILED with held capacity',
             'late real healthy reports and original-key replay cannot revive failure',
             'explicit STOP exact cleanup release failed history retained','owned cleanup preserved evidence'])


if __name__=='__main__':raise SystemExit(FailedRollbackRun().run())
