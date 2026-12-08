# Bounded manual UNKNOWN reconciliation evidence — 2026-11-26

Scope and contract: [Phase 03](phases/PHASE_03.md),
[ADR-011](DECISIONS.md#adr-011), [runbook](../api/RECONCILIATION.md).
The accepted timeout baseline is
`runs/researchdock-api-20261126T135349-a2615ff6/results.json`; all 38 source
hashes matched before implementation. The new control install hook, reconciliation
module and migration have separate current evidence; the old result is not
claimed to certify these additions. Existing migrations 001–003 remain unchanged.

## First execution and verifier correction

Executed `sh scripts/verify_reconcile.sh` with approved local Docker access.
Preserved first run:
`runs/researchdock-api-20261126T151948-101d3e1b/results.json`.
It reports seven passed, one failed/blocked and one not-run gate.

The failure is `failure-07.traceback.txt`, at the verifier's audit DELETE test:
the existing control role lacks DELETE on attempt_events, so PostgreSQL raises
InsufficientPrivilege before reaching the append-only trigger. The verifier
incorrectly expected CheckViolation. This is a verification expectation defect,
not an environment/BuildKit error or failed reconciliation API publication.
Existing evidence already shows capacity retention, publication rollback and
one applied plus two replay responses; nevertheless the final successor gate
was NOT_RUN and the run is not accepted as complete.

Correction changes only `scripts/verify_reconcile.py`: UPDATE (which the existing
role is allowed to attempt) must hit the append-only trigger; DELETE must hit
the existing privilege denial. No DB grant, API logic or migration was weakened.
Original results/logs were not rewritten.

## Fresh execution

Current run: `runs/researchdock-api-20261126T152759-fa22fa54/results.json`.
**Nine passed, zero failed/blocked, zero not run.** Actual command:
`sh scripts/verify_reconcile.sh`.

| Gate | Result |
| --- | --- |
| Dependencies and evidence tests | PASSED: five reconciliation, seven deadline and four verifier tests |
| Isolated PostgreSQL | PASSED |
| Migration and permissions | PASSED |
| Registered images and API | PASSED |
| UNKNOWN retains last capacity | PASSED |
| Ordinary-user denial and unverifiable evidence retain capacity | PASSED |
| Atomic concurrent reconciliation releases capacity once | PASSED |
| Late Worker fenced and queued task claimable | PASSED |
| Owned cleanup and evidence retention | PASSED |

### Observed capacity and audit chain

The old attempt is `1d655848-8d9d-4da1-a0d9-1ff3e1cd39bb`; the waiting job
belongs to the other ordinary user. `capacity_chain` records:

| Observation | Old attempt | Total reserved CPU / MiB | Confirmed resolution count | Waiting job |
| --- | --- | --- | --- | --- |
| Lease expired; last capacity quarantined | UNKNOWN | 2 / 1024 | 0 | QUEUED; claim returned null |
| Live, wrong-ID and unavailable-adapter observations rejected | UNKNOWN | 2 / 1024 | 0 | QUEUED; claim still null |
| Operator confirmed exit, before reconciliation | UNKNOWN | 2 / 1024 | 0 | QUEUED |
| Injected final-publication failure rolled back | UNKNOWN | 2 / 1024 | 0 | QUEUED |
| Reconciliation transaction committed | FAILED | 0 / 0 | 1 | QUEUED |
| Waiting job claimed a distinct attempt | FAILED | 1 / 128 | 1 | RUNNING, subsequently SUCCEEDED |

The committed event is 6, actor `reconciliation-admin`, UNKNOWN→FAILED.
`committed_reconciliation` records exact attempt/container/node/image identity,
Engine start/finish/observation times, confirmed exit 137, ownership/termination
checks, no cancellation intent and DB audit time. Engine duration was about
3.569 seconds, below the 300-second limit: FAILED, not timeout or success.

Two concurrent requests produced one `applied: true` and one `applied: false`;
a repeat returned the same event with `applied: false`. Missing, ordinary-user
and Worker credentials returned 403. Live/wrong-ID checks returned 409;
unavailable-adapter check returned 503. Synthetic final-publication failure
returned 503 with no committed audit or release. Audit UPDATE was
trigger-rejected; DELETE was privilege-rejected. The ordinary DB role could
not insert audit. No privilege was expanded to make these checks pass.

Old Worker SUCCEEDED/UNKNOWN reports and heartbeat returned 409 after resolution;
the job remained FAILED. The queued job then acquired distinct attempt
`4c19d0f3-ad68-4a07-816f-db88bbef1791` and reached SUCCEEDED. Its actual container
exit was 0 after about 0.252 seconds; valid outputs survived owned cleanup.
Its Worker adapter ran in the verifier process against a separate real API;
this does not claim a new independent-Worker-process acceptance.

### Source and log audit

All 43 recorded source SHA-256 values match current files, with empty in-run
drift. Against the accepted 38-file baseline, only `api/control.py` changed
among existing entries (the install hook), and five implementation/verifier
files were added. Worker/deadline code and migrations 001–003 are unchanged.
All 30 command entries exited 0; all 60 referenced output files exist. Separate
`evidence-audit.json` stores the recomputation without rewriting results.
Key evidence: `reconciliation_checks`, `http_checks`, `capacity_chain`,
`committed_reconciliation`, `atomic_publication_rollback`,
`control-docker.jsonl`, `api-5.log` and `api-6.log`. Final API shutdown and owned
cleanup are recorded. Prior failures, retained DB data and unrelated resources
are preserved.

Also executed successfully:
`.local/api-venv/bin/python -m unittest discover -s tests -p test_reconciliation.py`.
Shell syntax and `git diff --check` passed. No unrelated complete M1/M2 or
13-gate cancellation suite was rerun.

## Evidence boundaries

The live/unreachable/mismatch checks retain the entire two-CPU/1024 MiB job
reservation and one different owner's queued job. The unavailable-adapter case
uses an isolated API process PATH wrapper directing only its Docker CLI to a
nonexistent local socket; global context and other workloads are unchanged.
It demonstrates fail-closed adapter unavailability, not a physical node-loss test.

The verifier/operator, not the reconcile endpoint, terminates the owned held
container. One injected final Job-publication failure tests whole-transaction
rollback before the successful concurrent/repeated resolution. The old job is
not retried. The waiting job has a distinct attempt and actual normal container
execution. This bounded acceptance covers UNKNOWN→FAILED with nonzero confirmed
exit. Other resolution classifications have deterministic evidence tests, not
a real end-to-end transition matrix. Whole M3, general recovery, retry, broader
admin permissions, load/UI and P1-09 understanding remain incomplete.

## Shared-logic regression after bounded retry — 2026-11-30

Migration 005 and current-attempt claim/report fencing changed shared controls.
The reconciliation verifier was rerun with an additional owner retry-denial
assertion after UNKNOWN→FAILED. All original capacity/authority/rollback/replay/
late-report/successor gates passed; resolution did not imply retry permission.
[Retry acceptance](M3_RETRY_ACCEPTANCE.md) owns the fresh run and source/log audit.
This supplements the historical snapshot without claiming general recovery or
a complete reconciliation outcome matrix.
