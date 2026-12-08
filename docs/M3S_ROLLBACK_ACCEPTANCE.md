# Owner previous-stable rollback evidence — 2026-12-02

Status:**bounded previous-stable rollback ACCEPTED**:independent rollback/refusal20,
healthy9,Service20 and restart17 pass66/0/0. M3S IN_PROGRESS,
P1-09 awaits the user. Scope is **successful healthy v2→saved previous v1**;
failed first UPDATE with previous=null is a proven rejection,not a recovery.

Authority:[contract](../api/SERVICES.md#explicit-previous-stable-rollback--2026-12-02),
[task/read-only target review](M3S_ROLLBACK_INCREMENT.md),ADR-014,Phase03S.

## Target decision and actual entries

The user preferred failed-v2 restore but explicitly allowed the contract's
permitted path plus rejection of the other. Existing stable-chain text requires
previous_stable,never current last_stable. No policy change was invented to make
(v1,null)rollback succeed. Both main and read-only reviewer agreed before target
implementation. Additive010 preserves001–009 and existing exact release rules.

Root:`sh scripts/verify_service_rollback.sh`,independent direct exit0,serial:

| Starting state | Actual run under runs/ | Actual outcome |
| --- | --- | --- |
| Natural FAILED first v2,held,stable(v1,null) | researchdock-api-20261202T220535-c2dd8b00 |10/0/0;owner409 NO_PREVIOUS_STABLE,no ROLLBACK operation,then original late-health/STOP |
| Successful healthy v2,stable(v2,v1) | researchdock-api-20261202T220634-4074595f |10/0/0;real ROLLBACK selects saved v1,then normal restored STOP |

Refusal identity:Servicefa152036-3a5b-41a1-aed5-3f956df08413,
failed UPDATEde742778-6b4c-463d-93de-88543272fdca. Before/after request counts
are2 operations/2 runtimes/1 held,chain unchanged(v1,null). No selected target
or ROLLBACK ID exists. Exact v2 remains held,then existing explicit owner STOP
e97d4208-ae08-48ea-bdbb-e64c8e3020dc completes proof/release. The suite inherits
the full original failed-update10 including real503/deadline,late-health
immutability and STOP. Historical211906-ef6659a9 evidence remains untouched.

## Positive actual Service and frozen selection

- Service4b9f9310-9cef-4aa8-a030-df28283f72a7.
- Original DEPLOY0ad5434c-d1c5-42c1-bb82-6ed75d23b351;
  successful UPDATEaad3269e-e891-4f0f-9e28-c7775b16fac2;
  ROLLBACKa49b16e6-ed0d-4874-ba22-0cb83b49a620.
- Selected original v1 revisionb6bae265-737b-4cb6-b199-d2e1ace1331c,
  image sha256:320bfcfcdf780a27b5bc8e8536c871591c4db4eff5c7d3c8875c6303c6dbe400,
  full approved configuration{message:service-a},identical to pre-update save.
- Source v2 revisione96d6abc-7145-4d07-b6aa-9db297237a46,
  image sha256:18f938b3902acb68bfd2e638d3098eab24722deca1a692aa4ac5db90d6dc494d,
  configuration{message:service-b}.
- Source v2 runtime62e38e1b-be83-4d7a-9620-7dc1653ffa9c,
  CID63c682267e3e350ccc9084b74388bf9376cbf978ebb80a8bd11d7c297ab81ab5.
- Restored v1 runtime4de20ef0-6972-4aff-95a5-f5e6a0a45ad5,
  CIDc48dfaff2a3eefd59da0342779aade525e011eaf4eaee0fe3912668f61428838;
  distinct from both prior original-v1 and v2 runtimes/CIDs.

Both original DEPLOY and successful UPDATE full projections stay unchanged.
Exactly two immutable revisions remain with three total execution runtimes;
rollback references original v1 instead of creating a new same-version revision.

| Observation | Selected revision | Actual runtime | Owner entry | Operation | Node reservation |
| --- | --- | --- | --- | --- | --- |
| Healthy v2 before request |No rollback yet;previous is saved v1 |Source v2 |200,v2/service-b |UPDATE SUCCEEDED |1CPU/256MiB |
| ROLLBACK accepted |Original v1 frozen |Still source v2 |503 |ROLLBACK RUNNING/CLEANING_OLD |1CPU/256MiB |
| v2 cleanup confirmed |Same v1 |Only historical released source v2 |503 |PENDING/WAITING_CAPACITY,WAITING_JOB_QUEUE |0 |
| First valid restored probe |Same v1 |New restored v1 |503 |RUNNING/STARTING_NEW |1CPU/256MiB |
| Second probe/restoration complete |Same v1 |Same new v1 |200,v1/service-a |SUCCEEDED/COMPLETE |1CPU/256MiB |
| Original key replay after stable swap |Still same v1,not newly previous v2 |No additional runtime |200,v1/service-a |Same ROLLBACK/applied=false |1CPU/256MiB |
| Final normal STOP |Same saved revision |Restored runtime exited/cleaned |503 |STOP SUCCEEDED |0 |

Rows retain each response's own timestamps in update_points and are not claimed
atomic across endpoints. Exact-runtime private gates stabilize cleanup and
probe boundaries. Runtime/image/config/operation fields are explicit projections
or privileged verifier reads,not owner-selected image/config injection. Operator
preparation/Job execution/gates remain distinct from real owner API requests.

## Capacity,permissions and late reports

Rollback old cleanup reuses exact inspect,command drain,exit capture,scoped
container/network absence and unique release under the node lock. New v1 claim
does not inherit the old slot:Job703d5614-379a-4644-814a-cb516ed2ba6c runs first,
then new reservation. resource-curve.json is committed ordered evidence,not
polling-only maxima. Old v2 RELEASED precedes restored RESERVED and two new v1
health observations;final STOP ends0. No two held Service instances are allowed.

Ordinary B404;agent/Job Worker/read/reconcile/no credentials401;owner target
override422. Same-key concurrent replays after acceptance and completion do not
increase operation/runtime counts. Completion swaps stable(v2,v1)→(v1,v2);
replay resolves persisted operation before reading the new previous pointer.
Different key during active rollback409. Privileged fixture captures actual old
v2 lease/token,valid observation payload,operation,generation and a high sequence;
real report requests receive409 STALE_SERVICE_REPORT before/after source cleanup.
They cannot open entry after only one new-v1 probe or overwrite completed restore.
Ownership tokens are never persisted in reviewed evidence.

## Preserved first failure and final independent regressions

215848-78401e41 retains the first sandbox Docker denial;outside-sandbox main
smoke215948-870fc18f/220047-5d3ddb08 passed10+10 but is not the independent
execution above. No product assertion failure was hidden/repaired. All original
failed-update/STOP runs and current new DBs/evidence remain preserved. No prune,
clock/lease change,dependency installation,commit or push. Final freeze/regression
and independent report findings follow.

[Independent report](M3S_ROLLBACK_STAGE_TESTER.md) confirms all four actual root
entry exits0 and all122 frozen files unchanged before/after. Seven fresh run
source-drift arrays empty;221 child commands exit0 and442 referenced outputs
exist. Each environment's22 Service units pass. Main updated progress documents
only after the independent tester released the freeze.

| Actual entry / portion | New run under runs/ | Passed / failed / not run |
| --- | --- | --- |
| verify_service_rollback.sh — failed-v2 refusal/original STOP | researchdock-api-20261202T220535-c2dd8b00 |10/0/0 |
| Same entry — previous-v1 restoration | researchdock-api-20261202T220634-4074595f |10/0/0 |
| verify_service_update.sh | researchdock-api-20261202T220851-7004384d |9/0/0 |
| verify_service.sh — core | researchdock-api-20261202T220938-e631e113 |14/0/0 |
| Same entry — queue | researchdock-api-20261202T221254-93f836d3 |6/0/0 |
| verify_service_restart.sh — recovery | researchdock-api-20261202T221313-2bbda1c5 |10/0/0 |
| Same entry — refusal | researchdock-api-20261202T221641-50885499 |7/0/0 |
| Total | Strictly serial suites,no automatic retry |66/0/0 |

Failed-update10 actually executes through the refusal subclass's full original
methods;it is not only an old result reference or a separately claimed command.
Shared version/control/010 changes justify the current healthy9/Service20/
restart17 reruns. Earlier healthy/failure/restart acceptances remain historical
snapshots;the old failed-update STOP record was preserved rather than edited.
Original Job scheduler/Worker code remains unchanged;no unrelated M1/M2 suite.

Actual committed curve has ten transitions:original v1→0→Job2CPU→0→v2→0→
Job2CPU→0→restored v1→0. Peak held Services1,node2CPU/256MiB;not a sampled
peak. Separate complete Engine intervals show five non-overlapping executions
(three Services and two Jobs),without cross-clock duration arithmetic. v2
RELEASED40 at14:06:57.518950Z precedes restored RESERVED41 at14:07:00.530348Z;
first restored good OBSERVED46 cannot open entry;second good publication yields
ROLLBACK_SUCCEEDED48 and OBSERVED49. Normal STOP uniquely releases restored
runtime at RELEASED60,14:07:05.765040Z. DB event times are audit insertion times;
node locking proves transaction order,not directly measured commit timestamps.

Both rollback runs,healthy control and queue supplement end held0. Original
Service observer-loss and each restart negative matrix deliberately retain one
quarantined DB allocation;verifier teardown does not impersonate product release.
All old resources/evidence remain preserved. Prior HTTP/DB incidents remain
root-cause unknown,not claimed cured by these passing executions.

This closes **healthy successful-v2→saved previous-v1** rollback and the specified
failed-first-v2 rejection. It does not restore failed-v2 from(last=v1,previous=
null);that is prohibited by current previous-only contract. Induced rollback
failure,rollback/update interruption,other previous-present starting states,
legacy populated-DB upgrade,UI,phase workload/demo remain unaccepted. M3S stays
IN_PROGRESS;P1-09 awaits user. No commit or push.

## Subsequent accepted-operation failure evidence — 2026-12-03

The [new startup-failure increment](M3S_ROLLBACK_FAILURE_ACCEPTANCE.md) supplies
the previously missing accepted ROLLBACK→FAILED evidence. It is independent of
this66 baseline's pre-operation409 and does not relabel that refusal. No product
source changed;positive rollback preparation was extracted and actually rerun.
New failure11/positive10 records and precise historical applicability are linked
there. Original successful/null-previous results and first failures remain intact.
