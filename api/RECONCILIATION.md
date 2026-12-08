# Bounded local UNKNOWN reconciliation

The timeout-repair baseline is
`runs/researchdock-api-20261126T135349-a2615ff6/results.json`, with all 38 source
hashes matching before this increment. PostgreSQL remains state authority.
This is an explicit operator action, not retry, container stop, node recovery,
automatic redispatch or a general administrator product.

## Authority and request

The previous API had ordinary-user and Worker development bearer identities,
but no implemented application administrator. This increment reuses their
server-configured bearer mechanism with a separate, least-scope allowlist:
`reconciliation_admin_tokens` in the private control config maps long random
tokens to registered `researchdock.principals.id` values. Tokens must be distinct
from ordinary/Worker tokens. Missing configuration enables nobody. No identity
or role may be chosen in a request body. This remains development identity,
not production authentication or a complete admin permission matrix.

`POST /admin/attempts/{attempt_id}/reconcile` accepts exactly:

```json
{"container_id": "<full 64-character lowercase Docker container ID>"}
```

Only the explicitly configured reconciliation administrator may call it. No
caller-selected state, resource count, path, image or stop command is accepted.
Ordinary users/Workers/missing credentials receive 403. Invalid bodies receive
422. The configured control DB role retains its existing grants; no submission
role privilege is expanded. Migration 004 adds structured fields to the existing
attempt audit, a unique reconciliation index and guarded UNKNOWN transitions.
Migrations 001–003 are unchanged.

## Evidence and allowed transitions

Only this node's current UNKNOWN attempt/job can be newly resolved. The API
independently inspects its fixed attempt container name, matches full container
ID, attempt/deployment labels, configured immutable image, input/output mounts,
request resources and isolation using the existing runtime adapter. It also
requires no automatic restart policy and no recorded restart. Unreachable or
missing container evidence returns 503; live, mismatched, invalid or ambiguous
evidence returns 409. All retain UNKNOWN and its entire reservation. An
authenticated failed observation appends RECONCILE_BLOCKED with operator,
attempt, expected container ID and controlled error type, without credentials.

The established terminal-state vocabulary determines these new explicit exits:

| UNKNOWN resolution | Required evidence |
| --- | --- |
| CANCELLED | Confirmed stopped owned container, valid Engine timestamps and recorded cancellation request for this attempt; committed cancellation intent takes precedence |
| TIMED_OUT | Confirmed stopped container and Engine execution duration at least the request limit |
| FAILED | Confirmed nonzero exit before the limit, without prior cancellation |
| SUCCEEDED | Confirmed exit 0 before the limit plus existing strict manifest/schema/checksum artifact validation for this attempt |

Missing success artifacts keep UNKNOWN; no success or failure is guessed from
unverifiable output. Docker observation and artifact validation run outside DB
transactions. Engine timestamps, not the API host clock, define execution time.
Evidence records include node/job/attempt/container/image identity, Engine
start/finish/observation time, exit code, ownership and termination confirmation,
cancellation intent and any validated artifact hashes. No raw configuration,
attempt token or personal path is recorded.

## Atomic publication and replay

The same node lock used by claim/report serializes both DB snapshots and final
publication. The final transaction rechecks the current attempt, state, node,
ownership token, lease timestamp and immutable request against its snapshot.
It inserts one RECONCILED audit event with operator, UNKNOWN→terminal state,
evidence and DB time; updates the attempt and job; and commits them together.
Only then does the existing RUNNING/UNKNOWN sum stop charging this reservation.
No separate resource counter is decremented. Failure rolls back all three writes.

The unique per-attempt event and node lock permit one committed resolution.
Repeats/concurrent calls using the same container ID return its original event,
operator and state with `applied: false`; only the winner has `applied: true`.
Conflicting container IDs return 409. Audit rows are append-only. UNKNOWN exits
without matching audit and later terminal rewrites are rejected by DB guards.
Old Worker tokens/leases are not renewed: existing report/heartbeat fencing
rejects them after reconciliation. No new attempt is created for the old job.

This relies on the existing trusted single-host operator boundary: another host
administrator can mutate/restart containers outside this API. Missing containers
cannot be declared safe merely because their names no longer exist. Remote-node
reconciliation, Engine clock jumps, retry and resource discovery remain outside
this increment.

## Focused verification

```sh
sh scripts/verify_reconcile.sh
```

It reuses isolated PostgreSQL, image, role, source-hash, command-output and
owned-cleanup helpers; it does not repeat unrelated complete M1/M2/cancellation
suites. One UNKNOWN reserves the full two-CPU/1024 MiB job budget, blocking one
other owner's queued job. Tests cover ordinary-user denial, running and
wrong-container evidence, and an isolated API generation directed to a nonexistent
local Engine socket. That last case is a test-side unavailable-adapter injection,
not a physical node-disconnect claim; global Docker configuration is unchanged.

After the verifier/operator explicitly terminates only its owned held container,
publication fault injection must roll back all resolution writes. Two concurrent
admin requests plus a repeat must produce exactly one audit/state effect. Old
Worker reports/heartbeat must remain fenced; the queued task must then claim a
different attempt and finish normally. Only this run's resources are cleaned.
Actual outcomes belong to [the acceptance record](../docs/M3_RECONCILIATION_ACCEPTANCE.md).
