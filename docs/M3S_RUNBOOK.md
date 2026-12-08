# M3S local operator runbook

Status: core automated reproduction accepted; manual follow-up commands are
code/CLI/config-path checked,not fully replayed. Authority:
[Service contract](../api/SERVICES.md), [stage matrix](M3S_TEST_MATRIX.md),
[core demo](M3S_DEMO.md). Local ARM64 Docker Desktop only; one example project,
fixed v1/v2 templates, one held Service, node workload budget2CPU/1024MiB.
No general recovery, cloud, replica manager or public gateway is supported.

## Reproduce safely from a clean isolated starting point

Prerequisites: existing `.local/api-venv` Python environment with the versions in
[ENVIRONMENT](ENVIRONMENT.md), Docker desktop-linux engine and cached accepted
statistics/PostgreSQL/Python images; Node>=22.12.0, installed web dependencies
and Google Chrome. The harness uses retained accepted baseline records to select
immutable cached images. It is not a clean-machine installer; preserve historical
runs used by `ServiceRun.postgres` and `PermissionsRun.image`. Do not delete them.
[Worker setup](../worker/README.md) and [UI installation](../web/README.md)
own dependency bootstrap. No dependency installation is performed by the demo.

Read-only preflight, repository root:

```sh
docker --context desktop-linux info --format '{{.NCPU}} {{.MemTotal}} {{.ServerVersion}}'
.local/api-venv/bin/python -m pip check
npm --prefix web ls --depth=0
```

Then run `.local/api-venv/bin/python scripts/demo_m3s.py`. This creates a fresh
synthetic DB, roles and distinct private user/agent/Worker/read-only credentials,
builds the UI, runs real Chrome and tears down its own resources. A printed
`runs/<run-id>/results.json` is the evidence locator. Failed prerequisites keep
subsequent checks NOT_RUN. Preserve first failure logs; do not overwrite a run.
Docker socket denial is an environment blocker, separate from an API failure.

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

P1-09 remains USER_PENDING. Demo/matrix delivery does not close whole M3S;
overall exit review and external/user review remain separate.

## Verification scope — 2026-12-04

[Actual independent verification report](M3S_DEMO_STAGE_TESTER.md) links the new
real Chrome/API/agent/Worker/Docker core run003130-60f32d46,exit0,8/8. Root tool
transport executed the frozen entry and the independent reviewer checked raw
results and actual screenshots. All core setup/build/migration/operation/cleanup
steps executed. CLI --help checks for api.serve,service_agent.main,worker.main
also actually exited0. Retained-environment manual restart commands and optional
extension scripts were not rerun here;paths/parameters are checked against code
and the generated private files. No historical UI run substitutes for this Demo.
