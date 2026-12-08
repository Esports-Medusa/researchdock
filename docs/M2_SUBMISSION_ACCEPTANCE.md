# M2 submission/query acceptance — user local Terminal

Reviewed on 2026-11-07. Evidence: local ignored run
`runs/researchdock-api-20261106T230914-62da0b7d/results.json`.
Execution source is the user's Terminal, not the agent session.

- All nine required gates PASSED. All nine recorded SHA-256 source hashes
  matched the files **before this Worker increment**. All 30 command output
  files exist; 15 commands returned 0. Reviewed dependency/image/stop outputs,
  both API startup/shutdown logs, 11 DB rejection records and 63 HTTP checks.
- Applied `001_jobs.sql`; reapplication was empty, checksum drift rejected.
  PostgreSQL uniqueness, principal FK, request/resource/key/status constraints
  and SELECT/INSERT-only submission-role restrictions were exercised.
- HTTP submission, replay/conflict, concurrent idempotency, input validation and
  owner-only lookup passed. Submission persists QUEUED; it does not execute work.
- Confirmed API process termination and restart with a different PID preserved
  the same job, request and key behavior. PostgreSQL remained running:
  **database restart/crash/restore recovery was not tested**.
- Project PostgreSQL container was stopped and data retained. No other database
  or Postgres.app instance was used. Earlier run evidence remains unchanged.

Observed environment: PostgreSQL 16.15, linux/arm64, image
`postgres@sha256:5264710be20f409750ac6dc4e5706dcef929c87e241605463f0f9aefa932a8d9`;
FastAPI 0.162.0, Pydantic 2.14.3, psycopg 3.3.8, Uvicorn 0.54.0.

This accepts the submission/query slice at that source snapshot. The subsequent
Worker increment changes API retrieval/startup and migration discovery, adds
migration 002, control endpoints and execution code. Those changes need their
own verification; this record does not retroactively certify them. No repeat of
the unaffected M1/P2-01 or full submission suite is requested. M2 as a whole and
P1-09 understanding remain incomplete.
