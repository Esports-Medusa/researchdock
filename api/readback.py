"""Owner-only bounded log reads and integrity-checked statistics downloads."""
import csv
import json
import os
from pathlib import Path
from uuid import UUID

from fastapi import Depends, HTTPException, Request, Response
from tasks.statistics.validate_output import FILES, validate_data
from worker.storage import (ARTIFACT_LIMIT, LOG_LIMIT, LOG_RECORD_LIMIT,
                            attempt_path, directory, read_file, snapshot)


def install(app, principal, database):
    location = os.environ.get('RESEARCHDOCK_CONTROL_CONFIG')
    config = json.loads(Path(location).read_text()) if location else None

    def owned(conn, job_id, owner):
        row = conn.execute('SELECT status,current_attempt,result FROM researchdock.jobs WHERE id=%s AND user_id=%s',
                           (job_id, owner)).fetchone()
        if row is None:
            raise HTTPException(404, 'job not found')
        return row

    def configured(request):
        if request.query_params:
            raise HTTPException(422, 'query parameters are not supported')
        if config is None:
            raise HTTPException(503, 'storage unavailable')

    @app.get('/jobs/{job_id}/logs')
    def logs(job_id: UUID, request: Request, owner=Depends(principal), conn=Depends(database)):
        status, attempt, result = owned(conn, job_id, owner)
        configured(request)
        if attempt is None:
            raise HTTPException(409, 'logs not generated')
        try:
            with directory(attempt_path(config, job_id, attempt, logs=True)) as fd:
                value = json.loads(read_file(fd, 'execution.json', LOG_RECORD_LIMIT))
            if (not isinstance(value, dict) or set(value) != {'version','job_id','attempt_id','complete','truncated','text'}
                    or type(value['version']) is not int or value['version'] != 1
                    or value['job_id'] != str(job_id) or value['attempt_id'] != str(attempt)
                    or type(value['complete']) is not bool or type(value['truncated']) is not bool
                    or not isinstance(value['text'], str) or len(value['text'].encode()) > LOG_LIMIT
                    or (value['complete'] and value['truncated'])):
                raise ValueError('invalid log record')
        except FileNotFoundError:
            raise HTTPException(404 if status in ('SUCCEEDED','FAILED','TIMED_OUT','CANCELLED') else 409, 'logs missing or not yet generated')
        except (OSError, ValueError, TypeError):
            raise HTTPException(409, 'log record incomplete or unsafe')
        state = 'truncated' if value['truncated'] else ('complete' if value['complete'] else 'incomplete')
        return dict(job_id=str(job_id), attempt_id=str(attempt), job_status=status,
                    state=state, limit_bytes=LOG_LIMIT, text=value['text'])

    @app.get('/jobs/{job_id}/artifacts/{filename:path}')
    def artifact(job_id: UUID, filename: str, request: Request, owner=Depends(principal), conn=Depends(database)):
        status, attempt, result = owned(conn, job_id, owner)
        configured(request)
        if filename not in ('summary.json', 'summary.csv'):
            raise HTTPException(404, 'artifact not found')
        if status != 'SUCCEEDED' or attempt is None:
            raise HTTPException(409, 'successful result unavailable')
        try:
            if (not isinstance(result, dict) or result.get('attempt_id') != str(attempt)
                    or result.get('termination_confirmed') is not True):
                raise ValueError('invalid execution evidence')
            data = snapshot(attempt_path(config, job_id, attempt), FILES, ARTIFACT_LIMIT)
            hashes = validate_data(data, result.get('exit_code'))
            if hashes != result.get('artifacts'):
                raise ValueError('published artifact hashes changed')
        except (OSError, ValueError, TypeError, csv.Error, OverflowError):
            raise HTTPException(409, 'result missing, unsafe or integrity check failed')
        return Response(content=data[filename], media_type='application/json' if filename.endswith('.json') else 'text/csv',
                        headers={'Content-Disposition': f'attachment; filename="{filename}"',
                                 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff'})
