# Independent accepted-ROLLBACK startup failure — 2026-12-03

**Accepted ROLLBACK→startup-health failure slice ACCEPTED:**new failure11 and
original positive rollback10 passed21 gates,0 failed,0 not run. Both top-level
exit0 values were directly observed. M3S remains IN_PROGRESS;P1-09 awaits the
user. This is startup503 failure,not rejection before operation creation or an
UPDATE failure. Interrupted rollback,other failures,UI/load/demo remain open.

## Contract and source review before execution

Read AGENTS,existing Service rollback/stable/deadline/late-health rules,Phase03S,
accepted previous-stable rollback and new rollback-failure task. No product gap
or contradictory required assertion was found. Known unhealthy evidence only
ends the accepted ROLLBACK at its natural new-runtime DB deadline;it must record
ROLLBACK_FAILED while preserving prior stable/history and retaining capacity.
Late health is observational truth,not permission to resurrect a terminal action.

The only shared executable change extracts original positive RollbackRun setup
through its before_probe_1 window into prepare_restored. Positive restore_first_probe
calls that setup then retains its original two-probe success assertions. Production
API/agent/schema/images remain byte-identical to the prior accepted snapshot.
The new failure subclass uses a real healthy v2,an owner-accepted ROLLBACK and
new restored-v1 container;it does not forge reports or change deadline/lease.

All125 freeze hashes matched before/after;full manifest copied into both actual
run directories as stage-tester-source-freeze.json. Both in-run/current mapped
source drift arrays are empty.66 subprocess commands exit0;all132 output
references exist. No frozen source was edited,dependencies installed,clocks/
leases/deadlines adjusted,resources pruned or new agents delegated by stage_tester.
Actual commands ran strictly serially:

| Entry | Actual record under runs/ | Passed/failed/not run | Direct exit |
| --- | --- | --- | --- |
| sh scripts/verify_service_rollback_failure.sh | researchdock-api-20261203T010358-471c33a3 |11/0/0 |0(session85161) |
| .local/api-venv/bin/python scripts/verify_service_rollback.py | researchdock-api-20261203T010522-4362e6af |10/0/0 |0(session74805) |

Detailed independent audit:failure run/stage-tester-rollback-failure-audit.json.
No independent failure or blind retry occurred. Main's original010005 sandbox
failure and010140 smoke are preserved distinct records,not substituted for these.

## Failure matrix and real identities

| Required gate | Result |
| --- | --- |
| Source/adapter units | PASSED |
| Isolated PostgreSQL | PASSED |
| Rollback schema/allocation ledger | PASSED |
| Fixed images/real API | PASSED |
| Healthy original v1 saved | PASSED |
| Healthy v2/previous-stable chain | PASSED |
| Owner ROLLBACK accepted/frozen target | PASSED |
| New restored-v1 real503/natural ROLLBACK FAILED/held capacity | PASSED |
| Late real healthy reports/original-key replay cannot revive | PASSED |
| Explicit STOP exact cleanup/release/failed history retained | PASSED |
| Owned teardown/evidence retention | PASSED |

Service87f48c12-ef9c-4794-ae5a-9f4825a72025;
successful DEPLOYaa4335c3-2c6d-410e-96cf-b05705a2e9c5;
successful UPDATEabd48b4b-4f85-47cf-9876-795bb4ff0730;
**actual accepted ROLLBACK8a357a8e-9d8d-441d-a269-58ca37e181b3**.
New restored runtimefc650bb3-ae05-4139-b13a-2c0c18dcc347,
CID2b872f8563321864c39fa922c7f8a026a6a7b42d4834ff95f9cc2f80a4949523.
The failure projection's type=ROLLBACK,state=FAILED,reason=ROLLBACK_FAILED;
selected revision51845496-99c0-4cec-9b0f-d93920fc9704 is saved v1.
No NO_PREVIOUS_STABLE request or failed UPDATE is counted as this proof.

## Actual observations,not inferred readiness

| Snapshot | Operation/current evidence | Owner entry |
| --- | --- | --- |
| Healthy v2 before rollback |DEPLOY/UPDATE succeeded,stable(v2,v1) |200 v2 |
| ROLLBACK accepted |target saved v1,old v2 observation/allocation retained |503 |
| Old v2 cleaned,Job ahead |WAITING_JOB_QUEUE,no held Service;real Job executes before new reservation |503 |
| First restored-v1 probe503 |ROLLBACK RUNNING,PROBING,one failure |503 |
| Second restored-v1 probe503 |ROLLBACK still RUNNING,UNHEALTHY;startup window not shortened |503 |
| Natural deadline |Same ROLLBACK FAILED/ROLLBACK_FAILED,NOT_READY,restored CID still RUNNING/held |503 |
| After actual late HTTP_OK reports |Current HEALTHY but FAILED/NOT_READY/closed route,allocation held |503 |
| Explicit owner STOP pending |new STOP generation;raw health may be UNKNOWN,exact restored CID still running,held |503 |
| Confirmed STOP |STOPPED,allocation released,failed ROLLBACK and stable chain unchanged |503 |

Fixture first reads the new fixed root and proves v1/service-a,then SIGUSR1
makes direct /healthz return503 with revision=v1 before releasing first agent
probe. Fixture health evidence is distinct from both owner entry503 and accepted
agent/controller observations. It is never substituted for readiness publication.

DB launch_claimed_at2026-12-02T17:04:17.800419Z;
deadline17:04:47.799898Z;
completed_at17:04:48.843871Z (Asia/Shanghai2026-12-03T01:04:48.843871+08:00).
Actual deadline-minus-launch timestamp29.999479s reflects the existing separate
clock_timestamp()+30s deadline and following launch-timestamp SQL statement;
completion is1.043973s after the actual deadline. No fixture edits/shortened
thresholds or cross-host/Engine subtraction establish this failure.
Exactly one runtime/operation-bound ROLLBACK_FAILED event61 appears;no
ROLLBACK_SUCCEEDED event exists. The triggering observed report is503.

After SIGUSR2,the same restored CID answers200. Independent audit matches every
dated restored-v1 DB OBSERVED probe to an actual agent report's checked_at,CID,
ROLLBACK ID,generation3 and lease epoch0. Late HTTP_OK DB events63/64 received
17:04:50.862346Z and17:04:52.901282Z;the second has successes2/current HEALTHY.
These reports went through the real control publication path,not only a direct
fixture check. Neither changes the failed operation,stable references or access.

## Stable chain,history,replay and exact release

Throughout the rollback window,full stable rows remain:

| Pointer | Immutable reference and approved configuration |
| --- | --- |
| last |revisiond2dcb493-301a-46ef-b80f-4401cb057ccf,versionv2,image sha256:041865844c1a75f71f1bee7b7ac9d33ed1e510e97697f5c856398fb345695c63,configuration{message:service-b} |
| previous |revision51845496-99c0-4cec-9b0f-d93920fc9704,versionv1,image sha256:71c91a423477be04eb1bb52977fcc096a4f734d9fd97b2d57f0bcd276d367574,configuration{message:service-a} |

Canonical full-chain SHA256 before/after is identical:
7bb4668483f20b8945335f9de716affb754866b9918b0cbd1b3a49935dfa157a.
Both old successful operations'full API projections are identical at every
rollback observation through STOP. The failed ROLLBACK full projection remains
identical after late health and STOP;no implicit promotion or history rewrite.

Two original-key replays(after failure and after late health)return the same
ROLLBACK/applied=false,selected saved-v1 target,and unchanged counts3 operations/
3 runtimes/1 allocation. No additional execution or fresh rollback selection.

Owner STOP53e9fa7e-ab31-4a1e-895a-d26ef724e965 holds capacity while its deterministic
cleanup gate still has a running restored CID. DB sequence:failed61→late63/64→
STOP COMMAND_DRAINED68→EXIT_VERIFIED72 at17:04:55.588922Z→final DRAINED74→
unique restored-runtime RELEASED75 at17:04:55.892440Z. Its operation is the STOP,
not the failed ROLLBACK. API independently verified exact exit and scoped container/
network absence before release. Failure or health recovery itself never releases.
DB audit times are not directly measured commit timestamps.

Committed resource curve retains explicit IDs/transactions and CPU
1→0→2→0→1→0→2→0→1→0 through initial update,rollback and final STOP. Peak held
Services1,node2CPU/256MiB. All three runtime rows end released;both new test DBs
finish held0. Records/volumes/private configs remain retained;only owned runtime
resources are removed. This is budget accounting,not a hardware-utilization claim.

## Regression applicability and conclusion

The positive rollback10 was actually rerun because its helper changed;all its
original target/replay/health/promotion/cleanup assertions pass. Prior accepted66
records220535/220634/220851/220938/221254/221313/221641 have identical mapped
production hashes to current files. UpdateRun/FailedUpdateRun,original Service20
and RestartRun paths do not call the new RollbackRun.prepare_restored;their
bounded historical evidence remains applicable. This is not a statement that
the older archived whole-script footprints match:the unused rollback helper and
new verification scripts differ. No unnecessary full20/17 rerun or unexecuted
script was counted as current execution.

Only accepted ROLLBACK startup503→natural FAILED→late-health immutability→owner
STOP acceptance closes here. Other rollback failures,operation interruption or
recovery,other starting states,UI,phase load/demo and whole M3S closure remain
open. Previous HTTP/DB incident causes remain unknown;passing current tests does
not cure them. M3S IN_PROGRESS;P1-09 pending;no commit,push or next feature.

### Direct positive-control gate results

| Original positive rollback gate | Result |
| --- | --- |
| Source/adapter units | PASSED |
| Isolated PostgreSQL | PASSED |
| Rollback schema/allocation ledger | PASSED |
| Fixed images/API | PASSED |
| Healthy v1 saved immutable configuration | PASSED |
| Healthy v2/previous v1 promotion | PASSED |
| Owner frozen rollback target/auth/replay/stale fencing | PASSED |
| Old v2 cleanup/FIFO/new restored runtime/first probe | PASSED |
| Second restored probe/stable swap/replay/normal STOP | PASSED |
| Owned cleanup/evidence retention | PASSED |
