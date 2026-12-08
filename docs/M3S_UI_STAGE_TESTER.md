# Independent M3S Service UI acceptance — 2026-12-03

Result: **the bounded minimum Service polling UI is accepted**. Executed final
snapshot: 36 PASS / 0 FAIL / 0 NOT RUN across the selected three entries. This
does not close M3S. The Service permissions consolidation, load and demo gates
remain separate; P1-09 awaits the user's answers.

Authority: [Service contract](../api/SERVICES.md),
[exit review](M3S_EXIT_REVIEW.md), [UI scope](M3S_UI_ACCEPTANCE.md).
The independent tester read the contract, frontend and verifier paths, executed
the entries serially, inspected raw results/events and selected screenshots,
and did not change implementation files or delegate work.

## Actual final executions

All paths below are relative to `runs/`. Each shell exit was obtained directly
from the original process session, rather than inferred from a results file.

| Exact entry from repository root | New run | PASS / FAIL / NOT RUN | Top-level shell exit |
| --- | --- | --- | --- |
| `sh scripts/verify_service_ui.sh` | `researchdock-api-20261203T014711-cdebdf41` | 8 / 0 / 0; 13 browser assertions | 0 |
| `sh scripts/verify_service.sh` — core | `researchdock-api-20261203T014933-55fe8e73` | 14 / 0 / 0 | 0 for the combined core/queue shell |
| Same serial shell — queue | `researchdock-api-20261203T015237-a7674a97` | 6 / 0 / 0 | Same exit 0 |
| `sh scripts/verify_service_ui_jobs.sh` | `researchdock-api-20261203T015254-fcab98b9` | 8 / 0 / 0; 10 browser assertions | 0 |

Real installed headless Chrome 158.0.8127.91, built Vue, isolated PostgreSQL,
real API, Service agent and Job Worker were used. No browser installation,
public deployment, trace/HAR/video, dependency installation, clock modification,
lease/deadline change or parallel test execution was used for these entries.

### Preserved earlier records and orchestration

`researchdock-api-20261203T014053-066c15fb` passed all eight UI gates but its
top-level exit was **1**, because the full-tree source guard detected the
concurrent repair of `scripts/verify_service_ui_jobs.py`. That wrapper was not
called by the Service UI entry. The original manifest and `results.json` remain
unchanged; this is not represented as a clean final-snapshot acceptance.

The repair replaced an invalid borrowed zero-argument `super()` method with
the wrapper's own `command()` method. It was found statically before that
wrapper ran; no fictitious wrapper-failure run was created. Final wrapper SHA256:
`d59b99800bc7ede36eeb5335f50876386cc65df875f302781adfbb64c9c70186`.

An intervening escalated exact UI command did not return a process session or
an explicit permission error before parent interruption; no new run was found.
There is no evidence to classify that unreturned tool call as a confirmed
permission denial or application failure. The later direct exact command
completed normally. Main-session smoke/failure records are also retained.

## Contract-derived observations

| Requirement and trigger | Actual observation and evidence |
| --- | --- |
| Owner deploy/list/detail/log/entry through the page | A created Service `6b1b7dd6-45ad-4f05-af3b-f7718646e1bb`, DEPLOY `48d82441-5075-48a6-96bb-3f228fadaef5`; automatic polling reached readiness and real controlled entry returned v1/service-a. Page STOP and explicit START then completed. |
| Healthy update and separate stable pointers | Page UPDATE `1a008e09-9303-42ff-8afb-09341906e51e` reached v2/service-b; last stable v2 revision `38800d61-d660-4562-aa34-a783425cc999`, previous v1 `f932da38-eecd-4b1e-9f35-d3a27247c4a3`. |
| Accepted rollback startup failure is not rejection or current-health success | Page ROLLBACK `52b90564-1ecd-4b95-9280-2d172cbb64de` launched restored runtime `dd286099-94df-4459-901c-8b39f0f7967a`, generation 5, CID `3e5e67978a032f6d5800f8c1607084afc7c6f11cc0eab2318a0ef5d5ba9b5072`. Real agent probes saw /healthz503; the unmodified natural startup deadline produced FAILED / ROLLBACK_FAILED. Stable remained v2/previous v1 and the distinct owner entry returned 503. |
| Later health does not rewrite operation or routing | Same runtime/CID subsequently produced two accepted HTTP_OK observations (events103/104, successes1/2). Page showed HEALTHY alongside ROLLBACK FAILED, effective NOT_READY, stable v2 and real controlled-entry503. The full failed-operation projection remained unchanged. |
| STOP acceptance retains capacity until proof | Page STOP `f79546d0-b7b4-408b-bc1f-91b252fc61fb` stayed RUNNING while allocation remained held. Pending screenshot has raw container RUNNING but effective UNKNOWN after generation change; it does not claim STOPPED. EXIT_VERIFIED, command completion/drain and absence proof preceded the unique runtime RELEASED event. Page then automatically showed STOP SUCCEEDED, STOPPED and held=false. |
| Identity/selection fences, including actual late response | Same Chrome A→B cleared list/detail/log/entry. A genuine upstream A log response was held and released after B login; it could not refill B's view. B's own Service `4a22635c-255b-4a1f-918c-c42484491c1f` returned v1/service-b. Both directions of known foreign IDs returned 404 without foreign content. |
| Explicit delete and retained history | Owner page deletes retained readable own tombstones after confirmed cleanup; the other identity could not read them. Both Service allocations ended at zero. |
| Original Job and reader shared-session regression | Page-submitted Job `0c23767d-3a3f-400b-811d-15fdf6ea285f` succeeded on its first attempt, JSON/CSV downloads matched synthetic expectation. Original ten browser assertions also passed late-response isolation, explicit poll error/time display, CANCEL_REQUESTED before confirmed cancellation, eligible one-time retry, NODE_CAPACITY with CPU2/2 and memory1024/1024, then NOT_QUEUED / actual SUCCEEDED with independent observation times. |

The browser script performs the owner controls and entry reads through the
page. Fixtures seed B's distinct stopped Service, start the real agent, hold
probe/STOP windows and signal only the restored runtime's real HTTP process.
Fixture signals are not page operations and do not publish fabricated health
reports. `fixture_steps`, browser `operations`/`network`/`assertions`,
`ui_service_events`, agent/API logs and Docker traces preserve that distinction.
Only one document navigation is used in the Service browser flow; no manual
refresh is required.

### Exact failure/health/cleanup event order

The following are DB event `at` values in UTC, not transaction commit times or
cross-clock duration assertions:

| Event | ID | DB time |
| --- | --- | --- |
| ROLLBACK_FAILED |101|2026-12-02 17:48:23.781953+00:00|
| Late HTTP_OK, success1 |103|2026-12-02 17:48:25.825320+00:00|
| Late HTTP_OK, success2 / HEALTHY |104|2026-12-02 17:48:27.861112+00:00|
| STOP accepted |105|2026-12-02 17:48:28.713783+00:00|
| STOP EXIT_VERIFIED |111|2026-12-02 17:48:30.612877+00:00|
| Cleanup command completed |112|2026-12-02 17:48:30.836900+00:00|
| Command drained |113|2026-12-02 17:48:30.861124+00:00|
| Unique restored-runtime RELEASED |114|2026-12-02 17:48:30.927665+00:00|

`ui_failed_rollback.completed_at` is
2026-12-02T17:48:23.781519+00:00. Historical failure, full stable chain and
exact runtime attribution are checked again after STOP. The original core14
intentionally retains one UNKNOWN allocation in its isolated negative-case DB;
`final_service_held=1` there is required conservative behavior, not a leaked
normal-path release. Queue6 and both browser runs finish at zero.

## Independent source, authorization and evidence audit

The initial and final independent manifests each contain145 files. Only the
unused Job browser wrapper differed during the preserved first UI run. All
final four run records report `source_changed_during_run=[]`; current hashes
match the final145-file manifest with no drift. A copy is attached to each
final run as `stage-tester-source-freeze-final.json`. The first UI run retains
`stage-tester-source-freeze-before-wrapper-repair.json`. Consolidated findings
and selected raw runtime events are attached to final UI run as
`stage-tester-final-audit.json`.

Static snapshot audit found that removing exactly the new `stable_revisions`
projection block from current `api/services.py` reproduces the SHA256 recorded
for that file in `researchdock-api-20261203T010522-4362e6af`. No control,
agent, admission or schema change is hidden by the new DTO. The query is scoped
by `service_id`; its public result contains only `revision_id` and `version`
under `last`/`previous`. Independent inspection of **472 actual core response
snapshots** confirmed exactly those keys. Existing authorization precedes the
snapshot: actual foreign member reads/log/history/entry returned404; absent,
Worker, scheduling-reader, reconciliation-only and agent credentials returned401.
No task content, approved configuration, image location or credential is added
by this projection. Full Service permission consolidation is still a separate gate.

The browser/build verifier credential scans passed. An additional independent
scan against the private runtime browser credentials found zero matches in
88 final Service-UI evidence/build files and160 Job-UI evidence/build files;
credential values were neither printed nor copied. Private configurations
remain under ignored `.local/`. Build assets have recorded SHA256 values in
both browser results. No credential persistence or URL credential was observed.

Visual inspection covered final Service screenshots02–05: late healthy/failed
operation/503, pending STOP with capacity, confirmed STOP with preserved failure,
and B's distinct positive page. Original Job screenshots01 and06 were also
viewed: successful first-attempt download page and exact NODE_CAPACITY reader
snapshot. These are readable and match the raw assertions. Other screenshots
are retained but are not claimed as independently visually inspected.

## Applicability and limits

Historical **66** from [rollback acceptance](M3S_ROLLBACK_ACCEPTANCE.md) and
later **21** from [accepted-rollback failure](M3S_ROLLBACK_FAILURE_ACCEPTANCE.md)
are distinct prior executions, not part of today's36. Their control/agent/schema
evidence remains applicable to the unchanged invoked product paths; the new
snapshot-only block was verified as above. Whole archived script footprints
are not claimed identical. Current Service20 exercises the affected snapshot
and authorization, and current Job/reader browser8 exercises shared frontend
session/polling behavior. Unrelated suites were not rerun.

No new failure-update, interrupted-command recovery, full restart inventory,
general permissions system, Service load, demo or user understanding claim is
established here. The minimal Service UI gate can close; M3S remains IN_PROGRESS.
