# First local statistics Worker loop

The first local loop is accepted from user Terminal run
`researchdock-api-20261110T202610-601fb998` (eleven gates, 29 matching pre-edit
hashes); see [acceptance](../docs/M2_WORKER_ACCEPTANCE.md). The earlier image-name
failure remains preserved. Runtime was not executed in the restricted agent
session. New persistent task logs and owner downloads are implemented but need
their [focused readback verification](../api/READBACK.md); do not rerun this full
suite for unchanged competition/timeout gates.

## Unified verification

From the repository root in the working local Terminal:

```sh
sh scripts/verify_worker.sh
```

Uses the existing Python 3.13 project venv and Docker desktop-linux; installs
only the existing API dependency requirements in that venv. No Conda-base or
system installation. A new unique `runs/researchdock-api-<timestamp>-<suffix>`
directory records `kind=worker-loop`, source SHA-256 (including end-of-run drift
check), dependency/image IDs, command output/exit codes, API and independent
Worker process logs, HTTP status assertions and artifact hashes. Runtime Docker
commands have separate JSONL logs; inspect evidence omits container environment.
Return the printed results path and referenced failure logs; never private
configuration. Failed prerequisites leave subsequent gates NOT_RUN, not passed.
Failures now print the stage, exception, failing command exit/stderr path when
applicable, and sanitized traceback/process-log locations. `first_failure` keeps
the original cause separately from cleanup diagnostics. Focused verifier tests
cover naming, cleanup-cause preservation and secret redaction inside this same
entrypoint; they do not replace the Docker execution gates.

The verifier reuses the isolated database/bootstrap implementation; it does not
repeat the full M1, artifact-unit or previous API acceptance suite. It creates
only a project database, private credentials, network/volume and labeled task
containers. Migration 001 stays unchanged; migration 002 is applied separately
and ledger-checked. Existing databases and old evidence are never modified.

The normal image reuses the accepted statistics Dockerfile and pinned M1 Python
base digest. Actual task image ID is recorded. Three **test-only** fixed images
exercise exit 17, corrupt exit-0 artifacts and a sleeping deadline case; they are
explicit deployment-registry overrides inside this isolated verifier, never
request-selected images or changes to the formal statistics/benchmark code.

Required gates include independent-process success and correct output, owner
queries, failure/invalid-output rejection (including forged success reports to
the API while the lease is live), timeout and confirmed exit, two processes
released from a test barrier competing for one job, FIFO/capacity/user limits,
foreign/stale/duplicate reports, DB terminal immutability, UNKNOWN quarantine,
and persisted artifacts after owned container removal. Cloud intent remains
QUEUED. No database restart/restore claim is made.

## Execution and identity boundary

The API uses the original SELECT/INSERT-only submission role plus a separately
configured restricted control role. Ordinary user tokens cannot access control
endpoints. Worker credentials map to server-defined worker identities; a Worker
gets no database credentials. Private per-run API/control/Worker configuration
is mode 0600 under ignored `.local/api-dev/`.

This first deployment has one registered local node, two CPU/1024 MiB **job
budget** and one unresolved attempt per user. That budget is not a claim about
the host's total capacity; reserve room for Docker/control/PostgreSQL outside it.
No multi-node scheduling or Service reservations are implemented in this slice.

POST `/control/claim` locks the node, expires old leases, checks the oldest local
QUEUED job and reserves capacity/creates its attempt atomically. A blocked head
is not skipped. RUNNING and UNKNOWN both consume reservations. An attempt has
its own ID, ownership token and 30-second DB-clock lease; heartbeat every five
seconds. One attempt per job is enforced until a later reconciliation/retry
design. No automatically resumed attempt and no exactly-once guarantee.

The independent Worker runs one claim per process with fixed image ID, registered
dataset SHA-256 and fixed statistics command. It uses nonroot UID/GID, no network,
read-only root/input, dropped capabilities, PID/CPU/memory limits and isolated
`job_id/attempt_id` output paths. API-supplied user data cannot select commands,
images or host paths. Worker config is trusted operator configuration.

Control transactions end before Docker execution or filesystem validation. For
terminal publication the API independently inspects the owned container/image,
mounts and stopped state. SUCCEEDED additionally requires observed exit 0 and
the existing strict artifact validator. TIMED_OUT needs confirmed nonzero exit
and elapsed Docker start/finish timestamps meeting the requested deadline. The
attempt is fenced again in the final DB transaction. Duplicate terminal reports
return 409 and cannot rewrite the result. Rejected ownership reports are audited
without tokens. GET returns result hashes/exit/image only to the job owner.

API calls expire lost leases to persisted UNKNOWN. No background sweeper is
provided: expiry becomes visible on the next claim/heartbeat/report/owner query.
Lost communication or uncertain launch/stop/report retains the attempt and its
reservation. Manual reconciliation is deliberately deferred; do not clear the
reservation or rerun a job merely because a process disappeared. The verifier
uses bounded privileged lease-expiration injection only in its own database.

2026-11-26 update: explicit local administrator reconciliation is now available
under [the bounded contract](../api/RECONCILIATION.md), with
[one-scenario acceptance](../docs/M3_RECONCILIATION_ACCEPTANCE.md). This supersedes
the preceding manual-reconciliation deferral only. UNKNOWN still consumes
capacity until verified, audited publication; this adds no retry or automatic
recovery. Worker lease/report rules remain unchanged.

## Retention and next boundary

Normal Worker execution retains stopped containers for diagnosis; the verifier
removes only its labeled task containers after confirming stop, and checks that
successful artifacts remain valid. It stops its API/Worker/database processes
and retains DB volume/network, artifacts, private configs and built image IDs.
Never use global prune. A failure to confirm cleanup fails the run.

The optional development API launch is in [API runbook](../api/README.md); Worker
configs generated by verification contain that run's original ephemeral API URL.
Before manual reuse, the operator must align the private Worker URL with the
new loopback API port. Run a configured Worker with:

```sh
.local/api-venv/bin/python -m worker.main --config <private-worker-config>
```

Owner log/download gates are accepted in [M2](../docs/M2_ACCEPTANCE.md).
The [cancellation baseline](../docs/M3_CANCELLATION_ACCEPTANCE.md) passed in user Terminal. Subsequent [review repairs](../docs/M2_M3_REVIEW.md) remain Not run.
Retries, UNKNOWN reconciliation/node recovery and production authentication remain
deferred. No Service/UI/cloud or model evaluation. P1-09 learning is
pending and does not block this authorized engineering slice.

2026-11-30 correction: [one bounded statistics retry](../api/RETRY.md) is now
accepted with [current evidence](../docs/M3_RETRY_ACCEPTANCE.md), including the
shared reconciliation regression. It supersedes the earlier one-attempt/retry
deferral only for this policy: owner request, verified first output-permission
failure, at most two executions. Requeue reserves nothing; normal claim creates
independent attempt 2. Old attempts remain terminal, UNKNOWN remains quarantined,
and general recovery/production authentication are still separate work.
