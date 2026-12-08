# Local owner cancellation

Implemented; local user Terminal verification **Passed**, see [evidence](../docs/M3_CANCELLATION_ACCEPTANCE.md). New migration 003 preserves migrations 001/002
and adds cancellation states/transition guards. No new DB grants or system
dependencies. Existing development identity and single-node deployment limits
apply. No retry or manual UNKNOWN-resolution capability is introduced.

`POST /jobs/{job_id}/cancel` authenticates the ordinary user and filters ownership
in the database. It never trusts a body user ID. Worker credentials are not user
credentials. Missing authentication is 401; foreign/missing jobs are 404.

| Stored state | Response and effect |
| --- | --- |
| QUEUED | 200 CANCELLED; no attempt/container; serialized against claim |
| RUNNING | 202 CANCEL_REQUESTED; reservation retained |
| CANCEL_REQUESTED | 202, unchanged |
| CANCELLED | 200, unchanged |
| SUCCEEDED / FAILED / TIMED_OUT / UNKNOWN | 409, unchanged; no false success or retry |

The node lock orders cancellation, claims and terminal publication. A completion
committed first wins and cancellation returns 409. A cancellation request
committed first wins: after independently verified container exit the terminal
report resolves to CANCELLED, including a concurrent normal-completion report.
Cancelled results never expose success artifact hashes/downloads. Duplicate
terminal reports remain fenced with 409. Lease duration and renewal rules are
unchanged; a stale executor cannot complete cancellation.

Worker heartbeat reports include the cancellation flag. After a claimed job's
container is created, the Worker may start it briefly if cancellation races
launch, but cannot acknowledge cancellation until that owned container has
actually exited. A queued cancellation winning before claim never launches.
All Docker work remains outside database transactions. Terminal publication
rechecks ownership/lease and only then releases the attempt's reservation.

Missing/unobservable/still-running containers do not prove cancellation. The
Worker uses existing UNKNOWN handling for uncertain stop/report; pending requests
also become UNKNOWN on lease expiry. UNKNOWN keeps its reservation and cannot
be cancelled/retried by this endpoint. Logs remain readable under existing owner
rules; success-only downloads remain denied for CANCELLED.

## Focused real verification

```sh
sh scripts/verify_cancel.sh
```

Fresh isolated run, same setup/image/owned-cleanup/evidence helpers. Verifies:
queued no-launch/repeat/owner checks and claim race; real independent running
Worker cancellation with temporary pause of only that owned process; live
container false-ack rejection and capacity retention; cancel-first, complete-first
and concurrent completion; stale/duplicate reports; pending cancellation lease
loss while a real container is still running, with UNKNOWN capacity quarantine.
Affected regressions cover normal success/download/owner/replay/conflict,
nonzero failure and heartbeat/timeout. It does not rerun unrelated readback
path/malformed-file tests or full old suites.

The test registry reuses fixed sleeping/exit images; no user-selected commands
or image paths. Lease-expiry injection affects only the new isolated DB. Results
include a bounded workload description, source hashes, command output/exit codes,
HTTP outcomes and process evidence. Return the new results path; preserve all
old runs. Exit/lease/resource assertions are never skipped to manufacture success.

### Post-review deadline boundary

The accepted baseline precedes the [review repairs](../docs/M2_M3_REVIEW.md).
Worker/API now classify confirmed execution at or beyond its limit as TIMED_OUT,
even if a late natural exit returns 0 with valid outputs. A committed cancellation
still takes precedence. The existing entrypoint now includes focused deadline
and evidence-timestamp regressions; these repairs remain Not run pending new
user Terminal evidence.

### Clock-domain correction — 2026-11-24

The post-review run `researchdock-api-20261111T032153-30628866` exposed a
normal-task regression: the host wall clock was about 48 seconds ahead of the
Docker Engine clock. Comparing host UTC with Engine `StartedAt` killed a task
with a 30-second limit after about 0.17 seconds of actual execution. The API
correctly rejected the resulting timeout report for insufficient duration.

Running observations now sample `docker --context desktop-linux info --format
'{{.SystemTime}}'` before inspecting the container and carry that Engine sample
as `ObservedAt`. Both running elapsed time (`ObservedAt - StartedAt`) and stopped
elapsed time (`FinishedAt - StartedAt`) use Engine timestamps. Sampling before
inspection provides a lower bound while running; CLI response delay never resets
the execution start. Host log timestamps are diagnostic only. Invalid/missing
execution evidence does not fall back to the host clock. Engine wall-clock
jumps remain a limitation; this is not a monotonic-clock guarantee.

The API still independently requires confirmed exit and sufficient Engine
duration for TIMED_OUT, reclassifies late success/failure, and preserves committed
cancellation precedence and final lease fencing. See the focused repair evidence
in [the acceptance record](../docs/M3_DEADLINE_REPAIR.md).

2026-11-26 evidence update: the current focused entrypoint passed all gates and
its source/process/Engine evidence was audited. This supersedes the earlier
preparation-time Not run statement for this repair; see the acceptance record
above. Whole M3 is still incomplete and the documented clock/stage limits remain.
