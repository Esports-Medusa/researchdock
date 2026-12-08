# Independent M3S first-slice runtime review — 2026-12-01

The independent stage_tester executed the current frozen snapshot, not just the
previous main-session passes. **Service slice gates PASSED:14/14,0 failed,0 not
run. Independent supplemental gates PASSED:6/6,0 failed,0 not run.** This accepts
the fixed local first Service slice within the boundaries below; whole M3S stays
IN_PROGRESS. Shared Job regressions are reported by the main session separately.
P1-09 understanding remains pending. No update/rollback/UI or full agent takeover
acceptance is inferred.

## Actual entrypoints and records

- `sh scripts/verify_service.sh` executed with approved Docker/loopback access:
  runs/researchdock-api-20261201T172653-2d693bbb/results.json.
- Independent additional test: `.local/api-venv/bin/python .local/stage-tester-service-extra.py`,
  runs/researchdock-api-20261201T173057-cfea971e/results.json;entry exit0 observed.
  This local-only test imports the existing ServiceRun,adds queued-Job precedence
  and never-claimed STOP/DELETE assertions,and modifies no production/verifier file.
- Primary record contains all fourteen completed gates and owned cleanup. The
  initial tool wait handle was interrupted during approval/orchestration,so its
  top-level shell return code was not recovered;do not invent one. Its completed
  PASSED record,38 zero-exit subprocess commands and referenced outputs were
  independently inspected. No application assertion failure occurred in this
  independent run. Supplemental entry's return code was directly observed.

The84-file pre-execution freeze is copied into the primary directory as
stage-tester-source-freeze.json (including Service contract and first-increment
requirements). All84 hashes matched after both executions. Production schema/
agent/verifier/source drift was empty. stage-tester-audit.json records independent
cross-checks,not a replacement for original results. All76 command stdout/stderr
references exist. Ten persisted lease_token response fields are redacted;
private credentials/actual ownership tokens were neither printed nor copied into
this document. Main's earlier interrupted/pending hygiene narrative was corrected
against the actual frozen source:the redaction fix preceded this execution.

## Same-Service proof chain

Service1877d85f-c8f8-442a-bf4c-1a2133e679d8;
DEPLOY operationcf3d5f2f-bdb4-496d-8eea-aaa91526bdc0;
runtime73f0dd6c-9ff2-4832-829f-2c1c1ebdc3d0;
container3e6d0f297a0f8dd0b4bac8805665b77e3ff986e5d8299810fafe0046043053e1.
This is one correlated initial Service/runtime,not observations stitched from
separate deployments. Fixture root-HTTP readiness checks do not count as agent
successes;only current-generation agent observations advance the health window.

| Preconditions / action | Actual observation | Evidence |
| --- | --- | --- |
| A deploys;second agent probe held by deterministic gate | First accepted probe successes1,STARTING,operation RUNNING,proxy503 | service_timeline:first two entries;service_http operations/proxy;agent-events.jsonl |
| Release second probe | successes2,HEALTHY,operation succeeds,owner proxy returns exact synthetic v1/message payload | Same runtime/operation records,real probe and proxy response |
| After successful deployment,signal fixed container to return503 without exit | Same container RUNNING and UNHEALTHY;historical DEPLOY remains SUCCEEDED;proxy503 | Timeline unhealthy entry,actual HTTP_STATUS_FAILED/http503 agent records,Engine inspect |
| Restore health response | Two good observations restore access/current health;old operation not rewritten | Recovery timeline and probe sequence |
| Submit2CPU Job while Service holds1CPU | Claim null,admin reservedCPU1,reason NODE_CAPACITY | http_checks,service_http admin responses |
| STOP accepted and cleanup deliberately held | desired STOPPED,reservation held,proxy503;STOP dispatched despite queued Job | Stop operation9db9b979-25fe-405e-8b30-6d4d5e325639,timeline,gate records |
| Permit real owned stop/cleanup | COMMAND_DRAINED09:27:10.820653Z;EXIT_VERIFIED09:27:11.185089Z;final COMMAND_DRAINED09:27:11.386475Z;RELEASED09:27:11.443948Z | ordered_primary_events,service-docker.jsonl,successful scoped container/network absence inventories |
| Explicitly invoke ordinary Job Worker after release | Jobb801962c-3a15-4180-b07c-56daa84dca96 claimed09:27:11.568674Z,then SUCCEEDED | queued_job_claimed_at,Worker process log,current attempt;DB claim timestamp is after DB release timestamp |

Stop's immediate effective snapshot was UNKNOWN because the desired generation
had advanced while the retained old observation had not;it did not fabricate
STOPPED. Raw evidence/held reservation and route denial remained explicit.
Source timestamps are DB event/claim times for ordering;Engine times describe
container execution;agent probe timestamps are separate. No Mac/VM subtraction.

## Remaining executed boundary matrix

| Case | Trigger / actual result | Record location |
| --- | --- | --- |
| Idempotency and ownership | Concurrent same-key create/stop share operation;different body/key conflict409;eligible healthy start no-op;B404 on ownable object,nonuser capabilities401,nonmember403;state/allocation unchanged | Gate6,service_http,before-denial snapshot,one RELEASED count |
| Explicit restart/delete | STOPPED→new runtime,real readiness→DELETE;new-key delete no-op;STOP on DELETED409;DELETE on separate STOPPED creates tombstone | Gate7,operation/runtime chain and owner log read |
| Durable cleanup | Agent absent31s;DELETED/NOT_CHECKED and identical cleanup proof remain,zero allocation | Gate7 durable-before/after timeline |
| Startup superseded | Container CREATED,old start gate paused;STOP bumps generation;old publication409;serial action drained before full cleanup/release | Gate8,supersession_events,service-docker.jsonl;one RELEASED |
| Logs/Engine uncertainty | Running snapshot capture fault retains old bytes/times and marks error;health stays HEALTHY. Injected unobservable inspection→UNKNOWN/held/proxy503;wrong service identity rejected before destructive action | Gate9,timeline/log responses/agent events |
| Startup deadline/late health | Actual30s startup failure;later health HEALTHY but NOT_READY,no stable promotion,proxy503,start409;explicit stop then new runtime can succeed | Gate10,deadline operation/probe/timeline records |
| Unexpected exit0 | SIGTERM produces actual exit0 under RUNNING intent;EXITED/health UNKNOWN/held;prior DEPLOY remains success,no automatic replacement | Gate11,Engine exit/API/operation responses |
| Cleanup isolation | A1CPU independent long-running Job container has identical ID and remains Running across Service cleanup;explicit fixture teardown later confirms Job stop | Gate11,cleanup_sentinel,Job/Service Docker logs |
| Reverse capacity |2CPU Job holds budget;Service claim returns no assignment/runtime,NODE_CAPACITY. Confirmed Job release permits first Service runtime | Gate12,service_http and DB runtime checks |
| Agent loss | Kill only agent(-9),container retained;natural15s freshness/30s lease expiry,UNKNOWN/proxy503;old report409;no automatic takeover | Gate13,intentional_unknown,agent logs/lease/API evidence |
| Queued Job precedence supplement | Budget free but local Job QUEUED;Service gets WAITING_JOB_QUEUE,no runtime/allocation;STOP/DELETE fast path completes despite queue | Supplement independent_extra and service_http |

Supplement Service76dc76b5-b142-4ea0-8fab-d97259ff21c4 and queued
Job018f49fe-b495-415d-8037-76e9b13870a4 are independent synthetic objects.
The supplemental Job is finally cancelled and its Service has no allocation.

## Capacity, retention and acceptance limits

Normal lifecycle/confirmed-cleanup paths release exact reservations. The final
core DB **intentionally retains one UNKNOWN Service allocation**. Owned verifier
teardown stops/removes its container/network but never mutates DB to impersonate
product reconciliation. This is the required conservative negative outcome,
not final-zero success. The independent supplemental DB ends without held Service
allocation. Both stopped DBs/volumes/evidence remain;existing resources/runs were
not pruned or overwritten. Source freeze was unchanged;other failed/prior runs
remain separate evidence owned by the main report.

This independently executed bounded matrix supports first-slice acceptance,
subject to main's directly affected Job regression closure. It does not prove
all race interleavings or an arbitrary unreachable Docker command completing
later;uncertain external actions must remain quarantined. The identity mismatch
case directly exercises the runtime guard;Engine uncertainty uses a named private
fault fixture,not a claim of a real host/network outage. stop command deadline
and arbitrary repeated failure campaigns are not inferred from successful stop.
Full takeover inventory,version update/previous-stable rollback,Service UI and
whole-stage repeatable demo remain later M3S gates. No release/commit/push.

## Shared Job regression closure

Independently opened the main-session current records and matched all their
mapped API/Worker/Service production hashes to the final tree,with no in-run
source drift:permissions15/15 researchdock-api-20261201T171123-7e8693c0;
loss/admission11/11 researchdock-api-20261201T173058-b249f7dc;
cancellation/deadline13/13 researchdock-api-20261201T171319-6c20a231.
The earlier fixture-selection and concurrent-IPAM setup failures are preserved
by the main session,not relabelled as application failures or erased by passes.
The condition on shared Job regression closure above is now satisfied.
**Final independent conclusion:first local Service executable slice accepted
within the recorded executed matrix;M3S remains IN_PROGRESS.**

## Final reproducible repository entrypoint — independent rerun

After the supplemental assertions were preserved in scripts/verify_service_queue.py,
executed the final repository command `sh scripts/verify_service.sh` again. It
serially runs the unchanged core and queued-Job supplement,avoiding concurrent
IPAM initialization. **Top-level shell exit0 directly observed (session54994):
20 PASSED,0 FAILED,0 NOT_RUN** across:

- Core:runs/researchdock-api-20261201T173651-922212bb/results.json,14/14.
- Queue supplement:runs/researchdock-api-20261201T173954-d851a5a3/results.json,6/6.

The complete88-file freeze was verified before execution,copied into the new core
as stage-tester-source-freeze.json,and verified again afterward with zero drift.
Both runs have empty within-run/current mapped source drift;every subprocess
command exited0 and all referenced command outputs exist. The new core contains
stage-tester-final-entry-audit.json with the directly observed entry exit and
20-gate aggregate. Core intentionally preserves one UNKNOWN DB allocation;queue
supplement preserves none. Neither verifier cleanup fabricates reconciliation.

Only harness/launch documentation changed for this final reproducible entry;API/
agent/SQL and core behavioral cases were unchanged. Existing independently checked
M3 regressions15/11/13 therefore remain applicable and were not rerun gratuitously.
The earlier independent14/6 runs and their missing-top-level-handle note remain
history;this fresh final entry supplies a directly observed exit without rewriting
that history. Final conclusion remains first-slice accepted,M3S IN_PROGRESS;
update/rollback/UI/full agent restart inventory and P1-09 remain outside this
acceptance.
