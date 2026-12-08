# Bounded Service-agent restart evidence — 2026-12-02

The independently executed restart matrix passed17 gates;the affected current
first-slice regression now passed20 gates. This bounded increment is **ACCEPTED**.
The earlier blocked records below are preserved and superseded by the final closure.
**M3S remains
IN_PROGRESS.** This is completed-local-v1 observation recovery,not arbitrary
unfinished command recovery,version work,UI,load or demo. P1-09 awaits the user's
own answers. Contract:[bounded restart](../api/SERVICES.md#bounded-v1-agent-start-reconciliation--2026-12-02),
[ADR-015](DECISIONS.md#adr-015),[read-only review](M3S_RESTART_REVIEW.md).

## Phase order and implemented boundary

Phase03S item3 groups update/rollback with restart inventory;neither it nor PLAN
requires completed version update before restart inventory. Accepted v1 is the
satisfied prerequisite. Explicit user authorization selects this bounded subset;
no automatic progression to v2 or broader recovery.

Migration008 adds immutable container/image/deployment pins and an audited epoch/
new-session lease handoff. Existing001–007 migrations stay unchanged. Inventory
and recover use the existing Service-agent capability,not owner/admin role growth.
API independently verifies exact actual container ID,image,labels,network and
isolation,checks complete paired CREATE/START ledger,then rechecks original
candidate/current intent under node lock. Adoption rotates token/epoch once,
never changes the reservation or replays CREATE/START. Old samples/receipt time
are retained;new-epoch observations and two new probes establish current health.
Historical successful deployment operations are immutable. EXITED evidence alone
is not resource cleanup;owner STOP still requires independent exit,command drain
and scoped container/network absence before one guarded release.

Legacy without pins,live leases,wrong/missing identity,unreachable Engine,
unresolved commands and changed owner intent do not qualify. Ordinary sync
cannot steal an expired lease. New agent performs one explicit startup inventory
pass;it does not periodically relaunch/reconcile ambiguous execution.

## Independent actual records

Command from repository root:`sh scripts/verify_service_restart.sh`.
Directly observed top-level exit0,**17 PASSED /0 FAILED /0 NOT_RUN**:

| Matrix | Run under runs/ | Observed outcome |
| --- | --- | --- |
| New processes,live/exited original,duplicate/race/changed intent | researchdock-api-20261202T113455-7205decc |10/10;both main scenarios exact cleanup and Job successor;one deliberate STOP-race quarantine at end |
| Identity,capability,Engine and unresolved command refusals | researchdock-api-20261202T113841-7a8a4e13 |7/7;one deliberate unresolved-command allocation retained |

The independent tester froze99 source/contract files,verified before/after and
copied manifests to new run directories. stage-tester-restart-audit.json retains
PID/container/epoch/command/lease-token-redaction checks. Positive32+refusal31
subcommands all exit0. Eighteen adapter/projection/ledger/evidence units pass.
The actual task/check results are distinguished from earlier main-session smoke
110944-276c1de9(9 gates),112856-9f4d3b28(9) and113143-04f476f6(7),which remain
preserved snapshots before the final different-session race test was added.

## Two real process restart paths

Times below are DB event times converted to Asia/Shanghai(+08:00),not measured
transaction commit times. Node-lock ordering proves a Job claim follows release
transaction commit. Probe/sample clocks remain separate in raw records.

| Scenario | Before restart | New evidence after restart | Capacity outcome | Run |
| --- | --- | --- | --- | --- |
| Original container remains running | Agent58220 killed(-9);API/DB/container kept live. Natural15s stale and30s lease expiry;old received_at preserved,UNKNOWN with allocation | Fresh process58426,no old assignment/bootstrap;API pinned inventory at11:35:34.913946. Same Service aeccdfdf-6d0b-463f-a470-7704b779f038 /DEPLOY f2fcf674-83d0-43d4-81a8-7c2715657591 /runtime e0fa102e-98d5-469f-8ea6-6559de5d0303 /container9020f05439036ac80ca1d5656397c61b996491672a518760e9230e49169cbd89. First new probe11:35:35.211944 PROBING1,second11:35:37.376932 HEALTHY2 | Same one1CPU/256MiB allocation while stale/adopted/healthy;owner STOP release11:35:40.249388;blocked Job claim11:35:40.392642 then success |113455-7205decc |
| Original exits while agent offline | Agent58534 killed;actual original SIGTERM exit0 while API retains old report. Natural lease expiry→UNKNOWN,capacity held | New process58748 independently inventories same exited container446a02290eb83090ad706e734d7106e9b7ded6237f4db821fb318c139bafe9a4 at11:36:16.265181;fresh EXITED receipt11:36:16.401305. Same Service a39cc39a-a08b-434e-a347-05bda451e73e /DEPLOY89452f6c-2804-40eb-90be-7edb011d0f9e remains historically SUCCEEDED | EXITED alone still held/no cleanup proof. Explicit owner STOP exit/drain/absence→release11:36:19.303340;blocked Job claim11:36:19.484462 then success |113455-7205decc |
| Unsafe candidates | Identical-label/image replacement has different actual ID;controlled absent Docker socket;durable unmatched command fixture | Reject,no new epoch or runtime. New process cannot replay unknown command | Allocation retained,not released by inventory or teardown |113841-7a8a4e13 |

The two primary new processes receive no initial_assignments/old ownership token;
they obtain authority solely via persistent API inventory and recovery. New agent
Docker traces show **no CREATE/START after restart**. Both retain exactly one
runtime,one handoff and the original container/deployment. Race-specific tests
use explicit adopted assignment bootstrap only to exercise controller concurrency;
they are not falsely described as additional full startup-discovery scenarios.

## Repeat,late reports and intent races

- Concurrent identical session requests return one recovery ID/token/epoch,one
  applied=true,one replay;no duplicate allocation or counter reset.
- Two different new session requests compete:one winner,one409,one handoff row.
- Actual old token/epoch requests with higher sequence cannot report or renew;
  rejected before observation/cleanup publication. No old result overwrites new.
- Owner STOP committed while API external inspect is paused invalidates its
  candidate;recovery refuses. This counterexample retains its allocation rather
  than pretending an offline STOP was completed.
- Wrong-CID refusal uses a real differently identified CREATED container with
  original labels/image,then restores the original fixture. Engine uncertainty
  is a real command to a controlled absent socket,not physical host outage.
- Unmatched-command refusal is a named privileged durable-intent fixture,not a
  claim that an actual Engine command timed out. The new process does not replay it.

## Regression failure retained and repair

Independent first `sh scripts/verify_service.sh` regression:
researchdock-api-20261202T113946-fd11e666,10 passed/1 failed/3 not run;subsequent
queue6 was not launched. Gate startup deadline expected FAILED,but actual first
and subsequent probes were HTTP200 and deployment legitimately succeeded.
SIGUSR1 command exit0 did not establish the intended503 precondition. Original
failure-10.traceback.txt,api-4.log,agent-events.jsonl,signal command/time and all
results remain. A signal/readiness race is a hypothesis,not instrumented proof
of the original handler-registration timing;no production timeout defect inferred.

Main repaired only late_health verifier preconditions:wait for real fixed root
HTTP readiness,send signal,then actually observe /healthz503 before releasing
first probe gate. service_fault_proofs records established503 and its time.
No API/agent/schema/timeout behavior changed. Eighteen units still pass;the source
freeze changed only scripts/service_cases.py. Restart17's API/agent behavior and
its unused late-health helper remain distinguishable in applicability review.
Actual independent repair rerun is recorded below;success does not erase failure.

## Remaining restart windows

Not covered/restored by this increment:unfinished/UNKNOWN Docker commands or
cleanup,missing original plus residual resources,legacy pin backfill,STOP/DELETE
already pending during agent loss,API/PostgreSQL restart,real host/network loss,
recovery-response loss or crash between handoff commit and receipt,multiple
successive epoch handoffs,and arbitrary old in-flight Engine interleavings.
Old-report requests are deliberately delivered with original authority;the old
SIGKILL process is not claimed to revive. No version update/rollback or Service UI.

Both main restart cases end with exact released capacity. The positive suite's
owner-intent-race and the refusal suite intentionally retain one1CPU/256MiB DB
reservation each. Verifier-owned container removal is not product reconciliation;
final DB quarantine is retained in stopped isolated DBs. Historical first-slice
UNKNOWN records remain untouched as the contrast baseline. No cache/network/volume
pruning,commit,push,release or P1-09 learning signoff.

### Second preserved regression failure — DB-clock discontinuity

The next independent first-slice run114800-487e3b64 established real503 and
passed late-health,but gate12 Job terminal publication returned409:
12 passed/1 failed/1 not run;the queue6 supplement never launched. Original
failure-12.traceback.txt,api-7.log and results remain. No root-cause inference
was made from the generic expired/foreign/terminal message alone.

Main started only that stopped isolated DB,queried in a READ ONLY transaction,
and stopped it again. job-fencing-diagnostic.json confirms worker-a,current
attempt true,Job/attempt UNKNOWN and a real lease-expired audit event. DB
started_at03:50:29.105744Z,lease_until03:50:59.105740Z(explicit30s),expired event
04:10:49.235698Z:1220.13s in DB timestamps,against about15.3s in host request
logs. This is observed clock-domain discontinuity;the precise VM/host time-
synchronization mechanism is unconfirmed. It is not evidence of a wrong token
or a weakened deadline. Production correctly fenced and quarantined the attempt.
The original results were not modified;no lease was extended or state released.

No production or further fixture change was made for this environment event.
Independent retry first recorded HostUTC/EngineSystemTime twice:approximately
0.666s/0.141s offset across a3s sample,without the large discontinuity. These
are environment diagnostics only,not execution-duration/timeout criteria and
not a guarantee that clocks can never step. No clock setting was changed.
The next new-DB full regression result is recorded separately below;success
will not erase this failure or establish a cure for the clock mechanism.

### Final regression disposition — not closed

Independent run121621-2e7737fe passed13 core gates,but observer-loss verification
encountered psycopg ConnectionTimeout;the queue6 supplement was not launched.
postgres-availability-diagnostic.json records no OOM/restart,a PostgreSQL
authentication timeout,and a subsequent successful cleanup DB read. The cause
of transient availability is unknown. This is not a failed state assertion.

One task-scoped control used `/usr/bin/caffeinate -i sh scripts/verify_service.sh`:
122540-e6ee8481 exited1,with **5 passed/1 failed/14 not run** across the20 gates.
Owner GET while waiting for STOP raised RemoteDisconnected. Correlated trace
service-0068 in api-2.log records request04:25:58.248441Z and server200 end
04:25:58.461965Z,but the client did not receive a response. The API was later
terminated by verifier cleanup;no preceding API crash is established. Neither
sleep nor a shared cause with historical November report disconnect is proven.
The original failure-05.traceback.txt and all four regression runs are retained.

The99-file freeze remained unchanged during this last execution. After the
first fixture repair,only scripts/service_cases.py::late_health changed;the
restart17 cases do not call it. Their production hashes remain applicable.
See [independent report](M3S_RESTART_STAGE_TESTER.md) for snapshot/audit details.
No Job claim/capacity implementation changed;existing shared M3 evidence retains
its original scope. Current first-slice20 regression is required and still open.

Next blocker:diagnose the correlated response loss and transient database
availability,then rerun `sh scripts/verify_service.sh` on the attributed snapshot.
Do not discard the original errors,relax fencing or silently retry mutations.
No further unconditional retry was made. Only a complete relevant regression
can close this bounded increment;17 passed alone does not close it or M3S.

## Evidence-preserving closure — 2026-12-02

The user authorized separate read-only HTTP/DB reviews,then minimal diagnostic
instrumentation and one independent frozen-current-version regression. Both
reviews returned before another execution. See [diagnosis](M3S_FAILURE_DIAGNOSIS.md)
and [independent final report](M3S_DIAGNOSTIC_STAGE_TESTER.md).

Correction of association precision:old client exception↔server service-0068
is strong inference from serial ordering/path/time,not a persisted two-sided
trace match. STOP0062 is directly matched;last read0067 STOPPING/held and final
held1 are known. No original successful STOP/release is established. The old
DB failure was the main verifier's connect before cleanup,not API connection or
cleanup stopping DB. PG authentication timeout cannot be tied to that connection.

New diagnostics preserve client start/error trace,ASGI send/exception/disconnect,
and original DB connect/query phases. STOP failure follow-up queries remain
separate reads;the original failure still raises. No replay,lease/timeout/clock
change,relaxed assertion or production fix. Nineteen related unit tests pass.

Final independent command:`sh scripts/verify_service.sh`,direct exit0:

| Current regression | Run under runs/ | Passed / failed / not run |
| --- | --- | --- |
| Lifecycle,permissions,cleanup,health/deadline,shared Job and observer loss | researchdock-api-20261202T125310-61012d63 |14/0/0 |
| Queue precedence and never-claimed stop/delete | researchdock-api-20261202T125623-a37158bb |6/0/0 |
| Total | Same serial root entry,no automatic retry |20/0/0 |

The100-file freeze matched before/after;both source-drift arrays empty.751 client
requests have paired read events,zero transport errors;2012 ASGI sends returned
without recorded exception/disconnect.88 original lease connections completed
in7.36–13.92ms,queries1.69–3.21ms(monotonic);natural DB expiry was observed.
These conditions did not reproduce either incident;their root causes remain
unknown. ASGI send return is still not a network-delivery guarantee.

New primary Service a673de1c-c41e-4c0f-9f1e-0fb481404f98 and STOP
464e95ed-7019-4ad4-b697-ba2a5c715595 completed normal cleanup. Release DB event
04:53:32.431642Z precedes Job b3b0007b-9465-450d-88ae-b60a9d9d1205 claim
04:53:32.653137Z,then SUCCEEDED;shared node locking supplies transaction order.
Core's final held1 is its deliberate observer-loss UNKNOWN negative case;
queue supplement ends held0. No negative allocation was cleared to pass.

Independent applicability audit found no API/agent/Worker/container/migration/
Service-contract change from passed restart17. Only transparent verifier tracing,
DB diagnostics,their unit test,and phase progress text changed. Restart key
assertions remain unchanged;no unnecessary17 rerun was used to imply new scope.
All first failures and old runtime snapshots remain. The earlier NOT CLOSED
disposition is superseded **only for this bounded completed-v1 restart increment**.
M3S IN_PROGRESS;remaining restart windows above,update/rollback/UI/load/demo and
P1-09 remain open. No commit or push.

## Applicability after healthy-update implementation — 2026-12-02

The later [healthy-update increment](M3S_UPDATE_ACCEPTANCE.md) changes revision
storage,assignment/projection and agent cleanup routing. Its independent tester
therefore reran this entire17 entry on current009 code rather than claiming
the earlier unchanged-production comparison still described the newest code.
204750-dc140388 passes10/0/0 and205115-662632ac7/0/0,root exit0;originalService20
also passes current code. [Independent report](M3S_UPDATE_STAGE_TESTER.md).
The accepted recovery scope remains completed pinned **v1 DEPLOY**,not UPDATE
or interrupted version replacement. Earlier records/failures remain intact.

### Subsequent rollback integration — 2026-12-02

[Owner rollback](M3S_ROLLBACK_ACCEPTANCE.md) extends shared phase routing and010;
its tester actually reruns both17 matrices on that snapshot. Current detailed
records are linked there. Recovery eligibility stays completed pinned v1 DEPLOY,
not completed/interrupted ROLLBACK. No old failure/run is overwritten.
