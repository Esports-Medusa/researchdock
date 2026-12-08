# Bounded statistics retry evidence — 2026-11-30

Contract: [retry runbook](../api/RETRY.md), [ADR-012](DECISIONS.md#adr-012),
[Phase 03](phases/PHASE_03.md). Before edits all 43 manual-reconciliation baseline
hashes matched `researchdock-api-20261126T152759-fa22fa54`. No existing count or
failure allowlist existed; the new two-execution limit is explicit. The fixed
statistics algorithm/input contract remains; its output PermissionError now has
a dedicated, narrowly scoped exit/marker. Generic errors do not gain retry.

## Executions and corrections

- Initial affected unit invocation found a multiline-with SyntaxError in new
  `tests/test_retry.py`. Corrected parentheses; then three policy tests and six
  existing statistics tests passed. This was a local test-source error, not a
  Docker/environment or runtime result; no synthetic run directory was created.
- Executed `sh scripts/verify_retry.sh`:
  `runs/researchdock-api-20261130T153029-93d732b5/results.json`, nine PASSED gates.
  Original evidence retained. Final static review then removed a duplicate
  history-route registration, added route-uniqueness coverage, bound re-observation
  to original execution timestamps, and exposed lease/resource history with
  legacy-result fallback. That historical passing snapshot does not certify
  these final adjustments.
- New final-snapshot retry run:
  `runs/researchdock-api-20261130T153611-6e43b936/results.json`.
  Nine passed, zero failed/blocked, zero not run. Post-run audit matches all
  49 source hashes, with empty in-run drift, 42 zero-exit commands and all 84
  referenced output files present. `evidence-audit.json` is separate from results.
- Shared reconciliation/claim/terminal guards changed; a fresh
  `sh scripts/verify_reconcile.sh` regression completed as
  `runs/researchdock-api-20261130T154310-c00492af/results.json`: nine passed,
  zero failed/blocked, zero not run. All 49 hashes match the same current
  snapshot, with empty drift, 30 zero-exit commands and all 60 output files
  present. Quarantine, fail-closed observation, atomic rollback, concurrent
  reconciliation, stale reports and successor execution passed. The new owner
  retry request after actual UNKNOWN→FAILED reconciliation returned 409.

## Observed retry chain

Job `b57a381b-791a-4f2f-9318-511c9d20d75c` retained the identical statistics
request, image and registered input across both executions.

| Snapshot | Job | Attempt 1 | Attempt 2 | Total reservation CPU / MiB |
| --- | --- | --- | --- | --- |
| First task exited; directory fault removed | FAILED | FAILED, exit 75, confirmed stopped | Absent | 0 / 0 |
| Owner retry committed | QUEUED | Unchanged FAILED | Absent | 0 / 0 |
| Two concurrent claim calls | RUNNING | Unchanged FAILED | One RUNNING attempt | 2 / 1024 |
| Second completed; old reports rejected | SUCCEEDED | Unchanged FAILED | SUCCEEDED, exit 0 | 0 / 0 |

Attempt 1: `99b801fa-e9db-4f22-acb1-e53f9283f689`, started at
`2026-11-30T07:40:17.287900+00:00`, terminal at
`2026-11-30T07:40:18.054290+00:00`, recorded lease until
`2026-11-30T07:40:47.340859+00:00`.
Attempt 2: `9bcde7a8-6095-414f-9ca4-8061ccb244c9`, started at
`2026-11-30T07:40:18.499059+00:00`, terminal at
`2026-11-30T07:40:19.075544+00:00`, recorded lease until
`2026-11-30T07:40:48.561645+00:00`. Times are DB/audit evidence, not latency
measurements. Different ownership tokens were asserted without recording them.

The API observed first exit 75 plus real bounded Docker marker logs. Its
retry proof includes exact container ID, Engine start/finish and log hash.
Two simultaneous retry requests produced one committed event and one replay;
another repeat had no effect. Two simultaneous claim calls returned one new
attempt and one null result. The old terminal row never returned to RUNNING.

The first empty output directory remains separate from attempt 2's valid result.
The original first task log file hash still matches
`828f0925c27ad6424013d18b6266f12b4e96a7224cdb15d3a4e9ef531a3866f5`.
Owner download passed; post-run independent fixture comparison checked the full
alpha count/mean/min/max `(2,2,1,3)` and beta `(1,10,10,10)`, not just existence
of a success marker. Foreign-owner retry/history/download requests returned 404.
Old first-attempt SUCCEEDED/UNKNOWN reports and heartbeat returned 409 while the
new successful result remained unchanged. Valid artifacts survived cleanup.

## Observed limits and exclusions

- A second job failed with the same real permission fault on both attempts.
  Its final history has two FAILED rows, zero reserved capacity. A new request
  anchored to attempt 2 was rejected; replaying attempt 1 did not requeue it;
  claim returned null and no third attempt appeared.
- A preexisting-output failure used the same statistics image but exited 1
  without the marker. It was rejected for retry. A cancelled queued job was
  rejected. A real persisted UNKNOWN report before launch was rejected and
  retained two CPU/1024 MiB; no missing-container stop was inferred.
- Four current policy/route tests, six existing statistics tests, seven deadline
  tests and five reconciliation-classification tests passed in the focused run.
  The task error-classification tests keep input PermissionError non-retryable.
- Relevant logs: four `worker-*.log` process logs, `second-worker.log`, their
  Docker JSONL and `control-docker.jsonl`, first task `artifacts-logs/.../execution.json`,
  API process logs, `timeline`, `http_checks` and `evidence-audit.json`. First
  fault Workers are independent processes; attempt 2 of the success case uses
  the Worker adapter in the verifier process against the separate real API and
  actual container. No new independent-process guarantee is claimed for it.

## Verification boundaries

The verifier-only Worker entry creates a real container using the trusted
statistics image, then chmods only its own attempt output directory before
launch. The real nonroot task encounters a filesystem PermissionError; exit 75,
Engine exit confirmation and API-captured real Docker marker logs supply proof.
The operator/verifier removes that permission fault; ordinary attempt 2 uses
its own fresh directory and unchanged request/image/data. No arbitrary code or
new user-selected image/command is admitted.

The first execution uses an independent Worker process. The second success
executes the same Worker adapter in the verifier process against the separate
real API/Engine; two real API requests race to claim it first. Do not infer a new
independent-Worker-process acceptance for that second execution. The exhaustion
case again uses real Worker processes and containers. No general recovery or
exactly-once claim follows from these bounded cases.

The UNKNOWN exclusion intentionally retains its capacity in the isolated DB;
cleanup does not reconcile or retry it. Existing evidence, stopped DB data and
unrelated workloads/resources are preserved. Whole M3 and P1-09 remain pending.
