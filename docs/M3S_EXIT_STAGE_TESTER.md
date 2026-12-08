# Independent M3S overall engineering exit review — 2026-12-04

Result: **PASSED — bounded local engineering exit conditions satisfied**.
M3S remains **IN_PROGRESS**, awaiting user and external final acceptance.
Actual independent reviewer: `/root/matrix_stage_tester`, acting as stage_tester
under the explicit user request; no custom-agent configuration is claimed.
This is Executed / Static-only evidence and source review,not new Service,
Worker,Chrome or fault-recovery runtime execution.

## Actual independent checks

Exact command from repository root:
`.local/api-venv/bin/python scripts/audit_m3s_evidence.py`.
Direct exit0; this turn's independent record:
`runs/m3s-evidence-audit-20261203T170736-aa353915/audit.json`.
The timestamp is UTC; review date in Asia/Shanghai is2026-12-04.
Audit stdout/stderr and source manifest are retained. The script reads13
selected raw records; it does not automatically cover every registry entry.

The reviewer separately opened C's queue023633-818ab2ee,G's three Job regression
records171123-7e8693c0/173058-b249f7dc/171319-6c20a231,and both Demo003025-
f8a239bb/003130-60f32d46. Their result counts,changed paths and output-file
existence checks are saved alongside audit.json in independent-extra-audit.json.
These extra records are not falsely counted in the13 scripted records.

Independent systematic parsing of every S01–S30 forward mapping and all11
evidence groups found53 labelled relations,zero forward-only or reverse-only
relations after correction. Actual exit0 check output is preserved as
independent-matrix-index.json. Labels Primary,Supplemental and Cross match in
both directions; a cross assertion is not promoted into full scenario proof.

## Mapping correction review

The pre-correction discrepancy record identifies4 forward-only and11 reverse-
only links. The reviewer checked their semantic repair against invoked code/raw
results,not merely formal symmetry:

- C genuinely supplements S05(capacity denial/Service allocation),S06(its actual
  queue supplement),S07(real STOP held/cleanup/release/Job successor). It does
  not establish browser polling or identity-response fencing.
- P's STOP/release path is Cross for S07,not the primary full cleanup proof.
- U actually executes a healthy page UPDATE to v2 and verifies its result and
  stable version; Cross for S15 is sound. Its accepted rollback startup failure
  does not prove successful restoration,so U is removed from S17.
- R's positive recovery and negative authorization supplement S24;refusal is
  never described as successful recovery. C/Q share S28 capacity/queue checks,
  not the whole original Job concurrency/permission suite.
- Load does not DELETE;restart does not reproduce live paused START supersession;
  core late DEPLOY health is not null-previous rollback refusal;UI does not
  induce the log-capture failure. Unsupported reverse claims are removed.

No new runtime behavior or fictitious archived assertion was added to repair
an index. This documentation defect did not invalidate the primary evidence.

## Formal engineering exit conditions

| Condition and authority | Independently reviewed actual basis | Disposition / boundary |
| --- | --- | --- |
| Fixed template,lifecycle,dimensions,health,owner reads;Phase2/SERVICES | C14 and P11 raw API/state/agent/Engine snapshots | S01–S04,S20–S23 historical applicable;202 is not readiness |
| Shared budget/FIFO and owned STOP/DELETE proof;Phase2/ADR-014 | C/Q,three L rounds,ordered reservation curves and events | S05–S09,S28–S30 applicable;UNKNOWN holds are not cleared |
| Lease/fencing/stale and bounded restart;Phase3/ADR-015 | R actual new-process running/exited cases,epoch replay/races/refusals;C observer loss | S10–S14 applicable;completed pinned v1 DEPLOY only |
| Healthy UPDATE,previous-stable ROLLBACK,separate induced failures;Phase3 | F/B/X raw accepted operations,actual503 deadlines,late reports,stable chain and STOP proof | S15–S19 applicable;failed startup differs from pre-acceptance409 |
| Full scoped permissions and minimum UI;Phase4 | P35 equal write-invariant pairs and exact DTO;U real browser assertions,owned B content and identity fencing | S22–S26 applicable;historical UI36 is not new execution |
| Original Job invariants and affected integration;M3 prerequisite | G archived original suites,unchanged invoked Job paths;J actual browser;C/P/L enabled-Service integration | S27/S28 applicable;M3 engineering scope not enlarged or re-signed |
| Fixed bounded repeatable workload;PLAN146/Phase4 | L1/L2/L3 actual1/2/1/2/2/4 reconciliation,2CPU/512MiB peak,final0,100x200+7x503,unexpected0 | S29/S30 applicable;not scale/SLA/physical-peak proof |
| Matrix D01;Phase4 | Current corrected53-relation map and independent static audit | VERIFIED_CURRENT_RUN for delivery audit,not runtime |
| Core Demo/runbook D02;Phase4 | New full003130-60f32d46,8/8,exit0,5 Chrome assertions/PNGs,4 downloads,STOP proof then waiting Job | VERIFIED_CURRENT_RUN with explicit execution/review roles |

No unresolved mandatory engineering behavior gap or necessary product regression
was identified. All30 behavior rows retain VERIFIED_HISTORICAL. D01/D02 retain
VERIFIED_CURRENT_RUN with different execution natures;P01 is USER_PENDING.
These are requirement-status counts,not an additive total of overlapping
historical36/31/66/21/33 execution groups.

## Source applicability and failure preservation

The13-record script independently confirms raw outputs and recorded hashes.
Current product matches mapped runs except api/services.py's later scoped stable
DTO;removing exactly that block reproduces the older hash. Current C/P/U cover
owner authorization and field scope. Old broad inventories include a modified
positive rollback helper not invoked by F/R;its changed positive branch is
actually executed in B/P. Additional G differences are classified in the matrix:
Service-only bootstrap/cases/test code and unrelated load/UI paths do not replace
original Job assertions;J/C/P/L provide affected shared integration coverage.
G's unknown original top-level exit is left unknown,not inferred from PASSED.

The successful Demo has no current mapped source drift. First Demo raw record
has5 PASS/1 FAIL/2 NOT_RUN from duplicate test-ledger installation;successful
fresh rerun has8 PASS/0 FAIL/0 NOT_RUN. Only Demo fixture duplication was removed.
No production code changed in delivery or overall review. First lifecycle,
transport/database,fixture,source-guard and environment failures remain linked
from the accepted increment reports. Unreturned interrupted tool calls retain
unknown process outcome;they are not invented application failures.

The previous independent Demo reviewer actually viewed screenshots01/03/05,
verified raw events/artifact hashes and ran three CLI --help checks. Its reviewer
is this same agent;the actual complete Demo process was started via main-session
transport,not independently launched here. Manual retained-environment restart
and optional extension demos remain unexecuted. Core automated reproduction is
accepted only on the prepared isolated local environment,not a clean-machine
installer. Current review reopens raw Demo evidence;it does not claim new Chrome
execution or new screenshot capture.

## Limits,personal acceptance and formal state

The matrix preserves each NOT_COVERED window:UPDATE and ROLLBACK interruption
at cleanup/wait/startup;actual ambiguous Engine-command recovery;generic offline/
failed STOP/DELETE cleanup;other accepted-rollback cleanup failures;in-flight
API/PostgreSQL restart;real host/network loss;handoff commit/receipt crash and
multiple sequential epoch takeover. Conservative refusal/UNKNOWN holdings are
verified where indicated,but are not successful recovery. These windows are
outside the accepted bounded adoption increment under ADR-015/SERVICES and are
not newly promised or retrospectively declared passing. Automatic relocation,
relaunch,rollback,data restore and general host recovery remain OUT_OF_SCOPE.
Image/config rollback does not restore persistent data. Load's identical RootFS/
runtime Config does not imply identical top-level image IDs or reproducible build.

PLAN's M3S milestone and Phase03S require accepted M3 engineering;they do not
list P1-09 as a separate automated M3S engineering gate. PLAN128 and Phase01
still require the user's own conceptual answers;Phase01 retains learning/model-
comparison dependencies and its explicit bounded-engineering authorization.
Thus engineering exit can be ready while P1-09 remains USER_PENDING. This review
neither answers it nor changes its dependencies. Personal understanding is not
satisfied. Formal M3S closure is not performed: user/external final acceptance
and any remaining personal-learning acceptance must be handled explicitly.
No new formal stage state is invented;STATUS remains IN_PROGRESS.

Final decision: no mandatory engineering blocker,overall engineering review
PASSED within the frozen contract. Stop for user/external acceptance. M4 remains
unstarted and requires formal M3S dependency plus explicit provider/budget
approval under PLAN. No commit,push,release,cloud deployment or new recovery
promise follows from this review.

## Final freeze verification

The reviewer independently read and hashed the main-session final inventory
`runs/m3s-evidence-audit-20261203T170805-5d7f35ca/exit-source-evidence-freeze.json`.
All47 production,84 verifier/fixture and196 original-evidence hashes match,
68 archived run directories are indexed,and unresolved references are0.
Actual independent check exit0; supplemental JSON is
independent-final-freeze-check.json in this review's audit directory. Git HEAD
and initial dirty-worktree inventory are recorded without staging or rewriting
user changes. Final delivery documents are intentionally frozen separately
after signoff wording; the manifest does not hash itself.

The latest matrix now separates all three UPDATE interruption phases,all three
ROLLBACK phases,and handoff receipt versus repeated epoch takeover. This is
more precise limitation indexing,not additional execution or changed scope.
The independent PASSED engineering conclusion remains unchanged.
