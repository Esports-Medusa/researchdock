# M3 local same-Job demo

Run from the repository root. Requires the existing project Python environment,
Docker Desktop desktop-linux context with accepted cached immutable task/fault/
PostgreSQL images, installed Google Chrome, and web dependencies. No cloud,
normal browser profile, old UI database or old evidence directory is used.

## Prepare, start, execute, clean up

```sh
# Existing dependencies; install only if missing, using the real lockfile.
npm --prefix web ls --depth=0
# If missing: npm --prefix web ci --cache .local/npm-cache
# One command builds, generates fresh private configs/data, migrates a new DB,
# starts API/UI, performs the visible Chrome demo, then stops owned processes.
sh scripts/demo_m3.sh
# Optional unattended equivalent, still real installed Chrome:
# UI_HEADED=0 sh scripts/demo_m3.sh
```

The command prints its new runs/<run-id>/results.json. Configuration is generated
at .local/api-dev/<run-id> with private permissions. Never print credentials or
put them in commands/URLs. A and scheduling-reader credentials are supplied to
the page password field at runtime through private browser configuration.
Database, volume, private configs, downloads and evidence remain after automatic
owned-only cleanup; no prune or deletion. The original UI run remains unchanged.

## Operator narration / page checklist

1. **Fixture:** new synthetic m3-demo input (2,6,10); B owns a live holder using
   the local node's 2 CPU/1024 MiB. Heartbeats preserve its lease.
2. **Chrome page:** A connects, sees an empty own list, submits statistics/v1.
   Read the returned job_id and QUEUED detail. All following steps use this ID.
3. **Fixture:** invoke a real one-shot Worker: capacity denial returns IDLE,
   with no attempt. This process has exited; it will not wake after release.
4. **Chrome page:** switch to scheduling-read identity, enter that job_id.
   Show 2/2 CPU,1024/1024 MiB,NODE_CAPACITY and each panel's own observed_at.
   Contact text describes DB heartbeat freshness, not Engine readiness.
5. **Fixture:** confirm holder container exit and publish it through the API;
   capacity becomes zero. **Page:** current reason becomes ELIGIBLE while the
   job is still QUEUED. Eligible does not mean claimed.
6. **Page:** switch back to A/select the same job. **Fixture:** explicitly start
   a new Worker invocation. It claims/runs one job and exits. Additional queued
   jobs always require additional invocations; worker.main is not a daemon.
7. **Page:** automatic polling reaches SUCCEEDED; RUNNING can occur between
   polls. Inspect complete log metadata (empty stdout is valid). Download both
   JSON and CSV; expected group m3-demo,count3,mean6,min2,max10.
8. **Page:** reader checks the same job: NOT_QUEUED,actual SUCCEEDED,zero reserved.

Browser operation/response records and screenshots distinguish page actions from
fixture IPC. No manual refresh, mocked API or fabricated transient UI states.
No M3 video requirement exists in PLAN/Phase03; recording is not enabled because
runtime credential entry is involved. This is an automated visible demonstration,
not a claim that a human has signed off.

## Restart the newly generated environment for inspection

Use only the new run ID and recorded API port (local_endpoints in results.json):

```sh
# Terminal 1
docker --context desktop-linux start <run-id>
.local/api-venv/bin/python -m api.serve --config .local/api-dev/<run-id>/api.json --port <api-port>
# Terminal 2
RESEARCHDOCK_API_ORIGIN=http://127.0.0.1:<api-port> npm --prefix web run dev
# Terminal 3: one job per invocation, repeat explicitly when necessary
.local/api-venv/bin/python -m worker.main --config .local/api-dev/<run-id>/demo-worker.json
# Stop these foreground API/UI processes with Ctrl-C, then stop only this DB:
docker --context desktop-linux stop <run-id>
```

This restart inspects retained independent data; a new complete capacity demo
requires rerunning demo_m3.sh, which generates another isolated run. Do not reuse
the previous UI acceptance DB or remove any prior run. Stage evidence and source
applicability belong to M3_TEST_MATRIX and M3_EXIT_REVIEW.

## Executed evidence — 2026-12-01

Final: runs/researchdock-api-20261201T154304-84a78c26/results.json,
8 passed,0 failed,0 not run;7 visible installed-Chrome assertions and4 frontend
tests passed. Actual job a41fbd82-03c2-4559-bd6b-f17762ba0c0c,
attempt0003c42f-3b19-4932-b632-70a456c6a363,ordinal1.
DOM timeline actually observed QUEUED,RUNNING,SUCCEEDED; reader NODE_CAPACITY,
ELIGIBLE,NOT_QUEUED/SUCCEEDED. Screenshots01–05, demo-browser-results.json,
demo-summary.json/csv, fixture_steps, two Worker logs and API generations retain
correlated evidence. Node time07:43:15.098117Z and reason time07:43:15.114425Z
are separate responses, not one combined snapshot. Browser timestamps are UTC;
run process times also carry explicit +08:00 offsets.

Darwin25.5.0/arm64,installed Chrome158.0.8127.88,real local PostgreSQL16 and
accepted immutable ARM64 images. New input mean6 differs from old UI mean3/12.
Old UI evidence153 files/tree SHA256 unchanged before/after; old DB never started.
Cleanup confirmed both new/old UI databases stopped and no current owned running
container; configs, data volumes and networks retained. Source/build/download/
credential audit is exit-source-audit.json. Five screenshots visually inspected
for the primary queued/diagnosis/success paths through saved browser artifacts;
no credential trace/video/HAR. No human signoff is claimed.

Preserved first demo154125-1e67f619 failed creating a new network because automatic
address pools were exhausted (2 passed,1 blocked,5 not run). The final harness
inspects existing IPAM and assigns only its new network a free explicit /28;
this run10.203.0.0/28. No prune/global daemon changes or reuse of the old UI DB.
