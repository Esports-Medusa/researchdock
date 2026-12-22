"""Bounded local control plane. Docker/filesystem work never holds a DB transaction."""
import hmac
import csv
import json
import os
from pathlib import Path
import re
from uuid import UUID, uuid4

from fastapi import Depends, Header, HTTPException, Response
import psycopg
from psycopg.types.json import Jsonb
from tasks.statistics.validate_output import validate_output
from worker import runtime
from api.scheduling import admission_reason, reservations


def install(app, user_principal):
    location = os.environ.get('RESEARCHDOCK_CONTROL_CONFIG')
    if not location:
        return None
    config = json.loads(Path(location).read_text())
    if not re.fullmatch(r'sha256:[0-9a-f]{64}', config['image']):
        raise ValueError('immutable task image ID required')
    credentials = config['worker_tokens']
    ordinary = json.loads(os.environ['RESEARCHDOCK_DEV_TOKENS'])
    if (not isinstance(credentials, dict) or not credentials or set(credentials).intersection(ordinary)
            or any(len(k) < 32 or not k.isascii() or not isinstance(actor, str) or not actor
                   for k, actor in credentials.items())):
        raise ValueError('independent worker credentials required')

    def database():
        return psycopg.connect(config['database_url'], autocommit=True, connect_timeout=5,
                               options='-c statement_timeout=10000 -c lock_timeout=5000')

    def principal(authorization: str | None = Header(default=None)):
        scheme, _, token = (authorization or '').partition(' ')
        if scheme.lower() == 'bearer' and token.isascii():
            for key, worker in credentials.items():
                if hmac.compare_digest(token, key):
                    return worker
        raise HTTPException(401, 'worker authentication required')

    def expire(conn):
        rows = conn.execute("UPDATE researchdock.attempts SET state='UNKNOWN' "
                            "WHERE state='RUNNING' AND lease_until <= clock_timestamp() RETURNING job_id,id").fetchall()
        for job, attempt in rows:
            conn.execute("UPDATE researchdock.jobs SET status='UNKNOWN' WHERE id=%s", (job,))
            conn.execute("INSERT INTO researchdock.attempt_events(attempt_id,event) VALUES (%s,'lease expired')", (attempt,))

    def lock(conn):
        row = conn.execute('SELECT cpu,memory_mb,user_limit FROM researchdock.nodes WHERE id=%s FOR UPDATE',
                           (config['node'],)).fetchone()
        if row is None:
            raise HTTPException(503, 'node not registered')
        expire(conn)
        return row

    def refresh():
        with database() as conn, conn.transaction():
            lock(conn)

    @app.post('/jobs/{job_id}/cancel')
    def cancel(job_id: UUID, response: Response, owner=Depends(user_principal)):
        # Same node lock/order as claim and terminal publication: one winner commits.
        with database() as conn, conn.transaction():
            lock(conn)
            row = conn.execute('SELECT status,current_attempt FROM researchdock.jobs WHERE id=%s AND user_id=%s FOR UPDATE',
                               (job_id, owner)).fetchone()
            if row is None:
                raise HTTPException(404, 'job not found')
            status, attempt = row
            if status == 'QUEUED':
                status = 'CANCELLED'
                conn.execute("UPDATE researchdock.jobs SET status='CANCELLED' WHERE id=%s", (job_id,))
            elif status == 'RUNNING':
                status = 'CANCEL_REQUESTED'
                conn.execute("UPDATE researchdock.jobs SET status='CANCEL_REQUESTED' WHERE id=%s", (job_id,))
                conn.execute("INSERT INTO researchdock.attempt_events(attempt_id,event) VALUES (%s,'CANCEL_REQUESTED')", (attempt,))
            elif status not in ('CANCEL_REQUESTED', 'CANCELLED'):
                # UNKNOWN is explicitly not reconciled by this endpoint.
                response.status_code = 409
                return {'id': str(job_id), 'status': status, 'detail': 'job cannot be cancelled in this state'}
            response.status_code = 202 if status == 'CANCEL_REQUESTED' else 200
            return {'id': str(job_id), 'status': status}

    def owned(conn, attempt_id, worker, token):
        row = conn.execute('SELECT a.job_id,a.worker_id,a.token,a.state,a.lease_until > clock_timestamp() '
                           'FROM researchdock.attempts a JOIN researchdock.jobs j ON j.id=a.job_id '
                           'WHERE a.id=%s AND j.current_attempt=a.id FOR UPDATE OF a', (attempt_id,)).fetchone()
        if not row or row[1] != worker or str(row[2]) != token or row[3] != 'RUNNING' or not row[4]:
            conn.execute("INSERT INTO researchdock.attempt_events(attempt_id,event) VALUES (%s,'rejected stale or duplicate report')", (attempt_id,))
            return None
        return row

    @app.post('/control/claim')
    def claim(worker=Depends(principal)):
        with database() as conn, conn.transaction():
            cpu, memory, user_limit = lock(conn)
            conn.execute('UPDATE researchdock.nodes SET heartbeat_at=clock_timestamp() WHERE id=%s', (config['node'],))
            job = conn.execute("SELECT id,user_id,request FROM researchdock.jobs WHERE status='QUEUED' "
                               "AND request->>'environment'='local' ORDER BY queue_order LIMIT 1 FOR UPDATE").fetchone()
            if job is None:
                return None
            used = reservations(conn, config['node'], job[1])
            request = job[2]
            if admission_reason(request, (cpu, memory, user_limit), used) != 'ELIGIBLE':
                return None  # Strict FIFO: never bypass a blocked head.
            attempt, token = uuid4(), uuid4()
            number = conn.execute('SELECT count(*)+1 FROM researchdock.attempts WHERE job_id=%s', (job[0],)).fetchone()[0]
            conn.execute("INSERT INTO researchdock.attempts(id,job_id,node_id,worker_id,token,lease_until,state,cpu,memory_mb,attempt_no) "
                         "VALUES (%s,%s,%s,%s,%s,clock_timestamp()+interval '30 seconds','RUNNING',%s,%s,%s)",
                         (attempt, job[0], config['node'], worker, token, request['cpu'], request['memory_mb'], number))
            conn.execute("UPDATE researchdock.jobs SET status='RUNNING',current_attempt=%s WHERE id=%s", (attempt, job[0]))
            return dict(id=str(attempt), job_id=str(job[0]), token=str(token), request=request,
                        image=config['image'], dataset_id='synthetic-v1', dataset_sha256=config['dataset_sha256'])

    @app.post('/control/attempts/{attempt_id}/heartbeat')
    def heartbeat(attempt_id: UUID, body: dict, worker=Depends(principal)):
        accepted = False
        cancel_requested = False
        with database() as conn, conn.transaction():
            lock(conn)
            if owned(conn, attempt_id, worker, body.get('token')):
                updated = conn.execute("UPDATE researchdock.attempts SET lease_until=clock_timestamp()+interval '30 seconds' "
                                       "WHERE id=%s AND lease_until > clock_timestamp() RETURNING id", (attempt_id,)).fetchone()
                conn.execute('UPDATE researchdock.nodes SET heartbeat_at=clock_timestamp() WHERE id=%s', (config['node'],))
                accepted = updated is not None
                if accepted:
                    cancel_requested = conn.execute('SELECT status FROM researchdock.jobs WHERE current_attempt=%s',
                                                    (attempt_id,)).fetchone()[0] == 'CANCEL_REQUESTED'
                expire(conn)
        if not accepted:
            raise HTTPException(409, 'expired, foreign or terminal attempt')
        return {'accepted': True, 'cancel_requested': cancel_requested}

    @app.post('/control/attempts/{attempt_id}/report')
    def report(attempt_id: UUID, body: dict, worker=Depends(principal)):
        state = body.get('status')
        if set(body) != {'token', 'status'} or state not in ('SUCCEEDED', 'FAILED', 'TIMED_OUT', 'UNKNOWN', 'CANCELLED'):
            raise HTTPException(422, 'invalid terminal report')
        with database() as conn, conn.transaction():
            lock(conn)
            row = owned(conn, attempt_id, worker, body['token'])
            if row:
                job_status = conn.execute('SELECT status FROM researchdock.jobs WHERE id=%s', (row[0],)).fetchone()[0]
                if job_status == 'CANCEL_REQUESTED' and state != 'UNKNOWN':
                    state = 'CANCELLED'
                elif state == 'CANCELLED':
                    raise HTTPException(409, 'cancellation was not requested')
        if row is None:
            raise HTTPException(409, 'expired, foreign or terminal attempt')
        attempt = dict(id=str(attempt_id), job_id=str(row[0]))
        with database() as conn:
            attempt['request'] = conn.execute('SELECT request FROM researchdock.jobs WHERE id=%s', (row[0],)).fetchone()[0]
        result = None
        if state != 'UNKNOWN':
            stage = 'container observation'
            try:
                observation = runtime.inspect(attempt, config)
                observed = observation['State']
                if observed['Running'] or observed['Status'] not in ('exited', 'dead'):
                    raise ValueError('termination not confirmed')
                result = dict(attempt_id=str(attempt_id), exit_code=observed['ExitCode'],
                              image=config['image'], termination_confirmed=True)
                if state != 'CANCELLED':
                    stage = 'deadline evidence'
                    exceeded = runtime.deadline_exceeded(observation, attempt['request']['time_limit_s'])
                    if state == 'TIMED_OUT' and not exceeded:
                        raise ValueError('deadline termination evidence missing')
                    if exceeded:
                        # A late natural exit (including exit 0) is still a timeout.
                        state = 'TIMED_OUT'
                if state == 'SUCCEEDED':
                    stage = 'artifact validation'
                    result['artifacts'] = validate_output(runtime.output_path(config, attempt), observed['ExitCode'])
                if state == 'FAILED':
                    from api.retry import failure_evidence
                    try:
                        proof = failure_evidence(attempt, config, observation)
                        if proof:
                            result['retry'] = proof
                    except (ValueError, OSError, KeyError):
                        pass  # Incomplete failure evidence is never retry permission.
            except (ValueError, OSError, RuntimeError, KeyError, csv.Error, OverflowError) as exc:
                raise HTTPException(409, dict(stage=stage, error_type=type(exc).__name__)) from exc
        accepted = False
        with database() as conn, conn.transaction():
            lock(conn)
            if owned(conn, attempt_id, worker, body['token']):
                job_status = conn.execute('SELECT status FROM researchdock.jobs WHERE id=%s', (row[0],)).fetchone()[0]
                if job_status == 'CANCEL_REQUESTED' and state != 'UNKNOWN':
                    state = 'CANCELLED'
                    result.pop('artifacts', None)
                    result.pop('retry', None)
                updated = conn.execute("UPDATE researchdock.attempts SET state=%s,finished_at=CASE WHEN %s='UNKNOWN' THEN NULL ELSE clock_timestamp() END "
                                       "WHERE id=%s AND lease_until > clock_timestamp() RETURNING id",
                                       (state, state, attempt_id)).fetchone()
                if updated:
                    conn.execute('UPDATE researchdock.jobs SET status=%s,result=%s WHERE id=%s', (state, Jsonb(result), row[0]))
                    conn.execute('INSERT INTO researchdock.attempt_events(attempt_id,event,evidence) VALUES (%s,%s,%s)',
                                 (attempt_id, state, Jsonb(result)))
                    accepted = True
                else:
                    expire(conn)
        if not accepted:
            raise HTTPException(409, 'attempt expired during validation')
        return {'accepted': True, 'status': state}

    from api.reconciliation import install as install_reconciliation
    install_reconciliation(app, config, database, lock)
    from api.retry import install as install_retry
    install_retry(app, user_principal, config, database, lock)
    from api.scheduling_read import install as install_scheduling_read
    install_scheduling_read(app, config, database)
    return refresh
