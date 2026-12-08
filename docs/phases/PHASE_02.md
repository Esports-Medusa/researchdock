# Phase 02 — M2 local Job loop

Scope and invariants remain authoritative in [PLAN](../PLAN.md). M2 depends on
M1 engineering acceptance, completed through P1-06/P1-07/P1-08. Candidate
comparison and P1-09 learning remain separate pending tracks; no winner or
learner acceptance is inferred. This file defines only the first bounded
increment and the explicitly authorized submission/query slice, not completion
of the full M2 milestone at creation. M2 engineering is now accepted at the
[consolidated snapshot](../M2_ACCEPTANCE.md). Only P2-01 has an assigned ID.

## P2-01 — Validate completed statistics artifacts before consumption

- [x] Complete focused runtime verification of the artifact boundary. **User local Terminal evidence:** the user reports two executions, each `Ran 7 tests`, `OK`; the current seven tests map to the acceptance cases below. No agent-session execution is claimed.
- Dependency: accepted M1 output contract and completion manifest.
- Implementation: [read-only validator](../../tasks/statistics/validate_output.py)
  and [focused tests](../../tests/test_artifacts.py), prepared on 2026-11-06.
- Contract: trusted successful exit observation, exact file set/no symlinks,
  manifest hashes, strict JSON group schema, finite values, sorted unique groups
  and matching CSV/JSON. Support arbitrary valid groups rather than only the M1
  acceptance fixture. Never mutate outputs or publish a Job state.
- Acceptance: valid new synthetic group accepted; unknown/failed exit, partial
  output, tampering, invalid schema, mismatched formats and symlinks rejected;
  output bytes unchanged. No Docker/database or full M1 rerun required.
- Status: Accepted for this bounded artifact contract from user-reported results.
  Raw per-run logs/hashes were not supplied; no synthetic run records were made.
  The reported command is retained for reference, not a request to run it again:

  ```sh
  .local/statistics-venv/bin/python -m unittest discover -s tests -p 'test_artifacts.py'
  ```

This is the artifact-check portion of M2, not a submission API, scheduler or
Worker. A caller must establish termination, current attempt ownership and a
stable non-writable output directory before using the result. Checksums are not
authentication; this validator does not recompute statistics from the input,
provide a concurrent-filesystem security boundary or prove durable DB state.
Database-backed publication/download authorization and attempt fencing remain
future M2 tasks, with explicit PostgreSQL isolation and execution prerequisites.

## Authorized M2 increment — PostgreSQL submission and lookup (no assigned ID)

The user explicitly requested this next slice after P2-01 acceptance. The prior
phase contained no next task number, so none is invented or marked complete.
Dependency: accepted M1 plus P2-01; no model comparison or understanding gate is
added as a blocker to this authorized engineering work.

- [x] Validate the real PostgreSQL/HTTP submission and lookup chain. User local Terminal run `researchdock-api-20261106T230914-62da0b7d`: nine gates passed; nine pre-edit source hashes matched. See [acceptance review](../M2_SUBMISSION_ACCEPTANCE.md).
- Implementation: [API and runbook](../../api/README.md), versioned SQL migration,
  project-only dependency environment, isolated Docker database and
  [unified verification entrypoint](../../scripts/verify_api.sh).
- Contract: existing registered statistics request/resources, trusted server-side
  identity, user-scoped idempotency, owner-only lookup. 201 means persisted
  QUEUED, never executed; no Worker or Service.
- Required evidence: real PostgreSQL migration/reapplication/checksum protection,
  DB constraints, restricted runtime role, valid/invalid HTTP submissions,
  replay/conflict and concurrency, foreign-query denial, and unchanged record
  after confirmed API-process termination/restart.
- Isolation: unique labeled project container/volume, random loopback-only DB
  port, private per-run credentials, no Postgres.app or existing database access.
  Stop owned processes and retain database data/evidence; never globally prune.
- Status: Accepted for the recorded source snapshot. API restart persistence
  passed; database restart/recovery was not tested. New Worker changes are not
  covered retroactively. Earlier failures/results are preserved.

## Authorized M2 increment — first independent Worker loop (no assigned ID)

Explicit user authorization follows the accepted submission/query slice; no new
task number is invented. This does not complete M2 or P1-09 understanding.

- [x] Implement the bounded local control/Worker loop and a unified verification entrypoint (static-only).
- [x] Validate the migration, independent Worker and real Docker/PostgreSQL loop. User Terminal run `researchdock-api-20261110T202610-601fb998`: eleven gates passed, 29 pre-edit hashes matched; [local acceptance](../M2_WORKER_ACCEPTANCE.md).
- Implementation: [Worker runbook](../../worker/README.md), migration 002,
  control API, owner result query and [verification](../../scripts/verify_worker.sh).
- Contract: strict local FIFO; atomic attempt/capacity reservation; per-user
  concurrency; distinct Worker credentials; lease/heartbeat fencing; immutable
  terminal states; UNKNOWN retains capacity without automatic re-execution.
  Containers execute outside transactions using the registered image/dataset,
  existing CLI and artifact validator. Success needs confirmed exit 0 plus
  validated persisted artifacts; timeout needs confirmed container termination.
- Required evidence: success/owner result access, nonzero and invalid-artifact
  rejection, confirmed timeout, two independent Workers competing for one job,
  resource/FIFO/user blocking, foreign/stale/duplicate reports and UNKNOWN
  quarantine, output persistence after owned-container removal.
- Status (2026-11-10): User Terminal run `researchdock-api-20261108T101805-434e7c3e`
  passed dependency setup, isolated PostgreSQL, attempt migration/separated
  roles and owned cleanup. Image preparation failed at build command 12
  (exit 1: repository name must be lowercase); API startup and all five Worker
  execution gates were Not run. All 28 pre-repair source hashes matched.
  Repaired only verifier image naming/error reporting and added focused
  regressions; new Python/Docker verification remains Not run in the restricted
  agent session. Run `sh scripts/verify_worker.sh` for independent new evidence.
- Stop: first loop only. Cancellation, retries, manual UNKNOWN reconciliation,
  node recovery, downloads/log endpoints and other M2 gates remain deferred.

### Updated Worker acceptance

The failed-run status above is historical. The eleven-gate 2026-11-10 user run
supersedes that blocker for the recorded local Worker snapshot, not whole M2.

## Authorized M2 increment — owner logs and downloads (no assigned ID)

- [x] Implement owner-only bounded task logs and validated statistics downloads.
- [x] Verify readback and affected regressions: user Terminal run `researchdock-api-20261110T204625-b34ef7ce`, eleven PASSED gates, 34 matching pre-edit hashes.
- Dependencies: accepted submit/query/local Worker and artifact validation.
- [Contract and verifier](../../api/READBACK.md): server-recorded current attempt,
  fixed filenames, no-follow reads, bounded logs, exact-response snapshot
  validation and committed hashes. No lifecycle or role changes.
- Status: accepted within local single-node limits; [M2 evidence](../M2_ACCEPTANCE.md).
  No unchanged suite rerun is requested.

## Remaining acceptance inventory

PLAN places submit/claim/run/download and transaction/attempt/artifact tests in
M2; the later reliability items below belong to M3, not fabricated M2 task IDs.

- [x] Submission/idempotency/owner lookup and API-process restart persistence.
- [x] Local atomic FIFO claim, reservations, attempts, heartbeat/fencing,
  validated success/failure/timeout, competition and UNKNOWN quarantine.
- [x] Owner logs and valid downloads: reviewed user Terminal evidence.
- [x] Final M2 evidence/runbook review; [engineering accepted](../M2_ACCEPTANCE.md), no release made.
- [ ] Later M3: cancellation with confirmed exit, manual UNKNOWN reconciliation,
  retry policy, lost-node recovery, admin access matrix and bounded load evidence.
- [ ] P1-09 understanding, a separate learning track.

## Learning checkpoint (pending)

1. Why require process exit, complete artifacts and content validation together?
2. How do OOM termination and deadline termination differ in the observed evidence?
3. Why does a matching checksum not prove current attempt ownership or user access?
