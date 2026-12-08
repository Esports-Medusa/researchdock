# One bounded manual statistics retry

Scope: [Phase 03](../docs/phases/PHASE_03.md), ADR-012. The prior plan required
manual retry after execution reconciliation with independent attempts, but had
no failure allowlist, trigger contract or count. This increment permits at most
two executions: first attempt plus one explicitly owner-requested retry. There
is no background or automatic retry, node recovery or new administrator role.

## Narrow failure policy

Only the existing trusted `statistics/v1`, registered dataset, local target and
unchanged allowlisted request are eligible. Its CSV calculation has no external
side effect beyond its isolated output directory. A temporarily unavailable
output directory is represented by a real PermissionError during output
preparation/publication, dedicated exit 75 and exact task stderr marker
`RESEARCHDOCK_FAILURE:OUTPUT_PERMISSION_DENIED`. Input permission errors, generic
exit 1, invalid input, timeout, OOM, cancellation and unknown execution are not
this policy. Cleanup failure overrides the special exit and invalidates retry
permission. Operators must correct the directory fault before requesting retry;
a second failure consumes the final execution regardless of fault persistence.

The API independently inspects the owned container and confirms exit. For a
FAILED exit 75 it captures bounded real Docker logs itself; only complete,
untruncated, matching job/attempt log evidence with the exact marker creates a
`statistics-output-permission-v1` retry proof. Proof includes container identity,
Engine timestamps and log hash. The Worker cannot supply a retry reason in its
report. Missing/ambiguous evidence never grants retry. UNKNOWN reconciliation
to FAILED has no such normal-publication proof and is explicitly excluded.

## Trigger, queue and transitions

`POST /jobs/{job_id}/retry` uses existing owner authentication and exactly:

```json
{"previous_attempt_id": "<failed first attempt UUID>"}
```

The API requires current FAILED job/attempt, policy evidence, confirmed stopped
execution and execution number 1. It independently re-observes the exact stopped
container outside the DB transaction. Unavailable or mismatched evidence is
rejected. Ordinary users cannot retry another owner's job; Worker credentials
are not user credentials. The request cannot alter resources, template, target,
input, image, paths or maximum count.

The original container must still be inspectable. Prior removal does not grant
retry by absence; re-observation must match the proof's original start/finish
timestamps. Host-administrator restarts and remote recovery are outside scope.

The node-locked final transaction rechecks its DB snapshot, appends a unique
RETRY_REQUESTED audit with owner and original result evidence, and changes only
the job FAILED→QUEUED. It clears current public result and moves the job to the
queue tail. The failed attempt remains terminal and current until the existing
claim path atomically installs attempt 2. Requeue itself reserves no capacity.

Claim keeps strict local FIFO, capacity/per-user checks and existing ownership
rules. New attempt ID/token/lease and `job_id/attempt_id` output directory are
independent. Attempts never transition back to QUEUED or RUNNING after terminal
state. Attempt 1's result is preserved in append-only terminal audit; owner-only
`GET /jobs/{job_id}/attempts` exposes both executions without tokens. Downloads
still use only the current successful attempt's validated result bytes.

Repeated/concurrent triggers anchored to the same first attempt return the same
audit (`applied: false` for replays), even after success, cancellation or final
failure; they never reset queue or capacity. Simultaneous claims can install only
one attempt 2. Database ordinal checks, unique job/ordinal and unresolved-job
indexes enforce the two-attempt limit and one reservation. Triggering attempt 2
again is rejected. Old Worker reports/heartbeats remain current-attempt/lease
fenced and cannot overwrite the newer job result.

Migration 005 adds only this audited FAILED→QUEUED exception and authorized new
claim. It preserves UNKNOWN resolution gates and immutable terminal attempts.
Migrations 001–004 are not rewritten. Legacy execution history falls back to the
old current result where no structured terminal event was recorded; legacy
generic failures do not acquire retry permission.

## Verification boundary

```sh
sh scripts/verify_retry.sh
sh scripts/verify_reconcile.sh
```

The first uses the real statistics image with a verifier-only pre-launch chmod
fault on its owned attempt directory, not a fake exit code or changed algorithm.
It verifies first failure, fault removal, two concurrent trigger/claim requests,
second success/download/history, old-report fencing, persistent second failure
without attempt 3, and excluded states. The second reruns the shared manual
reconciliation/capacity scenario and checks reconciled FAILED is not retryable.
Each uses fresh isolated PostgreSQL and retained evidence; only its owned task
containers/processes are cleaned. Results belong to the acceptance record, not
script existence. Single trusted-host/container ownership and Engine wall-clock
limitations remain; no exactly-once execution claim is made.
