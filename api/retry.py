"""One explicit statistics retry; evidence, queueing and attempt history stay distinct."""
import hashlib
import json
import subprocess
from uuid import UUID

from fastapi import Depends, HTTPException
from psycopg.types.json import Jsonb
from worker import runtime
from worker.storage import directory, attempt_path, read_file, LOG_RECORD_LIMIT

POLICY = 'statistics-output-permission-v1'
MARKER = 'RESEARCHDOCK_FAILURE:OUTPUT_PERMISSION_DENIED'


def failure_evidence(attempt, config, observation):
    """Independently capture bounded real container logs, never trust a report reason."""
    state = observation['State']
    if (state['Running'] or state['ExitCode'] != 75 or state['OOMKilled']
            or observation['RestartCount'] != 0
            or observation['HostConfig']['RestartPolicy']['Name'] not in ('', 'no')):
        return None
    runtime.capture_log(attempt, config)
    with directory(attempt_path(config, attempt['job_id'], attempt['id'], logs=True)) as fd:
        record = json.loads(read_file(fd, 'execution.json', LOG_RECORD_LIMIT))
    if (record.get('job_id') != attempt['job_id'] or record.get('attempt_id') != attempt['id']
            or record.get('complete') is not True or record.get('truncated') is not False
            or MARKER not in record.get('text', '').splitlines()):
        return None
    return dict(policy=POLICY, reason='OUTPUT_PERMISSION_DENIED', container_id=observation['Id'],
                exit_code=75, started_at=state['StartedAt'], finished_at=state['FinishedAt'],
                log_sha256=hashlib.sha256(record['text'].encode()).hexdigest())


def eligible(request, state, number, result):
    return (request.get('template') == 'statistics' and request.get('version') == 'v1'
            and request.get('environment') == 'local' and state == 'FAILED' and number == 1
            and isinstance(result, dict) and result.get('termination_confirmed') is True
            and result.get('exit_code') == 75 and 'reconciliation_event_id' not in result
            and isinstance(result.get('retry'), dict) and result['retry'].get('policy') == POLICY
            and result['retry'].get('reason') == 'OUTPUT_PERMISSION_DENIED'
            and result['retry'].get('exit_code') == 75)


def install(app, user_principal, config, database, lock):
    @app.get('/jobs/{job_id}/attempts')
    def history(job_id: UUID, owner=Depends(user_principal)):
        with database() as conn:
            if not conn.execute('SELECT 1 FROM researchdock.jobs WHERE id=%s AND user_id=%s', (job_id, owner)).fetchone():
                raise HTTPException(404, 'job not found')
            rows = conn.execute(
                "SELECT a.id,a.attempt_no,a.state,a.started_at,a.finished_at,a.node_id,a.lease_until,a.cpu,a.memory_mb, "
                "COALESCE((SELECT e.evidence FROM researchdock.attempt_events e WHERE e.attempt_id=a.id "
                "AND e.event IN ('SUCCEEDED','FAILED','TIMED_OUT','CANCELLED','RECONCILED') "
                "ORDER BY e.id DESC LIMIT 1),CASE WHEN j.current_attempt=a.id THEN j.result END) "
                "FROM researchdock.attempts a JOIN researchdock.jobs j ON j.id=a.job_id "
                "WHERE a.job_id=%s ORDER BY a.attempt_no",
                (job_id,)).fetchall()
        return dict(id=str(job_id), attempts=[dict(id=str(r[0]), attempt_no=r[1], status=r[2],
                                                  started_at=r[3].isoformat(),
                                                  finished_at=r[4].isoformat() if r[4] else None,
                                                  node=r[5], lease_until=r[6].isoformat(),
                                                  cpu=r[7], memory_mb=r[8], result=r[9]) for r in rows])

    def previous_event(conn, attempt_id):
        row = conn.execute("SELECT id FROM researchdock.attempt_events WHERE attempt_id=%s "
                           "AND event='RETRY_REQUESTED'", (attempt_id,)).fetchone()
        return row[0] if row else None

    def current(conn, job_id, owner):
        return conn.execute('SELECT j.status,j.current_attempt,j.request,j.result,a.state,a.attempt_no '
                            'FROM researchdock.jobs j LEFT JOIN researchdock.attempts a ON a.id=j.current_attempt '
                            'WHERE j.id=%s AND j.user_id=%s FOR UPDATE OF j', (job_id, owner)).fetchone()

    @app.post('/jobs/{job_id}/retry')
    def retry(job_id: UUID, body: dict, owner=Depends(user_principal)):
        if set(body) != {'previous_attempt_id'}:
            raise HTTPException(422, 'previous attempt ID required')
        try:
            previous = UUID(body['previous_attempt_id'])
        except (ValueError, TypeError, AttributeError):
            raise HTTPException(422, 'previous attempt ID required')
        with database() as conn, conn.transaction():
            lock(conn)
            before = current(conn, job_id, owner)
            if before is None:
                raise HTTPException(404, 'job not found')
            # Replays are anchored to an attempt of this same owned job.
            event = conn.execute("SELECT e.id FROM researchdock.attempt_events e JOIN researchdock.attempts a "
                                 "ON a.id=e.attempt_id WHERE e.attempt_id=%s AND a.job_id=%s "
                                 "AND e.event='RETRY_REQUESTED'", (previous, job_id)).fetchone()
            if event:
                return dict(id=str(job_id), status=before[0], event_id=event[0], applied=False)
            if before[1] != previous or not eligible(before[2], before[4], before[5], before[3]) or before[0] != 'FAILED':
                raise HTTPException(409, 'retry policy does not permit this execution')
        attempt = dict(id=str(previous), job_id=str(job_id), request=before[2])
        try:
            observation = runtime.inspect(attempt, config)
            state = observation['State']
            proof = before[3]['retry']
            if (state['Running'] or state['Status'] not in ('exited', 'dead')
                    or observation['Id'] != proof['container_id'] or state['ExitCode'] != 75
                    or state['StartedAt'] != proof['started_at'] or state['FinishedAt'] != proof['finished_at']
                    or state['OOMKilled'] or observation['RestartCount'] != 0
                    or observation['HostConfig']['RestartPolicy']['Name'] not in ('', 'no')
                    or runtime.deadline_exceeded(observation, before[2]['time_limit_s'])):
                raise ValueError('retry exit evidence changed')
        except (ValueError, KeyError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
            raise HTTPException(409, 'retry exit evidence unavailable') from exc
        with database() as conn, conn.transaction():
            lock(conn)
            now = current(conn, job_id, owner)
            event = previous_event(conn, previous)
            if event:
                return dict(id=str(job_id), status=now[0], event_id=event, applied=False)
            if now != before:
                raise HTTPException(409, 'job changed during retry observation')
            event = conn.execute("INSERT INTO researchdock.attempt_events "
                                 "(attempt_id,event,actor,evidence,from_state,to_state) "
                                 "VALUES (%s,'RETRY_REQUESTED',%s,%s,'FAILED','QUEUED') RETURNING id",
                                 (previous, owner, Jsonb(dict(policy=POLICY, source_result=before[3])))).fetchone()[0]
            conn.execute("UPDATE researchdock.jobs SET status='QUEUED',result=NULL,queue_order=DEFAULT WHERE id=%s", (job_id,))
            return dict(id=str(job_id), status='QUEUED', event_id=event, applied=True)

