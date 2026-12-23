# M3S stage test matrix

The original matrix below describes the December 4 snapshot. See the
[December 8 decision](M3S_EXIT_REVIEW.md#formal-engineering-signoff--2026-12-08)
and [subsequent targeted checks](#post-signoff-local-regression). The terms
“current” and “this turn” in the original matrix refer to its execution date.

Scope authority follows [PLAN milestones](PLAN.md#milestones-and-dependencies),
[Phase03S required scope](phases/PHASE_03S.md#required-scope-and-order),
[exit review](M3S_EXIT_REVIEW.md), [Service contract](../api/SERVICES.md),
[ADR-007/014/015](DECISIONS.md#adr-014). This is an evidence index, not a new
contract, a generic recovery guarantee, or overall stage exit approval.

## Status and counting

There are **30 required engineering behavior requirements** (S01–S30), all
VERIFIED_HISTORICAL after the applicability audit below. Delivery requirements
D01/D02 are VERIFIED_CURRENT_RUN within the explicit static-review/core-demo
scopes below; P01 is USER_PENDING. Total33 rows:30 historical behaviors,
2 current delivery verifications,1 user-pending understanding requirement. Counts describe distinct requirement rows,
not the number of test gates, HTTP requests, browser assertions or executions.
Historical UI36, permissions31, rollback66, rollback-failure21 and load33 are
separate overlapping execution groups and are never added into a stage total.

VERIFIED_CURRENT_RUN means actually executed this turn; VERIFIED_HISTORICAL
means archived execution with checked current applicability. NEEDS_REGRESSION,
FAILED, BLOCKED, NOT_COVERED and OUT_OF_SCOPE retain their literal meanings.
USER_PENDING is personal understanding, not an automatic engineering failure.
Read-only audit execution itself does not turn historical behavior into a current
runtime pass. D01/D02 are not prerequisites for auditing S01–S30, but their exit
items cannot close without their own independent evidence.

## Evidence registry and reverse index

All full paths below are relative to `runs/`; each contains `results.json` with
checks, source_sha256, recorded commands and stdout/stderr file references.
Commands are repository-root commands. P/F/N counts and shell exits are historical
observations attributed to the cited independent reports; this audit does not
invent an original process handle from PASSED. Current audit opens raw results,
checks source hashes and output-file existence; reports retain direct exits.

| Key | Exact command | Actual run directory | P/F/N; direct shell exit attribution | Executor and raw evidence | Requirements |
| --- | --- | --- | --- | --- | --- |
| C | `sh scripts/verify_service.sh` | `researchdock-api-20261203T023315-6f627087` (core), `researchdock-api-20261203T023633-818ab2ee` (queue) | 14/0/0 +6/0/0; combined0, permissions tester session95200 | Independent sub-agent stage_tester; [report](M3S_PERMISSIONS_STAGE_TESTER.md). results.json service_http/service_cases/service_timeline/ordered_primary_events/supersession_events/service_fault_proofs/intentional_unknown; service-docker.jsonl,agent-events.jsonl | Primary: S01, S02, S03, S04, S08, S09, S10, S11, S12, S20, S21; Supplemental: S05, S06, S07; Cross: S28 |
| P | `.local/api-venv/bin/python scripts/verify_service_permissions.py` | `researchdock-api-20261203T023649-058fdfd7` | 11/0/0;0,session39075 | Independent sub-agent stage_tester; [report](M3S_PERMISSIONS_STAGE_TESTER.md). results.json permission_proofs/service_http/update_points/rollback_events,stage-tester-permissions-audit.json | Supplemental: S01, S04, S08, S15, S17, S20; Cross: S07; Primary: S22, S23, S24 |
| R | `sh scripts/verify_service_restart.sh` | `researchdock-api-20261202T221313-2bbda1c5`, `researchdock-api-20261202T221641-50885499` | 10/0/0 +7/0/0; combined0,session16759 | Historical independent stage_tester, exact canonical agent ID unavailable; [66 report](M3S_ROLLBACK_STAGE_TESTER.md). results.json restart_cases/restart_timeline/restart_events/refusal_identity/intentional_unknown;service-docker.jsonl,agent-events.jsonl | Supplemental: S10, S11, S12, S24; Primary: S13, S14 |
| F | `sh scripts/verify_service_rollback.sh` (first serial entry is refusal/full failed-update verifier) | `researchdock-api-20261202T220535-c2dd8b00` | 10/0/0; combined entry0,session3680 | Historical independent stage_tester; [report](M3S_ROLLBACK_STAGE_TESTER.md). results.json failure_events/failure_deadline/rollback_refusal/final_chain_unchanged,service_http,agent-events.jsonl | Primary: S16, S18 |
| B | `.local/api-venv/bin/python scripts/verify_service_rollback.py` | `researchdock-api-20261203T010522-4362e6af` | 10/0/0;0,session74805 | Historical independent stage_tester; [21 report](M3S_ROLLBACK_FAILURE_STAGE_TESTER.md). results.json update_points/rollback_identity/rollback_events/rollback_runtimes/stable_chain_after_rollback;resource-curve.json | Primary: S15, S17 |
| X | `sh scripts/verify_service_rollback_failure.sh` | `researchdock-api-20261203T010358-471c33a3` | 11/0/0;0,session85161 | Historical independent stage_tester; [report](M3S_ROLLBACK_FAILURE_STAGE_TESTER.md). results.json failed_rollback/rollback_failure_events/rollback_failure_deadline/failed_rollback_replays/restored_agent_probes;stage-tester-rollback-failure-audit.json | Cross: S18; Primary: S19 |
| U | `sh scripts/verify_service_ui.sh` | `researchdock-api-20261203T014711-cdebdf41` | 8/0/0;13 browser assertions;0 | Historical independent stage_tester; [report](M3S_UI_STAGE_TESTER.md). service-browser-results.json,results.json ui_service_events/ui_failed_rollback/ui_stable_chain;service-01 through service-05 PNGs | Supplemental: S02, S19; Cross: S15; Primary: S25, S26 |
| J | `sh scripts/verify_service_ui_jobs.sh` | `researchdock-api-20261203T015254-fcab98b9` | 8/0/0;10 browser assertions;0 | Historical independent stage_tester; [report](M3S_UI_STAGE_TESTER.md). results.json browser_summary/http_checks;browser result/screenshots listed there | Supplemental: S27, S28 |
| L1/L2/L3 | `.local/api-venv/bin/python scripts/verify_service_load.py --round N` (N=1,2,3) | `researchdock-api-20261203T120628-15107d60`, `researchdock-api-20261203T120710-f8b2991f`, `researchdock-api-20261203T120756-68562400` | each9/0/0;each0 | Independent `/root/load_stage_tester`; [report](M3S_LOAD_STAGE_TESTER.md). results.json submissions/load_http/job_timings/artifacts/peak_reserved/final_reserved;reservation-ledger.json,service-events.json,reconciled-records.json,stage-tester-load-audit.json,stage-tester-image-equivalence.json | Primary: S05, S07, S29, S30; Supplemental: S20 |
| Q | `.local/api-venv/bin/python scripts/verify_service_queue.py` | `researchdock-api-20261203T121059-a8dc6b58` | 6/0/0;0,session23370 | Independent `/root/load_stage_tester`; [report](M3S_LOAD_STAGE_TESTER.md). results.json queue_precedence/service_http | Primary: S06; Cross: S28 |
| G | `sh scripts/verify_service_regressions.sh permissions`, `loss`, `cancel` (separate commands) | `researchdock-api-20261201T171123-7e8693c0`, `researchdock-api-20261201T173058-b249f7dc`, `researchdock-api-20261201T171319-6c20a231` | 15/0/0,11/0/0,13/0/0; original top-level exit not independently retained here | Main-session executions independently inspected by historical stage_tester; [first slice report](M3S_STAGE_TESTER_REVIEW.md). each results.json and referenced process/HTTP/Engine outputs | Primary: S27, S28 |

## Requirement-to-test mapping

Each key resolves above to exact entry, run, executor and raw files. All rows
below are real integration execution evidence unless explicitly labelled browser.
Applicability codes A/B/C are defined and audited after the table. Primary
evidence is the main proof for the row. Supplemental evidence directly checks
part of the same requirement or reproduces it in a second entry. Cross coverage
checks only a shared assertion in a different scenario. The reverse registry
uses the same labels. L1–L3 means all three rounds as one evidence group.

| ID | Authority / section | Scenario and expected behavior | Layer / precise verifier gate | Evidence | Current applicability | Status | Boundary |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S01 | SERVICES Public API; phase2 | Fixed v1 request,approved config/local target/resource; arbitrary image/extra field rejected | API+DB; auth_idempotency,prepare | Primary: C; Supplemental: P | A | VERIFIED_HISTORICAL | No arbitrary image or command |
| S02 | SERVICES Scope and dimensions; Projection priority | Desired/container/health/operation separate;202 not ready,one probe insufficient | API+agent+HTTP;lifecycle,UI assertions | Primary: C; Supplemental: U | A | VERIFIED_HISTORICAL | No health inference from Docker RUNNING |
| S03 | SERVICES Object,operations and concurrency | Duplicate keys replay original operation; changed body and concurrent action conflict | API concurrency;auth_idempotency | Primary: C | A | VERIFIED_HISTORICAL | Best effort fencing;no exactly-once execution |
| S04 | SERVICES Object,operations and concurrency | Healthy START no-op;STOPPED START creates new runtime;DELETE/STOP no-op rules | API+Engine;start_delete_durable,final_matrix | Primary: C; Supplemental: P | A | VERIFIED_HISTORICAL | Unhealthy START is not auto recovery |
| S05 | SERVICES Shared resources;ADR-014 | Held Service charges Job admission;both are never over node budget | API+DB transaction+Worker;load boundary | Primary: L1–L3; Supplemental: C | A | VERIFIED_HISTORICAL | Budget is not physical hardware total |
| S06 | SERVICES Shared resources | Queued local Job precedes new Service claim;never-claimed STOP/DELETE safe | API+DB;queue_precedence | Primary: Q; Supplemental: C | A | VERIFIED_HISTORICAL | Strict FIFO can starve new Service |
| S07 | SERVICES STOP completion | STOP acceptance retains allocation;exit/drain/owned absence precede release | API+Engine+DB;stop_and_drain | Primary: L1–L3; Supplemental: C; Cross: P | A | VERIFIED_HISTORICAL | Acceptance is not cleanup success |
| S08 | SERVICES DELETE proof;public reads | DELETE running/stopped;retained tombstone and logs/history;release exactly owned runtime | API+Engine;start_delete_durable,final_matrix | Primary: C; Supplemental: P | A | VERIFIED_HISTORICAL | Other objects remain unauthorized |
| S09 | SERVICES Continuous observation authority | Superseding STOP fences pending START;drain required before absence/release | API+gated real agent;superseded_start | Primary: C | A | VERIFIED_HISTORICAL | Controlled live-command window only |
| S10 | SERVICES Who observes;ADR-015 | Old token/epoch/generation or sequence cannot publish;lease ownership independent of historic DEPLOY | API+DB;stale_report,observer_loss | Primary: C; Supplemental: R | A/B | VERIFIED_HISTORICAL | Not protection from trusted host root |
| S11 | SERVICES stale reads | Natural stale15s/lease30s expose UNKNOWN,old times preserved,HTTP503 | real agent death+API;observer_loss,expire | Primary: C; Supplemental: R | A/B | VERIFIED_HISTORICAL | No clock manipulation |
| S12 | SERVICES Shared resources;UNKNOWN | Lost observer or uncertain execution keeps capacity;teardown is not release proof | API+DB;intentional_unknown | Primary: C; Supplemental: R | A/B | VERIFIED_HISTORICAL | Quarantined isolated DB holdings intentional |
| S13 | SERVICES Bounded v1 reconciliation;ADR-015 | Completed pinned v1 DEPLOY running/exited can be adopted by genuinely new process;no recreate | real process+Engine;running/exited restart | Primary: R | B | VERIFIED_HISTORICAL | Completed v1 only |
| S14 | SERVICES Bounded v1 reconciliation | Same-session replay/races single handoff;changed candidate,wrong actual CID,unreachable Engine/unresolved commands refused | API+Engine;replay/race/refusal/uncertain | Primary: R | B | VERIFIED_HISTORICAL | Refusal is not successful recovery |
| S15 | SERVICES Fixed healthy update | Healthy v1→v2 stop-first,new runtime/new admission,two new probes,stable(v2,v1) | API+Engine+ledger;healthy_v2 | Primary: B; Supplemental: P; Cross: U | A/B | VERIFIED_HISTORICAL | One instance;downtime allowed |
| S16 | SERVICES Fixed v2 startup health failure | Real v2 health503 to natural deadline gives FAILED;stable unchanged;late health cannot revive | agent+HTTP+DB;fail_startup/late_health | Primary: F | B | VERIFIED_HISTORICAL | Startup-health failure only |
| S17 | SERVICES Explicit previous-stable rollback | Healthy v2 selects immutable previous v1,not last;cleanup/fresh runtime/two probes swap stable pointers | API+Engine+DB;accept_rollback/restore/complete | Primary: B; Supplemental: P | A/B | VERIFIED_HISTORICAL | Image/config restore,not data rollback |
| S18 | SERVICES Stable promotion chain | Failed first v2 with previous=null gets409,creates no rollback;terminal failure not late-success | API+DB;rollback_refusal and late reports | Primary: F; Cross: X | B | VERIFIED_HISTORICAL | Refusal not ROLLBACK_FAILED |
| S19 | SERVICES failure rule;phase accepted rollback failure | Accepted ROLLBACK starts actual restored v1,503 until deadline→ROLLBACK_FAILED;late200 no revival;STOP releases | real health fault+agent;failed rollback and owner STOP | Primary: X; Supplemental: U | A/B | VERIFIED_HISTORICAL | No cleanup-failure or arbitrary interruption coverage |
| S20 | SERVICES HTTP controlled access | Owner fixed root only;fresh healthy matching revision required;503 otherwise;exact synthetic payload | real proxy;load samples,point | Primary: C; Supplemental: P, L1–L3 | A | VERIFIED_HISTORICAL | No public URL or arbitrary upstream |
| S21 | SERVICES Probe/log outcomes | Bounded identity-bound snapshots;capture failure retains old timestamps and stale flag;Engine uncertainty independent of health failure | API+Engine fault;log_and_engine_uncertainty | Primary: C | A | VERIFIED_HISTORICAL | Not live streaming;empty snapshot valid |
| S22 | SERVICES Public API / DTO | Own lists exact objects incl tombstones;detail exact fields;stable only revision_id/version | real bidirectional reads;reads/projection | Primary: P | A | VERIFIED_HISTORICAL | No raw image/config/token exposure |
| S23 | SERVICES Public API permissions | B foreign404;agent/Worker/reader/reconciler/missing-invalid401;nonmember403;eligible writes unaffected then owner succeeds | real API all route groups;deny_write/final_matrix | Primary: P | A | VERIFIED_HISTORICAL | Full table in permissions acceptance |
| S24 | SERVICES control capability;ADR-015 | Only agent sync/report/inventory/recover;ordinary/scoped users401;fenced reports still409 | real API+recovery;prepare,R positives | Primary: P; Supplemental: R | A/B | VERIFIED_HISTORICAL | No implicit generic admin role |
| S25 | Phase4 minimum UI;SERVICES stale/failure projection | Browser polling shows actual desired/observed/health/history/stable/log/entry;late healthy failed rollback stays NOT_READY | Chrome13 assertions;Service UI8 | Primary: U | A | VERIFIED_HISTORICAL | Minimum UI;not every failure window interactive |
| S26 | Phase4 UI;object permissions | Same-page A→B clears content;real late A response fenced;own B positive/tombstone controls | Chrome identity/network assertions | Primary: U | A | VERIFIED_HISTORICAL | Historical real browser,not this-turn Demo UI |
| S27 | PLAN Job invariants;phase M3 dependency | Job execution/artifacts/readback/cancel/retry/UNKNOWN/fencing preserved | real original API/Worker suites and Job browser | Primary: G; Supplemental: J | A/C | VERIFIED_HISTORICAL | M3 accepted separately;not re-signed as whole platform |
| S28 | SERVICES Shared resources;Job regression | Reader NODE_CAPACITY,per-user quota/FIFO;no Service capabilities leak into Job controls | API+Worker+Chrome | Primary: G; Supplemental: J; Cross: C, Q | A/C | VERIFIED_HISTORICAL | No scheduling fairness claim |
| S29 | PLAN measured workload;phase4 | Three frozen mixed rounds;client manifests match Service/ops/runtime/Job/attempt/artifacts | real API+Engine+ledger;complete audit | Primary: L1–L3 | A | VERIFIED_HISTORICAL | Three is experiment choice,not scale proof |
| S30 | PLAN isolation/resource evidence;SERVICES audit | Normal holding vs peak vs final zero;sentinel survivesSTOP then removed;ordered audit provenance | Engine+DB;load audit/cleanup | Primary: L1–L3 | A | VERIFIED_HISTORICAL | Sentinel outside platform budget;Docker samples not physical peaks |

## Current source applicability audit

A: Current hashes match every mapped source_sha256 entry in C,P,U,J,L1–L3,Q.
New later scripts do not retroactively invalidate prior executions of unchanged
product paths. Current source additions are not claimed to have run historically.
Raw checks are PASSED with empty in-run drift; referenced result and output files
were opened/checked. Precise aggregate test counts/exits remain in registry and
independent reports, not a guessed whole-stage total.

B: X/B differ only in `api/services.py`. Removing exactly the additive scoped
stable_revisions DTO block reproduces the archived API hash. No agent,control,
state,admission,recovery,migration or image source changed. C/P/U directly cover
the resulting current snapshot and ownership/field shape. F/R additionally record
old `scripts/verify_service_rollback.py`: later extraction of positive restoration
setup is not imported or invoked by failed-update/refusal or restart scripts.
Those entrypoints' invoked helpers remain identical. The changed positive helper
is actually executed in B/P. Thus no untested lifecycle behavior is inferred from
a new helper's existence. Current contract clauses match these bounded branches.

C: Original G suites have later product differences in api/services.py and
api/service_state.py. Their broader inventory also differs in Service verifier
files(service_cases,verify_service.py/sh,verify_service_regressions.py),
load_api test harness,Service state/evidence unit tests,and for cancellation
some web documentation/session/main frontend files. The Job regression
entrypoints do not run the Service cases or Service UI. The regression bootstrap
binds cached isolated PostgreSQL setup; later Service bootstrap/unit changes do
not replace original Job scenario assertions. The frontend delta is separately
covered by J's actual original Job browser run. These are explicit uninvoked
or separately covered dependencies,not an all-tree equality claim. Their configuration has no services capability section,
so Service route installation returns without registering handlers or invoking
Service state projection. Their executed Job API/control/scheduling/Worker paths
are unchanged. Additive later Service-only schema changes do not change Job
lifecycle semantics. Current C/P/L/J exercise the enabled-Service/shared-capacity
integration. This dependency analysis allows scoped historical reuse, without
claiming all archived files or all old entire-tree manifests are identical.

[Prior independent UI applicability audit](M3S_UI_STAGE_TESTER.md),
[permissions audit](M3S_PERMISSIONS_STAGE_TESTER.md) and
[load freeze audit](M3S_LOAD_STAGE_TESTER.md) retain exact manifests and provenance.
Service image IDs differ between load builds, but actual inspected RootFS and
runtime Config agree; metadata cause unverified. This does not imply byte-identical
top-level image IDs. Original HTTP/DB incident causes remain unknown; later passes
do not establish a general reliability cure. Preserved first failures are linked
from the individual acceptance reports rather than erased from this index.

## Recovery window inventory — deliberately bounded

| Window | Actual executed coverage | Current claim / limitation |
| --- | --- | --- |
| Agent restart after completed pinned v1 DEPLOY,container RUNNING or EXITED | R new-process natural expiry/adoption/two probes/STOP | VERIFIED_HISTORICAL only for ADR-015 eligibility |
| STOP supersedes controlled paused CREATE/START in live original agent | C superseded_start drains old command before cleanup | VERIFIED_HISTORICAL controlled supersession;not generic crash recovery |
| Agent dies during unresolved/unpaired Docker command | R negative durable-intent fixture rejects,capacity held | Refusal/UNKNOWN verified;actual ambiguous Engine timeout recovery NOT_COVERED |
| Agent dies during UPDATE CLEANING_OLD | Healthy update exercises cleanup with a live agent | NOT_COVERED for interrupted cleanup recovery; uncertain holdings retained |
| Agent dies during UPDATE WAITING_CAPACITY | Healthy update exercises release and queued Job precedence | NOT_COVERED for restart during version admission wait |
| Agent dies during UPDATE STARTING_NEW | F induces startup health failure, without agent restart | NOT_COVERED for restart during new runtime startup |
| Agent dies during ROLLBACK CLEANING_OLD | B exercises the live-agent cleanup | NOT_COVERED for interrupted rollback cleanup recovery |
| Agent dies during ROLLBACK WAITING_CAPACITY | B exercises release followed by Job precedence | NOT_COVERED for restart during rollback admission wait |
| Agent dies during ROLLBACK STARTING_NEW | X induces startup health failure, without agent restart | NOT_COVERED for restart during restored runtime startup |
| Offline pending/failed STOP or DELETE,missing/unpinned/mismatched resources | R wrong actual identity/unavailable Engine refusal;no generic successful cleanup | Negative refusal covered,successful recovery NOT_COVERED |
| Cleanup or uncertain-command failure during accepted rollback | Only actual startup-health failure X | NOT_COVERED alternative failure injection;not individually mandated exit prerequisite |
| API or PostgreSQL process restart during in-flight Service action | No specific current end-to-end restart window certified by these Service runs | NOT_COVERED;ordinary API read success is not DB restart recovery |
| Host/network loss rather than controlled local agent kill | R local agent death and unavailable Engine socket only | NOT_COVERED real host/network-loss recovery;do not generalize local fault fixtures |
| New agent crashes after handoff commit, before response receipt | R tests same-session replay | NOT_COVERED for actual crash-at-receipt |
| Repeated sequential epoch takeover | R tests a single handoff and competing candidates | NOT_COVERED for multiple sequential epochs |
| Automatic relocation/relaunch/rollback,host/DB disaster recovery,stateful data restore | Frozen PLAN/ADR scope excludes generic automation | OUT_OF_SCOPE;image rollback does not restore data |

These NOT_COVERED recovery behaviors do not re-open S13/S14: contract and
EXIT_REVIEW explicitly bound adoption and do not require each interrupted-version
window to be recoverable before the present stage evidence can be consolidated.
If future scope changes, each needs a new contract and real execution evidence.

## Delivery and personal acceptance

| ID | Requirement / authority | Evidence and actual verification scope | Current status |
| --- | --- | --- | --- |
| D01 | Phase4 stage failure/test matrix with bidirectional evidence | This file plus independent M3S_MATRIX_STAGE_TESTER report | VERIFIED_CURRENT_RUN — Executed / Static-only independent review; [report](M3S_MATRIX_STAGE_TESTER.md) |
| D02 | Phase4 Demo/runbook,real current API/DB/agent/Engine/UI reproduction | Current written commands,isolated real core demonstration,independent actual verification | VERIFIED_CURRENT_RUN — real core Demo8/8 plus independent raw/visual/CLI review; [report](M3S_DEMO_STAGE_TESTER.md). Process launch by root transport,review by /root/matrix_stage_tester;manual follow-up/optional extensions not rerun |
| P01 | P1-09 personal understanding;PLAN learning route | User's own reviewed answers | USER_PENDING |

No mandatory broad final rerun entry is specified by Phase03S. Based on unchanged
invoked sources and existing current integration evidence, the initial minimum
runtime regression set is empty; independent review may require targeted checks.
Demo reproduction is a new delivery execution, not a reason to inflate historical
behavior coverage counts. Matrix closure and Demo closure are separate; whole
M3S remains IN_PROGRESS pending the later overall exit review and external review.

## This-turn reproducible static audit

Executed `.local/api-venv/bin/python scripts/audit_m3s_evidence.py`,main-session
exit0, `runs/m3s-evidence-audit-20261203T042304-3d349456/audit.json`.
Independent `/root/matrix_stage_tester` re-executed the same entry,exit0,
`runs/m3s-evidence-audit-20261203T042331-adb9f52a/audit.json`.
These are Executed / Static-only source-and-evidence audits,not runtime Service
or browser runs. They audit13 selected current/historical raw run records and
command output references. G's three older Job records are additional scoped
reuse based on the explicit dependency analysis above;do not imply this audit
script automatically covers them if absent from its run list. Independent final
matrix signoff is recorded separately after reviewing all mapped requirements.

## Delivery closure — 2026-12-04

D01 is accepted by [independent matrix review](M3S_MATRIX_STAGE_TESTER.md);
D02 by [independent scoped Demo/runbook verification](M3S_DEMO_STAGE_TESTER.md).
Actual current core command `.local/api-venv/bin/python scripts/demo_m3s.py`
returned0 in `runs/researchdock-api-20261204T003130-60f32d46`:8/0/0 with5 real
Chrome assertions and5 screenshots. Exact raw files are results.json,
service-browser-results.json,demo-01 through demo-05 PNGs,agent/Worker/Docker
logs and stage-tester-demo-review.json. Main-session transport started the
process; independent `/root/matrix_stage_tester` checked raw evidence,viewed
screenshots01/03/05 and executed three CLI checks. It did not independently
start the final process. The first DuplicateTable harness failure003025-f8a239bb
is preserved;only duplicate test-ledger installation was removed. No product
behavior changed. Optional/manual branches retain their stated non-execution.
This new delivery run does not reclassify all30 historical requirement rows as
new executions. Overall stage exit review and user/external review remain open;
P01 stays USER_PENDING and M3S remains IN_PROGRESS.

## Final bidirectional reconciliation — 2026-12-04

The initial audit of all 30 rows found four forward-only group links
(S20/P, S24/R, S28/C, S28/Q) and eleven reverse-only links
(S05/C, S06/C, S07/C, S07/P, S08/L, S09/R, S17/U, S18/C, S21/U, S25/C, S26/C).
The four forward-only links now appear in both directions. Core capacity,
queue, and STOP evidence (S05–S07/C) is supplemental. P's STOP overlaps only
the action and release path, so S07/P is cross coverage. The load rounds do
not issue DELETE, and the restart suite does not execute the live paused
CREATE/START supersession case. UI rollback evidence concerns failure, so
S17/U is removed from the successful restoration row. Core late DEPLOY
health does not prove the previous-null rollback refusal. The UI does not
inject the log-capture fault, and API-only core checks do not establish
browser polling or identity fencing. These unsupported reverse links are
removed. S18/X is retained only for late terminal-failure immutability,
with F as the primary previous-null refusal evidence. S28/C and S28/Q
are limited to shared-capacity and queue assertions. No scenario was
added to an archived run.

## Post-signoff local regression

The [December 23 batch](DEVELOPMENT_LOG.md#dl-20261223-001) uses separate
evidence for changed behavior. These checks overlap the original rows and add
no new milestone score. The [operator runbook](M3S_RUNBOOK.md) lists commands.

| Question | Check and decisive evidence |
| --- | --- |
| Could a missing input masquerade as a publication failure? | `quick` requires valid output first, verifies the injected call and diagnostic, and rejects absent fixtures. |
| Can an ordinary credential also claim work? | [Startup test](../tests/test_lifecycle_guards.py) creates the application with an overlapping token and requires rejection, then checks a disjoint configuration. Service `permissions` checks denied writes against before/after DB state and counts held runtimes before teardown. |
| Can a recovered observer immediately serve? | `lifecycle` compares database receipt times within a live lease, then checks stale, first and second fresh HTTP outcomes. Early startup and unreachable control are separate cases. Only a new inventory after natural expiry can adopt the pinned original v1. |
| Which revision is eligible after a failed switch? | `update` requires old absence before admission. `lifecycle` checks failed UPDATE and ROLLBACK, STOP/START, same-revision START, preserved failure history and a subsequent rollback. Compare actual revision, image and configuration. |
| Can a reused name select a different container? | [Identity checks](../scripts/verify_service_identity.py) use `identity-start` to replace the name after CREATE. Check the diagnostic, two CREATED IDs, no START intent, no start or logs command and closed owner access. [Unit tests](../tests/test_lifecycle_guards.py) cover rejected CREATE and invalid pins. |
| Can proof rejection outlast cleanup while the lease stays live? | `identity-cleanup` requires repeated 409 responses, renewed leases across the deadline, one expiry event, UNKNOWN, 503 and a held reservation. Removing the obstruction and replaying the old proof cannot release it. |
| Can a delayed cleanup release capacity twice? | `lifecycle` waits out STOP before command intent. It then defers the next explicit STOP's first proof delivery after removal. Inspect held state, exit, drain and the single release. Transport exceptions at individual report steps are unit simulations. |
| Does the demonstration need a prepared database or a seeded lease? | `demo` checks initial tables and scoped inventory, launches a fresh agent, uses the real Service page, matches four owner downloads and checks the final ledger. `queue` exercises never-claimed cleanup. `mixed` matches each sample to a distinct HTTP trace. |

The inherited `permission_matrix_status` field describes the older standalone
M3 Job matrix. Its default `INCOMPLETE` in Service records grants no Job
permission coverage. For the Service matrix inspect `kind`, `checks`,
`permission_proofs`, `service_http` and `permission_pre_cleanup_held`.

### Study exercise

Run `sh scripts/local_delivery.sh lifecycle` and compare `update_points` with
`cleanup_events`. Explain why a live lease can coexist with a closed route,
why an image that just failed can later become stable after an explicit restart,
and why an absent container alone cannot free a database reservation.
Trace [health and promotion](../api/service_state.py), [transactional checks](../api/services.py)
and [agent proof delivery](../service_agent/main.py). A durable outbox could
survive an agent crash but would require persistent authority checks and
recovery semantics beyond this batch. The current buffer deliberately limits
redelivery to a live process and unchanged authority.
