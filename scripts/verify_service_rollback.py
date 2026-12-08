"""Real previous-stable rollback from successful healthy v2 to saved v1."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from uuid import UUID
from verify_service_update_failure import FailedUpdateRun
import psycopg
from service_agent import runtime


class RollbackRun(FailedUpdateRun):
    def __init__(self):
        super().__init__()
        self.data.update(kind='M3S explicit previous-stable rollback from healthy v2',
                         scope='successful v2 with previous v1;no rollback from null previous or interruption')
        self.save()

    def healthy_v2(self):
        self.accept_update();self.clean_old();self.release_gate(self.second);self.ready(self.sid)
        view,ops=self.point('healthy v2 before owner rollback',self.sid,200,'v2')
        assert ops[-1]['state']=='SUCCEEDED' and view['previous_stable_revision_id']==self.old['revision_id']
        self.v1_saved=self.original_chain['last_stable_revision']
        self.before_rollback_chain=self.stable_chain()
        assert self.before_rollback_chain['previous_stable_revision']==self.v1_saved
        self.before_histories=ops;self.v2_id=self.new_id;self.v2_cid=self.new_cid
        self.v2_adapter=self.new_assignment
        row=self.db_runtime(self.sid)
        # Privileged fixture captures actual old authority;never persist the token.
        self.old_v2_report=dict(runtime_id=self.v2_id,lease_token=str(row['lease_token']),
            lease_epoch=row['lease_epoch'],operation_id=self.update,generation=row['generation'],
            sequence=row['sequence']+1000,kind='observation',payload=dict(
                container=row['observation']['container'],probe=row['observation']['probe']))
        self.rollback_stop_gate=self.gate(self.v2_id,'before_cleanup')
        self.rollback_after_gate=self.gate(self.v2_id,'after_cleanup')
        self.rollback_job=self.submit('job-before-rollback-claim',user=1,cpu=2,memory_mb=256)
        assert self.http('POST','/control/claim',{},worker=True) is None
        self.data.update(before_rollback_chain=self.before_rollback_chain,
                         before_rollback_histories=ops,rollback_points_start=len(self.data['update_points'])-1)
        self.save()

    def stale_v2(self):
        rejected=self.api('POST','/service-control/report',self.old_v2_report,role='agent',expected=409)
        assert rejected['detail']['code']=='STALE_SERVICE_REPORT'

    def accept_rollback(self):
        for role,status in [('B',404),('agent',401),('worker',401),('reader',401),('reconciler',401),(None,401)]:
            self.api('POST',f'/services/{self.sid}/rollback',{},role=role,key='foreign-rollback',expected=status)
        self.api('POST',f'/services/{self.sid}/rollback',dict(revision_id=self.v1_saved['id']),key='no-user-target',expected=422)
        accepted=self.api('POST',f'/services/{self.sid}/rollback',{},key='explicit-rollback',expected=202)
        self.rollback=accepted['operation_id']
        assert accepted['desired']['revision_id']==self.v1_saved['id']
        with ThreadPoolExecutor(max_workers=2) as pool:
            replies=list(pool.map(lambda _:self.api('POST',f'/services/{self.sid}/rollback',{},key='explicit-rollback',expected=202),range(2)))
        assert all(x['operation_id']==self.rollback and not x['applied'] for x in replies)
        self.api('POST',f'/services/{self.sid}/rollback',{},key='other-active-rollback',expected=409)
        self.wait(lambda:Path(str(self.rollback_stop_gate)+'.reached').exists(),'rollback old cleanup dispatched')
        self.stale_v2()
        view,ops=self.point('ROLLBACK accepted,target frozen old v1',self.sid,503,None)
        assert view['desired']['revision_id']==self.v1_saved['id'] and view['observed']['runtime_id']==self.v2_id
        assert self.counts(self.sid)==(3,2,1) and self.stable_chain()==self.before_rollback_chain
        with psycopg.connect(self.admin_dsn,row_factory=psycopg.rows.dict_row) as c:
            op=c.execute('SELECT revision_id,source_revision,phase,state FROM researchdock.service_operations WHERE id=%s',(self.rollback,)).fetchone()
            target=c.execute('SELECT id,version,image_id,configuration FROM researchdock.service_revisions WHERE id=%s',(op['revision_id'],)).fetchone()
        assert json.loads(json.dumps(target,default=str))==self.v1_saved
        assert str(op['source_revision'])==self.before_rollback_chain['last_stable_revision']['id']
        self.data['rollback_identity']=dict(service_id=self.sid,deploy_operation_id=self.deploy,
            update_operation_id=self.update,rollback_operation_id=self.rollback,selected_revision=self.v1_saved,
            v2_runtime_id=self.v2_id,v2_container_id=self.v2_cid,job_id=self.rollback_job)
        self.save()

    def prepare_restored(self):
        """Clean source and hold the new saved-v1 runtime before any probe."""
        self.release_gate(self.rollback_stop_gate)
        self.wait(lambda:Path(str(self.rollback_after_gate)+'.reached').exists(),'v2 verified cleanup before restored resource claim')
        assert not self.db_runtime(self.sid)['held']
        assert not self.api('POST','/service-control/sync',dict(leases=[]),role='agent')['assignments']
        view,ops=self.point('v2 cleaned;restored v1 waits behind Job',self.sid,503,None)
        assert ops[-1]['phase']=='WAITING_CAPACITY' and ops[-1]['reason']=='WAITING_JOB_QUEUE'
        assert self.counts(self.sid)==(3,2,0)
        result=self.finish(self.launch());assert result['job_id']==self.rollback_job and result['status']=='SUCCEEDED'
        self.wait(lambda:self.db_runtime(self.sid)['id']!=UUID(self.v2_id),'restored runtime normal capacity claim')
        r=self.db_runtime(self.sid);self.restored_id=str(r['id'])
        assert self.restored_id not in (self.old['runtime_id'],self.v2_id)
        assert str(r['revision_id'])==self.v1_saved['id'] and r['image_id']==self.v1_saved['image_id']
        self.restored_first=self.gate(self.restored_id,'before_probe_1')
        self.restored_second=self.gate(self.restored_id,'before_probe_2')
        self.release_gate(self.rollback_after_gate)
        self.wait(lambda:Path(str(self.restored_first)+'.reached').exists(),'restored container before first probe')
        a=dict(self.v2_adapter,runtime_id=self.restored_id,revision_id=self.v1_saved['id'],
            runtime_generation=r['generation'],image=r['image_id'],version='v1',container_id=None,
            configuration=self.v1_saved['configuration'])
        self.restored_adapter=a;url=runtime.proxy_url(a,self.agent_config)
        self.wait(lambda:self.raw_health(url),'restored fixed v1 root actually ready')
        self.restored_cid=runtime.inspect(a,self.agent_config)['container_id']
        assert self.restored_cid not in (self.old_cid,self.v2_cid)
        self.restored_url=url
        self.data['rollback_identity'].update(restored_runtime_id=self.restored_id,restored_container_id=self.restored_cid)
        self.save()

    def restore_first_probe(self):
        self.prepare_restored()
        self.release_gate(self.restored_first)
        self.wait(lambda:Path(str(self.restored_second)+'.reached').exists(),'one restored v1 good probe only')
        self.stale_v2()
        view,ops=self.point('first restored v1 probe;entry remains unavailable',self.sid,503,None)
        assert view['observed']['runtime_id']==self.restored_id and view['observed']['version']=='v1'
        assert view['health']['consecutive_successes']==1 and ops[-1]['state']=='RUNNING'
        assert self.stable_chain()==self.before_rollback_chain

    def complete_and_stop(self):
        self.release_gate(self.restored_second);self.ready(self.sid)
        view,ops=self.point('ROLLBACK complete,saved v1 actual response',self.sid,200,'v1')
        assert ops[-1]['id']==self.rollback and ops[-1]['type']=='ROLLBACK' and ops[-1]['state']=='SUCCEEDED'
        assert ops[:2]==self.before_histories
        chain=self.stable_chain()
        assert chain['last_stable_revision']==self.v1_saved
        assert chain['previous_stable_revision']==self.before_rollback_chain['last_stable_revision']
        replay=self.api('POST',f'/services/{self.sid}/rollback',{},key='explicit-rollback',expected=202)
        assert replay['operation_id']==self.rollback and not replay['applied']
        assert replay['desired']['revision_id']==self.v1_saved['id'] and self.counts(self.sid)==(3,3,1)
        self.stale_v2();self.point('same-key replay retains frozen v1 target',self.sid,200,'v1')
        self.finish_stop(self.sid,'stop-restored-v1')
        view,ops=self.point('restored v1 normal STOP complete',self.sid,503,None)
        assert view['effective_state']=='STOPPED' and not view['reservation']['held']
        assert ops[:2]==self.before_histories and self.stable_chain()==chain
        with psycopg.connect(self.admin_dsn,row_factory=psycopg.rows.dict_row) as c:
            events=c.execute('SELECT id,event,at,runtime_id,operation_id,evidence FROM researchdock.service_events WHERE service_id=%s ORDER BY id',(self.sid,)).fetchall()
            curve=c.execute('SELECT * FROM researchdock.service_update_curve ORDER BY seq').fetchall()
            rows=c.execute('SELECT id,revision_id,image_id,container_id,held,released_at FROM researchdock.service_runtimes WHERE service_id=%s ORDER BY generation',(self.sid,)).fetchall()
            assert c.execute('SELECT count(*) AS n FROM researchdock.service_revisions WHERE service_id=%s',(self.sid,)).fetchone()['n']==2
        v2release=next(e for e in events if e['event']=='RELEASED' and str(e['runtime_id'])==self.v2_id)
        restoreclaim=next(e for e in events if e['event']=='RESERVED' and str(e['runtime_id'])==self.restored_id)
        success=next(e for e in events if e['event']=='ROLLBACK_SUCCEEDED')
        assert str(v2release['operation_id'])==self.rollback and v2release['id']<restoreclaim['id']<success['id']
        assert v2release['evidence']['exit']['container_id']==self.v2_cid
        good=[e for e in events if e['event']=='OBSERVED' and str(e['runtime_id'])==self.restored_id and e['evidence']['probe']['outcome']=='HTTP_OK']
        assert len(good)>=2 and good[0]['evidence']['successes']==1 and good[1]['evidence']['successes']==2
        assert len(rows)==3 and all(not r['held'] for r in rows)
        assert max(r['held_services'] for r in curve)==1 and max(r['cpu'] for r in curve)<=2
        assert curve[-1]['cpu']==curve[-1]['memory_mb']==0
        self.data.update(rollback_events=events,rollback_runtimes=rows,stable_chain_after_rollback=chain,
                         capacity_curve='resource-curve.json',rollback_start='successful healthy v2,stable(v2,v1)')
        self.data=json.loads(json.dumps(self.data,default=str))
        (self.folder/'resource-curve.json').write_text(json.dumps(curve,default=str,indent=2)+'\n');self.save()

    def run(self):
        return self.run_checks([self.environment,self.postgres,self.migration,self.image,self.prepare,
            self.healthy_v2,self.accept_rollback,self.restore_first_probe,self.complete_and_stop],
            ['source adapter units','isolated PostgreSQL','rollback revision schema allocation ledger','fixed images API',
             'healthy v1 saved immutable configuration','healthy v2 promotion previous v1',
             'owner rollback frozen target authorization replay and stale fencing',
             'v2 cleanup FIFO independent restored runtime first probe',
             'second restored probe stable chain replay normal STOP','owned cleanup retained evidence'])


if __name__=='__main__':raise SystemExit(RollbackRun().run())
