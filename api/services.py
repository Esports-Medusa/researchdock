"""Bounded local Service intent, fenced observation, operations and exact reservations."""
import hmac
import json
import os
from pathlib import Path
import re
from uuid import UUID, uuid4
from datetime import timedelta
from urllib.request import Request as HTTPRequest, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError

from fastapi import Depends, Header, HTTPException, Request, Response
from fastapi.responses import JSONResponse
import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from api.scheduling import reservations
from api.service_state import representation, operation_view, stamp, stable_chain, next_health


TABLES = ('services','service_operations','service_runtimes','service_requests','service_events')


def error(code, name):
    raise HTTPException(code, dict(code=name,message=name.replace('_',' ').lower()))


def key_check(key):
    if not isinstance(key,str) or not 1 <= len(key) <= 128 or not key.strip() or any(not 32 <= ord(c) <= 126 for c in key):
        error(422,'INVALID_IDEMPOTENCY_KEY')


def install(app, user_principal):
    location = os.environ.get('RESEARCHDOCK_CONTROL_CONFIG')
    config = json.loads(Path(location).read_text()) if location else {}
    cfg = config.get('services')
    if not cfg:
        return
    if not re.fullmatch(r'sha256:[0-9a-f]{64}',cfg['image']):
        raise ValueError('immutable Service image required')
    images=cfg.get('images',{'v1':cfg['image']})
    if (not isinstance(images,dict) or set(images)-{'v1','v2'} or images.get('v1')!=cfg['image']
            or any(not isinstance(v,str) or not re.fullmatch(r'sha256:[0-9a-f]{64}',v) for v in images.values())
            or ('v2' in images and images['v2']==images['v1'])):
        raise ValueError('fixed distinct immutable Service version images required')
    credentials = cfg['agent_tokens']
    other = set(json.loads(os.environ['RESEARCHDOCK_DEV_TOKENS']))
    for scope in ('worker_tokens','reconciliation_admin_tokens','scheduling_read_tokens'):
        other.update(config.get(scope,{}))
    if (not isinstance(credentials,dict) or not credentials or other.intersection(credentials)
            or any(not isinstance(k,str) or not k.isascii() or len(k)<32 or not isinstance(v,str) or not v for k,v in credentials.items())):
        raise ValueError('independent Service agent credentials required')
    if not isinstance(cfg.get('members',{}).get('example'),list):
        raise ValueError('explicit example project membership required')

    def database():
        return psycopg.connect(config['database_url'],autocommit=True,row_factory=dict_row,connect_timeout=5,
                               options='-c statement_timeout=10000 -c lock_timeout=5000')

    def agent_principal(authorization: str | None = Header(default=None)):
        scheme,_,token = (authorization or '').partition(' ')
        if scheme.lower() == 'bearer' and token.isascii():
            for key,actor in credentials.items():
                if hmac.compare_digest(key,token):
                    return actor
        error(401,'SERVICE_AGENT_AUTHENTICATION_REQUIRED')

    def member(owner):
        if owner not in cfg['members']['example']:
            error(403,'PROJECT_MEMBERSHIP_REQUIRED')

    def node_lock(conn):
        row=conn.execute('SELECT cpu,memory_mb,user_limit FROM researchdock.nodes WHERE id=%s FOR UPDATE',(config['node'],)).fetchone()
        if not row:
            error(503,'NODE_NOT_REGISTERED')
        return row

    def owned(conn, service_id, owner, locking=False):
        member(owner)
        row=conn.execute('SELECT * FROM researchdock.services WHERE id=%s AND user_id=%s'+(' FOR UPDATE' if locking else ''),(service_id,owner)).fetchone()
        if not row:
            error(404,'SERVICE_NOT_FOUND')
        return row

    def runtime_for(conn, service_id):
        return conn.execute('SELECT r.*,v.version AS revision_version,v.configuration AS revision_configuration '
            'FROM researchdock.service_runtimes r JOIN researchdock.service_revisions v ON v.id=r.revision_id '
            'WHERE r.service_id=%s ORDER BY r.held DESC,r.released_at DESC NULLS FIRST LIMIT 1',(service_id,)).fetchone()

    def operation_for(conn,service):
        return conn.execute('SELECT * FROM researchdock.service_operations WHERE id=%s',(service['current_operation'],)).fetchone()

    def clock(conn):
        return conn.execute('SELECT clock_timestamp() AS now').fetchone()['now']

    def event(conn,s,actor,name,evidence=None,runtime=None,operation=None):
        conn.execute('INSERT INTO researchdock.service_events(service_id,runtime_id,operation_id,generation,actor,event,evidence) VALUES (%s,%s,%s,%s,%s,%s,%s)',
            (s['id'],runtime['id'] if runtime else None,operation or s['current_operation'],s['generation'],actor,name,Jsonb(evidence or {})))

    def assignment(s,r,op):
        return dict(service_id=str(s['id']),runtime_id=str(r['id']),revision_id=str(r['revision_id']),version=r.get('revision_version','v1'),
            configuration=r.get('revision_configuration',s['request']['configuration']),image=r['image_id'] or cfg['image'],deployment=r['deployment_id'] or config['deployment'],node=config['node'],
            container_id=r['container_id'],lease_epoch=r['lease_epoch'],
            cpu=r['cpu'],memory_mb=r['memory_mb'],generation=s['generation'],runtime_generation=r['generation'],
            operation_id=str(op['id']),operation_type=op['kind'],operation_state=op['state'],operation_phase=op.get('phase'),lease_token=str(r['lease_token']),lease_until=stamp(r['lease_until']))

    def snapshot(conn,s):
        r=runtime_for(conn,s['id']);view=representation(s,r,operation_for(conn,s),clock(conn))
        v=conn.execute('SELECT version FROM researchdock.service_revisions WHERE id=%s',(s['revision_id'],)).fetchone()
        view['desired']['version']=v['version']
        view['observed'].update(version=r['revision_version'] if r else None,runtime_id=str(r['id']) if r else None)
        def stable(identifier):
            row=conn.execute('SELECT id,version FROM researchdock.service_revisions WHERE id=%s AND service_id=%s',
                             (identifier,s['id'])).fetchone() if identifier else None
            return dict(revision_id=str(row['id']),version=row['version']) if row else None
        view['stable_revisions']=dict(last=stable(s['last_stable_revision']),previous=stable(s['previous_stable_revision']))
        return view

    def no_query(request):
        if request.query_params:
            error(422,'QUERY_PARAMETERS_NOT_SUPPORTED')

    def replay(conn,owner,route,key,body):
        row=conn.execute('SELECT * FROM researchdock.service_requests WHERE owner_id=%s AND route=%s AND key=%s',(owner,route,key)).fetchone()
        if row:
            if row['body'] != body:
                error(409,'IDEMPOTENCY_KEY_CONFLICT')
            s=conn.execute('SELECT * FROM researchdock.services WHERE id=%s',(row['service_id'],)).fetchone()
            op=conn.execute('SELECT * FROM researchdock.service_operations WHERE id=%s',(row['operation_id'],)).fetchone()
            return accepted(s,op,False)

    def accepted(s,op,applied=True):
        return dict(service_id=str(s['id']),operation_id=str(op['id']),desired=dict(state=s['desired'],revision_id=str(s['revision_id']),generation=s['generation']),accepted_at=stamp(op['accepted_at']),applied=applied)

    @app.post('/services')
    def create(body:dict,response:Response,owner=Depends(user_principal),idempotency_key:str|None=Header(default=None)):
        member(owner);key_check(idempotency_key)
        fields={'template','version','project_id','environment','target','cpu','memory_mb','configuration'}
        if (set(body)!=fields or any(body.get(k)!=v for k,v in dict(template='http-example',version='v1',project_id='example',environment='test',target='local',cpu=1,memory_mb=256).items())
                or type(body['cpu']) is not int or type(body['memory_mb']) is not int
                or body['configuration'] not in [dict(message=m) for m in ('hello-service','service-a','service-b')]):
            error(422,'INVALID_SERVICE_REQUEST')
        with database() as conn,conn.transaction():
            node_lock(conn)
            previous=replay(conn,owner,'/services',idempotency_key,body)
            response.status_code=202
            if previous:return previous
            sid,rid,opid=uuid4(),uuid4(),uuid4()
            conn.execute("INSERT INTO researchdock.services(id,user_id,project_id,target,request,revision_id,desired,generation) VALUES (%s,%s,'example','local',%s,%s,'RUNNING',1)",(sid,owner,Jsonb(body),rid))
            conn.execute('INSERT INTO researchdock.service_revisions(id,service_id,version,image_id,configuration) VALUES (%s,%s,%s,%s,%s)',(rid,sid,'v1',images['v1'],Jsonb(body['configuration'])))
            conn.execute("INSERT INTO researchdock.service_operations(id,service_id,kind,generation,revision_id,state,actor) VALUES (%s,%s,'DEPLOY',1,%s,'PENDING',%s)",(opid,sid,rid,owner))
            conn.execute('UPDATE researchdock.services SET current_operation=%s WHERE id=%s',(opid,sid))
            conn.execute('INSERT INTO researchdock.service_requests VALUES (%s,%s,%s,%s,%s,%s)',(owner,'/services',idempotency_key,Jsonb(body),sid,opid))
            s=owned(conn,sid,owner);event(conn,s,owner,'ACCEPTED',dict(action='DEPLOY'))
            return accepted(s,operation_for(conn,s))

    @app.post('/services/{service_id}/{action}')
    def mutate(service_id:UUID,action:str,body:dict,response:Response,owner=Depends(user_principal),idempotency_key:str|None=Header(default=None)):
        if action not in ('start','stop','delete','update','rollback'):error(404,'SERVICE_ACTION_NOT_IMPLEMENTED')
        key_check(idempotency_key)
        if action=='update':
            if (set(body)!={'version','configuration'} or body['version']!='v2' or 'v2' not in images
                    or body['configuration'] not in [dict(message=m) for m in ('hello-service','service-a','service-b')]):
                error(422,'INVALID_SERVICE_REQUEST')
        elif body:error(422,'INVALID_SERVICE_REQUEST')
        route=f'/services/{service_id}/{action}'
        with database() as conn,conn.transaction():
            node_lock(conn);s=owned(conn,service_id,owner,True)
            previous=replay(conn,owner,route,idempotency_key,body)
            response.status_code=202
            if previous:return previous
            op=operation_for(conn,s);r=runtime_for(conn,service_id);view=snapshot(conn,s)
            if s['desired']=='DELETED' and action!='delete':error(409,'SERVICE_DELETED')
            if action=='rollback':
                if op['state'] in ('PENDING','RUNNING','UNKNOWN'):error(409,'OPERATION_IN_PROGRESS')
                if s['previous_stable_revision'] is None:error(409,'NO_PREVIOUS_STABLE')
                if (s['desired']!='RUNNING' or view['effective_state']=='UNKNOWN' or not r or not r['held'] or r['command_unknown']
                        or s['revision_id']!=s['last_stable_revision'] or r['revision_id']!=s['revision_id']):
                    error(409,'ROLLBACK_REQUIRES_INSPECTION')
                target=conn.execute('SELECT * FROM researchdock.service_revisions WHERE id=%s AND service_id=%s',
                                    (s['previous_stable_revision'],service_id)).fetchone()
                if not target or not target['image_id'] or target['id']==s['revision_id']:
                    error(409,'ROLLBACK_TARGET_UNAVAILABLE')
                revision=target['id'];opid=uuid4();generation=s['generation']+1
                conn.execute("INSERT INTO researchdock.service_operations(id,service_id,kind,generation,revision_id,state,actor,phase,source_revision) VALUES (%s,%s,'ROLLBACK',%s,%s,'PENDING',%s,'CLEANING_OLD',%s)",(opid,service_id,generation,revision,owner,s['revision_id']))
                conn.execute('UPDATE researchdock.services SET revision_id=%s,generation=%s,current_operation=%s,route_enabled=false,cleanup=NULL,updated_at=clock_timestamp() WHERE id=%s',(revision,generation,opid,service_id))
                s=owned(conn,service_id,owner)
                conn.execute('INSERT INTO researchdock.service_requests VALUES (%s,%s,%s,%s,%s,%s)',(owner,route,idempotency_key,Jsonb(body),service_id,opid))
                event(conn,s,owner,'ACCEPTED',dict(action='ROLLBACK',selected_revision=str(revision),
                    source_revision=str(op['revision_id']),image_id=target['image_id'],configuration=target['configuration']),r)
                return accepted(s,operation_for(conn,s))
            if action=='update':
                if op['state'] in ('PENDING','RUNNING','UNKNOWN'):error(409,'OPERATION_IN_PROGRESS')
                if (not view['serving']['enabled'] or view['desired']['version']!='v1'
                        or not r or not r['held'] or r['command_unknown']):error(409,'UPDATE_REQUIRES_HEALTHY_V1')
                revision,opid=uuid4(),uuid4();generation=s['generation']+1
                conn.execute('INSERT INTO researchdock.service_revisions(id,service_id,version,image_id,configuration) VALUES (%s,%s,%s,%s,%s)',(revision,service_id,'v2',images['v2'],Jsonb(body['configuration'])))
                conn.execute("INSERT INTO researchdock.service_operations(id,service_id,kind,generation,revision_id,state,actor,phase,source_revision) VALUES (%s,%s,'UPDATE',%s,%s,'PENDING',%s,'CLEANING_OLD',%s)",(opid,service_id,generation,revision,owner,s['revision_id']))
                conn.execute('UPDATE researchdock.services SET revision_id=%s,generation=%s,current_operation=%s,route_enabled=false,cleanup=NULL,updated_at=clock_timestamp() WHERE id=%s',(revision,generation,opid,service_id))
                s=owned(conn,service_id,owner)
                conn.execute('INSERT INTO researchdock.service_requests VALUES (%s,%s,%s,%s,%s,%s)',(owner,route,idempotency_key,Jsonb(body),service_id,opid))
                event(conn,s,owner,'ACCEPTED',dict(action='UPDATE',version='v2',source_revision=str(op['revision_id'])),r)
                return accepted(s,operation_for(conn,s))
            noop = ((action=='stop' and view['effective_state']=='STOPPED') or
                    (action=='delete' and view['effective_state']=='DELETED') or
                    (action=='start' and view['serving']['enabled']))
            if noop:
                conn.execute('INSERT INTO researchdock.service_requests VALUES (%s,%s,%s,%s,%s,%s)',(owner,route,idempotency_key,Jsonb(body),service_id,op['id']))
                event(conn,s,owner,'NOOP',dict(action=action))
                response.status_code=200;return accepted(s,op,False)
            if action=='start' and view['effective_state']!='STOPPED':error(409,'NEEDS_INSPECTION')
            active=op['state'] in ('PENDING','RUNNING','UNKNOWN')
            if active and (op['kind']==action.upper() or (op['kind']=='DELETE')):error(409,'OPERATION_IN_PROGRESS')
            opid=uuid4();generation=s['generation']+1
            if active:
                if op['state'] in ('PENDING','RUNNING'):
                    conn.execute("UPDATE researchdock.service_operations SET state='FAILED',reason='SUPERSEDED',completed_at=clock_timestamp(),superseded_by=%s WHERE id=%s",(opid,op['id']))
                else:conn.execute('UPDATE researchdock.service_operations SET superseded_by=%s WHERE id=%s',(opid,op['id']))
            kind='DEPLOY' if action=='start' else action.upper();desired='RUNNING' if action=='start' else ('STOPPED' if action=='stop' else 'DELETED')
            conn.execute("INSERT INTO researchdock.service_operations(id,service_id,kind,generation,revision_id,state,actor) VALUES (%s,%s,%s,%s,%s,'PENDING',%s)",(opid,service_id,kind,generation,s['revision_id'],owner))
            conn.execute('UPDATE researchdock.services SET desired=%s,generation=%s,current_operation=%s,route_enabled=false,cleanup=NULL,updated_at=clock_timestamp() WHERE id=%s',(desired,generation,opid,service_id))
            s=owned(conn,service_id,owner)
            conn.execute('INSERT INTO researchdock.service_requests VALUES (%s,%s,%s,%s,%s,%s)',(owner,route,idempotency_key,Jsonb(body),service_id,opid))
            event(conn,s,owner,'ACCEPTED',dict(action=kind,supersedes=str(op['id']) if active else None),r)
            if kind!='DEPLOY' and (not r or not r['held']):
                # Node lock proves no claim or in-flight launch can exist here.
                proof=dict(generation=generation,operation_id=str(opid),confirmed_at=stamp(clock(conn)),evidence_id=str(opid),never_claimed=not r)
                conn.execute("UPDATE researchdock.service_operations SET state='SUCCEEDED',completed_at=clock_timestamp(),reason='NO_EXECUTION_RESOURCES' WHERE id=%s",(opid,))
                conn.execute('UPDATE researchdock.services SET cleanup=%s WHERE id=%s',(Jsonb(proof),service_id));event(conn,s,owner,'CLEANUP_CONFIRMED',proof)
            return accepted(s,operation_for(conn,s))

    @app.get('/services')
    def list_services(request:Request,owner=Depends(user_principal)):
        member(owner);no_query(request)
        with database() as conn,conn.transaction():
            conn.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
            rows=conn.execute('SELECT * FROM researchdock.services WHERE user_id=%s ORDER BY created_at,id',(owner,)).fetchall()
            return dict(services=[dict(id=str(s['id']),project_id=s['project_id'],target=s['target'],desired=s['desired'],effective_state=snapshot(conn,s)['effective_state'],stale=snapshot(conn,s)['stale'],created_at=stamp(s['created_at'])) for s in rows],snapshot_at=stamp(clock(conn)))

    @app.get('/services/{service_id}')
    def detail(service_id:UUID,request:Request,owner=Depends(user_principal)):
        no_query(request)
        with database() as conn,conn.transaction():
            conn.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
            return snapshot(conn,owned(conn,service_id,owner))

    @app.get('/services/{service_id}/operations')
    def operations(service_id:UUID,request:Request,owner=Depends(user_principal)):
        no_query(request)
        with database() as conn,conn.transaction():
            conn.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
            owned(conn,service_id,owner);r=runtime_for(conn,service_id);now=clock(conn)
            ops=conn.execute('SELECT * FROM researchdock.service_operations WHERE service_id=%s ORDER BY accepted_at,id',(service_id,)).fetchall()
            return dict(operations=[operation_view(op,r,now) for op in ops],snapshot_at=stamp(now))

    @app.get('/services/{service_id}/logs')
    def logs(service_id:UUID,request:Request,owner=Depends(user_principal)):
        no_query(request)
        with database() as conn,conn.transaction():
            conn.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
            s=owned(conn,service_id,owner);r=runtime_for(conn,service_id)
            if not r or not r['logs']:error(409,'LOG_NOT_AVAILABLE')
            now=clock(conn);log=r['logs'];stale=bool(r['log_error'] or (r['held'] and (now-r['logs_at']).total_seconds()>15))
            return dict(service_id=str(service_id),runtime_id=str(r['id']),revision_id=str(r['revision_id']),generation=r['generation'],
                text=log['text'][-8192:],truncated=bool(log.get('truncated') or len(log['text'])>8192),complete=log.get('complete',False),
                captured_at=log['captured_at'],received_at=stamp(r['logs_at']),stale=stale,error=r['log_error'])

    class NoRedirect(HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):return None

    @app.get('/services/{service_id}/http')
    def http_proxy(service_id:UUID,request:Request,owner=Depends(user_principal)):
        no_query(request)
        with database() as conn,conn.transaction():
            s=owned(conn,service_id,owner);r=runtime_for(conn,service_id);op=operation_for(conn,s)
            view=representation(s,r,op,clock(conn))
            if not view['serving']['enabled']:error(503,'SERVICE_NOT_READY')
            a=assignment(s,r,op)
        from service_agent import runtime
        try:
            url=runtime.proxy_url(a,dict(deployment=config['deployment'],image=cfg['image']))
            with build_opener(NoRedirect).open(HTTPRequest(url,method='GET'),timeout=2) as upstream:
                value=upstream.read(65537)
                if upstream.status!=200 or len(value)>65536:raise ValueError('bounded upstream response unavailable')
            payload=json.loads(value)
        except (OSError,ValueError,RuntimeError,URLError):error(503,'SERVICE_NOT_READY')
        # Recheck intent after external IO; an in-flight stop may have disabled access.
        with database() as conn,conn.transaction():
            s=owned(conn,service_id,owner)
            if not snapshot(conn,s)['serving']['enabled'] or s['generation']!=a['generation']:error(503,'SERVICE_NOT_READY')
        return payload

    def quarantine_cleanup(conn, s, actor, r, op):
        # Both callers hold the node and Service locks and require a RUNNING operation.
        conn.execute("UPDATE researchdock.service_operations SET state='UNKNOWN', "
                     "reason='OBSERVATION_UNAVAILABLE' WHERE id=%s", (op['id'],))
        event(conn, s, actor, 'CLEANUP_DEADLINE_EXPIRED', dict(state='UNKNOWN'), r)

    @app.post('/service-control/sync')
    def sync(body:dict,actor=Depends(agent_principal)):
        if set(body)!={'leases'} or not isinstance(body['leases'],list) or len(body['leases'])>8:error(422,'INVALID_AGENT_REQUEST')
        leases={str(v.get('runtime_id')):(str(v.get('lease_token')),v.get('lease_epoch',0)) for v in body['leases'] if isinstance(v,dict)}
        assignments=[]
        with database() as conn,conn.transaction():
            budget=node_lock(conn);now=clock(conn)
            services=conn.execute('SELECT * FROM researchdock.services ORDER BY created_at,id FOR UPDATE').fetchall()
            for s in services:
                op=operation_for(conn,s);r=runtime_for(conn,s['id'])
                if r and r['held']:
                    if r['agent_id']!=actor or leases.get(str(r['id']))!=(str(r['lease_token']),r['lease_epoch']) or r['lease_until']<=now:
                        if op['state']=='RUNNING' and r['lease_until']<=now:
                            conn.execute("UPDATE researchdock.service_operations SET state='UNKNOWN',reason='AGENT_LEASE_EXPIRED' WHERE id=%s",(op['id'],));event(conn,s,actor,'OPERATION_UNKNOWN',runtime=r)
                        continue
                    conn.execute("UPDATE researchdock.service_runtimes SET lease_until=clock_timestamp()+interval '30 seconds' WHERE id=%s RETURNING lease_until",(r['id'],))
                    r['lease_until']=clock(conn)+timedelta(seconds=30)
                    # A live agent can renew while the API cannot verify post-exit absence.
                    # Expire that proof window even if every report fails before the write fence.
                    if (op['state'] == 'RUNNING' and now >= op['deadline']
                            and (op['kind'] in ('STOP', 'DELETE') or op['phase'] == 'CLEANING_OLD')
                            and conn.execute(
                                "SELECT 1 FROM researchdock.service_events WHERE runtime_id=%s "
                                "AND operation_id=%s AND generation=%s AND event='EXIT_VERIFIED' LIMIT 1",
                                (r['id'], op['id'], s['generation'])).fetchone()):
                        quarantine_cleanup(conn, s, actor, r, op)
                        op = operation_for(conn, s)
                    if op['state']=='PENDING':
                        conn.execute("UPDATE researchdock.service_operations SET state='RUNNING',claimed_at=clock_timestamp(),deadline=clock_timestamp()+interval '15 seconds' WHERE id=%s",(op['id'],));op=operation_for(conn,s);event(conn,s,actor,'CLAIMED',dict(action=op['kind']),r)
                    assignments.append(assignment(s,r,op));continue
                launching_update=op['kind'] in ('UPDATE','ROLLBACK') and op['phase']=='WAITING_CAPACITY'
                if (op['kind']!='DEPLOY' and not launching_update) or op['state']!='PENDING' or s['desired']!='RUNNING':continue
                queued=conn.execute("SELECT id FROM researchdock.jobs WHERE status='QUEUED' AND request->>'environment'='local' LIMIT 1").fetchone()
                # reservations uses tuple rows, so keep the original helper's row factory.
                with conn.cursor(row_factory=psycopg.rows.tuple_row) as cur:
                    used=reservations(cur,config['node'])
                held=conn.execute('SELECT id FROM researchdock.service_runtimes WHERE held AND project_id=%s',(s['project_id'],)).fetchone()
                reason='WAITING_JOB_QUEUE' if queued else ('NODE_CAPACITY' if used[0]+1>budget['cpu'] or used[1]+256>budget['memory_mb'] else ('SERVICE_LIMIT' if held else None))
                if reason:
                    conn.execute('UPDATE researchdock.service_operations SET reason=%s WHERE id=%s',(reason,op['id']));continue
                rid,token=uuid4(),uuid4()
                revision=conn.execute('SELECT * FROM researchdock.service_revisions WHERE id=%s',(s['revision_id'],)).fetchone()
                conn.execute("INSERT INTO researchdock.service_runtimes(id,service_id,project_id,node_id,revision_id,generation,cpu,memory_mb,agent_id,lease_token,image_id,deployment_id,lease_until) VALUES (%s,%s,%s,%s,%s,%s,1,256,%s,%s,%s,%s,clock_timestamp()+interval '30 seconds')",(rid,s['id'],s['project_id'],config['node'],s['revision_id'],s['generation'],actor,token,revision['image_id'] or images['v1'],config['deployment']))
                conn.execute("UPDATE researchdock.service_operations SET state='RUNNING',reason=NULL,claimed_at=clock_timestamp(),deadline=clock_timestamp()+interval '30 seconds' WHERE id=%s",(op['id'],))
                if launching_update:
                    conn.execute("UPDATE researchdock.service_operations SET phase='STARTING_NEW',launch_claimed_at=clock_timestamp() WHERE id=%s",(op['id'],))
                r=runtime_for(conn,s['id']);op=operation_for(conn,s);event(conn,s,actor,'RESERVED',dict(cpu=1,memory_mb=256),r)
                assignments.append(assignment(s,r,op))
            if assignments:conn.execute('UPDATE researchdock.nodes SET heartbeat_at=clock_timestamp() WHERE id=%s',(config['node'],))
            return dict(assignments=assignments,snapshot_at=stamp(clock(conn)))

    def fenced(conn,body,actor):
        r=conn.execute('SELECT r.*,v.version AS revision_version,v.configuration AS revision_configuration '
            'FROM researchdock.service_runtimes r JOIN researchdock.service_revisions v ON v.id=r.revision_id '
            'WHERE r.id=%s',(body['runtime_id'],)).fetchone()
        if not r:return None
        s=conn.execute('SELECT * FROM researchdock.services WHERE id=%s FOR UPDATE',(r['service_id'],)).fetchone();op=operation_for(conn,s)
        if (not r['held'] or r['agent_id']!=actor or str(r['lease_token'])!=body['lease_token'] or r['lease_until']<=clock(conn)
                or body.get('lease_epoch',0)!=r['lease_epoch'] or str(op['id'])!=body['operation_id'] or s['generation']!=body['generation'] or body['sequence']<=r['sequence']):
            event(conn,s,actor,'STALE_REPORT_REJECTED',dict(kind=body['kind'],reported_generation=body['generation']),r)
            return None
        return s,r,op

    @app.post('/service-control/report')
    def report(body:dict,actor=Depends(agent_principal)):
        required={'runtime_id','lease_token','operation_id','generation','sequence','kind','payload'}
        if (set(body) not in (required,required|{'lease_epoch'}) or body['kind'] not in ('command','observation','exit','cleanup') or type(body['sequence']) is not int
                or type(body['generation']) is not int or not isinstance(body['payload'],dict)):
            error(422,'INVALID_AGENT_REQUEST')
        try:UUID(body['runtime_id']);UUID(body['operation_id']);UUID(body['lease_token'])
        except (ValueError,TypeError,AttributeError):error(422,'INVALID_AGENT_REQUEST')
        with database() as conn,conn.transaction():
            node_lock(conn);before=fenced(conn,body,actor)
        if not before:error(409,'STALE_SERVICE_REPORT')
        s,r,op=before;a=assignment(s,r,op);payload=body['payload'];kind=body['kind'];proof=None
        from service_agent import runtime
        rcfg=dict(deployment=config['deployment'],image=cfg['image'])
        try:
            if kind=='exit':
                proof=runtime.inspect(a,rcfg)
                if proof['state'] not in ('EXITED','CREATED') or proof['container_id']!=payload['container_id']:raise ValueError('exit not confirmed')
            elif kind=='cleanup':
                proof=runtime.verify_cleanup(a,payload,rcfg)
            elif kind=='command' and payload.get('phase')=='COMPLETED' and payload.get('action')=='CREATE' and payload.get('outcome')=='OK':
                proof = runtime.verify_creation(a, rcfg, payload.get('container_id'))
            elif kind=='observation' and payload.get('container',{}).get('state') not in ('UNKNOWN',None):
                proof=runtime.inspect(a,rcfg)
                if proof['container_id']!=payload['container']['container_id'] or proof['state']!=payload['container']['state']:raise ValueError('observation identity mismatch')
        except (OSError,ValueError,RuntimeError,KeyError):error(409,'SERVICE_EVIDENCE_UNAVAILABLE')
        rejected=False
        with database() as conn,conn.transaction():
            node_lock(conn);current=fenced(conn,body,actor)
            if not current:rejected=True
            else:
                s,r,op=current;now=clock(conn)
                cleaning_update=(op['kind'] in ('UPDATE','ROLLBACK') and op['phase']=='CLEANING_OLD'
                                 and r['revision_id']==op['source_revision'])
                if kind in ('exit','cleanup') or (kind=='command' and payload.get('action')=='CLEANUP'):
                    if (op['kind'] not in ('STOP','DELETE') and not cleaning_update) or op['state']!='RUNNING':
                        error(409,'CLEANUP_NOT_ACTIVE')
                    if now>=op['deadline'] and (kind in ('exit','cleanup') or payload.get('phase')=='INTENT'):
                        # No timely authoritative proof. Commit the quarantine even though this report is rejected.
                        quarantine_cleanup(conn, s, actor, r, op)
                        return JSONResponse(status_code=409,content=dict(detail=dict(
                            code='CLEANUP_DEADLINE_EXPIRED',message='cleanup deadline expired')))
                conn.execute('UPDATE researchdock.service_runtimes SET sequence=%s WHERE id=%s',(body['sequence'],r['id']))
                if kind=='command':
                    phase=payload.get('phase');outcome=payload.get('outcome')
                    if phase not in ('INTENT','COMPLETED','DRAINED') or payload.get('action') not in ('CREATE','START','CLEANUP') or outcome not in ('OK','UNKNOWN'):error(422,'INVALID_COMMAND_REPORT')
                    if phase=='INTENT':conn.execute('UPDATE researchdock.service_runtimes SET drained=false WHERE id=%s',(r['id'],))
                    elif outcome=='UNKNOWN':conn.execute('UPDATE researchdock.service_runtimes SET command_unknown=true WHERE id=%s',(r['id'],))
                    elif phase=='DRAINED':
                        if r['command_unknown']:error(409,'COMMAND_OUTCOME_UNKNOWN')
                        conn.execute('UPDATE researchdock.service_runtimes SET drained=true WHERE id=%s',(r['id'],))
                    event(conn,s,actor,'COMMAND_'+phase,dict(action=payload['action'],outcome=outcome,observation=proof),r)
                    if phase=='COMPLETED' and payload['action']=='CREATE' and outcome=='OK':
                        conn.execute('UPDATE researchdock.service_runtimes SET container_id=%s WHERE id=%s',(proof['container_id'],r['id']))
                elif kind=='exit':
                    if r['command_unknown']:error(409,'CLEANUP_NOT_QUIESCENT')
                    drained=conn.execute("SELECT id FROM researchdock.service_events WHERE runtime_id=%s AND generation=%s AND event='COMMAND_DRAINED' LIMIT 1",(r['id'],s['generation'])).fetchone()
                    if not drained:error(409,'CLEANUP_NOT_QUIESCENT')
                    event(conn,s,actor,'EXIT_VERIFIED',proof,r)
                elif kind=='observation':
                    c=payload.get('container',{});p=payload.get('probe',{});outcome=p.get('outcome')
                    if c.get('state') not in ('RUNNING','CREATED','EXITED','UNKNOWN') or outcome not in ('HTTP_OK','HTTP_STATUS_FAILED','HTTP_TIMEOUT','INVALID_RESPONSE','UNKNOWN','NOT_CHECKED'):error(422,'INVALID_OBSERVATION')
                    if len(json.dumps(payload))>90000:error(422,'OBSERVATION_TOO_LARGE')
                    good=c['state']=='RUNNING' and outcome=='HTTP_OK'
                    health,successes,failures=next_health(r,s['generation'],now,c['state'],outcome)
                    obs=dict(container=c,probe=p,generation=s['generation'],lease_epoch=r['lease_epoch'])
                    conn.execute('UPDATE researchdock.service_runtimes SET observation=%s,observation_at=clock_timestamp(),health=%s,successes=%s,failures=%s WHERE id=%s',(Jsonb(obs),health,successes,failures,r['id']))
                    log=payload.get('logs')
                    if log is not None:
                        if log.get('error'):
                            conn.execute("UPDATE researchdock.service_runtimes SET log_error='LOG_CAPTURE_UNAVAILABLE' WHERE id=%s",(r['id'],))
                        elif isinstance(log.get('text'),str) and len(log['text'].encode())<=65536:
                            conn.execute('UPDATE researchdock.service_runtimes SET logs=%s,logs_at=clock_timestamp(),log_error=NULL WHERE id=%s',(Jsonb(log),r['id']))
                    route=good and successes>=2 and op['state']=='SUCCEEDED' and s['desired']=='RUNNING'
                    starting_update=op['kind'] in ('UPDATE','ROLLBACK') and op['phase']=='STARTING_NEW' and r['revision_id']==s['revision_id']
                    if (op['kind']=='DEPLOY' or starting_update) and op['state']=='RUNNING':
                        if now>=op['deadline']:
                            if c['state']=='UNKNOWN':
                                conn.execute("UPDATE researchdock.service_operations SET state='UNKNOWN',reason='OBSERVATION_UNAVAILABLE' WHERE id=%s",(op['id'],))
                            else:
                                reason='ROLLBACK_FAILED' if op['kind']=='ROLLBACK' else 'HEALTH_CHECK_FAILED'
                                conn.execute("UPDATE researchdock.service_operations SET state='FAILED',reason=%s,completed_at=clock_timestamp() WHERE id=%s",(reason,op['id']))
                                event(conn,s,actor,op['kind']+'_FAILED',dict(reason=reason),r)
                        elif good and successes>=2:
                            conn.execute("UPDATE researchdock.service_operations SET state='SUCCEEDED',completed_at=clock_timestamp(),reason=NULL WHERE id=%s",(op['id'],))
                            if starting_update:
                                prior=conn.execute("SELECT id FROM researchdock.service_events WHERE operation_id=%s AND event='RELEASED' AND runtime_id<>%s",(op['id'],r['id'])).fetchone()
                                if not prior:error(409,'OLD_RUNTIME_CLEANUP_NOT_PROVEN')
                                conn.execute("UPDATE researchdock.service_operations SET phase='COMPLETE' WHERE id=%s",(op['id'],))
                            last,previous=stable_chain(s)
                            conn.execute('UPDATE researchdock.services SET last_stable_revision=%s,previous_stable_revision=%s WHERE id=%s',
                                         (last,previous,s['id']))
                            route=True;event(conn,s,actor,op['kind']+'_SUCCEEDED',dict(consecutive_successes=successes),r)
                    if (op['kind'] in ('STOP','DELETE') or cleaning_update) and op['state']=='RUNNING' and now>=op['deadline']:
                        state='UNKNOWN' if c['state']=='UNKNOWN' else 'FAILED'
                        reason='OBSERVATION_UNAVAILABLE' if state=='UNKNOWN' else 'STOP_NOT_CONFIRMED'
                        conn.execute('UPDATE researchdock.service_operations SET state=%s,reason=%s,completed_at=%s WHERE id=%s',(state,reason,None if state=='UNKNOWN' else now,op['id']))
                        event(conn,s,actor,op['kind']+'_CLEANUP_DEADLINE_EXPIRED' if cleaning_update else 'STOP_DEADLINE_EXPIRED',dict(state=state,reason=reason),r)
                    conn.execute('UPDATE researchdock.services SET route_enabled=%s WHERE id=%s',(route,s['id']))
                    event(conn,s,actor,'OBSERVED',dict(container=c,probe=p,health=health,successes=successes,failures=failures,lease_epoch=r['lease_epoch']),r)
                else:
                    exits=conn.execute("SELECT evidence FROM researchdock.service_events WHERE runtime_id=%s AND operation_id=%s AND generation=%s AND event='EXIT_VERIFIED' ORDER BY id DESC LIMIT 1",
                                       (r['id'],op['id'],s['generation'])).fetchone()
                    if not r['drained'] or r['command_unknown'] or not exits:
                        error(409,'CLEANUP_NOT_PROVEN')
                    if payload.get('container_ids')!=[exits['evidence']['container_id']]:error(409,'CLEANUP_IDENTITY_MISMATCH')
                    cleanup=dict(generation=s['generation'],operation_id=str(op['id']),confirmed_at=stamp(now),evidence_id=str(op['id']))
                    conn.execute('UPDATE researchdock.service_runtimes SET held=false,released_at=clock_timestamp() WHERE id=%s',(r['id'],))
                    if cleaning_update:
                        conn.execute('UPDATE researchdock.services SET route_enabled=false WHERE id=%s',(s['id'],))
                        conn.execute("UPDATE researchdock.service_operations SET state='PENDING',phase='WAITING_CAPACITY',reason=NULL,deadline=NULL WHERE id=%s",(op['id'],))
                    else:
                        conn.execute('UPDATE researchdock.services SET cleanup=%s,route_enabled=false WHERE id=%s',(Jsonb(cleanup),s['id']))
                        conn.execute("UPDATE researchdock.service_operations SET state='SUCCEEDED',reason=NULL,completed_at=clock_timestamp() WHERE id=%s",(op['id'],))
                    event(conn,s,actor,'RELEASED',dict(exit=exits['evidence'],cleanup=proof,cpu=r['cpu'],memory_mb=r['memory_mb']),r)
        if rejected:error(409,'STALE_SERVICE_REPORT')
        return dict(accepted=True)

    from api.service_recovery import install as install_recovery
    install_recovery(app,config,cfg,database,agent_principal,node_lock,runtime_for,operation_for,clock,event,assignment,error)
