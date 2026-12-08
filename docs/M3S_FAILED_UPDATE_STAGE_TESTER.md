# Independent fixed v2 startup-failure acceptance — 2026-12-02

**Bounded startup-health-failure slice ACCEPTED:**independent failure10 and
healthy-update9 positive control passed19 gates,0 failed,0 not run. Both actual
root entries exited0. Whole M3S remains IN_PROGRESS;P1-09 awaits the user.
Rollback,interrupted UPDATE recovery,other update failures,UI and stage load/demo
are not certified by this execution.

## Scope and frozen-source review

Read AGENTS,the fixed-v2-failure contract,ADR-014,Phase03S,healthy-update evidence
and M3S_FAILED_UPDATE_INCREMENT. No mandatory product gap was found before the
run. Existing API failure guard,terminal-operation immutability,stable revision
promotion gate,continuous agent observation and guarded STOP release implement
the specified behavior;this increment adds evidence,not a new failure policy.

All117 source/contract freeze hashes matched before/after. Full manifests were
copied into both actual run directories as stage-tester-source-freeze.json.
Both in-run drift arrays and current mapped source drift are empty.64 recorded
subprocess commands all exited0;all128 output references exist. Actual failure
suite environment ran21 Service units successfully. Independent detailed audit:
runs/researchdock-api-20261202T211906-ef6659a9/stage-tester-failed-update-audit.json.

No frozen code was edited by the independent tester;no installation,pruning,
clock/deadline/lease change,delegation or parallel test execution occurred.

| Actual command | Record under runs/ | Gate counts | Direct top-level exit |
| --- | --- | --- | --- |
| sh scripts/verify_service_update_failure.sh | researchdock-api-20261202T211906-ef6659a9 |10 passed,0 failed,0 not run |0(session3768) |
| sh scripts/verify_service_update.sh | researchdock-api-20261202T212042-b1e10df1 |9 passed,0 failed,0 not run |0(session20910) |

## Failure ten-gate matrix

| Required gate | Actual result |
| --- | --- |
| Source/adapter units | PASSED |
| Isolated PostgreSQL | PASSED |
| Revision schema/allocation ledger | PASSED |
| Fixed images/real API | PASSED |
| Healthy v1 and full stable chain | PASSED |
| Owner UPDATE authorization/idempotency/closed entry | PASSED |
| Real v2 HTTP503,natural deadline failure,retained capacity | PASSED |
| Late real healthy reports cannot revive failed UPDATE | PASSED |
| Owner STOP exact exit/cleanup/release and unchanged history | PASSED |
| Owned teardown/evidence retention | PASSED |

Positive control repeats all nine healthy-update gates on the extracted helper,
including distinct runtime/image,old cleanup/Job FIFO,new two-probe readiness,
promotion(v2,v1) and normal final STOP. Healthy success and induced failure are
separate real runs;one is not substituted for the other.

## Same-object identities and observation points

Service b200832f-501d-4aa7-9707-e5583e7f42a6;
original DEPLOY b2041ee3-55c6-4657-9161-71a0b692b46b;
UPDATE02b452e9-d777-4b2d-968b-2513fcc849b0;
STOP5515d170-21e3-41f5-8d9c-a9b671ddd645.

Original v1 CID2ea5f1e5eaf6de9cd7374680ffd1a4df6eff217508824b985b91e4c2126bddbd
is removed before v2 launch;successful filtered container/network inventories
confirm absence,not an inspect error. New v2 runtime
f9f35c20-4408-497c-b955-bdbb93f4ba15 and CID
136c3987b2a426219e4c9de79ccb4b2d24e589b7586b5d32be9faa88382776b1
remain the same through503,failure,late200 and explicit STOP.

| Actual API snapshot | Operation / health / capacity | Owner entry |
| --- | --- | --- |
| Before update |v1 DEPLOY SUCCEEDED,healthy1CPU/256MiB;stable(v1,null) |200,v1 |
| UPDATE accepted |desired v2,old v1 observation;allocation held |503 |
| Old cleaned,new waits behind Job |No Service allocation,WAITING_JOB_QUEUE;real Job runs before new claim |503 |
| First v2 failed probe |UPDATE RUNNING,PROBING,one503,new allocation held |503 |
| Two v2 failed probes |UPDATE still RUNNING,UNHEALTHY;two failures alone do not end startup |503 |
| Natural deadline failure |FAILED/HEALTH_CHECK_FAILED,NOT_READY,v2 physically RUNNING,held=true |503 |
| Late two good reports |Current HEALTHY,true HTTP200 observations;historical UPDATE remains FAILED,NOT_READY,serving=false,held=true |503 |
| Owner STOP accepted |New STOP generation,old raw health may become UNKNOWN;container RUNNING,allocation held |503 |
| STOP confirmed |STOPPED,held=false;UPDATE failure retained |503 |

## Natural deadline and real probe provenance

The fixed v2 root was actually ready before SIGUSR1. Direct container /healthz
returned503 with revision=v2 at21:19:23.959949+08:00,while probe1 was still held.
This is a fixture precondition;it is not owner-proxy evidence or an accepted
control observation. First real agent probe checked at13:19:24.098221Z and
accepted DB OBSERVED event27 at13:19:24.226264Z reports HTTP_STATUS_FAILED503.
There are16 actual503 agent/control/DB observations including the deadline trigger.

DB launch_claimed_at13:19:22.968875Z;
DB deadline13:19:52.968337Z;
FAILED completed_at13:19:53.938829Z.
The measured deadline-minus-launch timestamp is29.999462s:the unchanged API sets
clock_timestamp()+30s,then records launch_claimed_at in the next SQL statement.
No deadline shortening/extension was injected. Failure completes0.970492s after
the actual DB deadline,not after a fabricated host/Engine elapsed threshold.
UPDATE_FAILED event42 is bound to this UPDATE and new runtime;the triggering
503 OBSERVED follows within the same guarded publication transaction.

After failure,SIGUSR2 makes the same container actually healthy. Direct fixture
HTTP200 is not sufficient proof:agent reports with checked_at13:19:55.864211Z and
13:19:57.882496Z are accepted as DB events44/45 at13:19:55.952303Z and
13:19:57.985016Z. The second records successes2/current HEALTHY. Independent audit
matches every dated v2 DB probe to an actual agent report with the same checked_at,
CID,runtime,UPDATE,desired generation2 and lease epoch0. No new execution/epoch
or fake local-only 'healthy' assertion supplies these observations.

## History,stable chain,replay and cleanup proof

At every recorded point the full original DEPLOY projection is identical,
including IDs,generation,revision,status,reason,times,phase and superseded_by.
The complete stable reference remains revision058f9f9f-dbdf-4c9d-8372-c038f2b701f8,
versionv1,image sha256:7894d0dd6d423939b7b06a003dcb269a83da78bfbd61784c298961031d66d8f2,
configuration{message:service-a},previous=null. No failed-v2 image/config is promoted.
Last stable is history,not a live v1 fallback:its original CID/network are absent.

Original-key replay after failure returns the same operation/applied=false;
counts remain2 operations,2 runtimes,1 held allocation. Late health and owner STOP
do not mutate the failed UPDATE projection. Start after failure is rejected409.

The STOP gate holds a genuinely running v2 and its allocation before cleanup.
Ordered DB proof:COMMAND_DRAINED event48;EXIT_VERIFIED52 at13:20:00.676560Z;
final COMMAND_DRAINED54;RELEASED55 at13:20:01.076910Z. Release belongs to the STOP
operation and exact v2 CID,with independently verified exit and scoped container/
network absence. Exactly one RELEASED event exists for v2;failure itself or late
health never releases. DB event timestamps are not measured commit timestamps.

Committed resource-curve.json shows CPU1→0→2→0→1→0:old Service,release,intervening
Job,Job release,new v2,explicit STOP. Peak held Services1,node2CPU/256MiB;all final
runtime rows released and final zero occupancy. No reserve slot transfer or
cleanup-before-proof shortcut was used. Both new run DBs/artifacts/evidence remain
retained;teardown affects only their owned resources.

## Regression applicability and acceptance boundary

All mapped production hashes(API/Worker/agent/images/tasks/migrations)match the
accepted healthy9/original20/restart17 records202708-3a91a67d,
202820-37fb0ead,203134-1296687b,204750-dc140388 and205115-662632ac.
The only shared executable change extracts existing healthy verifier preparation
into prepare_v2 for UpdateRun/FailedUpdateRun;healthy9 was actually rerun and
passed. Original Service20 and RestartRun17 do not call this helper;no production,
shared scheduling or assertion change warrants unrelated reruns. The new contract
section states the preexisting failure rule;it does not relax behavior.

Main's earlier211609 Docker sandbox failure and211640 smoke remain separate
records;this independent19 result does not rewrite them. No independent failure
occurred and no automatic retry was used. Previous transport/DB faults remain
historical unknowns,not claimed cured by this pass.

This closes only fixed-v2 startup503→natural failure→late-health immutability→
explicit-owner-STOP acceptance. Explicit rollback,UPDATE interruption/recovery,
other release failures,UI,load/demo and P1-09 remain open. M3S IN_PROGRESS;
no commit,push,release or broader recovery claim.
