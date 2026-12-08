# M3S contract review — 2026-12-01

Historical contract-only review below. Current first-slice execution is in
[acceptance](M3S_FIRST_ACCEPTANCE.md) and [independent runtime review](M3S_STAGE_TESTER_REVIEW.md);
the static review itself is not reclassified as runtime evidence.

Historical contract-only review below. Subsequent implementation/runtime evidence
is now in [first-slice acceptance](M3S_FIRST_ACCEPTANCE.md);this document remains
the record of design review,not a substitute for actual execution.

Status: read-only reuse and independent stage_tester reviews completed;
**Contract reviewed;no remaining unaddressed contract testability blocker.**
Implementation and first runtime acceptance Not run.
**Static-only documentation review; Service implementation and runtime Not run.**
No Service acceptance run directory is created. M3 evidence is not Service evidence.

## Independent implementation reuse review

Requested explicitly by the user. Read-only agent service_reuse_review inspected
current files and returned this table before contract finalization; it reported
no file changes,tests,process starts or delegation. Paths refer to the current
working tree (including uncommitted/untracked files),not only HEAD.

| Existing mechanism | Reusable portion | Long-lived Service issue | File locations |
| --- | --- | --- | --- |
| One-shot Job Worker | Trusted control client,independent process | No observer after run_once returns;new persistent loop required | worker/main.py:40,70,111–122 |
| Lease/heartbeat | DB time,token/worker/current-attempt guards,5s renewal | Bind service/runtime/revision/operation/generation;loss cannot mean stopped | worker/main.py:45;api/control.py:85,135 |
| Lazy expiry | Durable UNKNOWN retains allocation | Not a sweeper;Service GET must derive freshness even without control writes | api/control.py:41–56;api/main.py:85,95 |
| Docker inspect | Image/labels/resources/isolation validation | Fixed CSV command/mounts and network-none cannot serve HTTP;new adapter | worker/runtime.py:55–92 |
| Time sources | Engine StartedAt/FinishedAt;safe operation records | Keep Engine,probe,DB receive/snapshot times distinct;no Mac/VM subtraction | worker/runtime.py:13,37,59 |
| Completion | Observe before guarded publication | Service exit0 is unexpected;HTTP health differs from operation success | worker/main.py:72,88;api/control.py:150 |
| Capacity/FIFO | Node lock,UNKNOWN charging,atomic claim | Current query includes Job attempts only;add Service reservations everywhere | api/control.py:48,95;api/scheduling.py:4 |
| Termination | Confirm exited/dead | kill/exit alone lacks Service route/network removal and owned-release proof | worker/runtime.py:110 |
| Reconciliation/audit | Outside-transaction inspect,final fencing,unique resolution | Guard operations/generations and exact release IDs,not reused Job terminal enum | api/reconciliation.py:73,118;api/migrations/004_reconciliation.sql |
| Authentication | Constant-time bearer/owner404,separate capabilities | Preserve narrower credentials;explicit project membership,no implicit admin content | api/main.py:43,99;api/reconciliation.py:39;api/scheduling_read.py:10 |
| Logs | Bounded no-follow reads/atomic snapshots | Existing capture is after task exit;need running snapshots by runtime/revision;log failure not health failure | worker/runtime.py:120;worker/storage.py:35,62;api/readback.py:31 |
| Node snapshots | Timestamped DB metadata | Heartbeat is not container/HTTP readiness | api/scheduling_read.py:37–52 |

### Disposition before testability handoff

All material findings incorporated into [contract](../api/SERVICES.md) and
[first slice](M3S_FIRST_INCREMENT.md):new continuous Service agent,DB-age derived
UNKNOWN,distinct dimensions,early mixed Job capacity,controlled route/cleanup,
ongoing health failure after deploy success,owner/capability isolation and live
log snapshots. Existing Job adapter is reused only by pattern/helpers;its fixed
mount/network/completion semantics cannot be renamed into Service execution.
No unresolved architecture disagreement with the read-only review remains.
The reviewer did not certify runtime or production safety.

## Independent stage_tester review

stage_tester independently read the draft,PLAN/phase/first-slice definitions and
reported Static-only,no edits/services/tests/run directory. Its first report found
four blockers and six important clarifications;an issued review request alone
was not counted as completion. Main accepted these findings and revised the
contract/first-slice definition before requesting recheck.

| Finding | Correction / required future assertion | Disposition |
| --- | --- | --- |
| STOP deadlocks behind Job needing Service capacity | New-resource admission gates apply only to launches;STOP/DELETE/observe/renew/cleanup bypass queue/free-capacity gates;test1CPU Service +queued2CPU Job | Corrected;runtime Not run |
| Durable STOPPED/DELETED becomes stale UNKNOWN | Current-generation complete cleanup proof is durable;expose confirmed_at;no continuing health claim | Corrected;runtime Not run |
| Late Docker create/start outlives report fencing | Per-Service serial IO,command intent/completion/drained acknowledgment,then inventory;unresolved command remains UNKNOWN | Corrected;runtime Not run |
| Late probes resurrect failed deployment | Real health can become HEALTHY,but NOT_READY/closed route/failed operation and stable pointer unchanged;explicit cleanup/new start | Corrected;runtime Not run |
| Stopping intent projection | STOPPING/DELETING while fresh physical RUNNING is retained;UNKNOWN has explicit priority | Corrected;runtime Not run |
| Previous stable ambiguous | Separate previous stable pointer/immutable promotion chain;v1 first has null previous,v2→rollback v1 | Corrected;full-phase test deferred |
| Raw vs effective state;ongoing observer authority | Reported health/stored op state distinct from derived values;runtime observer lease survives deploy-operation completion | Corrected;runtime Not run |
| Undefined DEGRADED/probe thresholds | Enumerated last_outcome;unknown not HTTP failure;2 good probes recover even after1 failure | Corrected;runtime Not run |
| Log capture errors and retention | 5s capture;old snapshot200/stale/error with unchanged times,no snapshot409;retained post-cleanup logs | Corrected;runtime Not run |
| Scope and final occupancy | First safety slice excludes update/rollback/UI/full restart inventory;normal cases zero,isolated UNKNOWN cases explicitly retain DB allocation | Clarified;not whole-phase acceptance |

### Independent scenario-based test design

| Scenario | Preconditions | Trigger | Observable assertions | Required evidence |
| --- | --- | --- | --- | --- |
| Accepted but not ready | Member A,free budget | Deploy,delay first good probe |202/opID,RUNNING container,operation not succeeded,proxy503;two matching probes then ready | Auth HTTP,owned inspect,real probes,DB times/operation |
| Health worsens after success | DEPLOY succeeded,agent stays running | Fixture503 while process runs,then restore | Historical success unchanged;threshold unhealthy,2-pass recovery,route gate | Post-operation probe sequence,container/API/proxy samples |
| Late health after timeout | Startup deadline expired/FAILED | Restore HTTP health | No late promotion/success/access;explicit cleanup/new operation | Deadline DB times,stable/route state,late probes |
| Stop awaiting proof | Healthy Service +Job sentinel | Stop,hold cleanup confirmation | Desired STOPPED/physical RUNNING,allocation held,route off;no false STOPPED |202,ordered allocation,Engine exit and resource absence |
| Stop with blocked Job | Service holds1CPU,2CPU Job queued | Stop Service | STOP dispatched despite queue,release then Job claim | Ordered claim/cleanup/release transactions |
| Cleanup survives agent exit | STOP/DELETE fully succeeded | Stop agent,wait15/30s | Confirmed STOPPED/DELETED,NOT_CHECKED,zero allocation | Cleanup proof,two later snapshots |
| Unexpected exit0 | Healthy desired RUNNING | Terminate fixed Service with exit0 | EXITED,health unknown,capacity held,no restart | Exact exit/logs,API,new-runtime absence |
| Observer loss | API/Engine live,Service healthy | Kill only agent |15s stale/effective UNKNOWN,raw sample preserved,proxy503,held capacity | Agent exit,last DB received/snapshot times,still-live container |
| Engine/identity uncertainty | Trusted runtime existed | Unreachable Engine or wrong identity | UNKNOWN not ABSENT;no destructive action/release | Typed error,identity checks,no-remove proof,DB diff |
| Idempotency/concurrency | Operable owned object | Same-key race/conflicting body/different-key action | Unique op/runtime/reservation,409 conflicts,one release | Concurrent HTTP,DB constraints,inventory,audit |
| STOP supersedes start | Pause old startup IO | Accept stop,resume old IO/report | Old ready report409,no premature release;drained then all owned runtimes cleaned | Barrier order,generation,command completion/inventory/release |
| Restart/delete | Confirmed STOPPED | Explicit start,delete,replay | New runtime/history,tombstone/logs,one release | Operation/runtime chain,cleanup proofs |
| Shared capacity both ways | Service holds resources;separate Job-filled case | Submit other workload | Same budget,no overbook,Job FIFO unchanged | Node-lock ledger,admin diagnostics,actual limits |
| Auth boundaries | A owns eligible real Service | B,Job/read/reconcile credentials call object | foreign404,nonuser401,nonmember403,no state/resource delta | Same-object owner success and denial,DB before/after |
| Log capture failure | Previous bounded snapshot exists | Fail capture independently | Old200/stale or no-snapshot409,unchanged times,health/capacity unchanged | Runtime/revision log identity,independent probe/allocation records |

The independent first report's conclusion was contract reviewed with required
corrections,not runtime acceptance. Final recheck disposition is appended below.


### Final recheck and conclusion

stage_tester re-read the actual revisions and confirmed the four blockers and
all other material points were resolved. One final idempotency ambiguity was
also corrected and independently re-read:STOP on STOPPED200 no-op;DELETE on
DELETED200 no-op;DELETE on STOPPED creates a new DELETE operation/generation
and tombstone proof;STOP on DELETED409. Original-key replay creates no action.
The first-slice gate explicitly covers these mappings.

Final independent conclusion: **Contract reviewed;no remaining unaddressed
contract testability blocker.** This is Static-only review of constraints and
test design. Service implementation,actual command entrypoints,timing/capacity
measurements and runtime acceptance remain Not implemented / Not run. No new
Service run is recorded. First v1 execution belongs to the next incremental
authorization,not to this documentation task. M3S stays IN_PROGRESS.

Main validation:local Markdown targets exist,git diff --check succeeds,and
production source hashes remain unchanged from accepted M3 demo/current13
records. These checks are not Service behavioral verification.
