# M2 engineering acceptance — local single node

**Accepted on 2026-11-10**, for the source snapshot recorded by the latest
readback run, before migration 003/cancellation changes. Execution evidence is
from the **user local Terminal**. The agent reviewed records/hashes/logs and did
not execute Python/PostgreSQL/Docker in its restricted session.

The original [PLAN M2 gate](PLAN.md) is
submit/claim/run/download, executed idempotency races/attempt fencing/artifact
checks, and migrations/API/Worker/tests. No new conditions were added to M2.

| Original condition | Accepted evidence |
| --- | --- |
| Durable submission, owner query, idempotency/races, migrations/API | [Submission review](M2_SUBMISSION_ACCEPTANCE.md); `runs/researchdock-api-20261106T230914-62da0b7d/results.json`, nine gates |
| Atomic claims, independent Worker/container run, reservations/leases/fencing | [Worker review](M2_WORKER_ACCEPTANCE.md); `runs/researchdock-api-20261110T202610-601fb998/results.json`, eleven gates |
| Artifact validation and failed-execution rejection | P2-01 plus Worker evidence; affected validator tests also passed in the readback run |
| Owner logs and validated persistent downloads, permission/path/integrity boundaries | `runs/researchdock-api-20261110T204625-b34ef7ce/results.json`, eleven gates; [readback contract](../api/READBACK.md) |
| Implemented migrations/API/Worker/tests and reproducible local evidence | Existing implementations and unified per-slice verifiers, with recorded source SHA-256, command/process logs and owned cleanup |

## Latest readback evidence review

All 34 recorded source hashes matched before this round's edits; no in-run source
drift. All 29 command exits were zero and all 58 referenced output files exist.
Reviewed artifact/storage regression outputs and API process logs alongside
35 read checks. Successful/failed real tasks, owner/foreign/no-auth access,
replay/conflict/spoof regression, traversal/query rejection, missing/corrupt/
self-consistent forged artifacts, links, bounded/partial logs and byte equality
passed. Both output integrity and log retention after owned container removal
are true in the record. Raw details remain in that run; they are not copied here.

Earlier failures and all accepted run directories are preserved. No unaffected
full suite was rerun to assemble this review. Subsequent cancellation changes
have separate pending M3 verification and are not certified by these hashes.

## Limits and separation

One local desktop-linux ARM64 target, trusted fixed statistics template,
development bearer identities, shared local storage and a separate local control
DB role. Not production authentication, cross-node execution, remote storage,
HA, database restart/crash recovery or deployment acceptance. API-process restart
is the restart scope actually tested. No release/commit/push was created.

M3 cancellation, manual UNKNOWN reconciliation/retry policy, node recovery,
admin matrix, bounded load and polling UI remain later milestones. P1-09 learning
and model comparison remain separate pending tracks; M2 engineering acceptance
does not certify the user's understanding.
