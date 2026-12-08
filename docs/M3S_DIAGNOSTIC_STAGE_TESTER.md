# Independent diagnostic-snapshot Service regression — 2026-12-02

**Executed:20 PASSED,0 FAILED,0 NOT_RUN;actual root shell exit0.** The earlier
bounded restart17 remains applicable to the unchanged production/contract code.
This closes the required current affected regression for that bounded increment;
M3S remains IN_PROGRESS. **Earlier transport/DB faults did not recur here;their
root causes remain unknown. No reliability cure is inferred from a passing run.**

## Independence and pre-execution review

Read AGENTS,Service contract,Phase03S,restart acceptance,previous tester reports
and current diagnostic code. Main froze100 files and did not edit them during
this independent execution. stage_tester changed no frozen source or assertions,
installed no dependencies,adjusted no clock/lease and ran no tests in parallel.
No caffeinate control was used in this execution.

The change review found client trace start/error persistence still raises the
original exception;no request replay. ASGI wrapper forwards the original
receive/send messages and rethrows exceptions;it changes only observational
logging. lease_expired still uses the original2s connect configuration and
DB-clock boolean;added connection/query stage logging does not extend or retry
leases. STOP-wait failure diagnostics read detail/operations then rethrow the
original transport error. No assertions,probe thresholds,deadlines,lease values
or mutation semantics were relaxed. Added unit verifies one attempted request
on a synthetic disconnect. Actual environment gate ran the19 Service units.
Logging adds observation overhead;it is not claimed to preserve identical timing
or prove absence of all transport faults.

## Actual command, files and all gate results

Command from repository root:`sh scripts/verify_service.sh`.
Actual terminal session63582 ended with exit0. Serial fresh environments:

- Core:runs/researchdock-api-20261202T125310-61012d63/results.json.
- Queue:runs/researchdock-api-20261202T125623-a37158bb/results.json.

Complete stage-tester-source-freeze.json copied into both runs;all100 hashes
matched before/after. Both source_changed_during_run arrays and current mapped
source drift are empty. Core38 plus queue24 recorded subprocess commands all
exit0,and all124 referenced stdout/stderr files exist. Independent audit:
core/stage-tester-diagnostic-audit.json.

| Entry/gate | Result |
| --- | --- |
| Core1 source environment and adapter checks | PASSED |
| Core2 isolated cached PostgreSQL | PASSED |
| Core3 additive schema and restricted roles | PASSED |
| Core4 trusted images and Service control API | PASSED |
| Core5 same Service deploy/ongoing health/access/stop with queued Job | PASSED |
| Core6 two owners,capabilities,concurrent idempotency/conflicts | PASSED |
| Core7 new runtime,delete,tombstone,durable cleanup | PASSED |
| Core8 superseded startup,drain,stale report fencing | PASSED |
| Core9 bounded log failure,Engine uncertainty,identity | PASSED |
| Core10 startup deadline/late health cannot revive deployment | PASSED |
| Core11 unexpected exit0/unrelated Job cleanup isolation | PASSED |
| Core12 Job blocks Service under shared node budget | PASSED |
| Core13 observer interruption/natural lease-expiry quarantine | PASSED |
| Core14 owned cleanup/evidence retention | PASSED |
| Queue1 environment | PASSED |
| Queue2 new PostgreSQL | PASSED |
| Queue3 migrations | PASSED |
| Queue4 images/API | PASSED |
| Queue5 queued Job precedence/never-claimed STOP/DELETE | PASSED |
| Queue6 owned cleanup | PASSED |

## New direct diagnostic evidence

Core service-diagnostics.jsonl records main verifier PID77632,wall/monotonic
samples,HTTP trace IDs and DB connection/query phases. Counts below cover that
Service API test client's751 calls,not every agent/probe/Job request on the host.

| Observation | Actual evidence / limit |
| --- | --- |
| Client transport |751 starts,751 completed response reads,0 client_request_error. Every client trace ID has matching server final response-body send-returned event |
| ASGI send |2012 send-start events and2012 send-returned across all traced core API traffic;0 send exceptions/request exceptions/observed disconnects. Returned send alone does not prove delivery;here matching client read supplies separate evidence |
| DB connection stages |88 lease_connect_start→lease_connected pairs,main verifier PID recorded;88 actual backend PIDs. Monotonic connection durations0.00736–0.01392s |
| DB query stages |88 lease_query_start→lease_query_end pairs;durations0.00169–0.00321s;0 lease_database_error. Rows retain actual DB clock_timestamp and lease_until |
| Natural expiry | Last actual DB time04:56:21.384497Z exceeds lease_until04:56:21.231357Z;boolean true,without lease edits. Earlier rows false;no substitute host/Engine duration arithmetic |

The no-error trace is this run's measured scope. It does not diagnose an old
missing response or establish generally reliable DB connections. No failure-side
DB instance collector or STOP exception collector was exercised here,because
no corresponding failure occurred. Their unchanged rethrow semantics were read
and the client no-replay behavior unit-tested,not mislabeled as an actual new
network-failure reproduction.

## Current normal lifecycle and resource proof

Primary Service a673de1c-c41e-4c0f-9f1e-0fb481404f98,
DEPLOY d0a78501-e2a6-4bdb-90f5-c2427ee54be3,
runtime bf1dac76-b8b7-4367-a5c8-506f2a2897ad,
CID3c5c66d077423a41d3137b5b7564d612af6c9f31e3600a70162e4acaeb67df46.
Initial one-good-probe window remains STARTING;two good probes succeed;real503
while container remains RUNNING changes health,not historical operation success.
First startup fault503 is explicitly established before releasing the first
agent probe;late healthy observation cannot reopen a failed deployment.

STOP464e95ed-7019-4ad4-b697-ba2a5c715595 is accepted while2CPU Job waits and
retains allocation pending actual proof. ordered_primary_events and Docker
trace show drain,independent exit and scoped absence before unique RELEASED.
DB release event04:53:32.431642Z precedes Jobb3b0007b-9465-450d-88ae-b60a9d9d1205
claim04:53:32.653137Z,then Job SUCCEEDED. Audit event time is not a measured
commit timestamp;the shared node lock serializes claim after committed release.
Successful owner GETs now directly observe STOPPED and held=false.

Normal confirmed cleanup releases capacity. The final core observer-loss
counterexample intentionally retains one UNKNOWN DB allocation;queue run has
zero held Service allocations. Verifier container/network removal does not
impersonate product reconciliation. Old DBs/runs and first failures remain intact.

## Earlier evidence corrections and reuse

The historical122540 server service-0068 association is a strong inference from
serial numbering/path/time,not direct two-sided correlation:its old client error
branch did not persist that trace ID. This new run's paired client/server events
do not retroactively strengthen that historical inference. No final STOP success
or release was proved in that failed run (final held1).

The historical121621 exception occurred in the main verifier's connect phase
with its original2s setting,before cleanup. A PostgreSQL authentication-timeout
log is not attributable to that exact connection without missing client/PID/
monotonic linkage. No claim is made that it caused the verifier timeout. Current
successful connection-stage measurements do not resolve its prior cause.

Bounded restart113455-7205decc10/10 and113841-7a8a4e137/7 retain applicability:
all their mapped API/Worker/Service production and Service contract hashes match
current files. Current differences are diagnostic wrappers/transparent test ASGI,
phase status and the previously isolated late_health fixture,which RestartRun
does not call. Recovery claims/ledger/epoch/pins,API/agent/schema and critical
restart assertions did not change. Thus another17 rerun would add no targeted
production coverage for these diagnostics;no full M1/M2/M3 Job rerun was needed.
These are historical same-production feature records plus a new current affected
Service20 execution,not a statement the older17 executed the new logging code.

## Conclusion and remaining phase gates

Independent current20 regression now passes on the attributed diagnostic snapshot.
Together with the applicable independent restart17,it supports closing only the
bounded completed-v1 agent-restart increment. Keep all earlier failure directories,
clock discontinuity,DB connection timeout and transport-loss limitations. Runtime
causes remain unresolved;diagnostics improve evidence,not production resilience.

Unfinished/UNKNOWN Docker actions,offline pending STOP/DELETE,missing resources,
legacy pin backfill,multiple successive handoffs,crash after recovery commit before
response,real host/network recovery,update/rollback,Service UI and phase load/demo
remain outside this accepted increment. M3S IN_PROGRESS;P1-09 awaits the user.
No commit,push,release,cloud deployment or general recovery claim.
