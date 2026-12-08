"""Real v2 startup failure,stable-chain preservation,late health and owner cleanup."""
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen
from verify_service_update import UpdateRun, UPDATE
import psycopg
from service_agent import runtime
from verify_api import DOCKER


class FailedUpdateRun(UpdateRun):
    def __init__(self):
        super().__init__()
        self.data.update(kind='M3S failed fixed v2 startup and explicit owner STOP',
                         scope='natural startup deadline; no rollback or interrupted-update recovery',
                         health_fixture=[])
        self.save()

    def stable_chain(self):
        with psycopg.connect(self.admin_dsn,row_factory=psycopg.rows.dict_row) as c:
            s=c.execute('SELECT last_stable_revision,previous_stable_revision FROM researchdock.services WHERE id=%s',(self.sid,)).fetchone()
            chain={}
            for name,identifier in s.items():
                row=c.execute('SELECT id,version,image_id,configuration FROM researchdock.service_revisions WHERE id=%s',(identifier,)).fetchone() if identifier else None
                chain[name]=json.loads(json.dumps(row,default=str))
            return chain

    def point(self,label,sid,status,version):
        view,ops=super().point(label,sid,status,version)
        self.data['update_points'][-1]['stable_chain']=self.stable_chain();self.save()
        return view,ops

    def prepare(self):
        super().prepare()
        self.original_chain=self.stable_chain()
        self.original_deploy=self.api('GET',f'/services/{self.sid}/operations')['operations'][0]
        assert self.original_chain['last_stable_revision']['version']=='v1'
        assert self.original_chain['last_stable_revision']['configuration']==dict(message='service-a')
        assert self.original_chain['previous_stable_revision'] is None
        self.data['original_stable_chain']=self.original_chain
        self.data['original_deploy_history']=self.original_deploy;self.save()

    def direct_health(self,expected):
        try:
            with urlopen(self.new_url+'/healthz',timeout=1) as response:
                status=response.status;body=json.load(response)
        except HTTPError as error:status=error.code;body=json.load(error)
        if status!=expected:return False
        assert body==dict(ok=expected==200,revision='v2')
        self.data['health_fixture'].append(dict(at=self.now(),runtime_id=self.new_id,
            container_id=self.new_cid,route='/healthz',status=status,body=body,
            purpose='direct container health fixture precondition;not owner proxy evidence'))
        self.save();return True

    def check_chain_and_history(self):
        assert self.stable_chain()==self.original_chain
        ops=self.api('GET',f'/services/{self.sid}/operations')['operations']
        assert ops[0]==self.original_deploy
        return next(op for op in ops if op['id']==self.update)

    def fail_startup(self):
        self.prepare_v2()
        self.command(DOCKER+['kill','--signal','SIGUSR1',runtime.name(self.new_assignment)])
        self.wait(lambda:self.direct_health(503),'real v2 health503 before first agent probe')
        self.release_gate(self.first)
        self.wait(lambda:Path(str(self.second)+'.reached').exists(),'one v2 failed probe delivered')
        view,ops=self.point('one v2 health503;owner entry separately503',self.sid,503,None)
        assert view['observed']['runtime_id']==self.new_id and view['observed']['version']=='v2'
        assert view['health']['http_status']==503 and view['health']['consecutive_failures']==1
        assert ops[-1]['state']=='RUNNING'
        self.release_gate(self.second)
        self.wait(lambda:self.view(self.sid)['health']['consecutive_failures']>=2,'two failed probes')
        view,ops=self.point('two v2 health503 do not immediately fail UPDATE',self.sid,503,None)
        assert view['health']['state']=='UNHEALTHY' and ops[-1]['state']=='RUNNING'
        self.wait(lambda:self.check_chain_and_history()['state']=='FAILED','natural v2 startup deadline',timeout=40)
        view,ops=self.point('UPDATE failed;v2 running and capacity retained',self.sid,503,None)
        self.failed_operation=self.check_chain_and_history()
        assert self.failed_operation['reason']=='HEALTH_CHECK_FAILED'
        assert self.failed_operation['completed_at'] and view['effective_state']=='NOT_READY'
        assert view['desired']['version']==view['observed']['version']=='v2'
        assert view['last_stable_revision_id']==self.old['revision_id'] and view['previous_stable_revision_id'] is None
        obs=runtime.inspect(self.new_assignment,self.agent_config)
        assert obs['state']=='RUNNING' and obs['container_id']==self.new_cid
        assert view['reservation']['held'] and self.counts(self.sid)==(2,2,1)
        self.wait(lambda:self.direct_health(503),'same v2 still503 at failure')
        # Authoritative filtered inventories establish absence of the original identity.
        _,containers,_=self.command(DOCKER+['ps','-a','--no-trunc','--filter','id='+self.old_cid,'--format','{{.ID}}'])
        _,nets,_=self.command(DOCKER+['network','ls','--filter','name='+runtime.network(self.old),'--format','{{.Name}}'])
        assert not containers.strip() and runtime.network(self.old) not in nets.splitlines()
        self.data['failed_operation']=self.failed_operation
        self.data['failed_v2_container']=obs
        self.data['v1_absence']=dict(container_id=self.old_cid,network=runtime.network(self.old),
                                     inventory_verified=True,at=self.now())
        before=self.counts(self.sid)
        replay=self.api('POST',f'/services/{self.sid}/update',UPDATE,key='fixed-update',expected=202)
        assert replay['operation_id']==self.update and not replay['applied'] and self.counts(self.sid)==before
        self.data['failed_replay_counts']=dict(before=before,after=self.counts(self.sid));self.save()

    def late_health(self):
        self.command(DOCKER+['kill','--signal','SIGUSR2',runtime.name(self.new_assignment)])
        self.wait(lambda:self.direct_health(200),'same v2 health recovers after terminal failure')
        self.wait(lambda:self.view(self.sid)['health']['consecutive_successes']>=2,'late actual v2 reports received')
        view,_=self.point('late v2 health200 accepted;failed UPDATE not revived',self.sid,503,None)
        assert self.check_chain_and_history()==self.failed_operation
        assert view['health']['state']=='HEALTHY' and view['health']['http_status']==200
        assert view['effective_state']=='NOT_READY' and not view['serving']['enabled']
        assert view['reservation']['held'] and self.counts(self.sid)==(2,2,1)
        self.api('POST',f'/services/{self.sid}/start',{},key='no-start-after-failed-update',expected=409)

    def stop_failed(self):
        gate=self.gate(self.new_id,'before_cleanup')
        stop=self.api('POST',f'/services/{self.sid}/stop',{},key='stop-failed-v2',expected=202)
        self.wait(lambda:Path(str(gate)+'.reached').exists(),'explicit STOP dispatched before cleanup')
        view,_=self.point('owner STOP accepted;proof pending and reservation held',self.sid,503,None)
        assert view['reservation']['held'] and runtime.inspect(self.new_assignment,self.agent_config)['state']=='RUNNING'
        self.release_gate(gate)
        self.wait(lambda:self.view(self.sid)['effective_state']=='STOPPED','failed v2 confirmed cleanup and release')
        view,_=self.point('owner STOP completed;capacity released',self.sid,503,None)
        assert not view['reservation']['held'] and self.check_chain_and_history()==self.failed_operation
        with psycopg.connect(self.admin_dsn,row_factory=psycopg.rows.dict_row) as c:
            events=c.execute('SELECT id,event,at,runtime_id,operation_id,evidence FROM researchdock.service_events WHERE service_id=%s ORDER BY id',(self.sid,)).fetchall()
            op=c.execute('SELECT deadline,launch_claimed_at,completed_at FROM researchdock.service_operations WHERE id=%s',(self.update,)).fetchone()
            curve=c.execute('SELECT * FROM researchdock.service_update_curve ORDER BY seq').fetchall()
            rows=c.execute('SELECT id,revision_id,image_id,container_id,held,released_at FROM researchdock.service_runtimes WHERE service_id=%s ORDER BY generation',(self.sid,)).fetchall()
        assert op['completed_at']>=op['deadline'] and (op['deadline']-op['launch_claimed_at']).total_seconds()<=30
        failed=next(e for e in events if e['event']=='UPDATE_FAILED')
        assert str(failed['runtime_id'])==self.new_id and str(failed['operation_id'])==self.update
        probes=[e for e in events if e['event']=='OBSERVED' and str(e['runtime_id'])==self.new_id]
        pre=[e for e in probes if e['id']<failed['id']]
        assert len(pre)>=2 and all(e['evidence']['probe']['http_status']==503 for e in pre)
        triggering=next(e for e in probes if e['id']>failed['id'])
        assert triggering['evidence']['probe']['http_status']==503
        late=[e for e in probes if e['id']>failed['id'] and e['evidence']['probe'].get('http_status')==200]
        assert len(late)>=2 and late[-1]['evidence']['successes']>=2
        exit_event=next(e for e in events if e['event']=='EXIT_VERIFIED' and str(e['runtime_id'])==self.new_id)
        released=next(e for e in events if e['event']=='RELEASED' and str(e['runtime_id'])==self.new_id)
        assert failed['id']<late[0]['id']<exit_event['id']<released['id']
        assert str(released['operation_id'])==stop['operation_id']
        assert released['evidence']['exit']['container_id']==self.new_cid
        assert len([e for e in events if e['event']=='RELEASED' and str(e['runtime_id'])==self.new_id])==1
        assert all(not row['held'] for row in rows) and curve[-1]['cpu']==curve[-1]['memory_mb']==0
        assert max(row['held_services'] for row in curve)==1 and max(row['cpu'] for row in curve)<=2
        self.data.update(failure_events=events,failure_deadline=op,update_runtimes=rows,
            stop_operation_id=stop['operation_id'],stable_chain_after_stop=self.stable_chain(),
            v2_agent_probes=[dict(event_id=e['id'],received_event_at=e['at'],runtime_id=e['runtime_id'],
                probe=e['evidence']['probe'],health=e['evidence']['health'],successes=e['evidence']['successes']) for e in probes],
            capacity_curve='resource-curve.json',final_chain_unchanged=True,old_deploy_history_unchanged=True)
        self.data=json.loads(json.dumps(self.data,default=str))
        (self.folder/'resource-curve.json').write_text(json.dumps(curve,default=str,indent=2)+'\n');self.save()

    def run(self):
        return self.run_checks([self.environment,self.postgres,self.migration,self.image,self.prepare,self.accept_update,
                               self.fail_startup,self.late_health,self.stop_failed],
            ['source adapter units','isolated PostgreSQL','revision schema allocation ledger','fixed images real API',
             'healthy v1 complete stable chain','owner UPDATE authorization idempotency closed entry',
             'real v2 health503 natural deadline failure retained allocation','late real healthy reports cannot revive failed UPDATE',
             'owner STOP exact exit cleanup release and unchanged history','owned cleanup retained evidence'])


if __name__=='__main__':raise SystemExit(FailedUpdateRun().run())
