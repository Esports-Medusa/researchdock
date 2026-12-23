# M3S local operator runbook

Use the [Service contract](../api/SERVICES.md), [stage matrix](M3S_TEST_MATRIX.md)
and [core demo](M3S_DEMO.md) together. The supported setup uses one example
project, fixed v1/v2 templates, one held Service and a 2 CPU / 1024 MiB
workload budget. See [current status](STATUS.md) for acceptance boundaries.

## Reproduce safely from a clean isolated starting point

Start from a new working directory containing the reviewed source and the
[statistics inputs](../tests/fixtures/statistics/). A Git checkout is optional.
No previous run, private config, benchmark seed or prebuilt workload is needed.
Run commands from that directory. Use a trusted ARM64 Mac, Python 3.13
(`python3.13`), Node >=22.12.0 and npm. Keep Python assertions enabled.
Integrated checks need permission to use the local `desktop-linux` Unix socket,
loopback ports, mounts and free Docker subnets. The demo needs installed Google
Chrome. Allow room for the database, Engine, build cache and retained evidence
in addition to the workload budget. Run one integration at a time.

```sh
sh scripts/local_delivery.sh setup
sh scripts/local_delivery.sh quick
docker --context desktop-linux info --format '{{.NCPU}} {{.MemTotal}} {{.ServerVersion}}'
sh scripts/local_delivery.sh demo
```

Setup installs [constrained Python packages](../api/local-constraints.txt)
in `.local/api-venv` and runs `npm ci` from the web lockfile if dependencies
are absent. It validates existing environments without deleting them. Use a
fresh directory to test a clean install. Package download may require network
access. Quick runs dependency checks and the Python and Node suites.

The [image resolver](../scripts/local_images.py) inspects the registered
PostgreSQL and [Python](../scripts/verify_worker.py) digests for linux/arm64.
Only a cache miss permits pulling that digest. A mismatched identity, unavailable
Engine or unexpected platform stops the check. Each run uses a unique local
base tag and builds the statistics and required HTTP images from source with
build networking disabled. Inspect `base_images` and workload IDs in the result.
A cached build can reuse layers. See [observed setup](ENVIRONMENT.md#local-delivery--2026-12-23).

Each integration starts fresh PostgreSQL, applies migrations and grants scoped
roles, generates private synthetic credentials and starts the API on loopback.
The demo launches the agent without preassigned work and uses a fresh Chrome
profile. Fault checks may deliberately preassign a real API lease to synchronize
probes. The following commands are separate checks for a compatible local runner.

| Argument to `sh scripts/local_delivery.sh` | Scope |
| --- | --- |
| `demo` | Vue build, real Chrome Service actions, Job API fixtures, Worker, four downloads and teardown |
| `lifecycle` | Stale probes, startup inventory, failed switches, explicit restart, cleanup deadline and deferred proof |
| `identity-start` | Replace the name before START and verify both original and replacement stay unstarted |
| `identity-cleanup` | Obstruct proof after removal while renewing the lease, then reject a late replay |
| `permissions` | Service identity matrix and direct pre-teardown reservation count |
| `queue` | Job precedence and STOP/DELETE before a Service claim |
| `update` | Healthy stop-first update, exact absence, readmission and fresh probes |
| `mixed` | One fixed mixed workload round with HTTP traces and a separate sentinel |
| `service` | Service lifecycle, ownership, command fencing, faults and intentional observer-loss quarantine |

Every invocation exits nonzero on failure and prints a result location for
integrations that started. Inspect `runs/<run-id>/results.json` and the first
failed gate. Preserve the first failure. Classify socket or package access
separately from application failures. Keep `.local/api-dev/<run-id>/` private.
Each integration retains its stopped database container, volume, network,
local image tags, artifacts and diagnostics for review. A retained database
can include an intentionally quarantined reservation even after fixture teardown.
Never publish these directories or apply global pruning. The older standalone
Job scripts may still rely on historical evidence. Preserve those records.

Use matching API and agent versions for the [creation handshake](../api/SERVICES.md#creation-identity-and-cleanup-proof-timeout).
Each identity check uses its own fresh environment and deliberately retains
one database reservation. Confirm `sentinel_removed`, `identity_events` and
`final_service_held` in its results. For the cleanup case, compare the
deadline, lease samples and rejected report count. If identity is uncertain,
preserve the evidence and never remove a container by name.

## Manual follow-up on a retained synthetic demo environment

After a completed run, API/agent/UI are stopped; its isolated DB and private
configuration remain. Use its actual recorded API port, not a guessed port.
Replace `<run-id>` and `<api-port>` below with the run's `results.json` values.
Each command runs from repository root in a separate terminal:

```sh
docker --context desktop-linux start <run-id>
.local/api-venv/bin/python -m api.serve --config .local/api-dev/<run-id>/api.json --port <api-port>
```

```sh
.local/api-venv/bin/python -m service_agent.main --config .local/api-dev/<run-id>/service-agent.json
```

```sh
RESEARCHDOCK_API_ORIGIN=http://127.0.0.1:<api-port> npm --prefix web run dev
```

```sh
.local/api-venv/bin/python -m worker.main --config .local/api-dev/<run-id>/demo-worker.json
```

Worker processes claim one Job and exit; explicitly repeat for another Job.
API port must remain the recorded one because agent/Worker configuration binds
that origin. Open the local Vite URL printed by the command. Inspect private
credential configuration locally, enter ordinary A in the runtime password input
and choose Service mode. Do not print tokens, paste them into URLs/commands,
commit private files or capture credentials in screenshots. Agent/Worker/read/
reconciliation capabilities are disjoint and do not grant Service owner rights.

Deploy via the fixed Service form (project example/environment test/target local,
v1,1CPU/256MiB,approved service-a message). Select its own list row. Inspect
desired,observed,health and current/history operation fields separately. Use the
page's controlled HTTP read and captured logs. START on confirmed STOPPED creates
a new runtime; STOP/DELETE acceptance is not proof of exit or released capacity.
Wait for STOPPED/DELETED,SUCCEEDED and held=false. Deleted own records remain
visible; other users get404. API paths and exact bodies are in the contract's
public API table; no user URL/image/path/port injection is supported.

For capacity competition, submit a local statistics Job through Job mode or the
core harness. Node/read-only mode exposes `/admin/nodes` and a known Job's
`/admin/jobs/{id}/queue-reason`. NODE_CAPACITY is a current admission explanation,
not a failed Job. Service1CPU prevents a2CPU Job claim on a2CPU node. Job strict
FIFO/user_limit1 still apply. STOP/DELETE bypass new-capacity waiting to clean up.

## Diagnosis and supported actions

- Check `results.json` checks/failure/commands and referenced stdout/stderr;
  `api-*.log`, `agent-events.jsonl`, `service-docker.jsonl`, Worker logs and
  `control-docker.jsonl` retain the actual local execution trace. Never dump a
  complete environment or raw Docker inspect configuration into shared logs.
- Inspect only named resources: `docker --context desktop-linux ps -a --filter label=researchdock.deployment=<run-id>`.
  DB logs: `docker --context desktop-linux logs <run-id>`.
  Use Service detail observation timestamps and stale flag; API acceptance or a
  running Docker container alone is not health/readiness. Log capture is bounded
  and asynchronous; empty/old snapshots are possible and must retain their times.
- Healthy v1 UPDATE accepts allowlisted v2/configuration only; it closes access,
  cleans old runtime, re-enters capacity admission and needs two fresh probes.
  Explicit ROLLBACK selects previous stable, not last stable. Null previous409
  is refusal before execution. Image rollback does not restore data.
- An accepted UPDATE/ROLLBACK health failure retains its operation failure and
  allocation; later healthy observations cannot revive it. Diagnose and use
  explicit owner STOP, wait for exact cleanup proof, then an allowed new START.
  Do not confuse HTTP health failure with unknown Engine/control contact.
- Agent restart adoption is only completed,pinned,successful local v1 DEPLOY with
  exact original identity and paired completed commands. Agent startup performs
  bounded inventory/recover; fresh epoch/probes are required, no CREATE/START
  replay. Missing/mismatched resources,unknown commands,unfinished operations,
  UPDATE/ROLLBACK adoption and generic host/database recovery are unsupported.
- UNKNOWN/stale observations retain reservations. Restore actual Engine/agent
  contact and inspect scoped evidence; owner STOP/DELETE can record intent, but
  cannot promise cleanup while execution is uncertain. Existing Job manual
  reconciliation is separate and grants no generic Service repair privilege.

- After a gap longer than 15 seconds, wait for two new consecutive successes
  even if the original lease is live. A successful START on a different revision
  moves the former stable revision into the rollback slot. A same-revision START
  preserves that slot.
- On `inventory_error`, check control access. On `inventory_no_expired_candidates`
  after a known observer loss, verify natural expiry and explicitly restart for
  another inventory. An early process does not poll for adoption.
- On `cleanup_report_deferred`, inspect the operation, runtime and lease. A live
  agent can resend pending proof for the same authority without another removal.
  Loss of the process or authority cannot justify releasing capacity. Never
  treat a missing resource or an expired operation as proof of cleanup.

## Cleanup

Prefer owner STOP/DELETE and wait for confirmed proof; the core harness also
removes only its deployment's labeled fixture resources and stops its processes.
Retained DB/artifacts are diagnostic records, not active Service capacity. For a
manual follow-up, finish all owned Jobs/Service operations first, terminate only
those terminal API/agent/Vite processes, then stop the named DB:
`docker --context desktop-linux stop <run-id>`.
Do not edit DB state, delete reservations, force-terminalize UNKNOWN work,
prune Docker globally, delete historical evidence or touch unrelated workloads.
If proof cannot be established, retain UNKNOWN/capacity and record the blocker.

See [formal engineering signoff](M3S_EXIT_REVIEW.md#formal-engineering-signoff--2026-12-08) and [learning status](STATUS.md).

## Verification scope — 2026-12-04

[Actual independent verification report](M3S_DEMO_STAGE_TESTER.md) links the new
real Chrome/API/agent/Worker/Docker core run003130-60f32d46,exit0,8/8. Root tool
transport executed the frozen entry and the independent reviewer checked raw
results and actual screenshots. All core setup/build/migration/operation/cleanup
steps executed. CLI --help checks for api.serve,service_agent.main,worker.main
also actually exited0. Retained-environment manual restart commands and optional
extension scripts were not rerun here;paths/parameters are checked against code
and the generated private files. No historical UI run substitutes for this Demo.
