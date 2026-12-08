# Phase 03S — bounded local HTTP Service

Authority: [PLAN M3S](../PLAN.md#milestones-and-dependencies), [ADR-007](../DECISIONS.md#adr-007).
Dependency: [M3 local engineering accepted](../M3_EXIT_REVIEW.md).
Status: **Engineering ACCEPTED and formally closed on 2026-12-08** within the local single-node scope. [Formal signoff](../M3S_EXIT_REVIEW.md#formal-engineering-signoff--2026-12-08).
At contract review no separate Service implementation/order existed. This phase refines
PLAN's existing scope, not a new generic platform or authorization to implement
all increments at once. The first real slice is evidenced below.

## Required scope and order

1. [Lifecycle/operation contract](../../api/SERVICES.md) and independent read-only
   implementation reuse/testability reviews; first [vertical slice definition](../M3S_FIRST_INCREMENT.md).
2. Fixed v1 local Service deploy/start→real owned container→continuous inspect /
   HTTP health→owner status/logs/restricted access→controlled stop/delete. Include
   stale/UNKNOWN,duplicate/conflict/fencing,object isolation and shared Job
   capacity from this first executable increment. Not a throwaway docker-start demo.
3. Fixed v2 update and explicit previous-stable rollback, failure separation,
   inventory after local agent restart and bounded resume/cleanup. No replacement
   launch before unresolved old execution is inspected; no automatic recovery.
4. Complete two-user/scoped-capability matrix and minimum Service polling UI,
   phase failure matrix,demo/runbook and measured bounded repeatable workload.

Full phase gates remain deploy/health/log/status/update/rollback/stop/delete,
strict permissions/audit/stale observations,separate induced health/update/
rollback failures,owned cleanup preserving unrelated workloads,shared capacity
and minimal UI. First-slice acceptance will not close M3S. Target is local only,
fixed template,one example project/test environment,one active instance. No
cloud,public exposure,arbitrary images/configuration,replica manager or secrets UI.

## Current authorized deliverables

- [x] Draft explicit desired/container/HTTP/operation dimensions and information
  sources/times,component ownership,staleness,request conflicts and evidence rules.
- [x] Read-only independent implementation reuse review, including no existing
  post-Worker observer; [findings and disposition](../M3S_CONTRACT_REVIEW.md).
- [x] Independent stage_tester testability review and recheck;all material draft
  findings resolved. Conclusion:contract reviewed,not runtime accepted.
- [x] First executable slice implemented and independently accepted: [runtime
  evidence](../M3S_FIRST_ACCEPTANCE.md),20/20 final gates and shared Job15/11/13.
- [x] Phase behavior matrix and core Demo/runbook delivery independently reviewed; see the delivery closure below.
- [x] Overall engineering exit review and independent evidence verification. See [final review](../M3S_EXIT_REVIEW.md#overall-engineering-exit-review--2026-12-04).
- [x] Formal M3S engineering signoff. The user authorized closure after external review of the submitted evidence package. P1-09 remains USER_PENDING in Phase 01.

Design defaults are specified/unmeasured; planned entrypoints are not verified
launch commands. Existing M3 evidence remains applicable: no code/schema/runtime
changed in this contract turn. P1-09 remains awaiting the user's answers, separate
from engineering design/review. No runs directory,sub-agent development,commit,
push or implementation acceptance is implied by a checked contract item.


## First executable increment accepted — 2026-12-01

Actual root entry `sh scripts/verify_service.sh` now runs14 lifecycle+6 queue
gates sequentially in independent fresh DBs. Final independent records
173651-922212bb and173954-d851a5a3 pass20/20,entry exit0;see linked acceptance
and stage_tester report for exact identities/times/source/first failures.
Migrations006/007,Service control/API,continuous agent,fixed v1 image and shared
Job reservations are implemented. Both legitimate HTTP503 health failure and
observer loss preserve historical deploy success;confirmed cleanup releases
only exact owned capacity. Core UNKNOWN test intentionally retains its DB
reservation after verifier teardown;normal/supplement paths are zero.

This supersedes the earlier documentation-only Not run statements for this slice
only. Update/rollback,full agent takeover/restart inventory,Service UI,remaining
failure coverage and whole-phase repeatable demo remain unaccepted. M3S stays
IN_PROGRESS;P1-09 awaits the user's answers. No cloud,public route,auto restart,
role expansion,subsequent feature,commit or push.

## Bounded restart increment — 2026-12-02

Item3 has no hard update-before-inventory dependency. Accepted local v1 is the
prerequisite for this explicitly authorized subset;version work remains open.
[ADR-015](../DECISIONS.md#adr-015) and [restart evidence](../M3S_RESTART_ACCEPTANCE.md)
define completed-v1 only:persisted pins/audited epoch handoff,new observations,
no CREATE/START replay,and no release from EXITED evidence alone.

Independent real-process live/exited recovery and refusal matrix passed17/17.
Both primary paths preserve exactly one allocation until owner STOP proves
exit/command drain/owned cleanup;then blocked Job claims. Negative races and
unresolved commands retain their own allocations. Current affected first-slice
regression remains blocked by recorded transport/database incidents;latest
entry5 passed/1 failed/14 not run. Therefore this increment is not closed.
The next required evidence is a completed current first-slice regression after
diagnosis,not broader restart/version/UI work. M3S remains IN_PROGRESS.

### Regression closure after diagnosis — 2026-12-02

The pending disposition above describes preserved failed runs. After two
read-only incident reviews and transparent instrumentation,independent current
root entry125310-61012d63(14)+125623-a37158bb(6) passed20/0/0,exit0,no source
drift or automatic retries. [Final independent report](../M3S_DIAGNOSTIC_STAGE_TESTER.md).
Old response loss and DB timeout were not reproduced;causes remain unknown.
Production/contract and restart assertions unchanged,so prior independent17
remains applicable. [Bounded restart increment accepted](../M3S_RESTART_ACCEPTANCE.md).
This supersedes only its open regression blocker. Unfinished-command recovery,
version update/rollback,Service UI,phase workload/demo remain open. M3S stays
IN_PROGRESS;P1-09 awaits the user's answers.

## Healthy fixed v1→v2 update accepted — 2026-12-02

[Contract/task and read-only review](../M3S_UPDATE_INCREMENT.md),
[actual acceptance](../M3S_UPDATE_ACCEPTANCE.md),
[independent tester](../M3S_UPDATE_STAGE_TESTER.md).
Additive009 implements immutable revision records and UPDATE phases. Existing
stop-first/no-surge policy is retained:entry closes at acceptance,old cleanup
releases exact reservation,new launch re-enters Job precedence/capacity,two fresh
v2 probes promote stable(v2,v1). Original DEPLOY history remains succeeded.

Independent update9 plus current originalService20 and boundedRestart17 pass
46/0/0,three entry exit codes0,114-file freeze unchanged during execution.
Normal final v2 STOP releases all its capacity. First test-ledger failure is
preserved and repaired without weakening cleanup assertions. These results
supersede the earlier 'update not implemented' statements only for healthy
v1→v2;they do not close full version-update failure coverage or all item3.

Next separate acceptance is induced failed update and explicit previous-stable
rollback. UPDATE-interrupted agent recovery,Service UI,remaining failure matrix,
phase workload/demo remain open. M3S IN_PROGRESS;P1-09 awaits the user. No next
increment starts here,no commit or push.

## Fixed v2 startup503 failure accepted — 2026-12-02

[Task/read-only findings](../M3S_FAILED_UPDATE_INCREMENT.md),
[acceptance](../M3S_FAILED_UPDATE_ACCEPTANCE.md),
[independent report](../M3S_FAILED_UPDATE_STAGE_TESTER.md).
Review found the existing failure/late-observation/owner-STOP behavior meets this
slice. No product/API/agent/image/schema change was required. Shared positive
verifier preparation was extracted and reused by a new real failure entry.

Independent failure10 plus healthy9 control pass19/0/0,two direct root exit0,
117-file freeze unchanged during execution. Real v2 health503 persists through
natural DB deadline before FAILED;original v1 history and full stable/config
chain stay(v1,null). Accepted late200 observations cannot promote/reopen access.
Failed v2 keeps its allocation until explicit owner STOP's exit/drain/absence
proof releases it once. Both normal new runs end0;first environment failure kept.
Original20/17 remain same-production/invoked-code historical evidence,not new
executions. This closes the single induced startup-health failure,not arbitrary
UPDATE failures or automatic recovery. Explicit rollback,UPDATE interruption,
Service UI,phase workload/demo and other failure limits remain open. M3S stays
IN_PROGRESS;P1-09 awaits the user. No next feature,commit or push.

## Owner previous-stable rollback accepted — 2026-12-02

[Target review/task](../M3S_ROLLBACK_INCREMENT.md),
[acceptance](../M3S_ROLLBACK_ACCEPTANCE.md),
[independent tester](../M3S_ROLLBACK_STAGE_TESTER.md).
Existing contract requires previous,not last stable. Fresh failed first v2 with
(v1,null)therefore proves409 NO_PREVIOUS_STABLE,no operation/runtime/allocation
change,and the original late-health/STOP cleanup. True rollback runs separately
from healthy successful v2(v2,v1),selects original v1 row/image/full config,
cleans v2 before new capacity admission,uses fresh runtime/CID and two probes,
returns actual v1/service-a,swaps(v1,v2),then normal STOP releases0.

Additive010 and generalized version-phase routing preserve001–009 and Job
scheduling. Independent rollback20(including full failed-update10),healthy9,
current originalService20 and restart17 pass66/0/0,four root exits0.122-file
freeze unchanged during execution. Original first failures/history/STOP evidence
retained. Only this start-state pair is accepted;no last-stable recovery policy
or automatic rollback was introduced. Induced rollback failure,interrupted
version operations,other starts,UI,phase load/demo and P1-09 remain open.
M3S IN_PROGRESS;no next feature,commit or push.

## Accepted ROLLBACK startup503 failure — 2026-12-03

[Task/evidence search](../M3S_ROLLBACK_FAILURE_INCREMENT.md),
[acceptance](../M3S_ROLLBACK_FAILURE_ACCEPTANCE.md),
[independent tester](../M3S_ROLLBACK_FAILURE_STAGE_TESTER.md).
The prior66 proves successful rollback and pre-operation409;it does not prove
an accepted operation failed. A new independent run records an accepted
ROLLBACK reaching FAILED/ROLLBACK_FAILED after restored-v1 actual503 to
natural DB deadline. Stable/image/config stays(v2,v1);owner entry remains503.
Late accepted200 reports and original-key replay cannot change failure/stable/
route. Capacity remains held until explicit owner STOP exit/drain/absence proof.

No production change was necessary. New failure11 and rerun positive10 pass
21/0/0,two direct entry exit0,125-file freeze unchanged during tests. Prior66
keeps its historical same-production/dependency scope;it is not claimed rerun.
The extracted positive helper is covered by actual current10. Old failures and
raw DB evidence preserved. This closes startup-health failure only;cleanup/
uncertain-command failures,version interruption,other starts,UI,phase load/demo
and P1-09 remain open. M3S IN_PROGRESS;no next feature,commit or push.

## Minimum Service polling UI accepted — 2026-12-03

[Exit dependency audit](../M3S_EXIT_REVIEW.md) found no specified interrupted
version-operation window as UI prerequisite. [Service UI acceptance](../M3S_UI_ACCEPTANCE.md)
and [independent report](../M3S_UI_STAGE_TESTER.md) record actual Chrome controls,
status/logs/access,accepted rollback failure then later health200 without revival,
owner STOP proof/release,identity fencing and original Job/reader regression.
Final UI8 + currentService20 + Job/reader8 pass36/0/0,three shell exits0;
145-file final freeze has no drift. Earlier source-guard exit1 is preserved.
Only the snapshot's scoped stable revision/version projection changed product
code;no lifecycle,agent,admission or schema behavior changed. Historical66 and
later21 remain separate applicable evidence,not newly rerun totals.

This supersedes earlier 'Service UI open' statements for the minimum UI only.
Complete permission-matrix consolidation,measured repeatable Service workload,
and phase failure matrix/demo/runbook/signoff remain required. Other interruption
windows remain unverified limitations rather than invented UI blockers. M3S stays
IN_PROGRESS;P1-09 awaits the user. No commit,push or next increment started.

## Service permission matrix accepted — 2026-12-03

Item4's complete two-user/scoped-capability matrix is now independently accepted.
[Authoritative matrix and execution](../M3S_PERMISSIONS_ACCEPTANCE.md),
[independent tester](../M3S_PERMISSIONS_STAGE_TESTER.md). Current permissions11
plus core14/queue6 pass31/0/0; historical restart positive evidence has checked
source applicability. No product behavior changed. First failures are retained.
Next is measured fixed Service workload, then whole-phase matrix/demo/runbook;
M3S remains IN_PROGRESS and P1-09 awaits the user.

## Fixed bounded Service workload accepted — 2026-12-03

Item4's measured repeatable workload is independently accepted under the
[frozen protocol and actual results](../M3S_LOAD_ACCEPTANCE.md),
[independent sub-agent tester](../M3S_LOAD_STAGE_TESTER.md). Three fresh mixed
Service/Job rounds and affected queue regression pass33/0/0,four exits0.
Transaction reservations,actual HTTP/Engine evidence,complete client inventory
and artifact reconciliation,STOP proof/release and unrelated sentinel survival
are recorded. This closes the fixed small workload only; whole-phase failure
matrix and demo/runbook remain next. M3S IN_PROGRESS;P1-09 awaits the user.

## Stage matrix and core Demo/runbook delivery — 2026-12-04

[Stage matrix](../M3S_TEST_MATRIX.md) maps30 engineering behavior requirements to
raw evidence with current applicability and explicit unsupported windows.
[Independent matrix review](../M3S_MATRIX_STAGE_TESTER.md) accepts D01;no broad
runtime rerun was needed. [Demo](../M3S_DEMO.md),[runbook](../M3S_RUNBOOK.md) and
[scoped independent verification](../M3S_DEMO_STAGE_TESTER.md) close D02 using
new real Chrome/API/DB/agent/Worker reproduction8/8,exit0. Execution transport is
root;independent reviewer checks raw results/images/CLI. Duplicate-ledger harness
failure is preserved,then minimally repaired and completely re-executed.
Manual follow-up and optional extensions are not claimed rerun. Required delivery
is complete within that scope;overall M3S exit review remains next and is not
performed here. M3S IN_PROGRESS;P1-09 USER_PENDING;no M4 or release.
