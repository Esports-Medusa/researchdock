# M3 fixed small-load acceptance protocol

The machine-readable freeze is [m3_load_protocol.json](../tests/m3_load_protocol.json).
Run `sh scripts/verify_load.sh` from the repository root using the existing
Python 3.13 project environment and local ARM64 Docker Desktop target. The
entrypoint does not install dependencies. Each invocation creates a unique
batch, immutable synthetic input, and three independently isolated round DBs,
credentials and artifact directories. Original evidence is retained on failure.

## Frozen envelope

- Three rounds on identical application/verifier source, image and protocol.
- Twenty serial normal `POST /jobs` submissions per round, distinct logical
  identifiers/idempotency keys; minimum 50 ms between request starts (at most
  20/s without concurrent catch-up). Both Workers start after submission.
- One synthetic owner, quota two. Node reservation budget two CPU / 512 MiB;
  each statistics/v1/local task reserves one CPU / 256 MiB, timeout 60 s.
- Two standalone drivers of unchanged Worker.run_once, existing 30 s lease /
  5 s heartbeat; at most 21 calls per process, 240 s drain timeout. A test-only
  first-claim barrier establishes two reservations and eighteen queued tasks;
  another normal claim must return no work. No task sleep is injected.
- CSV `(group,value)`: 800000 repetitions of alpha=1, alpha=3, beta=10,
  2400000 data rows. Expected alpha count1600000/mean2/min1/max3 and beta
  count800000/mean10/min10/max10, validated in both owner-download formats.
- Existing pinned ARM64 Python base and nonroot statistics image. First round
  builds; subsequent rounds inspect/reuse its immutable image ID. Record host
  OS/architecture/CPU, Docker Engine resources/version, dependency versions,
  database image, input digest, Git HEAD and working-tree file SHA-256 map.
- Engine prerequisite four CPU / 2048 MiB leaves control/DB headroom. A separate
  verifier-owned non-Job sentinel, 0.1 CPU / 64 MiB, must survive Job cleanup.
  Only its own label permits subsequent stop/confirmed-exit/removal. Sentinel,
  API and DB overhead are explicitly excluded from Job admission/peak totals.

## Evidence and pass criteria

`tests/m3_load_ledger.sql` installs test-only AFTER-state triggers in each new
isolated DB, never production migrations. Resource-changing operations acquire
the existing local node lock before allocating ledger sequence numbers. Rows
retain transaction ID and every charged RUNNING/UNKNOWN attempt with resources.
Heartbeat-only updates are skipped; rollback rows are not committed. The ledger
does not add capacity constraints that could force the application to pass.

Compute allocation peaks from the ordered committed mutation trace, validate
holding sums and owner/node limits at every row, and export `resource-curve.csv`
and SVG. These are reservation values, not sampled hardware utilization.
Actual execution peak is computed separately from complete Docker Engine
StartedAt/FinishedAt nanosecond half-open intervals (exit before start on ties).
The first two attempts must overlap, independently of the reservation barrier;
a peak of one leaves dual execution unexercised and does not pass this protocol.
The initial queue plus lack of a release until confirmed exit establishes other
queued work during this overlap. Do not subtract host and Engine wall clocks.
Per-job queue wait uses DB timestamps; execution duration uses Engine timestamps.

Start reconciliation at all twenty client identifiers: twenty distinct jobs,
one attempt_no1 each, all SUCCEEDED with API-confirmed exit0, no retry, exact
owner JSON and CSV downloads. Preserve per-job timings and anomalies, including
unknown submission destinations, duplicate attempts, unexpected terminals and
wrong output. Final queue, active attempts and reservations must all be zero.

## HTTP failure evidence

Client and Worker requests carry safe trace IDs and log UTC time, method,
route, logical/job/attempt correlation, status, exception and redacted traceback.
Test-only ASGI wrapping preserves the real routing/auth and logs corresponding
server start/end identifiers. Never log authorization or attempt tokens.
For a lost submission response only, retain the first error and replay the
identical body/key once using existing idempotency semantics. Never retry
execution or terminal publication. Save same-trace and two-second server windows
beside full sanitized API logs. Every HTTP error fails normal-load acceptance,
even if the submission is eventually reconciled.

Preserve historical `researchdock-api-20261130T163058-96a2b215`; a clean new round
establishes neither its transport root cause nor a cure. After a code/config
repair, retain previous attempts and run three fresh rounds on the final snapshot.
This gate closes only fixed small load. M3 stays IN_PROGRESS; ADR-012 owner/manual/
specific-failure/maximum-two policy, UI and other exit gaps remain unchanged.
