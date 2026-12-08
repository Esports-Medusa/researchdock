# M3 fixed small-load evidence — 2026-11-30

**Accepted only for the frozen local envelope. M3 remains IN_PROGRESS.**
Protocol and reproduction: [M3_LOAD_PROTOCOL](M3_LOAD_PROTOCOL.md),
`sh scripts/verify_load.sh`. ADR-012 is unchanged: owner/manual, allowlisted
failure only, at most two executions. This load uses only first executions;
no retry, recovery, UI or production behavior was added or changed.

## Preserved initial batch and verifier correction

Initial batch `runs/researchdock-load-batch-20261130T211119-03261669` ran three
rounds: `211119-58ec08e0`, `211551-05838cff`, `211616-98d3c008` (all full run IDs
start `researchdock-api-20261130T`). Each recorded 20 submissions/distinct jobs/
successes/validated downloads, execution peak2, reserved peak2 CPU/512 MiB,
zero final queue/active/reservation and zero workload HTTP errors. All recorded
runtime gates passed; original results remain unchanged.

Post-run source/command audit found a verifier defect: image setup and load
setup each created a sentinel, but cleanup stopped/removed only the latter.
Thus these passes do not close the complete frozen protocol. Separate
`review-gap.json` records this qualification; `sentinel-cleanup.json` records
exact-label ownership checks, stop, confirmed exit and removal of exactly those
three duplicate verifier-owned containers. Existing workloads, caches, volumes,
networks and historical runs were not pruned. A progress message initially said
the sentinel was missing; raw commands corrected that interpretation to duplicate
creation. No application defect or HTTP transport cause was inferred.

Removed the duplicate create, retained one owned non-Job sentinel per round,
added host RAM/database-image freeze checks and exported capacity curves at the
final state of each committed transaction (full mutation ledger also retained).
Then ran three independent rounds again on the final identical snapshot below.

## Final three-round acceptance

Batch: `runs/researchdock-load-batch-20261130T214843-3127cba3/results.json`.
Separate `final-audit.json` verifies evidence without overwriting results.

| Round / full run suffix | Submissions | Reconciled distinct jobs | Successes | Validated owner downloads | Actual Job execution peak | Reserved CPU / MiB peak | Final queue / active attempts / CPU / MiB | Workload HTTP errors |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: |
| `214843-b91a4dc5` | 20 | 20 | 20 | 20 | 2 | 2 / 512 | 0 / 0 / 0 / 0 | 0 |
| `215308-0335d4ae` | 20 | 20 | 20 | 20 | 2 | 2 / 512 | 0 / 0 / 0 / 0 | 0 |
| `215332-0078ee4b` | 20 | 20 | 20 | 20 | 2 | 2 / 512 | 0 / 0 / 0 / 0 | 0 |

Each evidence path is `runs/researchdock-api-20261130T<suffix>/results.json`.
Every download count means both summary.json and summary.csv, compared with the
frozen numeric expectation; downloaded hashes match preserved disk output.
Every job has exactly attempt_no1; no duplicate job/attempt, unknown submission,
unexpected terminal or wrong result was found. Both initial attempts overlap
in Engine execution intervals while other tasks remain queued. An extra claim
with two reservations and eighteen queued returns no work. The concurrency
limit was actually reached, not merely configured. Each single non-Job sentinel
survived Job cleanup and was subsequently stopped/exit-confirmed/removed.

Each round has seven passed gates, zero failed/blocked, zero not run; focused
three-test evidence/redaction unit command passed in each round. Shell syntax
and Git whitespace checks passed. No unrelated M1/M2 or full M3 suite rerun.
The separate audit checks 107/106/106 zero-exit commands and all 214/212/212
referenced stdout/stderr files, unique sentinel creation, artifacts and traces.

## Capacity and timing attribution

Each round retains `submissions.json`, `reconciliation.json` (twenty per-job
queue/execution timings), `reservation-ledger.json`, `resource-curve.csv/.svg`,
`execution-intervals.json`, `execution-curve.csv`, `control-docker.jsonl`, both
Worker logs/Engine logs and client/Worker HTTP JSONL plus `api-1.log`.

Each resource curve contains sixty committed transaction end states: twenty
queued submissions, twenty claims, twenty terminal releases. Every held attempt
identity and sum is checked against RUNNING/UNKNOWN charging; raw in-transaction
mutations are preserved separately. Ordered node-locked transaction evidence
establishes exact reservation peaks, not sampling peaks. Actual execution peak
uses twenty complete same-Engine nanosecond start/finish intervals and half-open
boundary ordering, separately from reservations. CPU/MiB values are allocations,
not measured CPU/RAM utilization; control/DB and the 0.1 CPU/64 MiB sentinel are
outside the two-Job budget and explicitly excluded from these peaks.

| Final round | DB queue wait min / median / p95 / max (s) | Engine execution min / median / p95 / max (s) | Submission HTTP p95 (ms) |
| --- | --- | --- | ---: |
| `214843-b91a4dc5` | 1.057 / 6.331 / 11.698 / 11.859 | 0.854 / 0.898 / 0.949 / 0.950 | 21.935 |
| `215308-0335d4ae` | 1.079 / 6.638 / 12.224 / 12.396 | 0.871 / 0.929 / 1.007 / 1.023 | 28.215 |
| `215332-0078ee4b` | 1.095 / 6.930 / 12.809 / 12.853 | 0.857 / 0.912 / 0.954 / 0.962 | 28.476 |

Percentiles use the nearest-rank rule on twenty observations. Queue wait is
DB created_at→attempt.started_at, including intentional queue formation/barrier;
execution uses only Engine StartedAt→FinishedAt. HTTP duration uses client
monotonic time. No host/VM clock subtraction or broader throughput/SLA claim.

## Snapshot and HTTP audit

Final rounds share all sixty source hashes and one frozen snapshot digest
`f89eb0bf56f9ffac6250766d137e711539f5dbb6596a05c16de65689ffae5550`;
no source drift during execution or post-run audit. All production API/schema/
Worker/task hashes recorded by accepted ADR-012 retry baseline still match.
Git HEAD alone is not implementation attribution; existing dirty/untracked work
is preserved. Protocol/input/image/dependencies/machine are frozen before load.

- Darwin25.5.0/ARM64, ten host CPUs/16 GiB RAM; Docker Engine29.9.2,
  ten VM CPUs/8319504384 memory bytes; execution target `desktop-linux`.
- Statistics image `sha256:4d6e36f790fbd0c6237ef5d4f6e63b02ffa87dcb325f6194006dfaf5dd35b348`,
  linux/arm64, UID10001; full pinned base/build evidence in round one.
- Dataset SHA-256 `c68e38cffccd2ac1545b3403ab0894302717b9ee49939104429606895a83d874`.
  Database image and dependency versions are recorded in batch `frozen.json`.

Each round has 163 traced workload/client/Worker requests, all matched to real
server method/route/status records; zero errors. The intentional unauthenticated
startup readiness probe returns expected401 and is outside workload error counts.
HTTP logs retain safe timestamps/identifiers and redact credentials; on errors,
the entrypoint saves same-trace/two-second server windows and preserves the first
request exception, even if same-key submission reconciliation succeeds.

Historical `runs/researchdock-api-20261130T163058-96a2b215` is retained. Its
completion-first `POST /control/attempts/{attempt_id}/report` raised
RemoteDisconnected within gate window16:39:14.881595–16:39:15.889335+08:00
(the exact failed request timestamp/trace was not recorded then). Original
`failure-09.traceback.txt`, results and `api-3.log` remain the evidence; no new
precise request identity/time is invented. This transport failure did not
recur in the new rounds. Root cause remains unknown; neither a production fix
nor runtime exercise of lost-submit-response recovery is claimed. The recovery
branch is present for future uncertain submissions, using the original key/body
only; Worker execution/terminal reports are never automatically retried.

**The fixed small-load gate can close.** Complete role/object/action and M3
failure/demo matrices and minimal polling UI remain outside this acceptance.
M3 remains IN_PROGRESS; no M3S work, sub-agent, commit or push.
