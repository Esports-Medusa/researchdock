# M3S first executable vertical slice — task definition

**First executable slice accepted;whole M3S IN_PROGRESS.** This document retains
the task specification;[actual execution](M3S_FIRST_ACCEPTANCE.md) and the independent
review own acceptance evidence. [Contract](../api/SERVICES.md) is authoritative;
[phase](phases/PHASE_03S.md) retains all subsequent scope. Existing PLAN gives no
different slice sequence. Start with one real local HTTP Service including its
lifecycle safety guards, before update/rollback/UI.

## Deliverables for the next implementation turn

- Additive PostgreSQL migrations for Service/revision/runtime/operation/
  observations/reservations/audit,unique idempotency/active operation/generation/
  release constraints; no rewriting accepted Job migrations. Document restricted
  API control role and explicit project membership. Preserve Job lifecycles.
- Fixed synthetic HTTP image v1 and immutable image attribution. Check runtime /
  dependency compatibility at implementation,do not invent pin/lock evidence.
  Fixed /healthz returns expected revision;fixed / returns synthetic revision/
  message JSON. Deterministic isolated fixture can delay/fail probes while
  keeping process running and induce container exit. Fault controls are verifier-
  only,not public APIs or arbitrary user commands.
- Separate Service Docker adapter (HTTP networking/isolation/identity),continuous
  local agent and scoped claim/renew/report APIs. Explicit launch and signal
  behavior. Agent success must leave observation loop alive. On agent termination
  preserve container/allocation and expose UNKNOWN; never masquerade as cleanup.
- Public v1 deploy/start,own list/detail/operation/log,restricted HTTP,stop/delete
  contract. Durable asynchronous202 with operation ID,not false readiness.
  Update/rollback endpoints not required in this slice; do not expose fake stubs
  as implemented. Add bounded current running logs as well as exit capture.
- Shared Job/Service node reservation query under existing lock,including admin
  node/queue diagnostics. Preserve Job FIFO/quota/UNKNOWN/fencing and ADR-012.
  Precise test of Job-blocks-Service and Service-blocks-Job,not separate budgets.
- Deterministic API/agent controls to expose startup and stopping observation
  windows,duplicate races and late reports; instrument only isolated test runs.
  Raw requests cannot forge membership or current execution proof.

## Frozen first-run envelope and evidence

One local ARM64 target,one example project/test environment,one held v1 Service
at1CPU/256MiB,node budget2CPU/1024MiB;two ordinary owners and existing read/
reconcile/Job Worker credentials for negative cases. At most one Service and one
unrelated statistics Job executing concurrently; bounded two-request races.
A2CPU Job tests capacity denial while Service holds1CPU,then can claim after
release. A separate1CPU long-enough Job sentinel tests cleanup isolation and
survives Service stop/delete. End the normal lifecycle and confirmed-cleanup cases with all owned workload
reservations zero,while preserving unrelated preexisting resources. Isolated
UNKNOWN negative cases deliberately retain their DB reservation and evidence;
verifier teardown may stop their owned container but must not fabricate product
reconciliation/release. They need a separate isolated case boundary and explicit
retained-occupancy count. Full agent-restart inventory remains later work. Private credentials remain
ignored/mode0600; synthetic datasets only,no public listening address.

Freeze contract policy defaults (2s cycle,1s probe timeout,2 successes/failures,
30s startup,15s freshness,30s lease/5s renewal,5s stop grace/15s confirmation),
image IDs,source SHA256,host/tool versions,node budget and agent config before
execution. They are specifications pending measurement,not guaranteed timings.
Record actual durations and expected bounded failures. No cross-clock duration
subtraction. Persist ordered DB reservation/action/observation events,not only
sampling. Include actor/service/runtime/revision/operation/generation and safe
HTTP correlation; no environment/token/full inspect dump. Retain original failed
runs and rerun affected cases on repaired snapshots.

## Independent stage_tester handoff (future actual execution)

Proposed root entrypoint: `sh scripts/verify_service.sh` — **to be implemented;
not currently executable or verified**. It must provision fresh isolated config/
DB/test data using existing helpers,build/inspect trusted image,start real API,
Service agent and Docker container,make real HTTP probes,then stop only owned
processes/resources while retaining data/evidence. Use explicit nonoverlapping
IPAM for its new network if Engine default pools are exhausted; no prune.
An optional inspect-only mode may reuse that new run; never modify old UI runs.
UI/browser is deferred; normal authenticated HTTP clients are sufficient here.

stage_tester must independently run and report each case,with PASSED/FAILED/
NOT_RUN counts and first failure/cleanup separately. Required cases:

| Gate | Preconditions and trigger | Required observable result / evidence |
| --- | --- | --- |
| First deployment | A member,capacity free;POST then start agent;delay first successful probes |202/opID;container RUNNING while operation not yet successful;proxy503;two actual matching probes later complete deployment;source/image/process/HTTP/DB linkage |
| Ongoing health | Leave agent running after SUCCEEDED;fixture forces HTTP503 with process alive,then restores |latest failure visible,threshold UNHEALTHY,container RUNNING;historical operation SUCCEEDED unchanged;proxy fails closed;two passes recover;continuous probe logs beyond operation end |
| Unexpected exit | Healthy Service;fixture terminates exact container,including exit0 |desired RUNNING / EXITED,health UNKNOWN,allocation held,no automatic start;exit identity/times and subsequent snapshots |
| Observer interruption | Healthy Service;kill only Service agent,keep API/Engine live |after15s old observations stale/effective UNKNOWN,proxy503,allocation held;old generation report rejected;30s lease expiry if active op. Stale derivation works without a background sweeper |
| Stop / cleanup | Healthy Service and1CPU Job sentinel;POST stop while deterministic exit confirmation held,then permit cleanup |202/desired STOPPED,route disabled,allocation held despite accepted command;exact exit/container/network/route proof then one atomic release+SUCCEEDED/STOPPED;sentinel unaffected |
| Late health after deadline | Keep first health failing beyond30s DB startup deadline,then restore | health may become HEALTHY but operation FAILED,NOT_READY,proxy503 and unchanged stable pointers;explicit stop/cleanup then new start required;retain deadline/probe/route/operation proof |
| Stop while capacity blocks Job | Service holds1CPU,2CPU Job is queued;POST STOP | STOP bypasses new-resource claim gates,cleans/releases once;Job then claims. Retain ordered dispatch/cleanup/release/claim events as deadlock regression |
| Durable cleanup after observer exit | STOP/DELETE complete;stop agent and wait beyond15s/30s | STOPPED/DELETED and cleanup time remain confirmed,health NOT_CHECKED,zero allocation;no false UNKNOWN |
| Start again / delete | Confirmed STOPPED;explicit new start then DELETE;repeat same/new key |new runtime/history on start,no old allocation reuse;DELETE exact cleanup/tombstone,including a new DELETE operation on STOPPED;STOP on DELETED409;replays/no-op cannot duplicate launch/release;retained logs/audit |
| Capacity both directions | Service holds1CPU:submit2CPU Job;separately2CPU Job holds node:request Service |Job cannot claim until Service release;Service waits behind queued Job / cannot overbook. Ordered node-lock reservation ledger and admin diagnostics agree. End queue/active/held totals zero |
| Identity / bounds | A owns valid operable Service;B and dedicated unrelated capabilities call same real object |foreign404;missing/invalid capability401;nonmember403;no foreign body/log/proxy/control access;invalid image/command/target/extras422;no state/allocation delta |
| Duplicate / supersession | Race same keys;hold deploy start IO then owner stop/delete;deliver old report |one operation/runtime/reservation,late report409;new desired intent preserved;do not call cleanup successful until old launch quiescent and every runtime removed. Known still-live → failure,unreachable → UNKNOWN,both retain capacity |
| Log error / Engine uncertainty | Running logs exist;fail capture separately;then inject unreachable inspect or mismatched identity |bounded log error/stale snapshot does not alter health or release;Engine/identity uncertainty UNKNOWN/no destructive action;raw error/config credentials absent |

A real Service startup200 alone is insufficient. All required first-slice gates
must have actual run evidence and direct-source hash applicability before slice
acceptance. No third-party test result can be invented from this review. If shared
Job admission changes,rerun existing permission15 and loss/admission11 plus
focused cancellation/deadline paths affected by the diff; add direct mixed-capacity
cases. Retry/exhaustion modules unchanged may retain applicable historical gates;
rerun only if touched. Do not automatically rerun unrelated M1/M2/evaluation/load.

Next-turn execution scope stops after this slice's runtime evidence and docs.
M3S remains IN_PROGRESS even if it passes. General recovery,update/rollback/UI
and whole-phase repeatable demo remain later gates. P1-09 stays pending.


## Execution correction — 2026-12-01

The planned repository entry now exists and was independently run to exit0 with
20/20 gates,not merely prepared. Detailed actual coverage/boundaries are linked
above;earlier future-tense task instructions remain the original specification.
The isolated UNKNOWN negative case retains its reservation;full takeover and
remaining phase functions are not inferred. P1-09 remains pending.
