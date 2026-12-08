# Phase 03 — bounded Job reliability increments

The actual next milestone is M3 in [PLAN](../PLAN.md), dependent on
[accepted M2](../M2_ACCEPTANCE.md). There was no existing numbered M3 task list;
no new task IDs or alternative architecture are invented here. Existing
owner-access/concurrency/resource evidence is reused. The first remaining
dependency-ready capability is cancellation, before manual reconciliation,
node recovery/admin/load/UI work. P1-09 learning remains separate and pending.

## Authorized increment — owner cancellation

- [x] Implement queued and running cancellation, and a focused real verifier.
- [x] Execute and review cancellation/race/affected regression gates: [user Terminal evidence](../M3_CANCELLATION_ACCEPTANCE.md).
- Contract: [cancellation runbook](../../api/CANCELLATION.md).
- QUEUED → CANCELLED under the same node lock as claim, without an attempt.
- RUNNING → CANCEL_REQUESTED; its attempt stays RUNNING/reserved. Worker observes
  the request through heartbeat, stops its owned container and confirms exit.
  API independently verifies exit and current lease before CANCELLED/release.
- Cancellation committed before terminal publication wins; completion committed
  first remains immutable. Duplicate cancellation is stable; foreign access is
  denied. Inability to confirm exit cannot produce CANCELLED. Expired pending
  cancellation becomes UNKNOWN and retains capacity, never auto-retries.
- Status: local cancellation baseline passed in user Terminal; [independent review](../M2_M3_REVIEW.md) completed. Timeout/evidence repairs implemented, runtime Not run. No runtime rerun in the restricted agent session.

2026-11-24 correction: the post-review normal-task failure was traced to mixed
host/Engine clocks and repaired. Deterministic red/green and current normal-task
runtime evidence exist; the 13-gate run has eight passed, one BuildKit-blocked
and four not run. Full repair acceptance remains pending; see
[the current evidence](../M3_DEADLINE_REPAIR.md). The earlier Not run statement
describes the original preparation, not the current execution status.

2026-11-26 acceptance: the unchanged focused verifier completed and its source
hashes/process/Engine logs were audited. The timeout repair is now accepted
within the local single-node envelope; see [the final gate table](../M3_DEADLINE_REPAIR.md).
The prior failed runs remain preserved. This closes the repair only, not M3 or
the unimplemented/unaccepted items listed below.

## Verification envelope and stop

One local ARM64 node with a two-CPU/1024 MiB task budget, at most one live test
container at a time, two simultaneous API requests per race. One queued race,
three completion orderings, one live cancellation and one unresolved case;
fixed sleeping/exit fault images are reused from the isolated verifier registry.
This is bounded correctness testing, not a load or scale claim. Actual command
timings/host evidence are recorded in the next run; no measurements invented.

Use real project-isolated PostgreSQL/Docker, record source hashes/commands/
process logs, and retain earlier evidence. Only owned test containers/processes
are stopped. The uncertain test's container is stopped by final cleanup while
its DB reservation remains UNKNOWN; cleanup does not implement reconciliation.

Stop after this increment's evidence review. Manual UNKNOWN reconciliation,
retry policy, lost-node recovery, admin permissions, repeatable load evidence,
minimal polling UI and the M3 demo matrix remain unimplemented/unaccepted.

## Authorized increment — manual UNKNOWN reconciliation and capacity release

The user's 2026-11-26 instruction authorizes this next bounded increment after
the accepted timeout baseline. This supersedes the preceding stop instruction
only for manual reconciliation, not retry, general node recovery or UI. No task
number is invented. [ADR-011](../DECISIONS.md#adr-011) records the authorization
gap found in the old implementation and the explicit transition boundary.

- [x] Implement an explicit local admin reconciliation route, migration 004 and
  focused verifier; no edits to accepted migrations 001–003.
- [x] Complete the real one-scenario acceptance and source/log audit; see
  [acceptance evidence](../M3_RECONCILIATION_ACCEPTANCE.md).
- Contract: [reconciliation runbook](../../api/RECONCILIATION.md).
- Require current UNKNOWN job/attempt, local node, exact owned container identity,
  confirmed exit, valid Engine timestamps and applicable artifact evidence.
- Keep UNKNOWN and all capacity on live/unreachable/mismatched evidence.
- Resolve only to established terminal states: prior cancellation → CANCELLED;
  sufficient execution duration → TIMED_OUT; timely nonzero exit → FAILED;
  timely exit 0 plus valid artifacts → SUCCEEDED. Invalid success evidence stays
  UNKNOWN. Do not reopen/retry the old job or create another attempt for it.
- Audit operator/attempt/evidence/from/to and release the reservation in one
  transaction using the existing node lock, with one unique committed resolution.
  Repeats/concurrent requests must not release twice; late Worker reports remain
  fenced. Ordinary users and Worker credentials cannot perform reconciliation.
- Envelope: one UNKNOWN using two CPU/1024 MiB, one different owner's queued job,
  at most one live test task, two concurrent admin requests; one isolated
  unavailable-Engine-socket injection and one final-publication rollback fault.
- Stop after this acceptance. Whole M3 remains in progress; retry, general
  node recovery, the broader admin matrix, repeatable load, polling UI and P1-09
  learning remain separate.

## Authorized increment — one owner-requested statistics retry

The 2026-11-30 user instruction authorizes only a bounded retry after the manual
reconciliation increment. Prior PLAN requires manual triggering and independent
attempts, but did not define count or eligible failure. [ADR-012](../DECISIONS.md#adr-012)
sets at most two executions (first plus one retry); no automatic retry is added.

- [x] Implement migration 005, owner retry/history routes, explicit output-
  permission failure evidence and reuse of ordinary FIFO/capacity claim.
- [x] Complete final-snapshot retry verification and shared manual-reconciliation
  regression; actual results belong to [acceptance](../M3_RETRY_ACCEPTANCE.md).
- Contract: [retry runbook](../../api/RETRY.md).
- Eligible: fixed statistics/v1/local, first normally published FAILED attempt,
  confirmed stopped container, dedicated exit 75 and complete API-captured output-
  permission marker. UNKNOWN/reconciled FAILED, cancellation, timeout, OOM,
  input/generic failures and exhausted jobs do not qualify.
- Owner request atomically audits FAILED→QUEUED at queue tail, with no reservation.
  The original attempt remains FAILED. Normal claim creates attempt 2 with new
  identity/token/lease/output path; first execution and audit remain immutable.
- Anchored duplicate triggers and concurrent claims permit one second attempt
  and one reservation. No third execution; old reports cannot overwrite new state.
- Verify real permission fault/removal, second success and owner result/history,
  persistent second failure, exclusions and current reconciliation regression.
- Whole M3 remains in progress. No node recovery, role-system expansion or UI;
  the broader admin/load/recovery/demo and P1-09 gates remain separate.

## M3 exit review — 2026-11-30

**IN_PROGRESS; milestone exit not accepted.** See [the required-gate inventory,
current executions and remaining gaps](../M3_EXIT_REVIEW.md), derived from PLAN.
Ordinary first-execution/download/zero-capacity evidence is separate from retry
success. Fresh cancellation and real owned Worker-loss/natural-expiry/current
admission checks passed. The first HTTP transport failure remains recorded and
unlocated; no cause or production fix is inferred from the successful rerun.

These commands are bounded verifiers, not whole-M3 acceptance or general
host/network recovery. Complete two-user/scoped-admin matrix, fixed repeatable
small-load evidence, minimal polling UI and executed demo/test matrix are still
required. A fixed small-load diagnostic acceptance is the next evidence task;
this review did not execute it. ADR-012 and P1-09's separate pending status remain.

## Authorized increment — fixed repeatable small load

The subsequent user instruction authorizes this bounded verification only;
the preceding next-load statements describe the earlier exit review.

- [x] Freeze [protocol](../M3_LOAD_PROTOCOL.md), twenty normal statistics/v1
  submissions, two-CPU/512 MiB node budget, two Workers/user quota2, task
  one-CPU/256 MiB/60 s, fixed synthetic input and expected owner downloads.
- [x] Deliver `sh scripts/verify_load.sh` and execute three independent rounds
  on the final identical source/configuration/image. See [acceptance](../M3_LOAD_ACCEPTANCE.md)
  for first-batch verifier correction and retained final evidence.
- [x] Validate exact transaction-based charged-attempt curves, real two-task
  Engine overlap with queued work, capacity denial, full client→job→attempt→
  download reconciliation, zero final capacity and owned sentinel isolation.
- [x] Capture credential-safe client/Worker/server HTTP correlation. The old
  report disconnect did not recur; its root cause remains unverified.

This overrides the older one-live-container correctness envelope only for this
two-Job load test. No production API/schema/Worker/task or ADR-012 change.
**M3 remains IN_PROGRESS**; complete permission/object, remaining phase failure/
demo matrices and minimal polling UI remain separate. No new increment begins.

## Authorized increment — two-user / scoped-admin permission matrix

The next user instruction authorizes matrix evidence, without inventing admin
content/delegation grants or silently implementing undefined product permissions.

- [x] Read existing API/ADR-012 contracts and publish [explicit expected cells,
  missing capabilities and scoped-admin boundaries](../M3_PERMISSIONS_ACCEPTANCE.md).
- [x] Prepare `sh scripts/verify_permissions.sh` using existing isolated roles,
  immutable images, real permission-failure/Worker/cancel/reconcile helpers and
  credential-safe HTTP traces. Syntax/import/whitespace checks passed only.
- [x] Execute the existing-interface A/B/admin entrypoint: user Terminal pre-list
  run11/11, then current owner-list full run12/12; [evidence](../M3_PERMISSIONS_ACCEPTANCE.md).
  The earlier rejected agent launch remains historical, not a current blocker.
- [x] Owner lists: GET /jobs implemented; empty, distinct A/B and final exact
  client-ID sets, stable creation-time/UUID order and authentication passed.
- [x] Admin node / queue-reason reads: [explicit minimal contract](../../api/SCHEDULING_READ.md),
  distinct scheduling-read capability, strict projections and DB-only snapshots;
  full matrix15/15 plus affected admission/loss regression11/11 passed.

Queued/running cancel and eligible retry checks must compare the same operable
object before/after foreign denial, then owner success. Reconciliation uses its
existing narrower authority; it does not grant admin user-content access.
**Permission matrix remains open; M3 stays IN_PROGRESS.** Accepted fixed small
load is preserved. Minimal polling UI and stage demo are not started here.

The 2026-12-01 owner-list authorization adds only the ordinary-user list route
and its existing-matrix checks. No schema/state/Worker/retry/admin-role changes;
API README owns the minimal fields/order/no-query contract. Current run
`researchdock-api-20261201T004014-7a93ab09` closes this list subitem only, not
the then-missing admin node/queue-read product contracts or the M3 milestone.

## Authorized increment — minimal scheduling reads, permission matrix closure

The user's next instruction authorizes only the two remaining read cells.
ADR-013 and the API contract were written before implementation. The old missing
read/open-matrix statements above describe earlier snapshots and are superseded
for permissions by the [final acceptance](../M3_PERMISSIONS_ACCEPTANCE.md).

- [x] Separate constant-time bearer scheduling-read mapping, disjoint from all
  ordinary/Worker/reconciliation credentials; preserve all control/content rights.
- [x] GET /admin/nodes and GET /admin/jobs/{job_id}/queue-reason with whitelisted
  metadata, snapshot time, heartbeat freshness caveat and current-condition reasons.
- [x] Reuse existing reservation query/admission predicate without changing node
  lock, lease expiry, FIFO, per-user quota, claims or terminal publication.
- [x] Real matrix preserves twelve original gates and adds scope, capacity and
  independent quota/FIFO scenarios: fifteen passed, zero failed/not run.
- [x] Affected real Worker-loss/admission/fencing regression: eleven passed,
  zero failed/not run; expected owned Worker-9 and natural lease expiry retained.

**Permission matrix accepted; M3 stays IN_PROGRESS.** Minimal polling UI and
stage demo, plus existing non-permission phase limits, remain open. ADR-012 and
accepted fixed small-load evidence keep their original scope. No new feature starts.

## Authorized increment — minimal Vue polling UI

The user's next instruction authorizes only the local M3 UI and real browser
acceptance, superseding earlier UI-not-started statements for this subitem.

- [x] Vue3 ordinary user submit/list/detail/log/history/JSON+CSV; preserve server
  list order/no query, lifecycle-aware cancellation and eligible owner retry.
- [x] Separate scheduling-read view: node environment/contact/budgets/reservations
  and known-job reason; each response has its own observed_at, accurate ELIGIBLE /
  NOT_QUEUED wording and actual job_status. No reconciliation/admin controls.
- [x] Runtime memory-only credentials, serialized non-overlapping poll cycles,
  abort/epoch invalidation on identity/logout/selection, explicit stale/error times.
- [x] Actual built Vue artifact in isolated real Google Chrome with PostgreSQL/API/
  independent Worker; page submit/downloads, same-browser A/B isolation with late
  response, cancel202→confirmed exit, real eligible manual retry, capacity→claim
  snapshots. Fixture preparation is explicitly separated from page interactions.
- [x] Final eight gates/ten browser assertions/four async/error tests passed;
  [acceptance](../M3_UI_ACCEPTANCE.md) retains first environment failure and
  pre-repair pass, final hashes/screenshots/downloads and exact reproduction.

**Minimal UI item accepted; M3 remains IN_PROGRESS.** Stage demo and existing
other phase/failure limits remain open. No backend production logic changed;
ADR-012, permission matrix and fixed-load conclusions retain scope. No automatic
milestone closure, sub-agent, commit, push or next feature.


## Final increment — same-Job demo and M3 exit review, 2026-12-01

This user-authorized exit review supersedes earlier IN_PROGRESS/open-demo text
for local M3 engineering only; historical records and failures remain retained.

- [x] Fresh private configuration, independent synthetic dataset/DB, existing
  migrations/build/API/Worker bootstraps and owned-only cleanup; old UI retained.
- [x] Visible real Chrome: same A page-created job queued under full capacity,
  scoped-reader node/reason with separate times, confirmed holder exit, explicit
  fresh one-shot Worker, automatic terminal/logs and both verified downloads.
- [x] Current affected cancellation/deadline thirteen-gate regression and final
  [stage matrix/source review](../M3_TEST_MATRIX.md); all required gates evidenced.
- [x] [Reproduction/narration checklist](../M3_DEMO.md), first environment failure
  retained, final8/8 gates/seven browser assertions; no mandatory M3 recording.

**M3 local engineering ACCEPTED.** No exactly-once/physical-node recovery,
production identity, Service/cloud or release claim. ADR-012 owner/manual/specific
failure/max2 stays fixed. P1-09 understanding awaits user review. M3S remains
planned; no next implementation begins, no sub-agent/commit/push/tag.
