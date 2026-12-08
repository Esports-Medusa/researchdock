"""Conservative proof selection for completed v1 runtime observation recovery."""


def verified_commands(events):
    """Only a fully paired, successful CREATE then START ledger is in scope."""
    pending=None
    completed=[]
    for event in events:
        name=event['event'];proof=event['evidence']
        if name not in ('COMMAND_INTENT','COMMAND_COMPLETED','COMMAND_DRAINED'):
            continue
        action=proof.get('action')
        if name=='COMMAND_DRAINED' or action not in ('CREATE','START') or proof.get('outcome')!='OK':
            return False
        if name=='COMMAND_INTENT':
            if pending is not None:return False
            pending=action
        else:
            if pending!=action:return False
            completed.append(action);pending=None
    return pending is None and completed==['CREATE','START']


def rejection(service,runtime,operation,events,now,deployment,image):
    if not runtime['held'] or service['desired']!='RUNNING' or operation['kind']!='DEPLOY' or operation['state']!='SUCCEEDED':
        return 'RECOVERY_OUT_OF_SCOPE'
    if runtime['lease_until']>now:return 'LEASE_STILL_ACTIVE'
    if not runtime.get('container_id') or not runtime.get('image_id') or not runtime.get('deployment_id'):
        return 'LEGACY_RUNTIME_UNPINNED'
    if runtime['deployment_id']!=deployment or runtime['image_id']!=image:return 'RECOVERY_IDENTITY_MISMATCH'
    if runtime['command_unknown'] or not verified_commands(events):return 'UNRESOLVED_COMMANDS'
    return None


def fingerprint(service,runtime,operation):
    return (service['desired'],service['generation'],service['current_operation'],operation['state'],
            runtime['held'],runtime['agent_id'],runtime['lease_token'],runtime['lease_epoch'],
            runtime['lease_until'],runtime['sequence'],runtime['container_id'],runtime['command_unknown'])


def install(app,config,cfg,database,principal,node_lock,runtime_for,operation_for,clock,event,assignment,error):
    """Install explicit startup reconciliation; ordinary sync cannot steal a lease."""
    from uuid import UUID,uuid4
    from fastapi import Depends
    from psycopg.types.json import Jsonb
    from service_agent import runtime as docker

    def context(conn,runtime_id,actor):
        r=conn.execute('SELECT * FROM researchdock.service_runtimes WHERE id=%s AND node_id=%s AND agent_id=%s',
                       (runtime_id,config['node'],actor)).fetchone()
        if not r:error(404,'SERVICE_RUNTIME_NOT_FOUND')
        s=conn.execute('SELECT * FROM researchdock.services WHERE id=%s FOR UPDATE',(r['service_id'],)).fetchone()
        return s,r,operation_for(conn,s)

    def commands(conn,r):
        return conn.execute("SELECT event,evidence FROM researchdock.service_events WHERE runtime_id=%s "
                            "AND event IN ('COMMAND_INTENT','COMMAND_COMPLETED','COMMAND_DRAINED') ORDER BY id",(r['id'],)).fetchall()

    def result(s,r,op,recovery_id,applied):
        a=assignment(s,r,op);a.update(recovered=True,recovery_id=str(recovery_id))
        return dict(assignment=a,recovery_id=str(recovery_id),applied=applied)

    def replayed(conn,s,r,op,body,session,actor):
        prior=conn.execute('SELECT * FROM researchdock.service_recoveries WHERE runtime_id=%s AND session_id=%s',(r['id'],session)).fetchone()
        if not prior:return None
        if (prior['from_epoch']!=body['lease_epoch'] or r['lease_epoch']!=prior['to_epoch']
                or r['lease_session']!=session or r['lease_until']<=clock(conn) or not r['held']
                or s['generation']!=prior['service_generation'] or op['id']!=prior['operation_id']):
            error(409,'RECOVERY_REPLAY_OBSOLETE')
        event(conn,s,actor,'RECOVERY_REPLAYED',dict(recovery_id=str(prior['id'])),r)
        return result(s,r,op,prior['id'],False)

    @app.post('/service-control/inventory')
    def inventory(body:dict,actor=Depends(principal)):
        if body:error(422,'INVALID_AGENT_REQUEST')
        with database() as conn,conn.transaction():
            conn.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
            rows=conn.execute('SELECT id,service_id,lease_epoch FROM researchdock.service_runtimes '
                'WHERE held AND node_id=%s AND agent_id=%s AND lease_until<=clock_timestamp() ORDER BY id',
                (config['node'],actor)).fetchall()
            return dict(candidates=[dict(runtime_id=str(r['id']),service_id=str(r['service_id']),lease_epoch=r['lease_epoch']) for r in rows])

    @app.post('/service-control/recover')
    def recover(body:dict,actor=Depends(principal)):
        if set(body)!={'runtime_id','lease_epoch','session_id'} or type(body['lease_epoch']) is not int or body['lease_epoch']<0:
            error(422,'INVALID_AGENT_REQUEST')
        try:rid=UUID(body['runtime_id']);session=UUID(body['session_id'])
        except (ValueError,TypeError,AttributeError):error(422,'INVALID_AGENT_REQUEST')
        denied=None
        with database() as conn,conn.transaction():
            node_lock(conn);s,r,op=context(conn,rid,actor)
            prior=replayed(conn,s,r,op,body,session,actor)
            if prior:return prior
            previous=conn.execute('SELECT * FROM researchdock.service_recoveries WHERE runtime_id=%s AND from_epoch=%s',(rid,body['lease_epoch'])).fetchone()
            if previous:
                if (previous['session_id']==session and r['lease_session']==session and r['held']
                        and r['lease_epoch']==previous['to_epoch'] and r['lease_until']>clock(conn)):
                    event(conn,s,actor,'RECOVERY_REPLAYED',dict(recovery_id=str(previous['id']),lease_epoch=r['lease_epoch']),r)
                    return result(s,r,op,previous['id'],False)
                denied='RECOVERY_EPOCH_CONFLICT'
            elif r['lease_epoch']!=body['lease_epoch']:denied='RECOVERY_EPOCH_CONFLICT'
            else:denied=rejection(s,r,op,commands(conn,r),clock(conn),config['deployment'],cfg['image'])
            if denied:event(conn,s,actor,'RECOVERY_REJECTED',dict(reason=denied),r)
            else:
                before=fingerprint(s,r,op);a=assignment(s,r,op)
        if denied:error(409,denied)
        try:
            proof=docker.inspect(a,dict(deployment=config['deployment'],image=cfg['image']))
            import json
            network=json.loads(docker.command(['network','inspect',docker.network(a)]))[0]
            if any(network['Labels'].get(k)!=v for k,v in docker.labels(a).items()):raise ValueError('network identity mismatch')
            proof['network_id']=network['Id']
            if proof['state'] not in ('RUNNING','EXITED') or proof['container_id']!=r['container_id']:
                raise ValueError('recovery requires exact running or exited original container')
        except (OSError,ValueError,RuntimeError,KeyError):
            with database() as conn,conn.transaction():
                node_lock(conn);s,r,op=context(conn,rid,actor)
                event(conn,s,actor,'RECOVERY_REJECTED',dict(reason='RECOVERY_EVIDENCE_UNAVAILABLE'),r)
            error(409,'RECOVERY_EVIDENCE_UNAVAILABLE')
        # Test-only external barrier, never enabled in normal Service configuration.
        gate=cfg.get('recovery_fixture_dir')
        if gate:
            from pathlib import Path
            import time
            prefix=Path(gate)/(str(rid)+'.after_inspect')
            if Path(str(prefix)+'.hold').exists():
                Path(str(prefix)+'.reached').write_text('API independently inspected candidate')
                deadline=time.monotonic()+10
                while not Path(str(prefix)+'.release').exists() and time.monotonic()<deadline:time.sleep(.05)
        with database() as conn,conn.transaction():
            node_lock(conn);s,r,op=context(conn,rid,actor)
            prior=replayed(conn,s,r,op,body,session,actor)
            if prior:return prior
            denied='RECOVERY_CANDIDATE_CHANGED' if fingerprint(s,r,op)!=before else rejection(s,r,op,commands(conn,r),clock(conn),config['deployment'],cfg['image'])
            if denied:event(conn,s,actor,'RECOVERY_REJECTED',dict(reason=denied),r)
            else:
                recovery_id,token=uuid4(),uuid4();epoch=r['lease_epoch']+1
                conn.execute('INSERT INTO researchdock.service_recoveries(id,runtime_id,from_epoch,to_epoch,session_id,actor,operation_id,service_generation,prior_lease_until,evidence) '
                    'VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',(recovery_id,rid,r['lease_epoch'],epoch,session,actor,op['id'],s['generation'],r['lease_until'],Jsonb(proof)))
                conn.execute("UPDATE researchdock.service_runtimes SET lease_token=%s,lease_epoch=%s,lease_session=%s,sequence=0,lease_until=clock_timestamp()+interval '30 seconds',successes=0,failures=0 WHERE id=%s",
                    (token,epoch,session,rid))
                conn.execute('UPDATE researchdock.services SET route_enabled=false WHERE id=%s',(s['id'],))
                event(conn,s,actor,'RECOVERED_OBSERVATION_AUTHORITY',dict(recovery_id=str(recovery_id),session_id=str(session),lease_epoch=epoch,container=proof,reservation_unchanged=True),r)
                r=runtime_for(conn,s['id'])
                return result(s,r,op,recovery_id,True)
        error(409,denied)
