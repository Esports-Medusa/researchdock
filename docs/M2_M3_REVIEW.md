# Independent M2 / cancellation review — 2026-11-11

The explicitly authorized independent reviewer `/root/reviewer` read current
working files, plans, migrations, verifiers and retained evidence. It made no
edits, installed nothing and ran no tests. Main made no implementation edits
during review. This was not a main-agent role switch or a HEAD-only review.

## Baseline and evidence

All 37 source entries in the cancellation results (local run `researchdock-api-20261110T211250-77591f7d`, [evidence policy](../runs/README.md))
matched at review start. The SHA-256 of `jq -S '.source_sha256'` output was
`0e2c2f84d7c861469360e81b6b62500c68482fe1f56ede1a89d74ab71e81a95f`.
All 108 referenced command output files exist. Eleven gates passed in user
Terminal, not the agent session. [Cancellation acceptance](M3_CANCELLATION_ACCEPTANCE.md)
and [M2 acceptance](M2_ACCEPTANCE.md) retain original scope and historical runs.
Git launcher access remains blocked; no clean-worktree claim.

## Confirmed findings, in priority order

### P2 — late natural completion could bypass timeout

Baseline locations: `worker/main.py:69–74`, `api/control.py:163–174`.
Worker started its deadline after Docker CLI returned and checked stopped state
before deadline. A delayed start response or late exit before the next poll
could therefore validate artifacts and report SUCCEEDED. API checked elapsed
time only for a TIMED_OUT report, so it did not reject this success path.
This is a confirmed code path, not a runtime reproduction in the old evidence.
The old timeout scenario exercised sleeping tasks killed by the Worker only.

Repair: [shared timestamp check](../worker/runtime.py), [Worker loop](../worker/main.py)
and [API report](../api/control.py) now use actual container execution timestamps.
A confirmed exit at/after the deadline is TIMED_OUT even with exit 0 and valid
outputs. API independently applies this classification to success/failure
reports; cancellation ordering, lease fences and confirmed exit remain required.
Running observations use the local host UTC clock against Docker StartedAt;
this retains the single-host clock assumption, not a remote clock guarantee.

Prepared verification: timestamp boundary tests plus real late-exit statistics
image, injected delayed start response, direct erroneous success report,
valid on-disk output/exit 0 checks and DB TIMED_OUT/no success artifacts/reservation
release assertions. Existing normal, killed-timeout and cancellation regressions
remain in the focused entrypoint. Runtime verification **Not run** after repair.

### P3 — cleanup replaced recorded Worker end timestamps

Baseline location: `scripts/verify_worker.py:348`; `finish()` recorded end at 186.
Cleanup unconditionally rewrote `ended` for already completed Workers. In the
original cancellation run, the success gate ended at 21:17:02.761, while its
Worker entry ended at cleanup time 21:25:21.504. These historical timestamps
cannot support runtime-duration or race-window claims; statuses/exit codes
are not invalidated. Original evidence was not rewritten.

Repair: preserve existing end/exit fields and separately record cleanup
observation time. [Focused verifier tests](../tests/test_worker_verifier.py)
cover completed and still-live processes. Runtime verification **Not run**.

## Coverage gap, not a confirmed defect

Cancellation tests use real concurrent requests with a thread barrier and check
DB/reservations. One run does not guarantee the exact interleaving between a
report's first transaction and final publication transaction. A future targeted
test should pause the observation/validation step, commit cancellation, resume
the report and require CANCELLED without success artifact metadata. The final
transaction already rechecks cancellation; no contrary defect was established.

## Boundaries and disposition

No confirmed issue was found in atomic claim/cancel serialization, final lease
fencing, terminal immutability, UNKNOWN capacity retention, confirmed cancellation
exit, identity/ownership checks, no-follow reads or returning validated byte
snapshots. This is review coverage, not proof that all interleavings are correct.
Development tokens, shared local storage, single node and deferred retry/manual
UNKNOWN reconciliation are documented stage limits. Host-admin attacks, remote
execution and production deployment were not validated.

After the reviewer finished, main applied only the two evidence-supported repairs
under the user's final instruction. Shell syntax passed; Python/Docker execution
remains unavailable in this agent session and was not probed again. Run
`sh scripts/verify_cancel.sh` once in user Terminal: the focused suite now has
13 gates including the new regressions and creates a fresh evidence directory.
Do not repeat unaffected full M1/M2 suites. M3 is not complete; P1-09 remains pending.

## Subsequent execution correction — 2026-11-24

The original repair was later executed and exposed a normal-task clock-domain
regression. Running Engine timestamps are now compared only with Engine time;
API stopped-duration validation remains intact. Deterministic red/green and
real normal-task acceptance exist, but the latest focused run was blocked by
BuildKit before running-cancellation/timeout scenarios. P2 runtime closure
remains pending. Verifier timestamp tests have now passed. See
[the repair evidence and remaining gates](M3_DEADLINE_REPAIR.md); historical
review conclusions and failure directories are preserved.

## Focused runtime closure — 2026-11-26

The unchanged focused verifier and post-run source/log audit now support closure
of the bounded timeout repair (P2) and evidence-timestamp regressions (P3).
See [the current acceptance evidence](M3_DEADLINE_REPAIR.md). Prior failed runs
and review findings remain intact. The exact publication-window interleaving
test remains a coverage suggestion; no new review or blanket concurrency proof
is claimed, and whole M3 remains incomplete.
