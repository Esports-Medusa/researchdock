"""Owner-scoped durable submission and lookup; never executes jobs."""
import hmac
import json
import os
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import JSONResponse
import psycopg
from psycopg.types.json import Jsonb

FIELDS = {"template", "version", "dataset_id", "parameters", "environment", "cpu", "memory_mb", "time_limit_s"}


def validate_submission(body, key):
    if key is None or not 1 <= len(key) <= 128 or not key.strip() or any(not 32 <= ord(c) <= 126 for c in key):
        raise HTTPException(422, "invalid Idempotency-Key")
    if set(body) != FIELDS:
        raise HTTPException(422, "missing or extra fields")
    for field, expected in (("template", "statistics"), ("version", "v1"), ("dataset_id", "synthetic-v1"), ("parameters", {})):
        if body[field] != expected:
            raise HTTPException(422, f"invalid {field}")
    if body["environment"] not in ("local", "cloud"):
        raise HTTPException(422, "invalid environment")
    for field, low, high in (("cpu", 1, 2), ("memory_mb", 128, 1024), ("time_limit_s", 1, 300)):
        if type(body[field]) is not int or not low <= body[field] <= high:
            raise HTTPException(422, f"invalid {field}")


def representation(row):
    return {"id": str(row[0]), "status": row[1], "request": row[2]}


def create_app():
    dsn = os.environ["RESEARCHDOCK_DATABASE_URL"]
    tokens = json.loads(os.environ["RESEARCHDOCK_DEV_TOKENS"])
    if (not isinstance(tokens, dict) or len(tokens) < 2
            or any(not isinstance(token, str) or len(token) < 32 or not token.isascii()
                   or not isinstance(owner, str) or not owner for token, owner in tokens.items())):
        raise ValueError("at least two configured development credentials required")
    app = FastAPI(title="ResearchDock local Job submission", docs_url=None, redoc_url=None)

    def principal(authorization: str | None = Header(default=None)):
        scheme, _, credential = (authorization or "").partition(" ")
        if scheme.lower() == "bearer" and credential.isascii():
            for token, owner in tokens.items():
                if hmac.compare_digest(credential, token):
                    return owner
        raise HTTPException(401, "authentication required", headers={"WWW-Authenticate": "Bearer"})

    def database():
        # Read committed allows the post-conflict SELECT to see the winner's commit.
        with psycopg.connect(dsn, autocommit=True, connect_timeout=5,
                             options="-c statement_timeout=10000 -c lock_timeout=5000") as conn:
            yield conn

    from api.control import install
    refresh = install(app, principal)
    from api.services import install as install_services
    install_services(app, principal)

    @app.exception_handler(psycopg.Error)
    async def database_error(request, exc):
        # Do not expose DSNs, SQL, credentials or another user's stored request.
        return JSONResponse(status_code=503, content={"detail": "database operation unavailable"})

    @app.post("/jobs")
    def submit(body: dict, response: Response, owner=Depends(principal),
               conn=Depends(database), idempotency_key: str | None = Header(default=None)):
        validate_submission(body, idempotency_key)
        with conn.transaction():
            row = conn.execute(
                "INSERT INTO researchdock.jobs(id,user_id,idempotency_key,request) "
                "VALUES (%s,%s,%s,%s) ON CONFLICT (user_id,idempotency_key) DO NOTHING "
                "RETURNING id,status,request", (uuid4(), owner, idempotency_key, Jsonb(body))).fetchone()
            created = row is not None
            if not created:
                row = conn.execute("SELECT id,status,request FROM researchdock.jobs "
                                   "WHERE user_id=%s AND idempotency_key=%s", (owner, idempotency_key)).fetchone()
                if row is None:
                    raise HTTPException(503, "concurrent record unavailable")
                if row[2] != body:
                    raise HTTPException(409, "Idempotency-Key content conflict")
        response.status_code = 201 if created else 200
        return representation(row)

    @app.get("/jobs")
    def list_jobs(request: Request, owner=Depends(principal), conn=Depends(database)):
        if request.query_params:
            raise HTTPException(422, "query parameters are not supported")
        if refresh:
            refresh()
        rows = conn.execute("SELECT id,status,request FROM researchdock.jobs WHERE user_id=%s "
                            "ORDER BY created_at ASC,id ASC", (owner,)).fetchall()
        return {"jobs": [representation(row) for row in rows]}

    @app.get("/jobs/{job_id}")
    def retrieve(job_id: UUID, owner=Depends(principal), conn=Depends(database)):
        if refresh:
            refresh()
        row = conn.execute("SELECT id,status,request,result FROM researchdock.jobs WHERE id=%s AND user_id=%s",
                           (job_id, owner)).fetchone()
        if row is None:
            raise HTTPException(404, "job not found")
        result = representation(row)
        if row[3] is not None:
            result['result'] = row[3]
        return result

    from api.readback import install as install_readback
    install_readback(app, principal, database)
    return app
