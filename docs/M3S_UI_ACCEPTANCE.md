# M3S minimum Service polling UI

Status: **minimum Service polling UI independently accepted**. M3S stays IN_PROGRESS.
Authority: [exit review](M3S_EXIT_REVIEW.md), [Service contract](../api/SERVICES.md).

## Scope and reproducible entry

```sh
npm --prefix web test
npm --prefix web run build
sh scripts/verify_service_ui.sh
sh scripts/verify_service_ui_jobs.sh
```

Uses installed Chrome, existing project Python environment and cached fixed
images, isolated PostgreSQL/API/agent and built Vue preview. No browser download,
public listener, credential persistence or trace/HAR/video. Each real execution
creates its own retained run and private configuration. Failure records remain.

The Service view offers fixed v1 deploy, own server-order list, selected status,
logs, operation history and explicit controlled-entry read; start/stop/delete,
fixed-v2 update and previous-stable rollback use existing owner APIs. No automatic
retry/recovery. Uncertain mutations retain their original private key/body for
explicit replay. Polling is serial, completion-scheduled and identity/selection
fenced. Health, target/observed/stable versions, immutable operation outcome and
current access readiness are distinct, with separate snapshot/sample/probe times.

Additive owner snapshot `stable_revisions` exposes only revision_id/version for
last/previous pointers. No mutation, admission, schema or agent logic changed.
All existing IDs and raw operation results remain authoritative.

## Fixture versus page

Fixtures seed B's distinct stopped Service, start the real agent, hold exact
probe/cleanup windows and signal only the new rollback runtime's real /healthz
503 then200. Product startup deadline, leases and readiness thresholds are intact.
Page actions deploy A, stop/start, healthy update, accepted rollback, controlled
entry reads, failure observation, STOP cleanup, delete and identity switches.
B's page positive access and bidirectional other-owner404 use real API objects.
A delayed genuine log response verifies identity fencing; no mock backend health.

Browser evidence includes sanitized request paths/statuses, timestamped actions,
assertions and screenshots. Ledger evidence connects failed operation, subsequent
real health200, still-closed route and exact STOP release; credentials are scanned
out of run evidence and compiled assets. The separate Job/reader regression
executes the original browser workflow with current backend attribution, rather
than asserting the long-obsolete pre-Service backend hash.

## Boundaries

This is not a Service load/demo gate or a complete per-API permissions signoff.
Other interrupted-version recovery windows remain unverified within the existing
conservative contract. Historical66 and later21 remain separately linked evidence,
not fresh executions. P1-09 awaits the user's answers.

## Final executed acceptance — 2026-12-03

[Independent execution and source/evidence audit](M3S_UI_STAGE_TESTER.md).

| Entry | Retained run under runs/ | Passed / failed / not run | Shell exit |
| --- | --- | --- | --- |
| verify_service_ui.sh | researchdock-api-20261203T014711-cdebdf41 | 8 / 0 / 0; Chrome13 assertions | 0 |
| verify_service.sh core | researchdock-api-20261203T014933-55fe8e73 | 14 / 0 / 0 | Combined0 |
| verify_service.sh queue | researchdock-api-20261203T015237-a7674a97 | 6 / 0 / 0 | Combined0 |
| verify_service_ui_jobs.sh | researchdock-api-20261203T015254-fcab98b9 | 8 / 0 / 0; Chrome10 assertions | 0 |

Final independent total36/0/0;145-file final freeze unchanged. Installed Chrome
158.0.8127.91, actual API/PG/agent/Worker and fixed images were used. Existing
Service Python units and frontend7 units passed within the real entries; they
are not added to gate counts. Current UI and queue runs finish at zero; core14
intentionally retains its UNKNOWN negative-case allocation in the isolated DB.

Service6b1b7dd6-45ad-4f05-af3b-f7718646e1bb, ROLLBACK
52b90564-1ecd-4b95-9280-2d172cbb64de and restored runtime
dd286099-94df-4459-901c-8b39f0f7967a are linked in the actual browser and ledger.

| Page observation | Target / stable | Health | Operation / controlled entry | Allocation |
| --- | --- | --- | --- | --- |
| Natural rollback startup failure | v1 / v2,previous v1 | UNHEALTHY, real503 | ROLLBACK FAILED / owner503 | 1CPU/256MiB held |
| Same runtime later health200 twice | v1 / v2,previous v1 | HEALTHY | Same ROLLBACK FAILED / owner503 | Still held |
| Page STOP accepted, cleanup held | v1 / v2,previous v1 | Timestamped prior evidence | STOP RUNNING, not completion | Still held |
| Confirmed STOP cleanup | v1 / v2,previous v1 | Not a readiness claim | STOP SUCCEEDED; failed rollback history retained | Zero |

DB event order101 failure,103/104 late health200,105 STOP acceptance,
111 confirmed exit,112 cleanup completion,113 drain,114 unique release is retained.
Screenshots02–04 show the dimensional distinction and cleanup boundary. A/B
page positives, bidirectional known-object404 and a late genuine A log response
released after B login all passed. No manual browser refresh was used.

Preserved records:013641-556b7b40 failed on Docker sandbox access;main smoke
013759-efd1e327 passed8. Independent014053-066c15fb passed behavior but exited1
because an unused wrapper changed during its full-tree hash guard. That static
wrapper repair is documented in the independent report;the final re-execution
above has no drift. No original record was overwritten or attributed to an
application root cause. The later unreturned tool call has no proven permission
or application error and is not counted as a run.

Production differs from prior21 only by the owner-scoped stable-version read
projection:removing it exactly restores the prior services.py hash. Current20
and inspected472 snapshots verify this addition. Historical66 and later21 remain
separate prior records,not reruns in this increment. Service agent/control/schema
and bounded restart evidence retain their existing scope. Only the minimal UI
item closes;full permissions consolidation,phase workload and demo remain open.
