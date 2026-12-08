# M3 two-user / scoped-admin object permission matrix

**Permission matrix accepted for the current local M3 contract. M3 remains
IN_PROGRESS.** The scheduling-read continuation below closes the last two cells
with explicit scoped authority and actual execution. No global admin powers are
inferred; minimal polling UI, phase demo and other stage limits remain separate.

Current result: fifteen permission gates passed in `121222-53dd0974`, including
all twelve previous gates, plus eleven affected admission/loss regression gates
in `121357-ae502fd0`. The earlier blocked launch and pre-list/owner-list results
are retained below as historical evidence, not present blockers.

## Historical identities and contract matrix — before scheduling reads

A and B are independently authenticated synthetic ordinary users. The admin
identity is the existing distinct `reconciliation_admin_tokens` principal, not
an ordinary-user token or host/Docker administrator. ADR-011 and the reconciliation
runbook grant only explicit UNKNOWN reconciliation. ADR-012 remains owner/manual,
allowlisted output-permission failure, maximum two executions. A scoped admin
credential is not a user credential: user endpoints reject it with401. This is
an observed authentication boundary, not a new general admin-role specification.

| Operation on A's object | Owner A | Ordinary B | Scoped admin | Contract basis / required evidence |
| --- | --- | --- | --- | --- |
| Submit own Job | Allow201 | Allow201 for B's own object | Deny401 | API README trusted user mapping; same key across A/B creates separate jobs |
| Own Job list | Allow200 A-only, including empty | Allow200 B-only, never A's objects | Deny401 | API README GET /jobs; current run verifies exact client-ID sets, fields/order and auth; permission-002/003,164/165,220/221 |
| Job detail | Allow200 | Deny404 | Deny401 | API README owner query; no admin user credential |
| Task logs | Allow200 when captured | Deny404 | Deny401 | READBACK owner predicate; exact IDs/text matched to disk; complete empty success output is valid |
| summary.json and summary.csv | Allow200 on SUCCEEDED | Deny404 | Deny401 | READBACK owner/exit/artifact contract; distinct synthetic owner result content |
| Attempt history | Allow200 | Deny404 | Deny401 | RETRY owner-only history, no tokens |
| Cancel QUEUED | Allow200 | Deny404 | Deny401 | CANCELLATION owner/current-state contract; compare same eligible object before/after denial |
| Cancel RUNNING | Allow202 intent; CANCELLED only after exit | Deny404 | Deny401 | CANCELLATION; live eligible container, reservation unchanged by denial and retained pending exit |
| Eligible manual retry | Allow200 | Deny404 | Deny401 | ADR-012/RETRY; actual exit75/marker, confirmed stopped/fault removed before identity probes |
| UNKNOWN reconciliation | Deny403 | Deny403 | Allow200 with valid evidence | ADR-011/RECONCILIATION; same eligible stopped attempt before/after ordinary denials |
| Worker claim / heartbeat / terminal report | Deny401 | Deny401 | Deny401 | Worker README / separated worker credential; current live attempt and unchanged state |
| Admin node inspection | N/A: read scope undefined | N/A: read scope undefined | N/A: missing interface/read contract | PLAN explicit node privilege is not an implemented read API; no invented endpoint/schema/role grant |
| Admin queue reasons | N/A: scope undefined | N/A: scope undefined | N/A: missing interface/contract | Requested matrix item; no implemented route, schema or authorization rule |

Tests also reverse A/B content ownership. Successful tasks use different trusted
synthetic registry fixtures (`owner-a-only` mean3 vs `owner-b-only` mean12),
selected by verifier/operator config between API generations with no unresolved
execution. Requests still use allowlisted statistics/v1/synthetic-v1 and cannot
choose an arbitrary dataset/path/image. No task algorithm/image modification.
Additional real invalid-input tasks emit distinct INVALID_A_LOG_MARKER and
INVALID_B_LOG_MARKER diagnostics. No stored logs/results are forged to test readback.

## Historical execution blocker — before user Terminal baseline

**Not run.** The outside-sandbox execution request for the command below was
rejected before process creation (`rejected by user`). No PostgreSQL/API/Worker
process was started by this entrypoint, no new permission run directory exists,
and no permission cell has new runtime evidence. This is an execution-authorization
blocker, not an application assertion, API403 or evidence that Docker is absent.
Entrypoint, ready for Mac Terminal from the repository root:

```sh
sh scripts/verify_permissions.sh
```

Reuse isolated PostgreSQL/roles/migrations, accepted immutable images, real
Worker/permission-fault fixtures, bounded cancellation and owned cleanup. HTTP
responses, exact states/attempt counts/reservations/audits, trace IDs and API
logs will be preserved with source and contract hashes. Expected 401/403/404
identity denials are assertions, not unexpected transport failures.

Executed static checks: Python compilation/import without instantiating a Run,
shell syntax and Git whitespace checks passed. AST inspection found the eleven
declared API business method/routes, no GET /jobs and no admin observability
routes. File hashing found no API/schema/Worker/task changes from the accepted
fixed-load snapshot. These static observations do not establish live responses
or fill any of the new runtime cells. Existing accepted increment evidence is
retained within its original scope.

## Historical product gaps — superseded by the scoped-read continuation

- Owner-only list was absent in the original matrix snapshot. The current
  increment implements GET /jobs and adds empty/populated/final client-ID-set
  reconciliation to the full entrypoint. New runtime evidence is recorded below;
  old missing-route405 results do not test this implementation.
- Node read and queue-reason read have no endpoint/response contract. Decide
  whether the existing reconciliation-only identity should gain either read
  capability or a distinct scoped grant should be configured; define exactly
  which node/resource/queue fields may be exposed and to whom.
- No current contract grants admin cross-owner task-content reads, cancellation
  on behalf of owners or owner-manual retry. Current scoped credentials must
  remain denied. Any future delegation requires an explicit separate decision,
  not a passing claim based on this matrix.

Do not close the permission item from a passing subset. Minimal polling UI and
stage demo remain separate; fixed small-load acceptance is preserved.

## User Terminal baseline and current owner-list increment — 2026-12-01

The earlier Not run paragraphs describe the rejected agent launch. The user
subsequently ran the unchanged full entrypoint in Mac Terminal:
`runs/researchdock-api-20261201T003256-360b9d18/results.json`, eleven passed,
zero failed/blocked, zero not run. Inspection verified all sixty source hashes
against files before this increment, empty in-run drift, fifty zero-exit commands
and all referenced outputs, and209 HTTP responses matching expected statuses
and recorded byte hashes. Original results/logs remain unchanged. This accepts
the executed existing-interface subset, not absent lists/admin-read capabilities.

This increment changes only api/main.py production code to add GET /jobs; no
existing authorization/state/claim/retry logic or schema change. Before this
change no list ordering or pagination contract existed. The API README now owns
the minimal envelope/fields/order and rejection of all query parameters. The
existing matrix entrypoint tracks client-created IDs (including inherited submit
helpers) independently for A/B, checks empty lists before any submission, exact
sets/representations/order after distinct fixtures and again after all cancel/
retry/reconciliation operations. Missing/invalid/admin/Worker credentials must
receive401, and owner/filter/pagination parameters422. Original-source load
evidence retains its executed scope; this new route requires fresh evidence.

At preparation the new list was Implemented / Not run. The subsequent execution
below supersedes that pending status. Full matrix command remains
`sh scripts/verify_permissions.sh`; admin node and queue-reason read
contracts/interfaces remain independent gaps. M3 stays IN_PROGRESS and
ADR-012/fixed small-load conclusions are preserved.

## Final owner-list and existing-matrix execution

Executed `sh scripts/verify_permissions.sh`:
`runs/researchdock-api-20261201T004014-7a93ab09/results.json`.
**Twelve passed, zero failed/blocked, zero not run** for all implemented-interface
gates. Missing admin product capabilities are not counted as passing gates.
The entrypoint completed real isolated PostgreSQL/API/Worker execution and owned
cleanup. No failed execution occurred in this increment; no earlier record was
overwritten. The original `003256-360b9d18` eleven-gate run remains intact.

| List checkpoint | A expected / actual IDs | B expected / actual IDs | Foreign IDs visible | Evidence check IDs |
| --- | --- | --- | ---: | --- |
| Before any job | 0 / 0 | 0 / 0 | 0 | permission-002 /003 |
| Distinct owner successes and real failure logs | 2 / 2 | 2 / 2 | 0 | permission-164 /165 |
| After queued/running cancel, retry and UNKNOWN reconciliation | 6 / 6 | 3 / 3 | 0 | permission-220 /221 |

These compare exact UUID sets and multiplicity, not counts alone. The client's
`list_submissions` establishes expected owner/ID/request mappings; the ordering/
status oracle queries only those client IDs rather than reusing the list owner
predicate. Every list has exact envelope/entry keys, canonical request and
current status; order matches immutable `created_at ASC,id ASC`. Actual full
arrays are retained in `owner_list_checks` and corresponding response files.
The normal A/B statistics outputs remain distinguishable and valid for owner
downloads, and the failed diagnostic markers remain distinct. Same-key A/B jobs
have different IDs. No request can select another owner by query parameters.

No-auth/invalid/admin/Worker list requests return401; all five owner/filter/
pagination probes return422. The real admin credential separately succeeds at
its explicit reconciliation operation, so its list401 is the scoped boundary,
not merely an unconfigured test credential. Existing foreign-object404 and
ordinary-to-admin403 behavior passed again. Eligible queue/run/retry scenarios
show unchanged state, attempt count, reservation and audit after denial and
successful owner operation on the same object. Retry still produces only
attempt2; confirmed admin UNKNOWN resolution releases only its held capacity.
Final unresolved jobs/active attempts/CPU/MiB are all zero.

Separate `owner-list-evidence-audit.json` preserves original results and checks:
sixty current source hashes and eight contract hashes, empty in-run/current
drift; fifty zero-exit commands/all one hundred referenced output files;
221 response byte hashes/expected statuses and matched server method/route/status
traces; six list checkpoints and unchanged denial snapshots. Compared with the
pre-list permissions run, source-map changes are only api/main.py and the matrix
verifier; API README also records the new contract. Production change versus
accepted load is only api/main.py. Schema, task/image, claim, leases, cancellation,
retry and reconciliation code/policy remain unchanged. The new route was not
covered by the old load snapshot; the bounded load gate stays accepted within
its previously measured scope, without a new load/scale claim.

| Capability category | Current state |
| --- | --- |
| Own list and existing detail/log/download/history/cancel/retry/reconcile/Worker separation cells | Implemented and runtime PASSED in current full entrypoint |
| Implemented but awaiting execution for this scoped increment | None |
| Admin node inspection | Interface/read-contract gap; not accepted |
| Admin queue-reason reads | Interface/read-contract gap; not accepted |

**Owner-list subitem closes; complete permission matrix remains OPEN and M3
IN_PROGRESS.** No implicit admin content/delegation grant, UI/demo, unrelated
suite, sub-agent, commit or push.

## Scheduling reads — final contract and execution, 2026-12-01

The user authorized the remaining node/queue metadata reads. Their contract was
written before implementation in [SCHEDULING_READ](../api/SCHEDULING_READ.md),
with [ADR-013](DECISIONS.md#adr-013). The old gap/open statements above describe
prior snapshots. This is a separate scheduling-read capability, not an expansion
of reconciliation-only tokens or a generic administrator/role system.

### Routes, exact fields and time meaning

- `GET /admin/nodes`: envelope `observed_at,nodes`; each configured local-node
  item has exactly `id,environment,heartbeat_at,contact_state,cpu_budget,
  memory_mb_budget,user_limit,reserved_cpu,reserved_memory_mb`.
- `GET /admin/jobs/{job_id}/queue-reason`: exactly `observed_at,job_id,job_status,
  node_id,reason,blocking_job_id`. No request, owner, lease/token, log, artifact,
  path, credential or raw-row serialization.
- Each read uses one PostgreSQL REPEATABLE READ / READ ONLY snapshot, timestamped
  by the DB transaction. Reads never expire/refresh a lease, heartbeat, lock the
  node, reserve resources, launch or audit a transition. Heartbeat contact_state
  is timestamp freshness, not an Engine/network online assertion or claim gate.
- Reasons are current conditions, not stored previous rejection records. Priority:
  NOT_QUEUED, TARGET_NOT_LOCAL, NODE_NOT_REGISTERED, FIFO_WAIT, then node capacity /
  user quota / ELIGIBLE for the local head. Capacity explanation precedes quota
  when both fail. Strict FIFO and RUNNING/UNKNOWN resource charging are unchanged.
  ELIGIBLE is not a claim guarantee. All query parameters422; missing known-format
  job404; malformed UUID422 for an authorized reader. Full exact rules are in
  the API contract, not copied into a second scheduler.

### Current runtime permission matrix

Public object rows below target A's object unless marked own. Success/download
and mutations use their valid lifecycle states; the denial uses the same valid
object before owner success. Separate configured tokens prove both scoped admin
identities are real, not intentionally invalid credentials.

| Operation | A | B | Worker | No / invalid credential | Reconcile-only | Scheduling-read |
| --- | --- | --- | --- | --- | --- | --- |
| Submit own / list own | 201 /200 | 201 /200 own only | 401 | 401 | 401 | 401 |
| Detail / logs / history | 200 | 404 | 401 | 401 | 401 | 401 |
| Successful JSON / CSV download | 200 | 404 | 401 | 401 | 401 | 401 |
| Queued / running cancel | 200 /202 then confirmed exit | 404 | 401 (Worker has no user authority) | 401 | 401 | 401 |
| Eligible ADR-012 manual retry | 200 | 404 | 401 (same user authentication contract) | 401 | 401 | 401 |
| UNKNOWN reconciliation | 403 | 403 | 403 | 403 | 200 | 403 |
| Worker claim / heartbeat / report | 401 | 401 | Existing authenticated Worker path | 401 | 401 | 401 |
| Node read | 403 | 403 | 403 | 403 | 403 | 200 |
| Queue-reason read | 403 | 403 | 403 | 403 | 403 | 200 |

Original cancellation/retry no/Worker credential tests retain historical support;
this final full entrypoint re-executes owner/foreign/admin/read-only boundaries,
real Worker paths and admin reconciliation, and directly probes all six rejected
identity categories on both new read routes. Public read/list and Worker-only
controls additionally test no/invalid/Worker credentials as recorded by check ID.
The new read credential is explicitly refused on an actually reconcilable stopped
UNKNOWN attempt before the reconcile-only credential succeeds. It is also refused
for content/history/download, submit/cancel/eligible retry and Worker controls.
No policy grants operator node control, content access or delegated owner retry.

### Current-condition evidence

`sh scripts/verify_permissions.sh` produced
`runs/researchdock-api-20261201T121222-53dd0974/results.json`:
**15 PASSED, 0 failed/blocked, 0 not run**. All original twelve gate names/operations
remain; three added gates cover read authority/projections, capacity transitions,
and quota/FIFO transitions. Seven focused predicate/configuration unit tests also
passed. No initial failed execution or speculative fix in this increment.

| Checkpoint | Reserved CPU / MiB | Target job / current reason | Actual claim outcome |
| --- | --- | --- | --- |
| A live holder occupies whole node; B waits, before any denied claim | 2 /1024 | `124dd727-eb6e-40cf-9fb4-2a710d423c15`: NODE_CAPACITY | Subsequent claim returns null; B has no held attempt/quota conflict |
| Same full state after denied claim | 2 /1024 | Same B job: NODE_CAPACITY | State remains queued |
| Holder stopped and FAILED published | 0 /0 | Same B job: ELIGIBLE | Read occurs before next claim; old reason cleared |
| B claimed, then succeeds | 1 /128 →0 /0 | Same job: NOT_QUEUED at RUNNING and SUCCEEDED | Real independent attempt executes successfully |
| A holds only1 CPU/128 MiB; A head waits | 1 /128 | `abde9ee9-79a1-49d2-bece-f5f8ea309f00`: USER_LIMIT | Requested1 CPU/128 MiB fits; only owner's quota1 fails |
| Other owner B younger than blocked A head | 1 /128 | `1410045f-73ef-4598-ad75-41fbd91fead2`: FIFO_WAIT, blocking_job_id=A head | Claim returns null; no head bypass |
| A holder released, then A head claimed | 0 /0 →1 /128 | A head ELIGIBLE; younger B FIFO_WAIT →ELIGIBLE | Both new claims succeed under ordinary resource/user checks |
| Scenario drained | 0 /0 | Younger B: NOT_QUEUED | Both real normal tasks succeed |

Full payloads, timestamps and IDs are retained in `scheduling_read_timeline` and
permission response files, not inferred from polling. Twelve checkpoints compare
protected state digests before/after node+reason reads (node heartbeat/budgets,
Job status/current attempt, attempt state/lease and audit count); all equal.
Authority probes also preserve the state digest. Fields are checked by exact key
sets, not merely presence of expected keys. The final list reconciliation is
A9/9 and B5/5 exact client IDs, zero foreign IDs; no unresolved Job, active attempt
or CPU/MiB reservation remains in this matrix run.

Separate `scheduling-read-evidence-audit.json` checks all63 source and9 contract
hashes/current/in-run drift,71 zero-exit commands/all142 referenced outputs,
297 expected HTTP status/byte hashes matched to server method/route/status,
strict scope denials, twelve immutable read snapshots and final zero occupancy.
Expected403/401/404/422 checks are successful assertions, not transport failures.

### Shared admission regression and acceptance boundary

Claim and diagnostics share only the existing reservation SELECT and equivalent
pure admission predicate (`api/scheduling.py`). Claim's node lock, expiry step,
FIFO selection, token/attempt allocation, lease and terminal writes are unchanged.
To validate this shared code, executed `sh scripts/verify_worker_loss.sh`:
`runs/researchdock-api-20261201T121357-ae502fd0/results.json`, **11 PASSED,0 failed,
0 not run**. Current atomic claim/FIFO/user/capacity, actual owned Worker SIGKILL,
natural unchanged-lease expiry, RUNNING→UNKNOWN with live container and retained
capacity, guarded/admin-unique release/successor and foreign/expired report fencing
passed. Expected Worker exit-9 is the injected fault, not a failed dependency.
Its intentional final nonexecuting UNKNOWN fixture remains quarantined in the
retained test DB; do not misreport it as the matrix's zero-occupancy ending.
Separate `scheduling-shared-regression-audit.json` verifies63 current source hashes,
empty drift and46 zero-exit commands/all92 outputs. No M1/M2/full-load rerun.

The twelve-gate baseline is intact. Production changes from that snapshot are
api/control.py's equivalent helper extraction plus two new scoped-read/helper
modules; normal owner list, schemas, Worker/task/image, cancellation/retry and
reconciliation logic are unchanged. New credentials/configuration are distinct;
normal-only configurations default to no read grants. No general roles added.
Older fixed-load evidence remains accepted for its measured snapshot; it does
not measure new read traffic or establish a new performance/stability guarantee.

**All required current M3 object-permission cells now have evidence; close the
permission matrix item.** No implemented permission cell awaits execution or
undefined admin read grant remains. M3 stays IN_PROGRESS: minimal polling UI,
stage demo and remaining non-permission phase/failure coverage are not closed.
ADR-012 remains owner/manual/specific failure/maximum two executions. No commit,
push, sub-agent or additional increment.
