# Independent M3S permissions review — 2026-12-03

Result: **Service permission matrix ACCEPTED**, with the bounded evidence below.
M3S remains IN_PROGRESS; fixed Service workload and phase matrix/demo remain open. The reviewer acted as
stage_tester under the explicit user request. No repository custom agent
configuration was found; no implementation was changed by this reviewer.

## Preserved first results

- `.local/api-venv/bin/python scripts/verify_service_permissions.py`, sandbox:
  `researchdock-api-20261203T022712-7e791521`, direct exit1. Docker socket
  permission denied during environment check and teardown; environment blocker.
- First escalated tool call was interrupted after172 seconds without a returned
  process session or exit. No run is attributed to that uncertain tool call.
- Same escalated entry, session42462: `researchdock-api-20261203T023038-2026211f`,
  direct exit1,10 PASS/1 FAIL/0 NOT RUN. Source drift empty. The failure was in
  the newly strengthened verifier: it required /healthz text in B's first valid
  captured log snapshot, which was empty and captured before health requests.
  Service/runtime IDs matched. This is an invalid timing precondition, not an
  authorization failure. Failed-run teardown leaves DB held1 in its isolated
  database; it is not claimed as normal owner cleanup or capacity release.

The main agent repaired only the assertion: service_id must match the owner object; runtime_id/revision_id must be
nonempty and text must be a string. Runtime binding is additionally checked
in the existing core lifecycle gate. Empty captured logs are
allowed by the contract. No product, deadline or lease behavior changed.
The repaired snapshot requires a fresh full execution below.

## Historical scoped-agent positive evidence

Actual archived restart records:
`researchdock-api-20261202T221313-2bbda1c5` (10 PASS) and
`researchdock-api-20261202T221641-50885499` (7 PASS). The first contains actual
recover200 and409 responses and real-process startup inventory, successful
live/exited adoption, replay/races and owner STOP proof. The second contains
wrong identity/unreachable Engine and unresolved-command refusals. Both PASSED.
All currently recorded product files match their source hashes except
api/services.py. Removing exactly its later stable_revisions projection block
reproduces the archived API SHA256. The recovery module, agent, control, runtime,
Worker and migrations match; the DTO block is service-scoped and does not alter
agent credentials, inventory, recovery eligibility or fencing. Thus positive
inventory/recover cells reuse these actual records, not script existence.

## Review scope

The consolidated matrix is in [acceptance](M3S_PERMISSIONS_ACCEPTANCE.md).
Registered public routes require ordinary principal, project membership and
owner predicate; four registered control routes require only the separate
Service-agent capability plus their existing request/lease/runtime guards.
Manual reconciliation and scheduling read confer no Service content access.
The dynamic owner mutation route accepts five fixed actions.

The final verifier exercises write denials on eligible healthy v1 UPDATE,
healthy v2 ROLLBACK, running STOP/DELETE and confirmed STOPPED START objects.
Each rejected identity is followed by persisted-state/count/allocation equality,
then the owner can perform that same action on that object. Create denials also
check the global Service count. The two users each have a real object: retained
A tombstone while B serves, then both tombstones. List exact IDs and keys,
whole-detail exact keys, stable last/previous exact keys, log identity, operation
history and B's exact service-b HTTP content are checked; all foreign IDs deny.
Missing, invalid, agent, Worker, reader and reconciler credentials are exercised
on every public read/write. A/B and non-agent scoped credentials are denied on
all four control routes; project nonmember403 covers every public route/action.

## Final independent executions

All entries ran serially; exits were read directly from their process sessions.

| Exact repository-root command | Run under runs/ | PASS / FAIL / NOT RUN | Shell exit |
| --- | --- | --- | --- |
| `sh scripts/verify_service.sh` — core | `researchdock-api-20261203T023315-6f627087` |14 / 0 / 0|0 combined entry(session95200)|
| Same serial entry — queue | `researchdock-api-20261203T023633-818ab2ee` |6 / 0 / 0|same0|
| `.local/api-venv/bin/python scripts/verify_service_permissions.py` | `researchdock-api-20261203T023649-058fdfd7` |11 / 0 / 0|0(session39075)|

Total final independent execution:31 PASS /0 FAIL /0 NOT RUN. Core executed
before the final permissions entry, after its assertion repair; it does not
invoke that new script. All three results have empty source_changed_during_run.
Final independent131-file manifest has no drift and is attached to every final
run as stage-tester-permissions-freeze-final.json. It covers product/verifier/
frontend sources; documentation is outside this code freeze. No product file
was changed in this increment. The independent raw-response audit is attached
to the final permissions run as stage-tester-permissions-audit.json.

The final matrix record contains448 real API requests,154 owner snapshots and
35 per-identity write invariant proofs (seven each for UPDATE,ROLLBACK,STOP,
START,DELETE),plus two bidirectional retained-read passes. All35 proof pairs
are equal. Independent inspection of all154 snapshots confirms stable last/
previous contain only revision_id/version or null. B's actual fixed root returns
v1/service-b; A's v1/v2/restored-v1 positive reads occur in the inherited version
flow. Both users' objects actually exist for each consolidated read pass, and
both tombstones remain owner-visible afterwards. Nonmember403 is executed on
all public routes/actions. These assertions close the table's required cells;
existing authorization precedes all Service detail fields.

Final matrix and queue finish with held0. Core's held1 is the intentional
observer-loss UNKNOWN quarantine, not a normal cleanup leak. The earlier failed
matrix's held1 is separately retained and is not promoted as owner cleanup proof.

## Signoff and limits

The permission consolidation item can close. Historical restart17 provides
compatible positive inventory/recovery evidence; the new matrix provides the
complete negative identity groups. Existing Service lifecycle/failure/UI records
remain historical evidence, not additional fresh test totals. No UI code changed,
so the previous independently accepted browser coverage is reused rather than
claimed rerun. Current core/queue cover affected shared API/read/cleanup paths.

The original asynchronous-log assertion failure and sandbox blocker are preserved,
with correction and final actual re-execution above. The interrupted escalation
has no fabricated exit/run. This report certifies the bounded owner/scoped Service
matrix, not general roles, arbitrary recovery, cloud, load or whole M3S. Next
required work is the fixed bounded Service workload; P1-09 remains for the user.
No commit, push, release, deployment or resource-policy change was performed.
