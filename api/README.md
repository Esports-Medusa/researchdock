# Local durable Job submission — M2 increment

Original submission slice accepted from [user Terminal evidence](../docs/M2_SUBMISSION_ACCEPTANCE.md);
runtime **Not run in the agent session**. P2-01 artifact tests have
separate user-reported passing evidence and are not rerun by this entrypoint.
Phase 02 has no next assigned task number: this is the user's explicitly
authorized M2 submission/query slice, not an invented P2-02 completion.

## Original submission acceptance entrypoint

The following suite already passed; do not repeat it for the current Worker
increment. Use [the Worker entrypoint](../worker/README.md) for that new scope.

From the repository root in the working local Terminal:

```sh
sh scripts/verify_api.sh
```

Requires the existing Python 3.13 and local Docker `desktop-linux` context.
Creates `.local/api-venv`; dependency installation stays there, never Conda base.
The declared version ranges in `requirements.txt` are resolution constraints,
not a fabricated lockfile. The run records pip resolution/check/freeze and actual
versions; observed versions are in the acceptance record. No M1 or P2-01 rerun.

Each execution creates unique `runs/researchdock-api-<time>-<suffix>/` evidence
and `.local/api-dev/<same-id>/` private configuration (mode 0600 files).
The runner refuses tracked raw/local artifacts, records source hashes, commands,
stdout/stderr/exit codes, HTTP assertions, SQLSTATE rejection evidence, process
PIDs/termination and restart persistence. Secrets/Authorization headers are not
logged; private endpoint/config values are omitted or redacted. Return the
printed `results.json` and referenced failure logs. Bootstrap failure before
that file exists must be returned as Terminal output. Any failed required gate
prevents PASSED; skipped later checks are not evidence of success.

## Database ownership and retention

The runner pulls official `postgres:16-bookworm` for linux/arm64 and records the
actual digest/image ID/version. It creates a uniquely labeled container, network
and named volume, maps a random **127.0.0.1-only** port, and connects exclusively to
that new `researchdock` database. It never connects to Postgres.app, port 5432 on
the host by assumption, or another project. Each new run is a clean independent
development database. There is no global prune, shared schema reset or data deletion.

Migrations are transactional, serialized with a PostgreSQL advisory lock and
recorded with SHA-256. Repeat application is a no-op; altered/unknown applied
migrations are rejected. The migration administrator owns schema changes.
`researchdock_app` is a separate non-superuser role with only schema usage,
job SELECT/INSERT and identity-sequence usage. No runtime UPDATE/DELETE/DDL is
granted to that role. PostgreSQL enforces owner foreign keys, per-user key
uniqueness and registered request/resource constraints. Migration 002 adds
attempts, allowed lifecycle states and terminal immutability; a separate control
role handles state updates. The original migration remains unchanged.

On completion/failure, the runner terminates only its API processes and stops
its labeled database container, confirming it is not running. The container,
named volume, network and credentials are **retained** for inspection/reuse, not removed.
If cleanup cannot be confirmed, the run fails. This consumes local disk; inspect
the exact recorded resources before any later authorized cleanup.

For development reuse (replace `<run-id>` with the actual recorded name):

```sh
docker --context desktop-linux start <run-id>
.local/api-venv/bin/python -m api.serve --config .local/api-dev/<run-id>/api.json
```

The server binds only 127.0.0.1:8000. The database keeps its assigned port after
stop/start. Private `api.json` contains the per-run credentials; do not paste it
into chat, logs or tracked files. This explicit development start is optional,
not needed for the unified acceptance command. No public deployment or complete
authentication product is provided.

## API contract

Trusted development identity comes from a server-configured random bearer-token
mapping to synthetic `user-a`/`user-b`. No body identity or X-User-Id is trusted.
Unauthenticated/invalid-token requests receive 401; request-body `user_id` is an
extra field and receives 422. This is a bounded local development adapter; token
distribution/rotation, project membership and production authentication remain
future work. The API runtime is trusted to enforce ownership; DB credentials
must never be given to untrusted clients.

`POST /jobs` requires `Idempotency-Key`: 1–128 printable ASCII characters, not
blank, and exactly this body:

```json
{"template":"statistics","version":"v1","dataset_id":"synthetic-v1","parameters":{},"environment":"local","cpu":1,"memory_mb":256,"time_limit_s":60}
```

The allowlisted environment is local/cloud; recording cloud intent does not
create resources or execute anything. CPU integers 1–2, memory integers
128–1024 MiB, time integers 1–300 seconds; booleans, floats/string coercions,
missing/extra fields, other templates/versions/datasets and nonempty parameters
are rejected with 422. All accepted fields participate in equivalence, ignoring
JSON key ordering.

First submission returns 201 with exactly `id` (UUID), `status="QUEUED"`, and
`request`. Same user/key/content returns 200 with the original record. Changed
content under that user/key returns 409. Other users can reuse the same key but
receive independent IDs. The transaction commits before a success response;
PostgreSQL uniqueness handles concurrent duplicates, not an in-memory lock.

`GET /jobs/{id}` returns the same representation to its owner (200), 404 for
foreign/nonexistent UUIDs, 422 for malformed UUIDs, and 401 without identity.
Database availability errors return 503 without SQL/credential details.
QUEUED means saved only. The new optional [Worker control plane](../worker/README.md)
adds execution independently of submission. Owner GET responses include `result`
when terminal evidence exists (attempt ID, image, exit/termination and success
artifact hashes). Owner logs/downloads are accepted; see [readback](READBACK.md).
The new [cancellation increment](CANCELLATION.md) is implemented with runtime verification pending.

## Acceptance scope and stop point

The runner exercises real PostgreSQL migrations twice, rejects migration hash
drift, directly tests uniqueness/FK/request/key/status constraints and runtime
write restrictions, then uses actual HTTP against a separate API process.
Coverage includes legal/illegal requests, normalized replay/conflicts, two-user
ownership, forged identity, concurrent same/different-content submissions and
post-error recovery. Finally it terminates the API, starts a different process
against the same DB, fetches the prior job unchanged, repeats its key and checks
foreign denial. The database remains running during API restart: this tests API
restart durability, not database crash/backup recovery.

The original nine gates are accepted at their recorded source snapshot; API
retrieval/startup and migration discovery now also support the new Worker slice.
Those changes remain runtime Not run until its separate evidence is reviewed.

Later accepted increments are separate from that historical preparation:
[bounded retry and attempt history](RETRY.md) have
[current acceptance](../docs/M3_RETRY_ACCEPTANCE.md), including shared manual
reconciliation regression. No automatic retry or mutable submission request is
introduced; the two-attempt limit applies only to the documented failure policy.

## Owner Job list (M3)

`GET /jobs` uses exactly the same trusted ordinary-user authentication as submit
and detail. The server binds `user_id` from that authenticated principal; callers
cannot choose an owner. Empty ownership returns200 `{"jobs":[]}`. Otherwise:

```json
{"jobs":[{"id":"<job UUID>","status":"QUEUED","request":{"template":"statistics","version":"v1","dataset_id":"synthetic-v1","parameters":{},"environment":"local","cpu":1,"memory_mb":256,"time_limit_s":60}}]}
```

Every entry reuses the existing submission representation: exactly `id`, `status`
and canonical `request`; no result/log/artifact/credential fields. Include all
of that user's states and both explicit local/cloud intents. Stable oldest-first
order is `created_at ASC, id ASC`; the UUID breaks timestamp ties. Retry moves
FIFO queue_order but does not reorder the list's immutable creation keys.
No previous list/pagination contract existed. This minimal local-M3 interface
returns all owned rows, without pagination or filters; any query parameter
(including owner/user_id, limit/offset) receives422 after authentication rather
than being silently ignored. Large-list pagination remains future work, not a
scalability claim. Lease refresh follows the existing detail-read behavior.

Missing/invalid identity, Worker credentials and the reconciliation-only admin
credential receive401 under the ordinary-user contract. Reconciliation authority
alone grants no list access. This does not change foreign-object404 or admin
reconciliation403 semantics. Verify with `sh scripts/verify_permissions.sh`;
actual evidence belongs to the M3 permission acceptance record.


## Separate local Service contract

The accepted finite Job API remains separate from the [M3S Service API](SERVICES.md).
Its first fixed v1 local slice now has [independent runtime evidence](../docs/M3S_FIRST_ACCEPTANCE.md).
Service routes are enabled only with explicit trusted Service configuration;
Job-only verifier configurations grant no Service capability. No Service update/
rollback,UI or generic recovery acceptance follows from the Job API evidence.
