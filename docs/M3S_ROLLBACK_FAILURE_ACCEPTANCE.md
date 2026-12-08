# Accepted ROLLBACK startup-health-failure evidence — 2026-12-03

Status:**accepted-ROLLBACK startup503 failure ACCEPTED**:independent failure11
and positive rollback10 passed21/0/0. M3S IN_PROGRESS,P1-09
awaits user. This is **an accepted ROLLBACK operation entering FAILED**,not a
NO_PREVIOUS_STABLE rejection and not an UPDATE operation failure.

Authority:[existing rollback contract](../api/SERVICES.md#explicit-previous-stable-rollback--2026-12-02),
[task/evidence inventory](M3S_ROLLBACK_FAILURE_INCREMENT.md),Phase03S,ADR-014.

## Evidence found and new actual execution

Before this increment,main found no accepted-ROLLBACK FAILED projection/event
among81 API result records and no ROLLBACK_FAILED in existing run JSON/JSONL/logs.
The latest66 baseline independently passed successful rollback/null-previous
refusal and explicitly left induced rollback failure open. Those original runs
remain preserved. New main smoke010140-2e1623da passed11 but is not independent.

Independent root:`sh scripts/verify_service_rollback_failure.sh`,exit0:
`runs/researchdock-api-20261203T010358-471c33a3/results.json`,11/0/0.

- Service87f48c12-ef9c-4794-ae5a-9f4825a72025.
- Original DEPLOYaa4335c3-2c6d-410e-96cf-b05705a2e9c5 and successful
  UPDATEabd48b4b-4f85-47cf-9876-795bb4ff0730 retain their full projections.
- Accepted ROLLBACK8a357a8e-9d8d-441d-a269-58ca37e181b3 is **FAILED**,reason
  **ROLLBACK_FAILED**,phase STARTING_NEW,desired generation3.
- Selected immutable v1 revision51845496-99c0-4cec-9b0f-d93920fc9704,
  image sha256:71c91a423477be04eb1bb52977fcc096a4f734d9fd97b2d57f0bcd276d367574,
  configuration{message:service-a}.
- Restored-v1 runtimefc650bb3-ae05-4139-b13a-2c0c18dcc347,
  CID2b872f8563321864c39fa922c7f8a026a6a7b42d4834ff95f9cc2f80a4949523,
  distinct from original v1 and source v2.
- Explicit owner STOP53e9fa7e-ab31-4a1e-895a-d26ef724e965 later proves release;
  it does not rewrite ROLLBACK failure.

## Same-operation observations

All local times below are DB UTC values converted to Asia/Shanghai(+08:00),
not host/Engine elapsed-duration criteria. ROLLBACK accepted2026-12-03
01:04:14.328245+08:00;new launch_claimed_at01:04:17.800419+08:00;deadline
01:04:47.799898+08:00;FAILED completed_at01:04:48.843871+08:00. Existing SQL
sets clock_timestamp()+30,then records launch time in a subsequent statement;
the observed delta29.999479s is not a shortened injected deadline. Completion
is after the actual DB deadline. Two failed probes alone do not finish startup.

| Observation | Same ROLLBACK state | Stable chain | Restored v1 /healthz | Separate owner entry | Capacity |
| --- | --- | --- | --- | --- | --- |
| Accepted from healthy v2 |RUNNING/CLEANING_OLD |(v2,v1) |Not launched |503 |Source v2 held1 |
| Old cleanup/new claim |PENDING→RUNNING/STARTING_NEW |Unchanged |New runtime,root correct |503 |Old release→Job→new held1 |
| One/two bad probes |RUNNING |Unchanged |503,UNHEALTHY after2 |503 |New v1 RUNNING/held1 |
| Natural startup deadline |FAILED/ROLLBACK_FAILED |Unchanged |Continues503 |503,NOT_READY |Same CID RUNNING/held1 |
| Late real good observations |Still FAILED,completion/reason unchanged |Unchanged |200 twice,current HEALTHY |Still503,NOT_READY |Held1 |
| Original key replay after failure/late health |Same failed ID,applied=false |Unchanged |No new runtime |503 |Counts3 operations/3 runtimes/1 held |
| Owner STOP pending |ROLLBACK FAILED;separate STOP RUNNING |Unchanged |Last raw observation separate |503 |Still held pending proof |
| STOP complete |ROLLBACK FAILED;STOP SUCCEEDED |Unchanged |Exited/removed |503 |0 |

The complete chain remains:last=v2 revisiond2dcb493-301a-46ef-b80f-4401cb057ccf,
image sha256:041865844c1a75f71f1bee7b7ac9d33ed1e510e97697f5c856398fb345695c63,
configuration{message:service-b};previous=the original selected v1/image/config
above. It is compared in full after failure,late health and STOP,not just by
version text. Desired/last observed v1 did not become last stable. Source v2 is
already cleaned,so historical last stable v2 is not a live fallback route.

## Probe provenance,late reports and cleanup

Operator preparation waits for this new v1 root to return the saved version and
configuration,then SIGUSR1 affects only that runtime. Direct /healthz503 body
{ok:false,revision:v1}is established before agent probe1. Direct fixture requests
are separate from accepted agent/report observations and owner proxy503.

Persisted restored-runtime OBSERVED46–60 report503;ROLLBACK_FAILED61 is followed
by triggering503 OBSERVED62 in the guarded failure publication. Real HTTP_OK
observations63/64 arrive afterward with successes1/2. They do not alter the
failed operation/full successful histories/stable chain or serving.enabled.
Both original-key replays retain counts3/3/1 and the frozen target/failed ID.
No fabricated local-only health result or operation-less409 supplies this proof.

Failure retains physical running v1 and allocation;no automatic cleanup occurs.
Explicit STOP supplies EXIT_VERIFIED72→final command drain74→RELEASED75,
01:04:55.892440+08:00. Unique release belongs to the STOP and exact restored CID,
with independent inspect and scoped container/network absence. No earlier
release exists for that runtime. The committed resource curve ends0;all three
runtime rows are released. DB audit insertion/order is not a measured commit
timestamp;node lock provides release/claim ordering. Verifier teardown is not
counted as cleanup success.

## First failure and final independent attribution

010005-33c589d9 preserves initial sandbox Docker socket denial,including its
cleanup denial. Approved outside-sandbox execution followed. No product defect
was repaired or failure erased. Only positive rollback test preparation was
extracted to before_probe_1 and a new failure entry added. Final independent
report,positive control and baseline66 applicability follow.

[Independent report](M3S_ROLLBACK_FAILURE_STAGE_TESTER.md) confirms:

| Actual entry | New record under runs/ | Passed / failed / not run | Direct exit |
| --- | --- | --- | --- |
| sh scripts/verify_service_rollback_failure.sh | researchdock-api-20261203T010358-471c33a3 |11/0/0 |0 |
| .local/api-venv/bin/python scripts/verify_service_rollback.py | researchdock-api-20261203T010522-4362e6af |10/0/0 |0 |
| Total | Strictly serial independent execution |21/0/0 |Both0 |

125 frozen source/contract files match before/after;both source-drift arrays
empty,66 child commands exit0 and132 outputs retained.22 Service units pass.
Detailed independent audit pairs each accepted restored-runtime probe to real
agent reports using checked_at,CID,runtime,ROLLBACK,generation3 and epoch0;
full stable-chain SHA256 stays the same. Normal occupancy ends0 in both runs.

No production API/agent/Worker/image/task/schema or scheduling source changed.
Only the positive rollback verifier preparation was extracted;that positive10
was actually rerun on current files. Baseline66 remains bounded **historical
same-production/invoked-path evidence**,not a new66 execution. Original
healthy9/failed-update10/Service20/restart17 and null-previous refusal do not
call the extracted helper. The old whole-script source footprint is not claimed
identical,as it archives even unused scripts. No duplicate/unrelated rerun is
implied. Original raw runs/DBs,including215848 and earlier failures,remain intact.

This closes only accepted previous-stable ROLLBACK with known running restored
v1 health503 through natural startup deadline,terminal immutability and explicit
owner STOP. Cleanup-failure induction,uncertain commands,interrupted operations,
other starting states,multiple restore cycles,UI,stage load/demo and P1-09 remain
open. M3S IN_PROGRESS;no commit,push or next implementation.
