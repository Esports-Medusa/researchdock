# M3S Service lifecycle and operation contract

Status: normative reviewed contract. The fixed v1 first slice is implemented
and independently accepted;see [executed evidence](../docs/M3S_FIRST_ACCEPTANCE.md).
Whole M3S remains unaccepted. Healthy local update is implemented with execution
status in phase evidence;failed update and rollback remain separate gates.
Scope authority: [PLAN](../docs/PLAN.md#service),
[ADR-007](../docs/DECISIONS.md#adr-007), [phase](../docs/phases/PHASE_03S.md).
The first vertical slice is narrower than the full phase; deferred phase gates
must not be presented as missing Job requirements or already delivered features.

## Scope and dimensions

Full M3S: fixed trusted stateless HTTP template, one example project/test
environment, explicit local target, one active instance, deploy/start, status,
bounded logs, authenticated/restricted HTTP access, stop, delete, image update
and explicit previous-stable rollback, permissions/audit, shared Job capacity,
failure/cleanup tests and small polling UI. No arbitrary image/command/mount,
secret product, stateful migration, automatic relocation/restart/rollback,
multiple replicas, cloud or generic node recovery. First slice implements only
v1 deploy/start/read/probe/controlled access/stop/delete and its failure guards.

Four dimensions must be returned independently:

| Dimension | Values and authority | Timestamp / unknown semantics |
| --- | --- | --- |
| desired | RUNNING,STOPPED,DELETED; desired_revision and explicit target | API-authorized DB intent, desired_generation, updated_at (DB clock); never inferred from Docker |
| container observation | NOT_OBSERVED,CREATED,RUNNING,EXITED,ABSENT,UNKNOWN plus observed_revision/generation,exit_code | Exact owned container ID/image/labels/target inspected by Service agent; sampled_at (agent UTC) and received_at (API DB clock). Missing/failed/identity-mismatched inspection is UNKNOWN; ABSENT requires authoritative scoped inventory, not command/network error |
| HTTP health | NOT_CHECKED,PROBING,HEALTHY,UNHEALTHY,UNKNOWN; last probe outcome/status/reason and consecutive counters | Real fixed /healthz probe, checked_at (agent UTC), received_at (DB); unavailable Engine/contact or stale reports override current health to UNKNOWN. No inference from running/exit0 |
| operation | PENDING,RUNNING,SUCCEEDED,FAILED,UNKNOWN; type DEPLOY,UPDATE,ROLLBACK,STOP,DELETE; immutable operation_id | DB accepted_at,claimed_at,completed_at; durable command/result evidence. Success is historical, not a promise of continuing health. Terminal result cannot be rewritten by later probes |

Service response additionally exposes effective lifecycle PENDING,STARTING,
HEALTHY,UNHEALTHY,NOT_READY,STOPPING,DELETING,EXITED,STOPPED,DELETED,UNKNOWN.
STOPPING/DELETING/NOT_READY refine PLAN's preliminary vocabulary. This is a projection, never the
Job terminal enum: RUNNING intent + current healthy correct revision → HEALTHY;
initial running without passing health window → STARTING; failed health window
with container RUNNING → UNHEALTHY; unexpected stopped container → EXITED even
exit0. STOPPED/DELETED require the completion proofs below. No observation or a
pending claim is PENDING. Missing/stale/invalid evidence for an existing run is
UNKNOWN. The last observation remains visible separately with stale=true.

## Who operates and who keeps observing

- API validates identity/catalog/config/resources, durably records intent and
  operation/audit in one transaction; it does not run Docker from request bodies.
- A **new long-running local Service agent**, launched separately from the
  one-shot Job Worker, polls bounded Service operations, claims with DB lease,
  performs owned Docker actions and continuously inspects/probes managed Services.
  It keeps observing after DEPLOY succeeds, after HTTP failure and after exit.
  No automatic relaunch on crash or health failure. Its process lifetime is not
  the lifetime of one operation. The existing worker.main remains run_once.
- Agent has an independent constant-time bearer capability, disjoint from user,
  Job Worker, reconcile-only and scheduling-read credentials. API holds DB
  authority. No DB credentials or user-selected Docker arguments in agent input.
- Agent ownership lease is30s DB time, renew every5s. Container/probe report
  every2s after previous cycle completes; HTTP timeout1s; cycles never overlap.
  Persist acquisition generation, report sequence and separate observations.
  All writes require current agent lease, operation/revision/generation and
  increasing sequence. Delayed/superseded reports return409 and are audited.
- API GET uses one read-only DB snapshot and returns snapshot_at. Current
  observation expires after15s since its DB received_at, or immediately if its
  generation/lease is invalid. Future/invalid timestamps are unknown; remote
  wall clocks are not subtracted to compute lease/freshness/deadline. Return
  stale=true,effective_state=UNKNOWN,current health UNKNOWN,original last report
  and last-seen times. GET must not run Docker/probes or silently refresh evidence.
  API success does not imply a live observer. Agent failure is observable even
  if no write/sweeper executes; reads derive staleness from DB time.
- Claimed operation with expired lease becomes effective UNKNOWN (also persisted
  on the next guarded control transaction), not succeeded/failed. No new agent
  reissues an uncertain command. Explicit bounded inventory of exact labels,
  container ID, route and reservation is required before resumption. First
  slice must demonstrate fail-closed loss and stale-report rejection; full
  restart inventory is a later M3S slice, not a general recovery framework.

Policy defaults are **specified, not measured**: two consecutive HTTP200 JSON
`{"ok":true,"revision":"<expected-version>"}` probes for initial readiness;
two consecutive failures mark unhealthy; two successes restore health. One
failed probe is visible as DEGRADED probe outcome while current health remains
HEALTHY until threshold; access is disabled on any failed latest probe. Startup
window30s from DB operation claim, absolute DB deadline; expiry with current
running/unhealthy evidence makes DEPLOY FAILED/HEALTH_CHECK_FAILED. Agent/control
unreachable instead makes it UNKNOWN, not a fabricated failed probe. Docker
stop grace5s, total stop/cleanup confirmation deadline15s from claim. Expiry
with known still-running/remaining resources → FAILED/STOP_NOT_CONFIRMED or
CLEANUP_INCOMPLETE; observation unavailable → UNKNOWN. Failure never frees
uncertain capacity. Probe timing uses monotonic intervals; no host/Engine elapsed
mixing. These defaults must be recorded/frozen and checked at first execution;
a change needs updated assertions, not an invented performance measurement.

## Object, operations and concurrency

Service, immutable revision, runtime instance, operation, observation and
reservation have distinct IDs. Runtime identity is service_id/runtime_id/
revision_id/target/deployment labels plus immutable actual Docker ID. Tokens
are never returned to users. An instance ID is not a Job attempt; Job success,
artifact validator and finite-task timeout are not Service semantics.

All public mutations require Idempotency-Key (existing printable1–128 contract),
scoped by owner+method+route. Canonical same request replays original operation
ID, returning202 even if it has since completed; differing body with same key409.
Concurrent matching keys create only one operation. Same logical action while
pending/running with a different key409 OPERATION_IN_PROGRESS. STOP on confirmed STOPPED and DELETE on confirmed DELETED with a new key
return200 applied=false,referencing the prior matching confirming operation
without a new command/reservation. DELETE on STOPPED still creates a DELETE
operation/new desired generation and completes tombstone/cleanup proof;it is
not a stop no-op. STOP on DELETED returns409. Matching prior idempotency keys
still replay their original accepted operation without a new action. Repeated start on a current healthy running revision with a successful current
DEPLOY/UPDATE/ROLLBACK and enabled access gives
200 applied=false; unhealthy running/uncertain instances cannot be restarted by
start (409 NEEDS_INSPECTION). No hidden runtime retry. Start on confirmed STOPPED
creates a new DEPLOY operation/runtime, retaining revision/history.

One active mutating operation per Service under DB lock. UPDATE/ROLLBACK during
another operation409; all operations after desired DELETED409 except idempotent
DELETE/read. STOP/DELETE are safety exceptions: they may supersede an active
DEPLOY/UPDATE/ROLLBACK (including UNKNOWN), atomically bump desired_generation,
record SUPERSEDED prior operation FAILED (if not already terminal), invalidate
its command token, disable HTTP route and create the STOP/DELETE operation.
Unknown prior operation stays historically UNKNOWN with superseded_by recorded.
DELETE may similarly supersede STOP. STOP during DELETE409. Subsequent late
launch/probe/report cannot publish readiness. A new executor must first inventory
all unresolved old/new owned runtime IDs and stop/confirm each; missing contact
keeps cleanup UNKNOWN and all reservations. Never start replacement while any
old runtime has uncertain exit. This is best effort fencing, not exactly-once:
a command already in flight must be found/cleaned before completion proof.

DEPLOY/UPDATE/ROLLBACK succeed only after exact desired revision/container and
two passing health probes, access checks active, and all previous instances
confirmed stopped/cleaned; audit last_stable_revision then. A later health failure
never rewrites SUCCEEDED. Failed UPDATE leaves last stable unchanged; FAILED
UPDATE, HEALTH_CHECK_FAILED and ROLLBACK_FAILED remain separate action/error
records. No automatic rollback. ROLLBACK restores only prior stable image and
compatible config reference, then rechecks health; it is not data rollback.
Brief downtime permitted; no two live replicas or surge reservation.

STOP completion requires exact owned instances confirmed exited (or verified
absence after scoped inventory), route disabled, runtime container and owned
network removed/confirmed absent, and no in-flight fenced operation capable of
an unobserved launch. Then in one transaction publish operation SUCCEEDED,
observed STOPPED and release exact reservation once. DELETE requires the same
proof plus no outstanding mutable operation/reference or owned route/network/
container; preserve revisions/log/audit tombstone, publish DELETED and release
once. Retaining stopped containers is a Job diagnostic behavior, not Service
cleanup success. Even EXITED while desired RUNNING retains reservation until
explicit verified STOP/DELETE cleanup. Unhealthy/unknown/expired leases retain it.

## Shared resources and isolation

Use the same node lock/budget as Jobs. Charge all held Service reservations
(including starting,unhealthy,exited-but-uncleaned,stopping,UNKNOWN) plus existing
RUNNING/UNKNOWN Job attempts in **every** admission/diagnostic query. Release is
keyed by reservation ID, guarded by current generation and unique release event;
not subtracting a request quantity from an aggregate counter. Node budget is
workload capacity, not total hardware; keep room for control/PostgreSQL.

First slice envelope: one local Service at1CPU/256MiB, existing node2CPU/1024MiB,
one unrelated statistics Job, two owners and read/reconcile capabilities for
negative authorization checks. At most one held Service instance in the example
project; enforce in DB, no general scheduler. Job user_limit keeps its existing
meaning (Job attempts only); Service limit is independently one. Only claims needing **new execution resources** (DEPLOY/start,and later
UPDATE/ROLLBACK launch) wait behind queued local Jobs and use the resource
admission gate. STOP/DELETE,cleanup,observations and renewals bypass both Job
queue and free-capacity gates (while retaining identity/node serialization);
they must remain executable while the node is full. A new-resource claim
waits behind any queued local Job and then uses the same node resource lock;
Jobs retain strict FIFO/no bypass. A waiting Service operation is PENDING with
WAITING_JOB_QUEUE or NODE_CAPACITY; no reservation before successful claim.
Starvation under continuous Jobs is an accepted bounded policy, not fairness.
Resource shortage is not a failed/healthy deployment. Shared capacity extension
necessarily changes Job admission/admin projections and needs regression.

Only operator-allowlisted image digests, port/path, CPU/memory and synthetic
configuration accepted. First fixed HTTP template runs nonroot/read-only root,
dropped capabilities,no privilege/host mounts/Docker socket,PID limit,no restart
policy. Its dedicated owned bridge network has no external route requirement;
host access binds only127.0.0.1 ephemeral port. No user URL/port/path injection.
Health URL is constructed from inspected owned port and fixed /healthz, not user
input. Agent inventory filters labels then verifies IDs/digests/isolation before
any stop/remove. Fail closed on ownership mismatch; never prune or bulk-clean.

Controlled GET HTTP access uses authenticated owner API proxy with fixed upstream
GET / only; do not expose a public unauthenticated route or advertise private
upstream port. Authorize on every request and require desired RUNNING,current
healthy revision/generation,fresh observations,successful last probe and enabled
route. Otherwise503 SERVICE_NOT_READY; unknown/foreign objects404. Strip auth
headers upstream; cap body64KiB and timeout2s; redirects disabled. Local host
operators remain trusted: loopback restriction is not isolation from host root.
This is sufficient for the fixed local example, not a public gateway product.

## Public API contract (v1,bounded update and explicit previous-stable rollback)

Reuse ordinary bearer principal, explicit configured example-project membership
and owner predicate; no body-supplied owner. Missing/invalid/Job Worker/read-only/
reconciliation credentials401 on user routes, valid ordinary nonmember403,
foreign/unknown objects404. Scheduling read grants no Service content/control;
no implicit administrator content/mutation rights. Unsupported fields/query
parameters422 after auth. No DSN,token,private port/path or raw Docker row exposed.

| Method/path | Body / explicit response projection | Semantics |
| --- | --- | --- |
| POST /services | template=http-example,version=v1,project_id=example,environment=test,target=local,cpu=1,memory_mb=256,configuration={message: approved synthetic string}; response service_id,operation_id,desired,accepted_at | 202 records DEPLOY intent, not readiness. Stage later allowlists v2; arbitrary extras rejected |
| POST /services/{id}/start | {}; same operation response | DEPLOY on confirmed STOPPED, current immutable revision |
| POST /services/{id}/stop or /delete | {}; same operation response | Safety intent, not cleanup success; preserve tombstone |
| POST /services/{id}/update | version=v2,configuration={message: approved synthetic string} | Healthy current v1 only;new immutable revision,same limits/target. Stop-first sequence below;202 is not readiness |
| POST /services/{id}/rollback | {} | Select frozen previous_stable revision server-side;previous null409 NO_PREVIOUS_STABLE;stop-first/new-runtime/two-probe chain below |
| GET /services | services:[id,project_id,target,desired,effective_state,stale,created_at],snapshot_at | Own objects including tombstones,created_at ASC/id ASC,no query |
| GET /services/{id} | id,project_id,target,desired:{state,revision_id,generation,updated_at},observed:{container_state,revision_id,generation,exit_code,sampled_at,received_at},health:{reported_state,state,last_outcome,http_status,reason,checked_at,received_at,consecutive_successes,consecutive_failures},effective_state,stale,last_stable_revision_id,previous_stable_revision_id,stable_revisions:{last:{revision_id,version}|null,previous:{revision_id,version}|null},current_operation_id,serving:{enabled,reason},cleanup:{generation,operation_id,confirmed_at,evidence_id},reservation:{held,cpu,memory_mb},snapshot_at | Unknown slots null/explicit UNKNOWN,not empty fabricated healthy data; no Docker labels/token/raw configuration |
| GET /services/{id}/operations | operations:[id,type,desired_generation,revision_id,state,effective_state,reason,accepted_at,claimed_at,completed_at,superseded_by],snapshot_at | Owner history stable accepted_at/id order; UNKNOWN not completed success |
| GET /services/{id}/logs | service_id,runtime_id,revision_id,generation,text,truncated,complete,captured_at,received_at,stale,error | Runtime-identity-bound bounded UTF8 snapshot; complete only after exit,capture≤64KiB/response≤8KiB tail,never claim live stream; no logs yet409 |
| GET /services/{id}/http | Fixed template JSON payload | Authenticated restricted GET proxy described above; no arbitrary upstream access |

Operation response desired is {state,revision_id,generation}; accepted_at uses
DB clock. No-op200 adds applied=false; new/replayed202 adds applied=true/false
respectively, same operation_id. Public errors have detail:{code,message};
message is sanitized. Internal control claim/renew/report endpoints must be
separate from Job control and require Service capability; claim/reports carry
service_id,runtime_id,operation_id,generation,lease_token,sequence and typed proof.
Final writes recheck lease/generation after external IO. API independently verifies
owned exit/absence and route/network cleanup before release, as Job terminal
publication does; a boolean 'stopped' report is insufficient. Health is a trusted
scoped agent observation tied to exact runtime, not a user-reported success.
Exact internal schemas/migration constraints are part of first implementation.

## Scenario-derived behavior

| Scenario / trigger | User sees | Allowed evidence update / operation completion |
| --- | --- | --- |
| Start accepted; correct container RUNNING, first probe absent/failing | desired RUNNING,container RUNNING,PROBING,STARTING; DEPLOY RUNNING,proxy503 | Current-generation inspect plus probe counters; never complete on create/start/exit0. Two passing probes within startup window required |
| Previously healthy, HTTP fails while still running | Historical DEPLOY SUCCEEDED; latest failed probe visible; after2 failures UNHEALTHY,container RUNNING,proxy503 even on first failure | Continuous agent real probes,independent timestamps. No new deploy failure/restart/rollback;2 later passes may restore health without rewriting operation |
| Stop accepted but exit unconfirmed | desired STOPPED; last container RUNNING (or UNKNOWN if stale),STOP RUNNING/PENDING,route disabled,reservation held | Stop command exit0 insufficient. Exact owned exit/absence,route/network/container cleanup and no unresolved launch required before atomic success/release |
| Unexpected exit, including exit0 | desired RUNNING,container EXITED,health UNKNOWN (reason CONTAINER_EXITED),effective EXITED; prior deployment success unchanged;allocation held | Fresh inspect/exit code/log; no automatic replacement or Job SUCCEEDED. Explicit stop/delete cleanup can complete/release |
| Agent killed or Engine unreachable after healthy | last observation+times retained,current UNKNOWN when failed inspect or15s stale;proxy503;operation success history remains | No liveness inferred from Job/API heartbeat. In-flight lease expiry → UNKNOWN,not exit/cleanup. Reservation retained |
| Late start/probe/report after STOP/DELETE supersedes deploy | STOPPED/DELETED intent stays; old evidence409 cannot restore RUNNING/HEALTHY | New generation inventory must confirm/clean every exact owned runtime; unresolved command cannot permit cleanup success |
| Duplicate same key/concurrent stop | Original operation_id,one claim,one reservation/release | Unique idempotency/active-operation/release constraints plus same node lock; no second Docker instance |
| Update unhealthy / explicit rollback also fails | desired requested revision; observed actual revision/probe and separate UPDATE_FAILED / HEALTH_CHECK_FAILED / ROLLBACK_FAILED records | last stable unchanged until successful health window; unknown environment is UNKNOWN,not successful rollback; no data restore claim |
| Delete requested while environment unreachable | desired DELETED,observed UNKNOWN,DELETE pending/UNKNOWN,tombstone intent,allocation held | Never DELETED/released until later exact cleanup proof. No broad deletion of unrelated workloads |

## Audit and evidence

Append actor/project/service/operation/runtime/revision/target/generation,
action/from/to,DB time,sanitized reason and proof references for acceptance,
claim,observations,conflicts,stale rejects,health transitions,cleanup and release.
Preserve observation samples and operation histories needed to reconstruct
ordering; never credentials/config values/full inspect environment. No external
network/public data required; fixtures synthetic. Evidence records source/image
hashes,frozen policy,all process/HTTP/Engine logs,exit codes and labelled cleanup
inventory; keep first failures and repair runs. Test assertions must distinguish
fixture actions from real API/HTTP/agent activity and raw vs effective states.


## Normative clarifications after independent testability review

These guards resolve the first draft's ambiguities;they are required assertions,
not runtime evidence.

### Projection priority and immutable history

1. A current-generation durable complete cleanup proof projects STOPPED or
   DELETED (matching desired intent),even without a running agent beyond15/30s.
   Return cleanup.confirmed_at and its operation/evidence reference;health is
   NOT_CHECKED,no claim of continuing observations. Cleanup proof is not a live
   sample and is not invalidated by freshness. A new generation or contradictory
   verified evidence invalidates that projection (contradiction→UNKNOWN,retained
   audit;do not silently adopt a foreign container).
2. For an unresolved runtime,invalid lease/stale/mismatched/unavailable evidence
   projects UNKNOWN with last raw sample retained. Existing healthy sample
   cannot override this. No-runtime PENDING intent with a provably never-claimed
   operation is PENDING,not inferred container disappearance.
3. With fresh evidence and STOP/DELETE in progress,project STOPPING/DELETING;
   keep last actual container RUNNING/EXITED and last health separately. Route
   remains disabled. Do not return STOPPED before complete cleanup proof.
4. RUNNING intent with fresh EXITED evidence projects EXITED;initial startup
   within window projects STARTING;normally successful deployment plus passing
   ongoing health projects HEALTHY,threshold failure UNHEALTHY.
5. A deployment already FAILED followed by late passing probes can report
   health HEALTHY truthfully but projects NOT_READY,serving.enabled=false,reason
   DEPLOYMENT_FAILED_REQUIRES_STOP. No late operation success,stable promotion or
   start no-op. Owner must stop/confirm cleanup,then explicitly start a new
   DEPLOY/runtime. UPDATE/ROLLBACK failures have the same no-late-promotion rule.

health.reported_state preserves latest persisted agent classification;health.state
is its effective current value after freshness/intent/cleanup rules. last probe
metadata retains its own actual times;unavailable/skipped probe has no fabricated
checked_at. operation.state is stored historical state,effective_state overlays
UNKNOWN only for PENDING/RUNNING with uncertain execution/expired lease. Completed
SUCCEEDED/FAILED history is never overwritten by health/freshness. STOPPED/DELETED
cleanup operations stay succeeded. GET always identifies which values are raw vs
derived;it does not persist a fake observation.

### Continuous observation authority and external-action quiescence

Service runtime observation has a renewable agent ownership lease distinct from
the lease for a pending mutation. Finishing DEPLOY does not revoke observation
authority. Post-success reports bind current runtime/revision/desired generation/
observer lease and sequence,with originating operation_id for provenance;they
do not require that old operation to remain RUNNING. Operation claims/results
additionally require active operation lease. Separate control schema must encode
this distinction before implementation can be accepted.

Each Service agent serializes Docker create/start/stop/remove IO per Service. It
records command intent before IO and a command completion/drained acknowledgment
after IO,including definite outcome or UNKNOWN. Superseding STOP/DELETE can record
intent immediately,disable access and fence old publications;its cleanup cannot
complete until the old local command returns and the agent acknowledges no old
command can issue further actions. Then inventory and remove every recorded owned
runtime/network before final guarded publication. An ABSENT sample taken while
a create/start is paused is not proof. Commands check generation before each new
IO,including start after create. A known-dead old process alone is insufficient
if an Engine command result is still uncertain. New agent takeover must resolve
that command ledger against Engine evidence;otherwise remain UNKNOWN and retain
capacity. That takeover inventory is later M3S work;the first slice tests the
controlled live-agent supersession barrier and conservative lost-agent outcome.

An operation provably never claimed/no command ever dispatched can be stopped/
deleted using DB intent/claim ledger plus disabled route/no allocated resources;
no fictional Docker absence is required. This fast path is guarded by the same
Service/node locks against simultaneous claim.

### Probe and log outcome definitions

last_outcome is NOT_CHECKED,HTTP_OK,HTTP_STATUS_FAILED,HTTP_TIMEOUT,INVALID_RESPONSE
or UNKNOWN. Non200,timeouts,wrong JSON/expected revision each count as a failure;
Engine/identity/contact uncertainty counts UNKNOWN,not HTTP failure. Counters
reset on generation change and contradictory outcome;an unknown interrupts the
consecutive window. Any failure disables access immediately. Recovery requires
two consecutive good probes (also after only one failed probe),not merely the
latest200. Thresholded health may remain HEALTHY after one failure while serving
is false;after two failures it is UNHEALTHY. Continuous correct health alone
cannot reopen a failed deployment's access gate.

Agent captures running-log snapshots every5s after prior capture completes,
without blocking probes indefinitely;bounded IO deadlines apply. Failed capture
with prior snapshot returns200 with stale=true,error=LOG_CAPTURE_UNAVAILABLE and
unchanged captured_at/received_at/text identity. No snapshot returns409
LOG_NOT_AVAILABLE. Log age over15s while running is stale;failed log capture
does not renew its timestamp or change health/operation/allocation. After
STOPPED/DELETED preserve final captured snapshot with complete=true only if
post-exit capture actually succeeded. Failed final capture retains older
complete=false/stale=true;missing logs do not imply failed container cleanup.

### Stable promotion chain

Keep last_stable_revision_id and previous_stable_revision_id (or equivalent
immutable uniquely ordered promotions). v1 first successful deploy sets(v1,null);
rollback then409 NO_PREVIOUS_STABLE. Successful v2 update sets(v2,v1);rollback
selects v1 at operation acceptance and freezes that revision/config reference.
Failed update/health/rollback never advances either pointer. Successful rollback
to v1 sets(v1,v2),retaining its operation/promotion history. The rollback endpoint
never interprets the current stable pointer itself as 'previous'. Full phase
tests these cases;the first v1 slice records the chain's null previous value.

## Bounded v1 agent-start reconciliation — 2026-12-02

This user-authorized increment refines restart inventory without requiring v2
update/rollback first. New agent startup performs one inventory/recover pass;
ordinary sync does not automatically steal expired runtimes or restart containers.

POST /service-control/inventory with{} requires the existing Service-agent
capability;returns expired held local candidates(runtime_id,service_id,lease_epoch).
POST /service-control/recover requires {runtime_id,lease_epoch,session_id(UUID)}.
It only adopts a current RUNNING-intent/SUCCEEDED DEPLOY with completed,paired OK
CREATE/START commands,no unknown/external action,and immutable pinned actual
container ID,image,deployment plus full original runtime identity/isolation.
Only RUNNING or EXITED containers qualify;missing/unreachable/mismatched/legacy
unpinned/ambiguous command state409 and retain allocation. Existing narrower
credentials get401;no user-facing recovery privilege or generic role is added.

API inspects outside transaction then rechecks exact candidate/current intent
and ledger under the node lock. One audited transaction rotates token/epoch,
records the new process session and keeps the same Service,revision,operation,
runtime,container and reservation. Old sync/report is fenced by token+epoch;
same session replay returns applied=false without another rotation/counter reset,
other simultaneous sessions cannot win twice. No CREATE/START command is replayed.

Handoff closes access,clears counters and requires two fresh current-epoch HTTP
probes to restore health. It does not refresh the old observation received_at or
rewrite successful deployment history. EXITED adoption publishes fresh actual
exit observation,not deployment failure or cleanup success. Allocation remains
held until owner STOP and existing independently verified exit,command drain,
container/network absence and exact-once reservation release(transactional unique
release event;not an exactly-once execution claim).

008 adds pinned runtime identity and an audited lease-handoff exception to the
prior immutable ownership guard;released rows and workload identity stay
immutable. Legacy rows lacking pins are deliberately not silently backfilled.
Recovery of unfinished/unknown Docker commands,missing-resource cleanup,pending
or failed operations,version replacement and general host recovery remain outside
this bounded increment. See [restart review](../docs/M3S_RESTART_REVIEW.md) and
phase evidence for actual execution;this specification alone is not a pass.

## Fixed healthy local v1→v2 update — 2026-12-02

This bounded increment follows the existing no-surge/no-two-live-replicas policy.
The owner may update only a currently serving healthy v1 with no active/UNKNOWN
operation to an operator-allowlisted distinct immutable v2 image. Exact request
fields are version and configuration;approved messages remain hello-service,
service-a,service-b. No owner image/target/CPU/memory/command selection is added.
Create still accepts v1 only. No implicit administrator control right is added.

The update route uses existing owner404/capability401,Idempotency-Key and
node/Service locking. Same body/key replays one original operation202,including
after success;different body409. A different key during an active operation409
OPERATION_IN_PROGRESS. Another new-key update outside healthy v1 returns409
UPDATE_REQUIRES_HEALTHY_V1. No hidden same-version redeployment or rollback.

Migration009 adds immutable revisions(version,image,configuration),backfills
existing v1 requests without inventing an unobserved legacy image,and permits
only accepted UPDATE to advance the desired revision pointer. The original
Service identity/request and all runtime identities remain immutable. Agent
assignments resolve image/version/configuration from the **runtime revision**,
not the new desired revision. This is essential while cleaning old v1.

| Phase | Operation / entry | Execution and resource authority |
| --- | --- | --- |
| Acceptance | UPDATE PENDING/CLEANING_OLD;desired v2,old observation retained;entry503 immediately | Disable route and bump generation atomically;keep old allocation. Active agent drains earlier work;old generation reports cannot restore access |
| Old cleanup | RUNNING/CLEANING_OLD;entry503 | Existing exit/command-drain/container+network absence proof chain,15s deadline from cleanup claim. Release exactly old runtime once;cleanup is not UPDATE success |
| New capacity wait | PENDING/WAITING_CAPACITY;effective PENDING,health NOT_CHECKED,entry503 | No held Service runtime. Re-enter original queued-Job precedence,node budget and one-held-Service checks. Waiting consumes no startup deadline |
| New startup | RUNNING/STARTING_NEW;entry503 through first valid probe | New runtime/CID/token/revision/image and one new1CPU/256MiB reservation. DB launch_claimed_at plus new30s deadline;two new v2 probes required |
| Success | SUCCEEDED/COMPLETE;entry returns v2 | Only matching desired v2 runtime plus two fresh good probes and old RELEASED proof promote stable to(v2,v1);original v1 DEPLOY history unchanged |

Old cleanup observations may truthfully show old revision EXITED;they cannot
complete/promote UPDATE. Accepted cleanup with live authority projects STARTING
and REVISION_SWITCH_IN_PROGRESS;stale/lost authority remains UNKNOWN. Desired
and observed revisions stay distinct. Detail adds desired.version and
observed.version/runtime_id;operation projection adds phase/launch_claimed_at.
These are explicit fields,not raw DB serialization. Existing observation times
and each response snapshot_at retain their original meanings. After old release,
the old raw observation may remain visible but cannot masquerade as current health.

There is no route overlap or atomic switch between two live ports:accepted intent
disables entry until v2 readiness. The allocation curve may be1→0→1,with a queued
Job using freed resources in between;the old slot is not inherited. STOP/DELETE
can supersede UPDATE through the existing guarded safety path and cannot publish
cleanup while current resources remain uncertain. Normal final STOP uses the
same exact cleanup/release chain for v2. No retained old runtime container/network
is a successful update outcome;history/log/revision/audit rows are retained.

Failed update/rollback acceptance and update-interrupted agent recovery are not
certified here. ADR-015 adoption stays restricted to completed pinned v1 DEPLOY;
this increment does not extend it to UPDATE or uncertain version replacement.
No automatic rollback,resource transfer,host recovery,UI or phase-load claim.

## Fixed v2 startup health failure — 2026-12-02

This acceptance slice verifies the existing failure rule,without a new cleanup
or retry policy. In UPDATE/STARTING_NEW,while the operation is RUNNING and the
reported runtime matches desired revision,the DB startup deadline is30s from
the new launch claim. Two real503 probes classify current health UNHEALTHY;
they do **not** immediately terminate the operation. A report at/after deadline
with known running/unhealthy evidence records FAILED/HEALTH_CHECK_FAILED and an
UPDATE_FAILED audit event for that runtime. Unavailable evidence is UNKNOWN,
not this induced health-failure result. Existing deadlines/leases are unchanged.

The complete stable chain(last/previous plus immutable version,image and approved
configuration references)and original v1 DEPLOY result stay unchanged. Desired
v2 and observed v2 may coexist with last stable v1:stop-first cleanup already
removed v1,and the owner entry is503 SERVICE_NOT_READY. Last stable is history,
not an implicit live fallback route or automatic rollback.

Failed v2 remains owned,observed and allocated;the agent neither recreates nor
automatically removes it. Subsequent real healthy reports may truthfully make
current health HEALTHY,but cannot change the FAILED operation,promote v2 or
enable access. The effective lifecycle remains NOT_READY and owner entry503.
Same-key UPDATE replay returns original operation202 without new execution.

An explicit owner STOP creates its own operation/generation. Hold the reservation
through acceptance and exit;only independently verified exit,command drain and
owned container/network absence permit the guarded transactional release. Keep
UPDATE's failure history after STOP succeeds. Explicit rollback,interrupted
UPDATE recovery,other update failure modes,UI and phase workload/demo remain
separate gates. Execution/acceptance status belongs in Phase03S evidence.

## Explicit previous-stable rollback — 2026-12-02

The stable-chain rule above governs target selection without a new fallback
policy. Failed first v2 UPDATE leaves(last=v1,previous=null),so owner rollback
returns409 NO_PREVIOUS_STABLE even while failed v2 runs/holds capacity. It does
not select last_stable,change target,create an operation or release resources.
Owner STOP remains the existing cleanup path. Successful v2 UPDATE yields
(last=v2,previous=v1):explicit owner rollback freezes the saved v1 revision,
immutable image ID and full approved configuration at acceptance. No request
body target/image/configuration override and no synthetic replacement revision.

POST /services/{id}/rollback accepts{} with the existing owner authentication,
membership/404 isolation and Idempotency-Key rules. No active/UNKNOWN operation
and non-DELETED intent are required;previous=null returns409 after ownership
checks. Existing unresolved/unheld/mismatched runtime or UNKNOWN observation
requires inspection(409 ROLLBACK_REQUIRES_INSPECTION);a missing/unpinned target
returns409 ROLLBACK_TARGET_UNAVAILABLE. The executable acceptance starting point
is healthy v2;other nonhealthy previous-present states are not runtime-certified
by this increment. This does not add automatic recovery or broaden credentials.

Migration010 permits ROLLBACK and guards its desired-pointer transition against
the previous pointer under the Service/node lock. Persist a separate operation
with target revision and source revision. Acceptance bumps generation and closes
entry;the old runtime still uses **its** saved image/config/labels during cleanup.
ROLLBACK reuses CLEANING_OLD(15s)→WAITING_CAPACITY(no allocated resources/deadline)
→STARTING_NEW(new30s DB deadline)→COMPLETE,with the existing exact exit/drain/
container+network absence proof before old release. New launch re-enters Job
queue/budget checks;no inherited slot,surge or double-live Service.

Restoration creates a new runtime/token/CID even though it reuses the original
v1 revision/image/config. One fresh good probe still gives owner entry503;only
two good probes and confirmed old cleanup can complete ROLLBACK and expose the
expected v1 response/configuration. Success swaps chain(v2,v1)→(v1,v2);original
DEPLOY and UPDATE results remain historical. A failed rollback records its own
ROLLBACK_FAILED rather than an UPDATE failure and cannot advance stable/access;
that induced-failure path remains a subsequent acceptance gate.

Replay of the same rollback key returns its frozen operation202 before selecting
any new target,including after the previous pointer becomes v2. Different key
during an active operation409 OPERATION_IN_PROGRESS. Delayed old-v2 reports
fail generation/operation/held-runtime fencing and cannot restore access. Final
owner STOP uses the ordinary exact proof/release chain for the restored runtime.
No data rollback or adoption of completed ROLLBACK by ADR-015 is implied.

## Local lifecycle guards after M3S

A successful DEPLOY, UPDATE or ROLLBACK promotes the revision that passed the
health window. Move the former last stable revision into the previous slot only
when the promoted revision differs. This includes START after STOP following a
failed switch. Restarting the same stable revision preserves its predecessor.
A failed switch alone still changes neither stable pointer.

Read projection and probe counting share the same 15-second DB observation
window. A gap beyond it interrupts both streaks, including within a still-live
30-second lease. After that gap the first good sample starts a new streak and
leaves the route closed. The second consecutive good sample can restore access
only under the existing operation and ownership checks.

A cleanup command requires a current RUNNING cleanup operation. The API checks
this again on command intent and exit confirmation. A known remaining runtime
at the cleanup deadline fails the operation. Uncertain completion keeps the
reservation quarantined. After verified removal the same agent can resend its
pending completion, drain and proof reports with increasing sequence numbers.
This is an in-memory buffer for the same live runtime, operation, generation,
lease and epoch. Resending never repeats Docker removal. The API rechecks exact
absence, operation-scoped exit evidence and the deadline before releasing once.
Lost process memory, expired authority and supersession during proof delivery
do not grant recovery or release rights. A changed authority with a pending
proof emits `cleanup_authority_changed` and quarantines the runtime.

Startup still makes a single inventory pass. `inventory_no_expired_candidates`
can mean that the prior lease is still valid or that there is nothing to adopt.
For a known lost observer, confirm expiry before restarting the agent for a new
inventory. `inventory_error` requires checking control access before another
startup. Neither diagnostic authorizes an automatic takeover or relaunch.

## Creation identity and cleanup proof timeout

Upgrade the local API and Service agent together. For a successful CREATE,
the agent includes the full Docker `container_id` in the command completion
payload. The API requires an independent inspection of that exact ID in
CREATED state with the expected labels, image and isolation settings before
pinning it. Older agents that omit the ID cannot complete this handshake.
A rejected or lost completion leaves the agent uncertain. If STOP overtakes
an unconfirmed CREATE, keep the reservation until reconciliation. No
name-based fallback or automatic replay is authorized.

Before START, the agent refreshes its assignment and compares the creation
result, database pin and live inspection. START and logs address the full
ID. If the name has been reassigned, the agent must not start the replacement.
A failed pre-start identity check records `startup_identity_changed` and
keeps the runtime uncertain. A missing or changed pin cannot authorize cleanup.

After EXIT_VERIFIED, successful lease renewal can coexist with rejected
absence proofs. On the first current sync at or past the database deadline,
a still-running STOP, DELETE or old-revision cleanup with matching exit
evidence becomes UNKNOWN with OBSERVATION_UNAVAILABLE. The transaction emits
one CLEANUP_DEADLINE_EXPIRED, preserves the reservation and grants no release
right to late proofs. The separate command-intent and report fences still
apply. This check needs a sync or applicable report. It adds no background
timer or new authority to adopt interrupted operations.
