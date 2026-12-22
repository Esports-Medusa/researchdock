"""Real owner healthy v1→v2 update; stopped-first,exact cleanup and new capacity claim."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
from verify_service import ServiceRun
from local_images import build
import psycopg
from service_agent import runtime
from verify_api import ROOT, DOCKER

UPDATE=dict(version='v2',configuration=dict(message='service-b'))


class UpdateRun(ServiceRun):
    def __init__(self):
        super().__init__()
        self.data.update(kind='M3S healthy local v1 to v2 update',update_points=[],
                         scope='healthy stop-first update only; no rollback or update-failure acceptance')
        for base in ('services/http_example_v2',):
            for path in (ROOT/base).rglob('*'):
                if path.is_file() and '__pycache__' not in path.parts:
                    self.data['source_sha256'][str(path.relative_to(ROOT))]=hashlib.sha256(path.read_bytes()).hexdigest()
        ledger=ROOT/'tests/service_update_ledger.sql'
        self.data['source_sha256'][str(ledger.relative_to(ROOT))]=hashlib.sha256(ledger.read_bytes()).hexdigest()
        self.save()

    def migration(self):
        super().migration()
        with psycopg.connect(self.admin_dsn) as c:c.execute((ROOT/'tests/service_update_ledger.sql').read_text())

    def image(self):
        super().image();self.stop_api()
        self.data['service_image_v2'] = build(self, 'http-v2', 'services/http_example_v2')
        v2 = self.data['service_image_v2']['id']
        if v2 == self.control['services']['image']:
            raise RuntimeError('distinct Service images required')
        self.control['services']['images']=dict(v1=self.control['services']['image'],v2=v2)
        self.private_json('control.json',self.control);self.start_api()
        self.data['service_images']=self.control['services']['images'];self.save()

    def point(self,label,sid,status,version):
        view=self.view(sid)
        actual=self.api('GET',f'/services/{sid}/http',expected=status)
        if version:assert actual==dict(service='http-example',revision=version,message='service-a' if version=='v1' else 'service-b')
        nodes=self.api('GET','/admin/nodes',role='reader')
        ops=self.api('GET',f'/services/{sid}/operations')['operations']
        self.data['update_points'].append(dict(label=label,at=self.now(),service=view,entry_status=status,
                                               entry=actual,nodes=nodes,operations=ops));self.save()
        return view,ops

    def counts(self,sid):
        with psycopg.connect(self.admin_dsn) as c:
            return c.execute('SELECT (SELECT count(*) FROM researchdock.service_operations WHERE service_id=%s),'
                '(SELECT count(*) FROM researchdock.service_runtimes WHERE service_id=%s),'
                '(SELECT count(*) FROM researchdock.service_runtimes WHERE service_id=%s AND held)',(sid,sid,sid)).fetchone()

    def prepare(self):
        accepted,old,_=self.fresh('update-v1');sid=accepted['service_id'];self.ready(sid)
        self.old=old;self.sid=sid;self.deploy=accepted['operation_id']
        self.old_cid=runtime.inspect(old,self.agent_config)['container_id']
        self.stop_gate=self.gate(old['runtime_id'],'before_cleanup')
        self.after_gate=self.gate(old['runtime_id'],'after_cleanup')
        view,ops=self.point('before update',sid,200,'v1')
        assert view['desired']['version']=='v1' and ops[0]['state']=='SUCCEEDED'
        self.job=self.submit('job-before-v2-claim',user=1,cpu=2,memory_mb=256)
        assert self.http('POST','/control/claim',{},worker=True) is None
        self.data['update_identity']=dict(service_id=sid,deploy_operation_id=self.deploy,
            v1_runtime_id=old['runtime_id'],v1_container_id=self.old_cid,job_id=self.job);self.save()

    def accept_update(self):
        sid=self.sid
        for role,status in [('B',404),('worker',401),('reader',401),('reconciler',401),(None,401)]:
            self.api('POST',f'/services/{sid}/update',UPDATE,role=role,key='foreign-update',expected=status)
        accepted=self.api('POST',f'/services/{sid}/update',UPDATE,key='fixed-update',expected=202)
        self.update=accepted['operation_id'];assert self.update!=self.deploy
        with ThreadPoolExecutor(max_workers=2) as pool:
            replies=list(pool.map(lambda _:self.api('POST',f'/services/{sid}/update',UPDATE,key='fixed-update',expected=202),range(2)))
        assert all(x['operation_id']==self.update and not x['applied'] for x in replies)
        self.api('POST',f'/services/{sid}/update',UPDATE,key='another-update',expected=409)
        self.api('POST',f'/services/{sid}/update',dict(version='v2',configuration=dict(message='hello-service')),key='fixed-update',expected=409)
        self.wait(lambda:Path(str(self.stop_gate)+'.reached').exists(),'update old cleanup dispatched')
        view,ops=self.point('request accepted',sid,503,None)
        assert view['desired']['version']=='v2' and view['observed']['version']=='v1'
        assert ops[-1]['type']=='UPDATE' and ops[-1]['state'] in ('PENDING','RUNNING')
        assert self.counts(sid)==(2,1,1)
        stale=dict(runtime_id=self.old['runtime_id'],lease_token=self.old['lease_token'],operation_id=self.deploy,
                   generation=self.old['generation'],sequence=10000,kind='observation',payload={})
        self.api('POST','/service-control/report',stale,role='agent',expected=409)
        self.data['update_identity']['update_operation_id']=self.update;self.save()

    def verify_old_absent(self):
        """Require successful, scoped inventories before admitting the replacement."""
        name, network = runtime.name(self.old), runtime.network(self.old)
        for selector in ('id=' + self.old_cid, 'name=^/' + name + '$'):
            _, rows, _ = self.command(DOCKER + ['ps', '-a', '--no-trunc', '--filter', selector,
                                                 '--format', '{{.ID}}'])
            if rows.strip():
                raise RuntimeError('old Service container still present')
        _, networks, _ = self.command(DOCKER + ['network', 'ls', '--filter', 'name=' + network,
                                               '--format', '{{.Name}}'])
        if network in networks.splitlines():
            raise RuntimeError('old Service network still present')
        self.data['update_old_absence'] = dict(container_id=self.old_cid, name=name, network=network,
                                               inventory_verified=True, at=self.now())
        self.save()

    def prepare_v2(self):
        """Finish old cleanup/FIFO and hold the new runtime before any probe."""
        self.release_gate(self.stop_gate)
        self.wait(lambda:Path(str(self.after_gate)+'.reached').exists(),'verified old cleanup before replacement')
        assert not self.db_runtime(self.sid)['held']
        assert not self.api('POST','/service-control/sync',dict(leases=[]),role='agent')['assignments']
        view,ops=self.point('old cleaned; new execution waits behind Job',self.sid,503,None)
        assert ops[-1]['phase']=='WAITING_CAPACITY' and ops[-1]['reason']=='WAITING_JOB_QUEUE'
        assert not view['reservation']['held'] and self.counts(self.sid)==(2,1,0)
        self.verify_old_absent()
        result=self.finish(self.launch());assert result['job_id']==self.job and result['status']=='SUCCEEDED'
        self.wait(lambda:self.db_runtime(self.sid)['id']!=__import__('uuid').UUID(self.old['runtime_id']),'new runtime acquired via normal admission')
        new=self.db_runtime(self.sid);self.new_id=str(new['id'])
        self.first=self.gate(self.new_id,'before_probe_1');self.second=self.gate(self.new_id,'before_probe_2')
        self.release_gate(self.after_gate)
        self.wait(lambda:Path(str(self.first)+'.reached').exists(),'v2 real container before probe')
        # Readiness precondition keeps a real startup connection race out of the probe assertion.
        a=dict(self.old,runtime_id=self.new_id,revision_id=str(new['revision_id']),version='v2',
               image=new['image_id'],runtime_generation=new['generation'],container_id=None)
        url=runtime.proxy_url(a,self.agent_config)
        from urllib.request import urlopen
        def actual_v2():
            try:
                with urlopen(url,timeout=1) as r:return json.load(r)['revision']=='v2'
            except OSError:return False
        self.wait(actual_v2,'fixed v2 root ready')
        self.new_cid=runtime.inspect(a,self.agent_config)['container_id']
        assert self.new_cid!=self.old_cid
        self.new_assignment=a;self.new_url=url
        self.data['update_identity'].update(v2_runtime_id=self.new_id,v2_container_id=self.new_cid);self.save()

    def clean_old(self):
        self.prepare_v2()
        self.release_gate(self.first)
        self.wait(lambda:Path(str(self.second)+'.reached').exists(),'one v2 success only')
        view,ops=self.point('v2 first valid probe; readiness not met',self.sid,503,None)
        assert view['desired']['version']==view['observed']['version']=='v2'
        assert view['observed']['runtime_id']==self.new_id and view['health']['consecutive_successes']==1
        assert ops[-1]['state']=='RUNNING' and ops[-1]['phase']=='STARTING_NEW'
        assert self.counts(self.sid)==(2,2,1)

    def promote(self):
        self.release_gate(self.second);self.ready(self.sid)
        view,ops=self.point('update complete',self.sid,200,'v2')
        assert ops[-1]['id']==self.update and ops[-1]['state']=='SUCCEEDED' and ops[-1]['phase']=='COMPLETE'
        assert ops[0]['id']==self.deploy and ops[0]['state']=='SUCCEEDED'
        assert view['last_stable_revision_id']==view['desired']['revision_id']
        assert view['previous_stable_revision_id']==self.old['revision_id']
        replay=self.api('POST',f'/services/{self.sid}/update',UPDATE,key='fixed-update',expected=202)
        assert replay['operation_id']==self.update and not replay['applied'] and self.counts(self.sid)==(2,2,1)
        old=dict(runtime_id=self.old['runtime_id'],lease_token=self.old['lease_token'],operation_id=self.deploy,
                 generation=self.old['generation'],sequence=10001,kind='observation',payload={})
        self.api('POST','/service-control/report',old,role='agent',expected=409)
        self.finish_stop(self.sid,'stop-updated-v2')
        view,_=self.point('normal STOP after update',self.sid,503,None)
        assert view['effective_state']=='STOPPED' and not view['reservation']['held']
        with psycopg.connect(self.admin_dsn,row_factory=psycopg.rows.dict_row) as c:
            events=c.execute('SELECT id,event,at,runtime_id,operation_id,evidence FROM researchdock.service_events WHERE service_id=%s ORDER BY id',(self.sid,)).fetchall()
            curve=c.execute('SELECT * FROM researchdock.service_update_curve ORDER BY seq').fetchall()
            rows=c.execute('SELECT id,revision_id,image_id,container_id,held,released_at FROM researchdock.service_runtimes WHERE service_id=%s ORDER BY generation',(self.sid,)).fetchall()
            releases=c.execute("SELECT count(*) FROM researchdock.service_events WHERE service_id=%s AND event='RELEASED'",(self.sid,)).fetchone()['count']
        assert releases==2 and all(not r['held'] for r in rows)
        old_release=next(e['id'] for e in events if str(e['runtime_id'])==self.old['runtime_id'] and e['event']=='RELEASED')
        new_reserve=next(e['id'] for e in events if str(e['runtime_id'])==self.new_id and e['event']=='RESERVED')
        assert old_release<new_reserve
        assert max(row['held_services'] for row in curve)==1
        assert max(row['cpu'] for row in curve)<=2 and max(row['memory_mb'] for row in curve)<=1024
        self.data.update(update_events=events,update_runtimes=rows,capacity_peak=dict(
            held_services=max(row['held_services'] for row in curve),cpu=max(row['cpu'] for row in curve),
            memory_mb=max(row['memory_mb'] for row in curve)),capacity_curve='resource-curve.json',
            old_release_before_new_reservation=True)
        # Timestamp/UUID normalization only;never include runtime ownership rows/tokens.
        self.data=json.loads(json.dumps(self.data,default=str))
        (self.folder/'resource-curve.json').write_text(json.dumps(curve,default=str,indent=2)+'\n');self.save()

    def run(self):
        return self.run_checks([self.environment,self.postgres,self.migration,self.image,self.prepare,self.accept_update,self.clean_old,self.promote],
            ['source and adapter units','isolated PostgreSQL','revision schema and allocation ledger','fixed v1 v2 images and API',
             'healthy owner v1 and queued Job','owner update idempotency authorization and closed entry',
             'old cleanup FIFO new runtime and first v2 probe','second v2 probe promotion history stop and capacity curve',
             'owned cleanup and retained evidence'])


if __name__=='__main__':raise SystemExit(UpdateRun().run())
