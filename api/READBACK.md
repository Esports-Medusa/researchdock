# Owner logs and statistics downloads

Accepted from the user Terminal readback run recorded in [M2 acceptance](../docs/M2_ACCEPTANCE.md).
No agent-session execution is claimed. Depends on the local Worker and artifact
contract. No migration, DB grant, state transition, lease or capacity changes.
Both routes use the existing trusted user identity and owner predicate.

## Contract

- `GET /jobs/{job_id}/logs` returns JSON: job/attempt IDs, job status, capture
  `state` (`complete`, `truncated`, `incomplete`), `limit_bytes` and `text`.
  Maximum text: 65,536 UTF-8 bytes. Empty complete output is valid; capture
  completeness does not imply task success. No live streaming guarantee.
- `GET /jobs/{job_id}/artifacts/summary.json` or `.../summary.csv` downloads only
  SUCCEEDED results with current-attempt/termination evidence, complete valid
  artifacts and hashes matching the committed DB result. All three files are
  revalidated on each request; the response uses those exact captured bytes.

Missing identity: 401; foreign/missing job: 404. No path/attempt/query parameters
accepted (422 after ownership check). Non-allowlisted or encoded traversal file
names: 404. Non-successful results: 409. Missing/corrupt/oversized/unsafe result
storage: 409, with no host path details. The completion marker is not downloadable.

Logs before an attempt exists: 409. Missing logs: 409 for unresolved work, 404
for terminal work. Malformed/unsafe record: 409. Valid partial/truncated captures
return 200 with explicit state, never complete. Failed tasks may read diagnostic
logs but cannot obtain successful results. Old runs predate persisted task logs;
their missing records are not fabricated from internal executor logs.

## Storage boundary

The deployment config plus PostgreSQL `current_attempt` determines paths:
`root/job_id/attempt_id` for results and the separate
`root-logs/job_id/attempt_id/execution.json` for logs. No client host paths or
attempt IDs. After container execution, task stdout/stderr is atomically saved;
control/API/Worker protocol logs are not exposed. Trusted workloads receive no
DB/Worker credentials. Known Worker/attempt tokens and host repository/home
prefixes are redacted. Capture errors leave incomplete/missing logs without
changing execution state or artifact files.

POSIX descriptor-relative O_NOFOLLOW opens reject symlinks at every component,
hardlinks, nonregular files and oversized reads. Each artifact is limited to
8 MiB; three files maximum. Log JSON has a separate encoded-record bound.
Snapshot validation reuses existing schema/checksum logic and checks committed
hashes, rejecting even a self-consistent replacement. Trusted fixed templates
and host administration remain the scope, not arbitrary-code hosting.

## Focused verification

```sh
sh scripts/verify_readback.sh
```

Creates a fresh isolated PostgreSQL/API/Worker run using existing setup, image
and owned cleanup helpers. Real successful statistics output and a real CLI
failure from an isolated invalid-CSV registry fixture exercise the chain.
Downloads/log text must equal disk records. Checks two-user/no-auth access,
replay/conflict/spoofing regression, paths, missing/corrupt/forged artifacts,
symlinks, queued/failed result denial and bounded/partial/missing logs.
Filesystem unit tests cover special files, hardlinks and atomic/redacted logs.
The seven artifact tests are affected by shared byte validation and are rerun;
the full Worker competition/timeout, M1 and submission suites are not repeated.

New run evidence includes source hashes, commands/exits/logs, HTTP statuses and
byte hashes. Cleanup removes only owned task containers, checks persisted
outputs/logs, and retains database/evidence. Return the printed results path.
Stop after this slice; cancellation/retry/reconciliation remain later work.
