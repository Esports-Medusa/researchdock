"""Minimal DB-snapshot scheduling metadata; no state refresh or control authority."""
import hmac
import json
import os
from uuid import UUID
from fastapi import Depends, Header, HTTPException, Request
from api.scheduling import admission_reason, reservations


def validate_credentials(config):
    credentials = config.get('scheduling_read_tokens', {})
    other = set(json.loads(os.environ.get('RESEARCHDOCK_DEV_TOKENS', '{}')))
    other |= set(config['worker_tokens']) | set(config.get('reconciliation_admin_tokens', {}))
    if (not isinstance(credentials, dict)
            or any(not isinstance(k, str) or len(k) < 32 or not k.isascii()
                   or not isinstance(v, str) or not v for k, v in credentials.items())
            or set(credentials) & other):
        raise ValueError('separate explicit scheduling-read credentials required')
    return credentials


def install(app, config, database):
    credentials = validate_credentials(config)

    def principal(authorization: str | None = Header(default=None)):
        scheme, _, token = (authorization or '').partition(' ')
        if scheme.lower() == 'bearer' and token.isascii():
            for key, actor in credentials.items():
                if hmac.compare_digest(token, key):
                    return actor
        raise HTTPException(403, 'scheduling read permission required')

    def no_query(request):
        if request.query_params:
            raise HTTPException(422, 'query parameters are not supported')

    def snapshot(conn):
        conn.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')
        return conn.execute('SELECT transaction_timestamp()').fetchone()[0]

    @app.get('/admin/nodes')
    def nodes(request: Request, actor=Depends(principal)):
        no_query(request)
        with database() as conn, conn.transaction():
            at = snapshot(conn)
            node = conn.execute('SELECT id,cpu,memory_mb,user_limit,heartbeat_at FROM researchdock.nodes WHERE id=%s',
                                (config['node'],)).fetchone()
            items = []
            if node:
                used = reservations(conn, node[0])
                age = (at - node[4]).total_seconds()
                contact = 'UNKNOWN' if age < 0 else ('RECENT_HEARTBEAT' if age <= 30 else 'STALE_HEARTBEAT')
                items.append(dict(id=node[0], environment='local', heartbeat_at=node[4].isoformat(),
                                  contact_state=contact, cpu_budget=node[1], memory_mb_budget=node[2], user_limit=node[3],
                                  reserved_cpu=int(used[0]), reserved_memory_mb=int(used[1])))
        return dict(observed_at=at.isoformat(), nodes=items)

    @app.get('/admin/jobs/{job_id}/queue-reason')
    def queue_reason(job_id: UUID, request: Request, actor=Depends(principal)):
        no_query(request)
        with database() as conn, conn.transaction():
            at = snapshot(conn)
            job = conn.execute('SELECT status,user_id,request FROM researchdock.jobs WHERE id=%s', (job_id,)).fetchone()
            if job is None:
                raise HTTPException(404, 'job not found')
            local = job[2]['environment'] == 'local'
            blocker = None
            if job[0] != 'QUEUED':
                reason = 'NOT_QUEUED'
            elif not local:
                reason = 'TARGET_NOT_LOCAL'
            else:
                node = conn.execute('SELECT cpu,memory_mb,user_limit FROM researchdock.nodes WHERE id=%s',
                                    (config['node'],)).fetchone()
                head = conn.execute("SELECT id FROM researchdock.jobs WHERE status='QUEUED' "
                                    "AND request->>'environment'='local' ORDER BY queue_order LIMIT 1").fetchone()
                if node is None:
                    reason = 'NODE_NOT_REGISTERED'
                elif head[0] != job_id:
                    reason, blocker = 'FIFO_WAIT', str(head[0])
                else:
                    reason = admission_reason(job[2], node, reservations(conn, config['node'], job[1]))
        return dict(observed_at=at.isoformat(), job_id=str(job_id), job_status=job[0],
                    node_id=config['node'] if local else None, reason=reason, blocking_job_id=blocker)
