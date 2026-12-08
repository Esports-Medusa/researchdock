# M3S exit review — 2026-12-03

Authority: [Phase03S](phases/PHASE_03S.md), [PLAN](PLAN.md),
[Service contract](../api/SERVICES.md). See the [formal engineering signoff](#formal-engineering-signoff--2026-12-08) for the current disposition.
Read-only independent exit audit completed before selecting this increment.

| Exit condition | Contract | Existing executed coverage | Actual remaining gap |
| --- | --- | --- | --- |
| Local lifecycle, health, status/logs/access, owned stop/delete | Phase items2/3; SERVICES | First20, restart17; current historical66 includes first20/restart17 | No new failure claimed; retained UNKNOWN cases have intentional held capacity |
| Update, previous-stable rollback and separate failure results | Phase item3; ADR-014 | Historical66; separately new accepted-rollback failure11 + positive10 =21 | Other interruption windows remain unverified, not individually specified exit prerequisites |
| Local restart inventory and bounded cleanup | Phase item3 | Restart17 live/exited new-process inventory, refusal and exact STOP release | No contract mandates a particular interrupted UPDATE/ROLLBACK window before UI; uncertain commands must retain UNKNOWN/capacity |
| Two-user and scoped permissions | Phase item4 | [Permission matrix and independent31](M3S_PERMISSIONS_ACCEPTANCE.md), historical restart17 with checked source applicability | **Closed** for bounded owner/scoped Service matrix; no general-role claim |
| Minimum Service polling UI | Phase item4 | [Independent UI evidence](M3S_UI_ACCEPTANCE.md), current36 gates including affected regressions | Minimum UI accepted; not full permissions/load/demo closure |
| Measured bounded repeatable Service workload | Phase item4 | [Frozen protocol and three executed rounds](M3S_LOAD_ACCEPTANCE.md), [independent33](M3S_LOAD_STAGE_TESTER.md) | **Closed** for fixed local mixed workload; no scale/SLO claim |
| Phase test/failure matrix | Phase item4 | [30-row matrix](M3S_TEST_MATRIX.md), [independent review](M3S_MATRIX_STAGE_TESTER.md) | **Closed** for engineering evidence consolidation; no runtime rerun total inferred |
| Demo/runbook | Phase item4 | [Core Demo](M3S_DEMO.md),[runbook](M3S_RUNBOOK.md),[actual scoped independent review](M3S_DEMO_STAGE_TESTER.md) | **Closed** for real core reproduction and explicit independent review scope; manual follow-up/optional branches not rerun |
| Overall exit review | Phase completion | [Final engineering review](#overall-engineering-exit-review--2026-12-04) and [independent signoff](M3S_EXIT_STAGE_TESTER.md) | **PASSED** for engineering. [Formally accepted](#formal-engineering-signoff--2026-12-08) on 2026-12-08. |

Decision: implement Service minimum polling UI next. No actual phase dependency
requires expanding automatic or interrupted-version recovery first. Preserve
uncertain-command limitations and accepted fencing/cleanup policy. Reports listing
an untested scenario do not by themselves establish a required blocking task.

Historical66 and later21 are separate records, not87 new executions in this turn.
See [rollback acceptance](M3S_ROLLBACK_ACCEPTANCE.md) and
[rollback failure acceptance](M3S_ROLLBACK_FAILURE_ACCEPTANCE.md) for exact runs.
P1-09 remains awaiting the user's answers.

## UI disposition

The chosen minimum UI increment is now independently accepted;see linked UI
acceptance and stage_tester report. No additional recovery prerequisite emerged.
Remaining required work is permissions evidence consolidation,measured bounded
repeatable Service workload,and whole-phase failure matrix/demo/runbook/signoff.
Other interrupted-version windows retain their explicit unverified limits.

## Permission disposition — 2026-12-03

The [complete matrix](M3S_PERMISSIONS_ACCEPTANCE.md) is independently accepted;
[tester report](M3S_PERMISSIONS_STAGE_TESTER.md). Final matrix11 plus current
core14/queue6 pass31/0/0, two direct entry exits0,131-file code freeze unchanged.
Historical restart17 supplies compatible positive inventory/recovery evidence.
First assertion failure and environment/tool blockers remain recorded separately.
The earlier next-increment decision is chronology; minimum UI and permissions
are now closed. Next required item is the measured bounded Service workload,
then whole-phase failure matrix/demo/runbook. M3S remains IN_PROGRESS and P1-09
awaits the user. No load execution or whole-phase signoff is inferred.

## Fixed workload disposition — 2026-12-03

The [fixed Service workload](M3S_LOAD_ACCEPTANCE.md) is independently accepted.
Three final isolated rounds each reconcile1 Service/2 operations/1 runtime/
2 Jobs/2 attempts/4 artifacts; each peak2CPU/512MiB,final0,HTTP100x200 +7x503,
unexpected0. Three load entries plus queue supplement exit0,33/0/0;117-file
freeze unchanged. Actual image ID differences and verified identical runtime
layers/configuration are disclosed in the independent report. Preserved sandbox
blocker and unreturned tool call are separate from application execution.
The earlier planned next-work statements are chronology. Remaining required
work is the whole-phase failure matrix and demo/runbook; leave those for the
next increment. M3S IN_PROGRESS;P1-09 awaits the user.

## Matrix and Demo delivery disposition — 2026-12-04

D01 [stage matrix](M3S_TEST_MATRIX.md) has independent static-only source/evidence
signoff for30 required behavior rows. D02 core Demo/runbook has a new real full
execution8/8,exit0 and independent raw/visual/CLI verification;actual executor/
reviewer roles are explicitly documented. Historical36/31/66/21/33 remain
separate groups. First Demo harness DuplicateTable failure is preserved and
repaired without production changes. Required matrix and core Demo delivery
items are closed within their stated scope. This is **not overall exit approval**.

Next required engineering task is M3S overall exit review with user/external
review. Stop here;M3S remains IN_PROGRESS,P1-09 USER_PENDING. No M4,commit,push,
release or enlarged recovery promise follows from these delivery signoffs.

## Overall engineering exit review — 2026-12-04

This section supersedes the earlier pending overall-review row. The scope is
the local single-node M3S milestone in [PLAN](PLAN.md#milestones-and-dependencies)
and the four tasks in [Phase 03S](phases/PHASE_03S.md#required-scope-and-order).
[ADR-007](DECISIONS.md#adr-007), [ADR-014](DECISIONS.md#adr-014) and
[ADR-015](DECISIONS.md#adr-015) govern the bounded product and restart rules.
The registered [matrix](M3S_TEST_MATRIX.md#evidence-registry-and-reverse-index)
resolves every evidence key below to the exact command, original runs, raw
files, executor, recorded exits and applicability analysis.

| Required condition | Actual evidence and review | State and boundary |
| --- | --- | --- |
| Phase item 1: lifecycle contract and independent reuse/testability review | [Contract](../api/SERVICES.md) and [recorded review](M3S_CONTRACT_REVIEW.md). Implementation evidence is supplied by the following rows. | Satisfied by documented review plus executed behavior evidence. |
| M3 prerequisite and affected Job paths | [M3 exit](M3_EXIT_REVIEW.md), matrix G/J/C/Q. Historical Job regressions and actual Job browser checks cover scoped scheduling, result and lifecycle paths. | Satisfied. M3's existing local engineering conclusion retains its original scope. G's original top-level process exits are unavailable. |
| Phase item 2: fixed local Service, explicit state, lifecycle, logs and controlled access | Matrix C/P/U/L. [First acceptance](M3S_FIRST_ACCEPTANCE.md) and current core raw Service requests, timelines and Engine actions. | Satisfied for the approved template and configuration. Desired intent, timestamped runtime observation, effective health/readiness and operation history remain distinct. |
| Phase item 2: health failure, audit, fencing and UNKNOWN | C/R/X record real probes, terminal failure versus late observation, guarded reports and retained reservations. [Initial and later diagnostics](M3S_FAILURE_DIAGNOSIS.md) preserve uncertain transport/DB outcomes. | Satisfied for the exercised boundaries. Unresolved execution continues to hold capacity. |
| Phase items 2–3: shared capacity and owned STOP/DELETE | C/Q/P/L prove FIFO/queue boundary, no premature release, owned exit/drain/absence, tombstones and unaffected work. D02 traces release before waiting Job claim. | Satisfied. One local held Service, bounded stop-first transition, no general scheduling guarantee. |
| Phase item 3: completed pinned v1 restart | R real new processes adopt known RUNNING/EXITED containers, reject unsafe candidates, preserve reservation until owner STOP proof. [Acceptance](M3S_RESTART_ACCEPTANCE.md). | Satisfied within ADR-015. See the per-window matrix for unverified cases. |
| Phase item 3: healthy UPDATE and explicit previous-stable ROLLBACK | B/P and [update](M3S_UPDATE_ACCEPTANCE.md) / [rollback](M3S_ROLLBACK_ACCEPTANCE.md) evidence. New runtime and probes precede promotion, with old cleanup before new admission. | Satisfied for fixed versions and saved image/configuration. |
| Phase item 3: distinct induced update and accepted rollback failures | F/X plus U for the rollback UI. [Failed update](M3S_FAILED_UPDATE_ACCEPTANCE.md) and [accepted rollback failure](M3S_ROLLBACK_FAILURE_ACCEPTANCE.md) preserve separate outcomes and late-health behavior. | Satisfied for the frozen startup-health branches. A previous-null 409 is a separate refusal. |
| Phase item 4: two users and scoped permissions | P/R, [complete route matrix](M3S_PERMISSIONS_ACCEPTANCE.md), 35 unchanged-state rejection proofs and current stable DTO checks. | Satisfied for the declared owner and controller capabilities. |
| Phase item 4: minimum polling UI | U/J actual Chrome assertions, including identity switches and late-response fencing. [UI acceptance](M3S_UI_ACCEPTANCE.md). | Satisfied for supported local UI flows. |
| PLAN workload and Phase item 4: repeatable measured Service workload | L1–L3/Q and [frozen load results](M3S_LOAD_ACCEPTANCE.md). Transaction ledger, real Engine and HTTP, full Job/artifact reconciliation and sentinel survival. | Satisfied for this fixed mix. See measured bounds below. |
| Phase item 4: test matrix and reproducible core Demo/runbook | D01 and D02. [Matrix review](M3S_MATRIX_STAGE_TESTER.md), [core execution and scoped review](M3S_DEMO_STAGE_TESTER.md). | Satisfied. Main session launched the Demo, independent reviewer checked CLI, raw records and selected screenshots. Manual retained-environment sequence and optional extensions were not replayed. |

### Compatibility, failures and frozen records

The final static audit reuses the 13-run entry documented in the matrix.
C's queue half, historical G Job runs and the successful and first failed Demo
are checked separately. G was reused through dependency analysis of the Job
routes, Worker and bootstrap with Service routes disabled. It is outside the
13-run script. Before the UI change, removing precisely the additive
service-scoped stable revision projection reproduces the recorded API hash.
Current permission and UI runs cover that projection. The extracted positive
rollback helper ran in B/P. The older F/R paths do not call it. Production
and invoked Demo source match the successful Demo manifest. No fresh runtime
regression was needed for this documentation and evidence review.

The evidence register retains the underlying failures and repairs, including
the first Service startup/fixture incidents, transient HTTP/DB diagnostics,
version ledger repair, permission async-log assertion, independent UI source
guard, Docker access blockers and the Demo DuplicateTable failure followed by
a complete exit-0 rerun. The respective acceptance and tester reports link
their original records. Tool calls lacking a session or exit are recorded as
uncertain. No application outcome is attributed to them.

Freeze artifacts are under
`runs/m3s-evidence-audit-20261203T170805-5d7f35ca/`.
`exit-source-evidence-freeze.json` contains the Git HEAD and worktree status,
production/configuration hashes, verifier and fixture hashes, and indexed
original evidence file hashes. `exit-delivery-documents.json` captures final
documentation separately, after signoff edits. Neither manifest hashes itself.
The evidence index includes the successful Demo's five screenshots and
browser/result records, artifact hashes within the results, capacity ledgers,
and failure records. It leaves historical files in place. Environment and
dependency observations are in the load/Demo tester reports and ENVIRONMENT,
with actual lock and requirements files in the source freeze.

### Technical handoff

Owners can deploy the fixed v1 HTTP Service, poll details and history, read
bounded logs, use the controlled HTTP entry, stop/delete and use the supported
v2 update and previous-stable rollback. PostgreSQL records intent, operations,
leases, runtime identity, observations and reservations. The Service agent
observes a long-running owned container. The Job Worker executes one finite
attempt and publishes checked results. Both use the same node budget. Owned
exit, command drain and absence proof precede release for a claimed Service.
Update/rollback uses stop-first replacement, fresh probes and immutable
revision provenance. Restart adoption is limited to ADR-015's pinned completed
v1 DEPLOY and fenced handoff.

The three load rounds used one Service and two Jobs each. Each had 100 HTTP
200 responses, seven expected 503 responses and zero unexpected errors. Peak
reserved capacity was 2 CPU / 512 MiB and final occupancy zero. Client readiness
was 2.345–2.490 s, STOP confirmation 2.535–2.981 s and each round's maximum
sampled HTTP latency 0.117–0.169 s. See the [raw measurement index](M3S_LOAD_STAGE_TESTER.md)
for timing boundaries, Docker samples and Job results. RootFS and runtime Config
matched across rounds. Image IDs differed and the precise metadata cause is
unverified. These are local observations under the fixed protocol.

From the prepared local repository, `.local/api-venv/bin/python scripts/demo_m3s.py`
reproduces the [core Demo](M3S_DEMO.md). The [runbook](M3S_RUNBOOK.md) identifies
the installed environment and retained baselines it needs. The review covers
the isolated prepared environment. It does not cover clean-machine installation.

The [recovery window inventory](M3S_TEST_MATRIX.md#recovery-window-inventory--deliberately-bounded)
separately records executed positive adoption, conservative refusal, and
unverified recovery. UPDATE and ROLLBACK cleanup/capacity/startup interruptions,
actual ambiguous Docker command recovery, generic offline STOP/DELETE recovery,
other rollback cleanup failures, API/PostgreSQL restart, real host/network loss,
handoff receipt crash and repeated epoch takeover are not covered by the bounded
adoption evidence. Automatic migration/restart/rollback and persistent data
restoration are outside M3S. A refused adoption and retained UNKNOWN reservation
remain diagnostic states.

### Formal disposition

**PASSED.** All required M3S engineering exit conditions are satisfied within the
bounded contract. [Independent overall review](M3S_EXIT_STAGE_TESTER.md) confirms
the original evidence, source applicability and all 53 labelled matrix links.
The main and independent static audit entries both exited 0. The 47 production,
84 verifier/fixture and 196 archived evidence hashes matched at final verification.
Formal M3S remains IN_PROGRESS until user/external final signoff. P1-09 is USER_PENDING under [Phase 01](phases/PHASE_01.md#p1-09--learn-and-design-the-jobservice-distinction-23-h-m0).
It requires the user's own reviewed Q1–Q3 answers and remains a prerequisite
in the candidate workflow. The recorded Phase 01 engineering authorization
allows local engineering to proceed independently. PLAN gives M3S an M3
engineering dependency and specifies no additional P1-09 engineering gate.
This review makes no change to either condition.

After formal M3S signoff, PLAN places M4 next. Its local/one-cloud work depends on
M3S and explicit provider and budget approval.

## Formal engineering signoff — 2026-12-08

**Engineering ACCEPTED. M3S is formally closed within its frozen local
single-node scope.** This disposition supersedes earlier pending statements.
The user accepted the engineering result and explicitly authorized closure.

- The user reported an external ChatGPT **PASSED** review of the uploaded
  exit reports, STATUS, audit and freeze JSON, and prior delivery reports.
  External checks covered the uploaded package and its internal consistency.
  Direct Mac workspace inspection and runtime execution were outside that review.
- The earlier [local independent reviewer](M3S_EXIT_STAGE_TESTER.md),
  `/root/matrix_stage_tester`, inspected original records, checked source
  applicability and ran the static audit. The archived Demo preserves
  the original main-session execution and independent raw, image and CLI
  verification roles. See the [Demo report](M3S_DEMO_STAGE_TESTER.md).
- This turn verified the current bytes of the 47 production/configuration,
  84 verifier/fixture and 196 evidence files, and existence of 68 indexed
  run directories. All matched. The local check also matched 119 historical
  audit source hashes and 13 results hashes against the freeze. The matrix
  holds 30 Primary, 18 Supplemental and 5 Cross relations with zero unresolved
  run references. Runtime evidence retains its archived execution dates.
- Original freeze SHA-256 is
  `c1a857f9cd3a8989e2643da283539b2203f5ac86cf88becd6394ba2ad51a8f07`.
  The signoff delta and checkpoint preflight are in
  `runs/m3s-formal-signoff-20261208T023343-5729aaf4/`.
  The prior source, evidence and document snapshots remain intact.

The [recovery window inventory](M3S_TEST_MATRIX.md#recovery-window-inventory--deliberately-bounded)
retains all exercised, unverified and excluded branches. P1-09 remains
USER_PENDING, with the user's own Q1–Q3 and the existing Phase 01 learning
and candidate workflow requirements. See [Phase 01](phases/PHASE_01.md)
and [the original questions](PLAN.md#p1-09-conceptual-review-rules-and-deferred-details).
M4 remains unstarted. PLAN requires M3S and explicit provider/budget approval.

## M3/M3S code reading index

Read the cited entry points before attempting each experiment. Commands run
from the repository root. Python unit experiments use the project virtualenv.
For a Python test pattern below, use
`.local/api-venv/bin/python -m unittest discover -s tests -p '<pattern>'`.
The integration experiments require the prepared isolated local environment
and retained baselines in the corresponding runbooks. They are study options,
with their execution evidence indexed in the stage matrices.

| Topic | Files and actual entry points | Small experiment |
| --- | --- | --- |
| Job and Service lifecycles | `api/main.py` `submit`, `api/services.py` `create` / `mutate`, `api/service_state.py` `representation` | Run `test_service_state.py` and inspect the fixtures for current intent, operation outcome and observation. |
| API and PostgreSQL state | `api/control.py` `cancel` / `report`, `api/services.py` `report`, `api/migrations/` | Run `sh scripts/verify_m3_cancel.sh` and trace cancellation and attempt transitions in the run evidence. |
| Atomic claim and shared admission | `api/control.py` `lock` / `claim`, `api/services.py` `node_lock` / `sync`, `api/scheduling.py` `reservations` / `admission_reason` | Run `test_scheduling.py` for the boundary rules. For database arbitration, use `.local/api-venv/bin/python scripts/verify_service_queue.py`. |
| Worker and Service Agent | `worker/main.py` `Worker.run_once` / `execute`, `service_agent/main.py` `Agent.run` / `cycle` | Run the core Demo and compare the finite Job attempt with the repeated Service observations. |
| Docker runtime and cleanup | `worker/runtime.py` `inspect` / `terminate`, `service_agent/runtime.py` `cleanup` / `verify_cleanup` | Run `test_service_agent.py`, focusing on the absence and identity guards. |
| Lease, fencing and epoch | `api/control.py` `owned` / `heartbeat`, `api/services.py` `fenced`, `api/service_recovery.py` `recover` | Run `test_service_recovery.py` for preconditions, or `sh scripts/verify_service_restart.sh` for the bounded real restart path. |
| UNKNOWN and manual reconciliation | `api/control.py` `expire`, `api/reconciliation.py` `classify` / `reconcile`, `api/service_state.py` `operation_view` | Run `test_reconciliation.py` for Job evidence classification. Compare the controlled Service loss case in `sh scripts/verify_service.sh`. |
| Health probes and readiness | `service_agent/runtime.py` `probe`, `service_agent/main.py` `cycle`, `api/service_state.py` `representation` | Run `test_service_state.py` for stale and late-health cases. |
| UPDATE and previous-stable ROLLBACK | `api/services.py` `mutate` / `report` and the Service schema migrations | Run `sh scripts/verify_service_rollback.sh` and follow the revision IDs through the refusal and restoration cases. |
| Permissions and minimal UI | `api/main.py` `principal`, `api/services.py` `member` / `owned` / `agent_principal`, `web/src/session.js` `createSession` | Run `npm --prefix web test` for session isolation. Use `.local/api-venv/bin/python scripts/verify_service_permissions.py` for the API matrix. |
| Tests, faults and runbook | [M3 matrix](M3_TEST_MATRIX.md), [M3S matrix](M3S_TEST_MATRIX.md), [runbook](M3S_RUNBOOK.md), `scripts/demo_m3s.py` `DemoRun.run` | Run `.local/api-venv/bin/python scripts/demo_m3s.py`. For the separate rollback fault use `sh scripts/verify_service_rollback_failure.sh`. |

The exercises are a reading and reproduction index. The user walkthrough in
Phase 01 supplies the personal understanding assessment.
