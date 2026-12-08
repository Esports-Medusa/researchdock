# ResearchDock minimal Vue 3 polling UI

Local M3 Job/scheduling views plus bounded M3S Service controls. No cloud/public
deployment, role manager or reconciliation control is added. See
[M3 UI evidence](../docs/M3_UI_ACCEPTANCE.md) and
[Service UI evidence](../docs/M3S_UI_ACCEPTANCE.md).
The API remains the authentication/ownership/state authority.

## Install and launch locally

Compatibility checked at first implementation: Node26.7.0/npm11.19.0 observed;
Vue3.5.46, Vite8.4.0 and Playwright1.65.1 resolved/installed, actual npm-generated
package-lock.json retained. Vite's recorded engine is ^20.19.0 or >=22.12.0;
Playwright >=20. This project selects Node>=22.12.0. No invented lock/resolution.
Primary references: [Vue quick start](https://vuejs.org/guide/quick-start.html),
[Vite guide](https://vite.dev/guide/),
[Playwright Chrome channels](https://playwright.dev/docs/browsers).

From the repository root:

```sh
npm --prefix web ci --cache .local/npm-cache
npm --prefix web run build
npm --prefix web test
sh scripts/verify_ui.sh
```

The last command is the real browser/API/Worker acceptance, not a static preview.
It requires existing Python3.13 project environment, local Docker desktop-linux,
retained accepted image/evidence baselines and installed Google Chrome. It does
not download another browser or touch a normal Chrome profile. Default real
Chrome runs headless; optional `UI_HEADED=1 sh scripts/verify_ui.sh` shows its
isolated browser. No Playwright trace/HAR/video contains credentials.

For manual use after an acceptance run, use its retained resources in three
terminals. Replace placeholders with safe run ID/API port in results.json
local_endpoints; keep that API port so the retained Worker URL matches:

```sh
# Terminal 1, repository root: restart only this isolated retained test DB.
docker --context desktop-linux start <ui-run-id>
.local/api-venv/bin/python -m api.serve --config .local/api-dev/<ui-run-id>/api.json --port <api-port>

# Terminal 2: loopback UI; the origin contains no credential.
RESEARCHDOCK_API_ORIGIN=http://127.0.0.1:<api-port> npm --prefix web run dev

# Terminal 3: existing one-job Worker command; repeat for further queued tasks.
.local/api-venv/bin/python -m worker.main --config .local/api-dev/<ui-run-id>/ui-worker.json
```

Open http://127.0.0.1:5173. Use runtime password input with an existing ordinary
user credential or a scheduling-read credential from that run's private config.
Inspect those local files privately; do not print/paste tokens into URLs,
commands, screenshots, environment variables or evidence. The UI does not store
tokens in local/session storage, cookies or build config. Refresh/logout requires
reentry. Private configs stay under ignored .local with restrictive permissions.
The retained registry is synthetic verifier data, not real user datasets.

## Bounded UI contract

- Ordinary view: normal authenticated submit, GET /jobs without query parameters
  or client sorting, selected detail/log/history, both owner downloads. No body-
  supplied identity. Only QUEUED/RUNNING can initiate cancel;202 applies actual
  returned CANCEL_REQUESTED and polling continues. Retry is explicit and shown
  only for first-attempt confirmed eligible failure proof under ADR-012. No
  automatic execution retry; an uncertain submit keeps body/key for user replay.
- Scheduling-read view: nodes plus an explicitly selected known job's reason.
  Each panel displays its own response observed_at; heartbeat text is DB record
  freshness, not online/readiness. ELIGIBLE means current admission conditions,
  NOT_QUEUED means left the queue; actual job_status is displayed separately.
- A serial request queue and completion-scheduled one-second polling avoid
  overlapping slow cycles. Ten-second request deadline exposes failures. Only
  current-view data is requested. Logout/identity/selection changes abort old
  work, clear relevant state and increment an epoch; every response checks its
  epoch before mutation. Unit tests also use uncancellable responses.
- Error panels retain HTTP/network error, browser last-attempt/last-success time
  and explicitly stale last-good data. Switching identity clears all old data;
  switching selected Job clears detail/log/history/reason. No cached owner data
  is used as a fallback under another identity. Errors never imply terminal state.
- Same-origin /api proxy targets only explicitly configured loopback HTTP without
  credentials/path/query. No API CORS, scheduling, lease, auth or schema changes.
  Vite preview serves the built artifact during browser acceptance; no frontend
  credential is compiled. Styling/scale/production identity remain outside scope.

## Evidence boundaries

The reproducible verifier separates fixture_steps (B preseed, trusted image/input
switches, permission fault/removal, Worker execution and capacity holder/release)
from actual browser operations. A initial submit, list/detail/log observation,
JSON/CSV downloads, same-browser identity switch, cancel/retry, node/queue reads
are page interactions. Browser-only503 injection and delayed real A log response
are explicitly test faults, not an API production-failure claim. Screenshots,
redacted operations, safe request paths/statuses, downloads/hashes and source/
build manifests are retained in ignored runs. A failed run is retained separately;
a repair requires a fresh run on the changed snapshot.

## Service view

Select the Service view and provide the existing owner credential at runtime.
Use the same loopback API/Vite startup above; the real Service agent is
continuous, unlike the one-Job Worker. Use the run-specific private
service-agent.json configuration with `python -m service_agent.main --config`
as described in service_agent/README.md. Do not publish credential contents.

From the repository root, `sh scripts/verify_service_ui.sh` runs real Chrome,
API, PostgreSQL and agent acceptance; `sh scripts/verify_service_ui_jobs.sh`
runs the existing Job/reader browser regression on the current backend.
Service target/stable/health/operation/access are independent dimensions.
A failed rollback stays failed even after later health200; use explicit STOP
and wait for cleanup/reservation release. Entry reads are explicit, not polled.
