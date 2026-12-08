# Independent explicit previous-stable rollback — 2026-12-02

**Bounded owner rollback accepted:**rollback entry20,healthy update9,original
Service20 and bounded restart17 independently passed66 gates,0 failed,0 not run.
Each top-level shell exit0 was directly observed. This accepts healthy-v2→saved-
previous-v1 restoration and failed-first-v2 rejection,not rollback failure or
interrupted version recovery. M3S stays IN_PROGRESS;P1-09 awaits the user.

## Contract-derived branch and static review

Read AGENTS,Service rollback/stable-chain contract,ADR-014,Phase03S,rollback task
and healthy/failed-update evidence. No blocking contradiction was found before
execution. The controlling distinction is **previous**,not last:

| Starting evidence | Contract/result tested |
| --- | --- |
| First v2 UPDATE failed;stable(v1,null),failed v2 still held |409 NO_PREVIOUS_STABLE,no ROLLBACK operation,no state/capacity change;then existing late-health/owner-STOP path |
| v2 UPDATE actually succeeded;stable(v2,v1) |Freeze saved previous-v1 revision/image/full configuration;separate ROLLBACK,stop-first cleanup/fresh claim/two probes;success stable(v1,v2) |

No failed UPDATE was silently relabeled as a successful rollback starting point.
The new010 guard permits only an accepted operation targeting the prior pointer;
idempotency replay precedes target reselection. Runtime assignments retain their
own revision through cleanup,not whichever desired revision was most recently
requested. Common version-control/agent/schema changes warrant current regressions.

## Actual independent executions and source attribution

| Root command | Actual records under runs/ | Passed/failed/not run | Direct exit |
| --- | --- | --- | --- |
| sh scripts/verify_service_rollback.sh | researchdock-api-20261202T220535-c2dd8b00;researchdock-api-20261202T220634-4074595f |10+10/0/0 |0(session3680) |
| sh scripts/verify_service_update.sh | researchdock-api-20261202T220851-7004384d |9/0/0 |0(session35314) |
| sh scripts/verify_service.sh | researchdock-api-20261202T220938-e631e113;researchdock-api-20261202T221254-93f836d3 |14+6/0/0 |0(session29861) |
| sh scripts/verify_service_restart.sh | researchdock-api-20261202T221313-2bbda1c5;researchdock-api-20261202T221641-50885499 |10+7/0/0 |0(session16759) |

All suites ran serially on new isolated resources.122-file freeze matched before/
after;full manifest copied into all seven run directories. Every mapped source
hash matches,all in-run source drift arrays are empty,221 recorded subprocesses
exit0 and all442 output references exist.22 Service units actually pass in the
recorded environment gate. Detailed source/identity/curve/Engine audit:
runs/researchdock-api-20261202T220634-4074595f/stage-tester-rollback-audit.json.

No frozen code was edited by the independent tester;no installation,clock/lease/
deadline change,pruning,commit,push or new delegation. Main's original sandbox
failure215848-78401e41 and smoke snapshots remain separate,not rewritten as
independent runtime passes. No new independent failure required a retry.

## Refusal after real failed v2 — ten complete failure gates

220535-c2dd8b00 executes the full inherited FailedUpdateRun:real fixed-v2 health503
before probe1,natural startup expiry,FAILED/HEALTH_CHECK_FAILED,stable preservation,
actual late healthy reports and exact owner STOP. RefusalRun adds the owner
rollback request while failed v2 is genuinely running/held. No original failure
assertion,late-health or STOP method is skipped;thus a duplicate standalone
failed-update10 entry was unnecessary.

At rejection counts remain2 operations,2 runtimes,1 held allocation. Full stable
chain remains saved-v1 image/configuration plus previous=null;old DEPLOY and failed
UPDATE projections stay unchanged. Owner receives409 NO_PREVIOUS_STABLE;B404,
other dedicated capabilities/no credential401. No ROLLBACK row or target revision
is created. Later same-CID HTTP200 does not reopen failed UPDATE;ordinary explicit
STOP alone releases after proof. Final held0. Rejection is not a ROLLBACK_FAILED
runtime operation and does not certify the separate failed-rollback gate.

## Actual rollback from healthy v2 — ten-gate matrix

| Gate | Observed result |
| --- | --- |
| Source/adapter units | PASSED |
| Isolated PostgreSQL | PASSED |
| Rollback revision schema/allocation ledger | PASSED |
| Fixed images/API | PASSED |
| Healthy v1 saved immutable configuration | PASSED |
| Healthy v2 promotion with previous v1 | PASSED |
| Owner rollback frozen target/auth/replay/stale fencing | PASSED |
| v2 cleanup/FIFO/independent restored runtime/first probe | PASSED |
| Second probe/stable swap/replay/normal STOP | PASSED |
| Owned teardown/evidence retention | PASSED |

Positive Service4b9f9310-9cef-4aa8-a030-df28283f72a7;
DEPLOY0ad5434c-d1c5-42c1-bb82-6ed75d23b351;
UPDATEaad3269e-e891-4f0f-9e28-c7775b16fac2;
ROLLBACKa49b16e6-ed0d-4874-ba22-0cb83b49a620.

The target is the original revision b6bae265-737b-4cb6-b199-d2e1ace1331c,
versionv1,image sha256:320bfcfcdf780a27b5bc8e8536c871591c4db4eff5c7d3c8875c6303c6dbe400,
full approved configuration{message:service-a}. Source v2 revision
e96d6abc-7145-4d07-b6aa-9db297237a46 carries message:service-b.
Persisted target/source and full immutable row match the saved chain;no replacement
revision is manufactured. Final DB assertion confirms2 revisions/3 runtimes.

| Observation | Desired/observed and controlled owner entry | Resource/history evidence |
| --- | --- | --- |
| Healthy v2 before rollback |v2/v2,200 actual v2/service-b | Both prior operations SUCCEEDED,stable(v2,v1) |
| ROLLBACK accepted |saved v1/old v2,503 |Old v2 reservation held,target frozen;two old histories unchanged |
| Old v2 cleaned |saved v1/retained v2 raw,503 |WAITING_CAPACITY/WAITING_JOB_QUEUE,no held Service;real Job executes first |
| First restored probe |v1/v1,new runtime,503 |successes1,ROLLBACK RUNNING;stable still(v2,v1) |
| Second restored probe |v1/v1,200 exact v1/service-a |successes2,ROLLBACK SUCCEEDED;stable(v1,v2) |
| Original-key post-success replay |still frozen v1,200 v1 |Same operation/applied=false;no new reservation/runtime or target-v2 reselection |
| Normal final STOP |STOPPED,503 |Exact restored-runtime release;all three historical runtime rows unheld |

Both original DEPLOY and successful UPDATE **full API projections** are equal to
the pre-rollback saved histories through final STOP. There is one ROLLBACK,not
a rewritten UPDATE or new DEPLOY. Same-key concurrent requests are replay races
after initial acceptance;they reuse its operation. Different active key409;
caller-supplied revision target422. B404 and unrelated capability401 are tested
on this eligible real object before owner success.

Three old-v2 reports use its actual captured token/epoch/generation,valid prior
container/probe payload and a higher sequence;all409 STALE_SERVICE_REPORT at
accepted rollback,first new probe and after completion. No token is persisted
in the report. The owner's entry remains503 before restoration readiness and
returns saved v1 afterward;late old-v2 publication never reopens a v2 route.

## Exact release,fresh admission and Engine intervals

Old v2 runtime62e38e1b-be83-4d7a-9620-7dc1653ffa9c/CID
63c682267e3e350ccc9084b74388bf9376cbf978ebb80a8bd11d7c297ab81ab5
is exited/drained/removed under ROLLBACK. EXIT_VERIFIED event37 precedes RELEASED40
at14:06:57.518950Z. Its evidence includes independently verified exit and scoped
container/network absence. The intervening Job703d5614-379a-4644-814a-cb516ed2ba6c
successfully executes before fresh Service RESERVED41 at14:07:00.530348Z.
ROLLBACK_SUCCEEDED48 occurs14:07:03.235971Z. No inherited allocation slot.

Restored runtime4de20ef0-6972-4aff-95a5-f5e6a0a45ad5/CID
c48dfaff2a3eefd59da0342779aade525e011eaf4eaee0fe3912668f61428838
is new and differs from both initial-v1 and v2 identities,while reusing saved-v1
revision/image/configuration. Its normal STOP has EXIT_VERIFIED57 then RELEASED60;
final occupancy0. This is image/configuration restoration,not data rollback.

Committed resource-curve.json records CPU1→0→2→0→1→0→2→0→1→0,with explicit
source IDs/txids and held-Service count. Exact reservation peaks are Service1,
node2CPU/256MiB;these are budgets,not hardware-utilization samples. Complete
same-Engine inspect/exit intervals independently confirm no live-Service overlap:

| Actual workload | Engine start UTC | Engine finish UTC |
| --- | --- | --- |
| Original v1 |14:06:42.161936635 |14:06:47.865359721 |
| Job before v2 |14:06:49.191416013 |14:06:49.555299763 |
| v2 |14:06:52.498952292 |14:06:56.705600461 |
| Job before restored v1 |14:06:58.011088295 |14:06:58.533002461 |
| Restored v1 |14:07:01.231535296 |14:07:05.001260840 |

DB event timestamps are not measured commit timestamps;the shared node lock
supplies release/claim transaction ordering. Engine intervals are compared only
within the Engine,without subtraction from host/DB clocks. Execution-budget
peak is likewise one Service and2CPU/256MiB in this fixed envelope.

## Regression disposition and remaining scope

Healthy9 was rerun because UPDATE/ROLLBACK share phases. Refusal suite actually
reran all original failed-update10 methods,so no duplicate entry was needed.
Current Service20/restart17 were also rerun because010,assignment/agent/report/
projection changed;old passing hashes were not treated as new-code execution.
Unrelated full M1/M2 suites were not run. Original Service core and each restart
negative suite intentionally retain one UNKNOWN DB allocation;their verifier
container removal is not product reconciliation. Both rollback-suite DBs and
healthy control end0. Evidence/configs/volumes remain retained separately.

This accepts only the specified healthy-v2 previous-stable restoration and
failed-first-v2/no-previous refusal. Failed ROLLBACK startup/cleanup,interrupted
version operations,other previous-present nonhealthy starts,multiple restore
cycles,Service UI,phase load/demo and P1-09 remain unaccepted. Earlier HTTP/DB
incidents remain root-cause unknown;current successful regressions do not cure
or erase them. M3S IN_PROGRESS;no release or next implementation is implied.
