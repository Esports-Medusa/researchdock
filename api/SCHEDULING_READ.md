# Scoped scheduling reads (M3)

This contract is written before implementation/execution for the authorized
remaining permission cells. It adds no control permission or general role system.

## Identity and boundaries

Private control config `scheduling_read_tokens` maps independent random ASCII
bearer tokens (minimum32 characters) to nonempty synthetic operator identities.
The existing constant-time bearer matching style is reused. Missing mapping
permits nobody. Keys must be distinct from ordinary, Worker and reconciliation
credentials; malformed/overlapping configuration fails application startup.
No request-supplied identity or role. The reconciliation-only mapping keeps its
existing sole authority and receives no implicit read grant.

Both routes below require this scheduling-read credential. A/B, Worker, missing,
invalid and reconciliation-only credentials receive403 with exactly
`{"detail":"scheduling read permission required"}`. Existing user routes still
return401 to the read-only credential; Worker control returns401; reconciliation
returns403 with its existing detail. No content access, submit/cancel/retry,
claim/heartbeat/report, reconcile, node registration/drain or stop is granted.

## GET /admin/nodes

Returns200 with exactly `observed_at` (DB transaction timestamp, ISO8601 offset)
and `nodes` (zero or one configured local-node item). Each item has exactly:

- `id`: configured node ID; `environment`: `local`, the existing execution target.
- `heartbeat_at`: last stored DB node heartbeat timestamp.
- `contact_state`: `RECENT_HEARTBEAT` if age in [0,30] seconds at observed_at,
  `STALE_HEARTBEAT` if older, `UNKNOWN` for a future timestamp.
- `cpu_budget`, `memory_mb_budget`, `user_limit`: existing node admission budgets.
- `reserved_cpu`, `reserved_memory_mb`: sums of all this node's RUNNING/UNKNOWN
  attempts, including expired-but-not-yet-classified RUNNING reservations,plus
  every held Service reservation(starting,unhealthy,stopping,exited-but-uncleaned
  and UNKNOWN). Job user_limit still counts Job attempts only. The M3S extension
  preserves response fields;[mixed-capacity execution](../docs/M3S_FIRST_ACCEPTANCE.md)
  and original15-gate permission regression validate the shared query.

No configured row returns an empty nodes array. Heartbeat freshness is a DB
observation (including registration/claim updates), not an Engine/network probe,
readiness or a new admission gate. No hidden host hardware/OS/private fields.
Budgets/reservations are not hardware utilization.

## GET /admin/jobs/{job_id}/queue-reason

Authorized unknown UUID returns404 `{"detail":"job not found"}`; malformed UUID
returns422. A found object returns200 and exactly these fields:

`observed_at`, `job_id`, `job_status`, `node_id`, `reason`, `blocking_job_id`.

No owner, task request/parameters, requested resources, result/log/artifact/path,
lease/token, credential or raw DB row is exposed. Job ID/status and optional
blocking head ID are the explicitly authorized minimal diagnostic metadata.
The single local node ID is null for a nonlocal target. Reasons, in order:

| Reason | Current snapshot condition |
| --- | --- |
| NOT_QUEUED | Stored job status is no longer QUEUED; no stale rejection reason |
| TARGET_NOT_LOCAL | QUEUED but explicit target is not this local controller's local queue |
| NODE_NOT_REGISTERED | Local configured node row absent (actual claim would report503) |
| FIFO_WAIT | Another local QUEUED job is the strict queue_order head; blocking_job_id identifies it |
| NODE_CAPACITY | Head cannot fit CPU or memory budget using RUNNING/UNKNOWN reservations |
| USER_LIMIT | Head fits node budget but its owner's held-attempt count reaches user_limit |
| ELIGIBLE | Head fits both resource and user gates now; not a claim/reservation or launch promise |

Only FIFO_WAIT has nonnull blocking_job_id. Capacity has explanatory precedence
if both capacity and quota fail; this does not change claim's combined rejection.
Current condition is computed even before any claim has occurred. On resource
release the next snapshot recomputes it; after dequeue it becomes NOT_QUEUED.
Strict local FIFO, per-owner concurrency and exact RUNNING/UNKNOWN charging are
shared with existing claim through a small common pure/query helper, not a
second scheduler. A stale heartbeat does not reject claims in the current model
and is deliberately not invented as a diagnostic scheduling gate.

## Snapshot and read-only behavior

Each response uses one REPEATABLE READ, READ ONLY PostgreSQL transaction. No
Docker/filesystem observations, lease expiry/refresh, node lock/heartbeat update,
reservation or audit write occurs in these endpoints. Snapshot time/state may
become stale immediately after response; later claim re-evaluates under its
existing node lock and can differ legitimately. Existing claim still expires
leases to UNKNOWN first; both states charge capacity identically. These reads
do not classify an unresolved attempt or imply container termination.

All query parameters are unsupported and return422 after authentication. Only
explicit response fields above are projected. Verify via
`sh scripts/verify_permissions.sh`; execute corresponding admission/loss
regression if the shared helper changes. Actual results belong to the matrix
acceptance record. ADR-012, fixed load, UI and demo scope are unchanged.
