# Healthy local v1→v2 update evidence — 2026-12-02

Status:**healthy fixed local v1→v2 increment ACCEPTED**:independent healthy9,
affected Service20 and restart17 passed on the frozen final version. M3S remains IN_PROGRESS;P1-09
awaits the user. Failure update/rollback are separate future acceptance slices.

Authority:[contract](../api/SERVICES.md#fixed-healthy-local-v1v2-update--2026-12-02),
[task and read-only review](M3S_UPDATE_INCREMENT.md),[Phase03S](phases/PHASE_03S.md).

## Actual independent healthy update

Root command:`sh scripts/verify_service_update.sh`,direct exit0;
`runs/researchdock-api-20261202T202708-3a91a67d/results.json`:9/0/0.
The main-session smoke170658-731ad6ce passed9 on its own snapshot;it does not
substitute for this independent execution. Actual final IDs:

- Service3d8665b9-276b-4b4f-8ee2-17d1e38474fc;
  original DEPLOY8f17200c-cbac-4363-9e63-79cde66b6d4f;
  UPDATEefa556c2-caf8-4bd4-91fa-fb0eb80fa060.
- v1 runtime6faccac9-b734-4535-adf5-a771e095634f,
  CIDf8b44b3aa9f0473a1bcd5bca5fc3868e253cae2c5781405f5a6c7a2aa2051935,
  image sha256:de8678a04c8b984b58bb867f1fa6b085131c8eab4f9631bb6df2a18f23c25d71.
- v2 runtime00df9132-8845-40d9-911b-4b733e5b0a8f,
  CID5be715571d98320a8f6ed171b85f4351e125561446d21af756950439a93fdebd,
  image sha256:fb00c78f9c630f267b663edbd2298091b874bd23061aa7824e41d51d0a4bc23b.

| Observation | Desired / observed version | Actual owner entry | Current operation | Node reservation CPU / MiB |
| --- | --- | --- | --- | --- |
| Before update |v1/v1 |200,v1,service-a |DEPLOY SUCCEEDED |1/256 |
| Accepted,old cleanup gated |v2/v1 |503 SERVICE_NOT_READY |UPDATE RUNNING/CLEANING_OLD |1/256 |
| Old cleanup proven,new claim behind queued Job |v2/v1 raw historical observation |503 |UPDATE PENDING/WAITING_CAPACITY,WAITING_JOB_QUEUE |0/0 |
| First valid v2 probe,second gated |v2/v2 |503 |UPDATE RUNNING/STARTING_NEW |1/256 |
| Update completed |v2/v2 |200,v2,service-b |UPDATE SUCCEEDED/COMPLETE |1/256 |
| Normal STOP after update |v2/v2 |503 |STOP SUCCEEDED |0/0 |

Rows are separate explicit API/entry/node observations,each retaining its own
snapshot time in update_points;they are not a fictional multi-endpoint atomic
read. Private exact-runtime gates stabilize the intermediate windows. Prep,
Job execution and gates are verifier actions;owner mutations and controlled
entry/probe requests are real API/HTTP,Docker actions performed by the agent.

Old1CPU/256MiB remains held until exact independent exit/drain/container/network
absence proof. Then UPDATE does not become SUCCEEDED:it releases and waits.
Jobbcdc0372-848f-4122-9a02-3e3210d9487b executes successfully before replacement
claim. New runtime has independent token/CID/revision/image and two fresh probes.
Same-key replay competition before cleanup and replay after success keep one
UPDATE operation,two total runtimes,at most one held Service. This does not
claim two concurrent initial creations from zero;replay race starts after first
acceptance. Changed-body/same-key and another active key409;other owner404,
narrow capabilities/no credentials401. Old report409 cannot overwrite new state.

The original DEPLOY remains SUCCEEDED and stable chain is(v2,v1). Both runtime
records survive;old container/network do not. Final normal STOP cleans v2 and
releases exactly once. resource-curve.json is committed transaction evidence
ordered under the shared node lock,not a sampled maximum:held Service peak1,
total CPU peak2(including the intervening Job),memory peak256MiB,end0. Docker
identity/isolation and scoped inventories support actual resource disposition.

## Preserved failures

141506-36188222 records Docker socket permission denial in sandbox,then explicit
outside-sandbox execution proceeded.164031-69710625 records7 passed/1 failed/
1 not run:the test-only curve trigger referenced NEW.state on a Service runtime
row,so PG rolled back release and API returned503. Actual original stopped-DB
logs identify the expression;ledger-failure-diagnosis.json preserves it. Repair
only nests table-specific record-field branches. This is a verifier defect,not
evidence the production cleanup assertion should be weakened. Old allocation
was retained and failed environment preserved. No prune,clock/lease change,
ignored assertion or fabricated success. Earlier import-order preflight stopped
before Run initialization;no artificial run record was invented for it.

## Closure boundary

The [independent report](M3S_UPDATE_STAGE_TESTER.md) confirms all three root
entry exit codes0,114-file freeze unchanged before/after,and all five new run
source-drift arrays empty.155 child commands exited0;310 referenced outputs
exist. Main changed only progress documents after the tester released the freeze.

| Entry | New run under runs/ | Passed / failed / not run |
| --- | --- | --- |
| sh scripts/verify_service_update.sh | researchdock-api-20261202T202708-3a91a67d |9/0/0 |
| sh scripts/verify_service.sh — core | researchdock-api-20261202T202820-37fb0ead |14/0/0 |
| Same root entry — queue | researchdock-api-20261202T203134-1296687b |6/0/0 |
| sh scripts/verify_service_restart.sh — recovery | researchdock-api-20261202T204750-dc140388 |10/0/0 |
| Same root entry — refusal | researchdock-api-20261202T205115-662632ac |7/0/0 |
| Total | Serial independent execution,no mutation during acceptance |46/0/0 |

The update normal STOP ends held0. Original core observer-loss and both restart
negative matrices deliberately retain one quarantined DB reservation each;
their verifier teardown is not product release. Queue ends0. No reservation was
cleared to pass. Original Job admission/scheduling/Worker code is unchanged;
current update/first-slice/restart paths exercise affected Service capacity use,
so no unrelated M1/M2 suite was repeated. Old17 records alone were not treated
as current proof after revision/assignment/009 changed:all17 were rerun here.

Exact probe evidence:current v2 runtime checked_at12:27:29.615389Z(success1)
and12:27:30.964025Z(success2);UPDATE_SUCCEEDED audit12:27:31.061230Z. Old
release audit12:27:25.179744Z precedes new reservation12:27:28.385009Z;ordered
node-lock transactions establish the sequence,not measured commit timestamps.
Engine intervals separately show v1 exit12:27:24.498472881Z,Job execution
12:27:25.646486382–25.972069340Z,v2 start12:27:29.124192467Z. No cross-domain
timestamp subtraction or polling-only no-overlap assertion is used.

This closes **only healthy fixed local update** on the executed snapshot.
No automatic rollback,no version-operation agent takeover,no surge or UI/phase
load/demo. Historical HTTP/DB incidents remain not reproduced/root-cause unknown
unless this increment supplies distinct new causal evidence. No commit/push.

### Later failure-slice positive control — 2026-12-02

The [fixed-v2 startup503 slice](M3S_FAILED_UPDATE_ACCEPTANCE.md) reuses extracted
pre-first-probe test preparation without changing production. Independent
healthy control212042-b1e10df1 passes9/0/0,exit0 on that current helper. Failure10
is a separate new run,not substituted for healthy success. Original20/17 keep
their same-production applicability and were not rerun for test-only extraction.

### Subsequent rollback integration — 2026-12-02

The later [rollback acceptance](M3S_ROLLBACK_ACCEPTANCE.md) changes shared
version/control/schema code and reruns healthy9,originalService20 and restart17
on current010 rather than substituting older same-production reasoning. Original
records remain historical;current source/results and scope are linked there.
