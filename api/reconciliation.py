"""Explicit local UNKNOWN resolution; observation never runs inside a DB transaction."""
import csv
import hmac
import json
import os
import re
import subprocess
from uuid import UUID

from fastapi import Depends, Header, HTTPException
from psycopg.types.json import Jsonb
from tasks.statistics.validate_output import validate_output
from worker import runtime


def classify(observed, attempt, config, cancellation_requested):
    """Require attempt-bound exit evidence; never accept caller-selected status."""
    state = observed['State']
    if (state['Running'] or state['Status'] not in ('exited', 'dead')
            or observed['HostConfig']['RestartPolicy']['Name'] not in ('', 'no')
            or observed['RestartCount'] != 0):
        raise ValueError('stable termination not confirmed')
    exceeded = runtime.deadline_exceeded(observed, attempt['request']['time_limit_s'])
    result = dict(attempt_id=attempt['id'], exit_code=state['ExitCode'],
                  image=observed['Image'], termination_confirmed=True)
    if cancellation_requested:
        status = 'CANCELLED'
    elif exceeded:
        status = 'TIMED_OUT'
    elif state['ExitCode'] != 0:
        status = 'FAILED'
    else:
        # Ambiguous/missing success artifacts retain UNKNOWN instead of guessing.
        result['artifacts'] = validate_output(runtime.output_path(config, attempt), 0)
        status = 'SUCCEEDED'
    return status, result


def install(app, config, database, lock):
    credentials = config.get('reconciliation_admin_tokens', {})
    ordinary = json.loads(os.environ.get('RESEARCHDOCK_DEV_TOKENS', '{}'))
    if (not isinstance(credentials, dict)
            or any(not isinstance(k, str) or len(k) < 32 or not k.isascii()
                   or not isinstance(v, str) or not 1 <= len(v) <= 128
                   for k, v in credentials.items())
            or set(credentials) & (set(ordinary) | set(config['worker_tokens']))):
        raise ValueError('separate explicit reconciliation credentials required')

    def administrator(authorization: str | None = Header(default=None)):
        scheme, _, token = (authorization or '').partition(' ')
        if scheme.lower() == 'bearer' and token.isascii():
            for key, actor in credentials.items():
                if hmac.compare_digest(token, key):
                    return actor
        raise HTTPException(403, 'reconciliation administrator required')

    def current(conn, attempt_id):
        return conn.execute(
            'SELECT a.job_id,a.state,a.node_id,a.token,a.lease_until,j.status,j.current_attempt,j.request '
            'FROM researchdock.attempts a JOIN researchdock.jobs j ON j.id=a.job_id WHERE a.id=%s',
            (attempt_id,)).fetchone()

    def completed(conn, attempt_id, container_id):
        row = conn.execute("SELECT id,to_state,evidence,actor,at FROM researchdock.attempt_events "
                           "WHERE attempt_id=%s AND event='RECONCILED'", (attempt_id,)).fetchone()
        if row is None:
            return None
        if row[2]['container_id'] != container_id:
            raise HTTPException(409, 'reconciliation evidence conflicts')
        return dict(attempt_id=str(attempt_id), status=row[1], event_id=row[0],
                    actor=row[3], at=row[4].isoformat(), applied=False)

    @app.post('/admin/attempts/{attempt_id}/reconcile')
    def reconcile(attempt_id: UUID, body: dict, actor=Depends(administrator)):
        if set(body) != {'container_id'} or not isinstance(body['container_id'], str) or not re.fullmatch(
                r'[0-9a-f]{64}', body['container_id']):
            raise HTTPException(422, 'exact container ID required')
        with database() as conn, conn.transaction():
            lock(conn)
            prior = completed(conn, attempt_id, body['container_id'])
            if prior:
                return prior
            before = current(conn, attempt_id)
            if before is None:
                raise HTTPException(404, 'attempt not found')
            if (before[1] != 'UNKNOWN' or before[5] != 'UNKNOWN'
                    or before[6] != attempt_id or before[2] != config['node']):
                raise HTTPException(409, 'current local UNKNOWN attempt required')
            cancelled = conn.execute("SELECT EXISTS(SELECT 1 FROM researchdock.attempt_events "
                                     "WHERE attempt_id=%s AND event='CANCEL_REQUESTED')", (attempt_id,)).fetchone()[0]
        attempt = dict(id=str(attempt_id), job_id=str(before[0]), request=before[7])
        try:
            observed = runtime.inspect(attempt, config)
            if observed['Id'] != body['container_id']:
                raise ValueError('container ID mismatch')
            status, result = classify(observed, attempt, config, cancelled)
            state = observed['State']
            evidence = dict(container_id=observed['Id'], attempt_id=str(attempt_id),
                            job_id=str(before[0]), node_id=before[2], image=observed['Image'],
                            started_at=state['StartedAt'], finished_at=state['FinishedAt'],
                            observed_at=observed['ObservedAt'], exit_code=state['ExitCode'],
                            termination_confirmed=True, ownership_verified=True,
                            cancellation_requested=cancelled, artifacts=result.get('artifacts'))
        except (OSError, RuntimeError, subprocess.SubprocessError, ValueError, KeyError,
                csv.Error, OverflowError) as exc:
            # A failed observation is audited, but never changes state/capacity.
            with database() as conn, conn.transaction():
                lock(conn)
                if current(conn, attempt_id) == before:
                    conn.execute("INSERT INTO researchdock.attempt_events "
                                 "(attempt_id,event,actor,evidence,from_state,to_state) "
                                 "VALUES (%s,'RECONCILE_BLOCKED',%s,%s,'UNKNOWN','UNKNOWN')",
                                 (attempt_id, actor, Jsonb(dict(container_id=body['container_id'],
                                                             error_type=type(exc).__name__))))
            code = 503 if isinstance(exc, (OSError, RuntimeError, subprocess.SubprocessError)) else 409
            raise HTTPException(code, 'exit evidence unavailable or does not match attempt') from exc

        with database() as conn, conn.transaction():
            lock(conn)
            prior = completed(conn, attempt_id, body['container_id'])
            if prior:
                return prior
            if current(conn, attempt_id) != before:
                raise HTTPException(409, 'attempt changed during observation')
            event, at = conn.execute(
                "INSERT INTO researchdock.attempt_events(attempt_id,event,actor,evidence,from_state,to_state) "
                "VALUES (%s,'RECONCILED',%s,%s,'UNKNOWN',%s) RETURNING id,at",
                (attempt_id, actor, Jsonb(evidence), status)).fetchone()
            result['reconciliation_event_id'] = event
            conn.execute("UPDATE researchdock.attempts SET state=%s,finished_at=clock_timestamp() WHERE id=%s",
                         (status, attempt_id))
            conn.execute('UPDATE researchdock.jobs SET status=%s,result=%s WHERE id=%s AND current_attempt=%s',
                         (status, Jsonb(result), before[0], attempt_id))
            return dict(attempt_id=str(attempt_id), status=status, event_id=event,
                        actor=actor, at=at.isoformat(), applied=True)
