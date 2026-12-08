# Fixed v2 startup health-failure evidence — 2026-12-02

Status:**fixed v2 startup503 failure increment ACCEPTED**:independent failure10
and healthy9 positive control pass19/0/0. M3S IN_PROGRESS,P1-09
awaits the user. No explicit rollback or interrupted-UPDATE acceptance.

Authority:[contract](../api/SERVICES.md#fixed-v2-startup-health-failure--2026-12-02),
[task/read-only review](M3S_FAILED_UPDATE_INCREMENT.md),[Phase03S](phases/PHASE_03S.md).

## Actual independent failure path

Root:`sh scripts/verify_service_update_failure.sh`,exit0,10/0/0.
Record:`runs/researchdock-api-20261202T211906-ef6659a9/results.json`.
Main smoke211640-b5fe7cfc also passed10;it is not the independent execution.

- Service:b200832f-501d-4aa7-9707-e5583e7f42a6.
- Original DEPLOY:b2041ee3-55c6-4657-9161-71a0b692b46b.
- UPDATE:02b452e9-d777-4b2d-968b-2513fcc849b0.
- v1 runtime:2d475363-5a6f-473f-9b81-7a41dbc85875;
  CID2ea5f1e5eaf6de9cd7374680ffd1a4df6eff217508824b985b91e4c2126bddbd.
- v2 runtime:f9f35c20-4408-497c-b955-bdbb93f4ba15;
  CID136c3987b2a426219e4c9de79ccb4b2d24e589b7586b5d32be9faa88382776b1.
- Owner STOP:5515d170-21e3-41f5-8d9c-a9b671ddd645.

Stable chain before/after failure,late health and final STOP is exactly:
last=058f9f9f-dbdf-4c9d-8372-c038f2b701f8/versionv1/
sha256:7894d0dd6d423939b7b06a003dcb269a83da78bfbd61784c298961031d66d8f2/
configuration={message:service-a};previous=null. Both revision identity and full
approved configuration/image were compared,not just version text. Target v2
has its own immutable configuration(service-b),but never enters stable chain.
The original complete owner DEPLOY projection remains field-for-field equal.

| Observation | UPDATE state | Stable chain | Real v2 health | Separate owner entry | Reservation / cleanup |
| --- | --- | --- | --- | --- | --- |
| Healthy v1 before request |Not requested |(v1,null) |Not created |200,v1 |v1 held1CPU/256MiB |
| Update accepted |RUNNING/CLEANING_OLD |Unchanged |Not started |503 SERVICE_NOT_READY |v1 held pending cleanup |
| Old removed,new launch waits behind Job |PENDING/WAITING_CAPACITY |Unchanged |Not started |503 |Service0;queued Job then executes |
| First/two actual v2 failed probes |RUNNING/STARTING_NEW |Unchanged |503;UNHEALTHY after2 |503 readiness denial |v2 running/held1CPU/256MiB |
| Natural startup deadline reached |FAILED/HEALTH_CHECK_FAILED |Unchanged |503,known RUNNING |503 |No auto cleanup or release |
| Real healthy results after terminal |Still FAILED,completion/reason unchanged |Unchanged |200 twice;current HEALTHY |Still503,NOT_READY |Same CID and one held allocation |
| Owner STOP accepted |UPDATE still FAILED;STOP RUNNING |Unchanged |Last result retained separately |503 |Still held,no cleanup success yet |
| Owner STOP confirmed |UPDATE still FAILED;STOP SUCCEEDED |Unchanged |No new running health asserted |503 |Exact exit/drain/absence→one release,held0 |

Each row retains separate detail/operation/node/owner-request observations in
update_points,not a claimed atomic read across endpoints. health_fixture records
operator preparation:real root ready,exact-runtime SIGUSR1 and direct
/healthz503 body{ok:false,revision:v2}before agent probe1. Actual agent probes
arrive through /service-control/report and persist OBSERVED;owner
/services/{id}/http503 has its own client trace and readiness-denial body. The
owner503 is not used as proof of the container's health failure.

## Deadline,late report and resource evidence

DB launch_claimed_at13:19:22.968875Z,deadline13:19:52.968337Z,completed_at
13:19:53.938829Z. Original SQL uses clock_timestamp()+30;launch_claimed_at is
recorded in the next statement,hence observed delta29.999462s. Completion is
after the actual DB deadline. No host/Engine subtraction,lease/deadline edit or
assumption that two503s alone fail the operation. Operation phase remains
STARTING_NEW as failure provenance,not evidence of continuing operation RUNNING.

Runtime-bound events27–41 contain503;UPDATE_FAILED42 is followed by503 observation43
in the failure publication. True healthy observations44/45 are accepted after
failure,with consecutive successes1/2. They update health but not operation,
stable pointers or route. Original-key replay keeps counts operations2/runtimes2/
held1 before/after;no hidden retry,new runtime or fallback to v1.

Original v1 EXIT_VERIFIED18 and RELEASED21 precede new reservation;filtered
successful Engine inventories later prove its exact CID/network absent. Last
stablev1 is history,not a running fallback. Failure leaves desired/observedv2,
last stablev1,current access unavailable. Same v2 remains running at failure and
late recovery,with held1. After explicit owner STOP,EXIT_VERIFIED52 precedes
RELEASED55;release evidence carries exact v2 CID,drain and owned absence proof.
No v2 release before STOP and only one such release. Final capacity curve ends0.
DB events/order describe audit insertion/node-lock transaction ordering,not
directly measured commit times. Verifier teardown is not counted as STOP proof.

## Preserved first execution and final independent audit

211609-e053753c retains the first sandbox Docker socket denial,including cleanup
denial;it is an environment limitation,not an UPDATE assertion failure. Approved
outside-sandbox main smoke then passed. No product defect was found or repaired;
only the reusable positive verifier preparation and new failure entry were added.
All existing failure directories,DBs,images and caches are retained. Final
independent report,healthy control and source applicability follow.

[Independent report](M3S_FAILED_UPDATE_STAGE_TESTER.md) confirms:

| Root command | Actual new run under runs/ | Passed / failed / not run | Direct exit |
| --- | --- | --- | --- |
| sh scripts/verify_service_update_failure.sh | researchdock-api-20261202T211906-ef6659a9 |10/0/0 |0 |
| sh scripts/verify_service_update.sh | researchdock-api-20261202T212042-b1e10df1 |9/0/0 |0 |
| Total | Serial independent execution,no automatic retry |19/0/0 |Both0 |

All117 frozen source/contract files matched before/after;both in-run source-drift
arrays empty.64 child commands exit0,128 output files retained. The21 Service
units pass. Normal final occupancy0 in both runs. The independent audit pairs
all16 failing503 and two late200 DB probe observations to actual agent reports
by checked_at,CID,runtime,UPDATE,generation2 and epoch0;no locally asserted fake
health replaces report-path evidence. STOP command-drain events48/54 surround
exit52 before release55. Failure operation fields and stable chain remain equal.

No production API/agent/schema/image/Worker or scheduling change was needed.
The positive control actually reruns the extracted test helper. Original
Service20(202820-37fb0ead/203134-1296687b)and restart17(204750-dc140388/
205115-662632ac)retain historical applicability:production hashes match and
their invoked verifier paths do not call the changed UpdateRun helper. They
were **not rerun this round**;the original whole-script source footprint is not
claimed byte-identical. New contract text clarifies the original policy only.

Only this known-running fixed-v2 startup503 failure path closes. Explicit
rollback,UPDATE interruption/recovery,other release failures,UI,phase workload/
demo and P1-09 remain open;M3S IN_PROGRESS. Historical HTTP/DB incidents remain
not reproduced/root unknown. No commit or push.

### Subsequent rollback integration — 2026-12-02

The [rollback increment](M3S_ROLLBACK_ACCEPTANCE.md) changes shared control/010
and actually re-executes all original failed-update methods in its new refusal
suite. Failure(v1,null)receives409 with capacity retained,then the original
late-health/STOP method proves release. It is not a failed-v2 restore or an edit
to this original211906 record. Current regressions belong to the linked report.
