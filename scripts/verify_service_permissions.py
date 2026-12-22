"""Real API permission matrix with eligible owner controls and DB invariants."""
import hashlib
import json
from pathlib import Path
from uuid import uuid4
import psycopg
from verify_service import BODY
from verify_service_update import UPDATE
from verify_service_rollback import RollbackRun
from verify_api import ROOT

DENIED = [('B',404),('agent',401),('worker',401),('reader',401),('reconciler',401),(None,401),('invalid',401)]

class MatrixRun(RollbackRun):
    def __init__(self):
        super().__init__()
        self.data.update(kind='M3S Service permission matrix',permission_proofs=[],scope='local Service route and identity matrix')
        self.data['source_sha256']['scripts/verify_service_permissions.py']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        self.save()

    def api(self,method,path,body=None,role='A',key=None,expected=200):
        # A synthetic unconfigured credential; keep the existing recorder/redactor.
        if role=='invalid':
            original=self.passwords[2]
            self.passwords[2]='invalid-synthetic-unconfigured-credential'
            try:return super().api(method,path,body,role='A',key=key,expected=expected)
            finally:
                self.passwords[2]=original
                self.data['service_http'][-1]['role']='invalid';self.save()
        return super().api(method,path,body,role,key,expected)

    def invariant(self,sid):
        with psycopg.connect(self.admin_dsn) as c:
            s=c.execute('SELECT desired,generation,revision_id,current_operation,route_enabled,last_stable_revision,previous_stable_revision FROM researchdock.services WHERE id=%s',(sid,)).fetchone()
            r=c.execute('SELECT id,held,cpu,memory_mb FROM researchdock.service_runtimes WHERE service_id=%s ORDER BY id',(sid,)).fetchall()
        return json.loads(json.dumps(dict(state=s,runtimes=r,counts=self.counts(sid)),default=str))

    def deny_write(self,sid,action,body):
        for role,status in DENIED:
            before=self.invariant(sid)
            self.api('POST',f'/services/{sid}/{action}',body,role=role,key=str(uuid4()),expected=status)
            after=self.invariant(sid);assert before==after
            self.data['permission_proofs'].append(dict(action=action,role=role,service_id=sid,before=before,after=after))
        self.save()

    def projection(self,v):
        assert set(v)=={'id','project_id','target','desired','observed','health','effective_state','stale','last_stable_revision_id','previous_stable_revision_id','stable_revisions','current_operation_id','serving','cleanup','reservation','snapshot_at'}
        assert set(v['stable_revisions'])=={'last','previous'}
        for name,pointer in [('last','last_stable_revision_id'),('previous','previous_stable_revision_id')]:
            row=v['stable_revisions'][name]
            assert (row is None and v[pointer] is None) or (set(row)=={'revision_id','version'} and row['revision_id']==v[pointer] and row['version'] in ('v1','v2'))

    def reads(self,ids,deleted=False):
        fields={'id','project_id','target','desired','effective_state','stale','created_at'}
        for owner,foreign in [('A','B'),('B','A')]:
            listing=self.api('GET','/services',role=owner)['services']
            assert {v['id'] for v in listing}=={ids[owner]}
            assert all(set(v)==fields for v in listing)
            for suffix in ('','/logs','/operations','/http'):
                path='/services/'+ids[owner]+suffix
                ready=self.api('GET','/services/'+ids[owner],role=owner)['serving']['enabled']
                value=self.api('GET',path,role=owner,expected=503 if suffix=='/http' and not ready else 200)
                if not suffix:self.projection(value)
                elif suffix=='/logs':
                    assert value['service_id']==ids[owner] and value['runtime_id'] is not None
                    assert value['revision_id'] is not None and isinstance(value['text'],str)
                elif suffix=='/operations':
                    assert value['operations'] and all(op['type'] in ('DEPLOY','UPDATE','ROLLBACK','STOP','DELETE') for op in value['operations'])
                elif suffix=='/http' and ready:
                    assert value==dict(service='http-example',revision='v1',message='service-b' if owner=='B' else 'service-a')
                self.api('GET',path,role=foreign,expected=404)
                for role,status in DENIED[1:]:self.api('GET',path,role=role,expected=status)
        for role,status in DENIED[1:]:self.api('GET','/services',role=role,expected=status)
        self.data['permission_proofs'].append(dict(action='bidirectional retained reads' if deleted else 'bidirectional real-object reads',objects=ids));self.save()

    def prepare(self):
        # Keep B's real object stopped while A exercises the single Service slot.
        b=self.api('POST','/services',dict(BODY,configuration=dict(message='service-b')),role='B',key='matrix-b',expected=202)['service_id']
        self.api('POST',f'/services/{b}/stop',{},role='B',key='matrix-b-stop',expected=202)
        self.b=b
        super().prepare()
        self.projection(self.view(self.sid))
        for role,status in DENIED[1:]:
            before=self.invariant(self.sid)
            with psycopg.connect(self.admin_dsn) as c:count=c.execute('SELECT count(*) FROM researchdock.services').fetchone()[0]
            self.api('POST','/services',BODY,role=role,key=str(uuid4()),expected=status)
            with psycopg.connect(self.admin_dsn) as c:assert c.execute('SELECT count(*) FROM researchdock.services').fetchone()[0]==count
            assert self.invariant(self.sid)==before
        for path,body in [('/service-control/sync',dict(leases=[])),('/service-control/report',{}),('/service-control/inventory',{}),('/service-control/recover',{})]:
            for role in ('A','B','worker','reader','reconciler',None,'invalid'):
                before=self.invariant(self.sid);self.api('POST',path,body,role=role,expected=401);assert self.invariant(self.sid)==before
        self.api('POST','/service-control/inventory',{},role='agent')
        self.deny_write(self.sid,'update',UPDATE)

    def accept_rollback(self):
        self.projection(self.view(self.sid));self.deny_write(self.sid,'rollback',{})
        super().accept_rollback()

    def finish_stop(self,sid,key='owned-stop'):
        self.deny_write(sid,'stop',{})
        super().finish_stop(sid,key)

    def final_matrix(self):
        self.deny_write(self.sid,'start',{})
        self.api('POST',f'/services/{self.sid}/start',{},key='matrix-start',expected=202)
        self.boot(self.sid);self.ready(self.sid)
        self.deny_write(self.sid,'delete',{})
        self.api('POST',f'/services/{self.sid}/delete',{},key='matrix-delete',expected=202)
        self.wait(lambda:self.view(self.sid)['effective_state']=='DELETED','A tombstone');self.stop_agent()
        self.api('POST',f'/services/{self.b}/start',{},role='B',key='matrix-b-start',expected=202)
        self.boot(self.b)
        self.wait(lambda:self.api('GET',f'/services/{self.b}',role='B')['serving']['enabled'],'B ready')
        # A tombstone logs/history coexist with B's actual running content.
        ids=dict(A=self.sid,B=self.b)
        self.reads(ids,deleted=True)
        self.api('POST',f'/services/{self.b}/delete',{},role='B',key='matrix-b-delete',expected=202)
        self.wait(lambda:self.api('GET',f'/services/{self.b}',role='B')['effective_state']=='DELETED','B tombstone');self.stop_agent()
        self.reads(ids,deleted=True)
        self.stop_api();self.control['services']['members']['example']=['user-a'];self.private_json('control.json',self.control);self.start_api()
        for method,path,body in [('GET','/services',None),('POST','/services',BODY)]+[('GET',f'/services/{self.b}'+suffix,None) for suffix in ('','/logs','/operations','/http')]+[('POST',f'/services/{self.b}/'+action,UPDATE if action=='update' else {}) for action in ('start','stop','delete','update','rollback')]:
            self.api(method,path,body,role='B',key=str(uuid4()),expected=403)
        self.verify_released()

    def verify_released(self):
        with psycopg.connect(self.admin_dsn) as db:
            held = db.execute('SELECT count(*) FROM researchdock.service_runtimes WHERE held').fetchone()[0]
        self.data['permission_pre_cleanup_held'] = held
        self.save()
        if held != 0:
            raise RuntimeError('Service reservations remain after both owner deletions')

    def run(self):
        return self.run_checks([self.environment,self.postgres,self.migration,self.image,self.prepare,self.healthy_v2,self.accept_rollback,self.restore_first_probe,self.complete_and_stop,self.final_matrix],['source units','PostgreSQL','schema','images API','eligible v1 identity matrix','healthy v2','eligible rollback matrix','restore first probe','rollback and eligible stop','start delete reads tombstones nonmember','cleanup'])

if __name__=='__main__':raise SystemExit(MatrixRun().run())
