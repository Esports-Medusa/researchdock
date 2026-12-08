# M3 exit-condition review — 2026-11-30

**Overall: local M3 engineering ACCEPTED on 2026-12-01.**
See [the final stage test matrix and source applicability review](M3_TEST_MATRIX.md)
and [executed same-Job demo/runbook](M3_DEMO.md). Earlier dated statements below
are retained as history; this final bounded conclusion supersedes open demo and
unspecified remaining-phase language. PLAN's M3 row, its Job
invariants and Phase 03 are the existing authority. Increment acceptance is not
milestone acceptance. No separate whole-M3 acceptance command or release gate
was found in the current stage/runbooks/scripts; existing commands are bounded
slice verifiers. This does not add a new mandatory command or a Git release.

## Existing required gates and evidence inventory

| M3 exit condition | Evidence and observed scope | Conclusion / gap |
| --- | --- | --- |
| Accepted M2 prerequisite and normal first execution/readback | M2 acceptance; `164127-70425ba5`, normal-first record and Worker log | Current ordinary first execution, exit 0/download/zero capacity verified, separately from retry |
| Two ordinary users/admin and object access gates | [Complete scoped matrix](M3_PERMISSIONS_ACCEPTANCE.md); current `121222-53dd0974`15/15 preserves all12 baseline gates, plus affected `121357-ae502fd0`11/11 | ACCEPTED: owner content/control boundaries, distinct reconcile/read capabilities, node metadata and current queue diagnostics verified. No generic administrator powers inferred |
| Atomic claim, per-user concurrency, FIFO, capacity and resource gates | Historical resource/runtime/retry evidence; shared-helper affected regression `121357-ae502fd0`11/11 and independent capacity/quota/FIFO read scenarios | Current bounded admission/FIFO/user/capacity/UNKNOWN charging passed; not a new load or hardware-enforcement benchmark |
| Confirmed cancellation, timeout, fencing and immutable terminal outcomes | `164127-70425ba5`, 13 passing gates | Current regression passed; preserved first run has an unlocated HTTP disconnect, not erased by the pass |
| Lost contact yields honest UNKNOWN and retained capacity; manual reconciliation | `154310-c00492af`, 9/9; `170819-8b57319b`, 11/11 with actual Worker termination/natural expiry | Bounded process/contact loss, quarantine and audited release verified; physical host/network recovery and the complete phase failure matrix are not claimed |
| Bounded retry per authorized ADR-012 | `researchdock-api-20261130T153611-6e43b936`, 9/9; shared reconciliation `researchdock-api-20261130T154310-c00492af`, 9/9 | Accepted within existing owner/manual/specific-failure/two-execution policy; no expansion |
| Small repeatable load test | Final three-round batch `researchdock-load-batch-20261130T214843-3127cba3`; [protocol and acceptance](M3_LOAD_ACCEPTANCE.md) | Accepted for fixed local 20-task/two-execution envelope; exact reservation and Engine interval peaks, full readback and zero final occupancy. Not a scale/general-stability claim |
| Minimal polling UI | Vue3 web plus real built-UI Chrome/API/Worker run `141351-c8a43f8f`:8/8 gates,10 browser assertions,4 frontend tests; [evidence](M3_UI_ACCEPTANCE.md) | ACCEPTED for local ordinary/scheduling-read paths; runtime credentials, late-response isolation, real downloads/cancel/retry/capacity states verified. No production/deployment claim |
| M3 demo and test matrix | Fresh same-Job real visible Chrome/API/PostgreSQL/Worker `154304-84a78c26`,8/8 gates,7 browser assertions; [stage matrix](M3_TEST_MATRIX.md) | ACCEPTED within local scope; no release/tag or human acceptance inferred |

P1-09 remains a separate pending understanding track, not an unrelated
engineering blocker. Service/cloud, monitoring/backup/restore and later
milestones are not imported into M3's exit checklist.

## Source attribution and reuse

Both requested November 30 records were opened: each has nine PASSED gates and
empty source drift, and all 49 hashes matched current files at review start.
No application/schema/Worker/task changes occurred after those accepted runs.
Those runs remain valid for their executed cases, including manual resolution
and ADR-012. Their success cases are manual claim or second execution, not proof
of a fresh ordinary Worker first claim.

Compared with the November 26 cancellation run, `api/control.py` and the
statistics CLI changed; new migrations and retry/reconciliation modules were
added. Unchanged artifact/ownership/Worker logic retains its historical support;
the full old passing result is not blanket certification of the newer snapshot.
The original cancellation entrypoint is rerun for the affected paths.

This review adds only verification: an explicit normal-first assertion/record
inside `success_regression`, and an isolated real Worker-loss verifier reusing
reconciliation plus selected existing admission/fencing gates. No production
or ADR-012 policy change. The new loss verifier is not imported/executed by the
cancellation suite; added verification files do not invalidate the old retry or
manual-resolution behavior. SHA-256 attribution is file-based, not HEAD-only;
the existing dirty/untracked working tree is preserved.

## Current executions

- `sh scripts/verify_cancel.sh` first produced
  `runs/researchdock-api-20261130T163058-96a2b215/results.json`:
  nine passed, one failed/blocked, three not run. The normal-first, queued and
  running cancellation gates passed; completion/cancellation stopped on
  `RemoteDisconnected`. `failure-09.traceback.txt` and `api-3.log` are preserved.
  No application traceback or unexpected API exit is established; cleanup
  subsequently terminated the API. Transport cause remains unverified, not
  attributed to BuildKit. No original uncertain terminal request was replayed.
- Fresh isolated rerun: `sh scripts/verify_cancel.sh`,
  `runs/researchdock-api-20261130T164127-70425ba5/results.json`: 13 passed,
  zero failed/blocked, zero not run. No production fix or uncertain-request retry
  was added. The first transport cause remains unverified.
- `sh scripts/verify_worker_loss.sh`,
  `runs/researchdock-api-20261130T170819-8b57319b/results.json`: eleven passed,
  zero failed/blocked, zero not run. Only an owned Worker process was terminated;
  this is not general host/network recovery.

### Normal first execution versus retry success

| Scenario | Bound evidence | Result |
| --- | --- | --- |
| Ordinary statistics/v1 first claim | `164127-70425ba5`: job `2a90f87c-4c56-4298-a93c-24c00d85be61`, attempt `93fbe3da-6505-4ada-8421-05413973be9e`; `normal_first_attempt`, `worker-88a86f4698ee4f9eb91e5560ffe3ed5d.log` | Independent `python -m worker.main` / Worker.run_once; exactly attempt 1, zero retry requests, API-observed exit 0, expected output and owner download, CPU/MiB reservation both zero |
| Fault removed, second execution | `153611-6e43b936`: job `b57a381b-791a-4f2f-9318-511c9d20d75c`; attempts `99b801fa-e9db-4f22-acb1-e53f9283f689` and `9bcde7a8-6095-414f-9ca4-8061ccb244c9`; `timeline`, `second-worker.log` | FAILED exit 75 → explicit owner retry → attempt 2 SUCCEEDED, valid download and zero reservation. Not first-entry regression proof |

The ordinary gate checks the full fixture and current attempt/termination state;
post-run audit independently recomputed expected disk output. A failed later
gate does not erase the separately observed normal success in the first run;
the fully passed fresh run is the preferred current reference.

### Natural contact loss and current admission

`worker_loss` records expected Worker SIGKILL exit -9, last lease
`2026-11-30T09:12:57.180534+00:00`, RUNNING→UNKNOWN, unchanged expired lease and a
still-running container. No direct lease UPDATE was used for this fault.
`capacity_chain` observes two CPU/1024 MiB reserved and another owner's job
QUEUED, then confirmed owned exit, rollback retention, unique admin resolution,
zero reservation and successor claim. Late reports remain rejected; reconciled
FAILED grants no retry. The killed Worker log is
`worker-ba457ffb24aa49f39e51b78907dcb868.log`; -9 is the controlled fault,
not a hidden failed dependency command.

The run reuses the existing competition/FIFO/user/capacity checks and foreign /
naturally expired report checks. Two independent Workers claim one job once;
concurrency/capacity-blocked FIFO heads are not bypassed. A final nonexecuting
UNKNOWN reservation remains quarantined in retained test DB data; cleanup does
not clear that state or implement recovery by deletion.

### Final audit and stage conclusion

Both fresh passing runs have 51 source entries matching current files and empty
recorded end-of-run source drift. Cancellation has 66 zero-exit commands and
132 present stdout/stderr files; loss/admission has 46 and 92. The earlier two
requested runs retain their nine passing gates and complete outputs. Their only
recorded-file mismatch is the verifier-only `scripts/verify_cancel.py`; no API,
schema, Worker, task or ADR-012 policy changed in this review. New verification
files are not platform implementation. Separate `m3-exit-review-audit.json` files
leave original results, first failure and older audits untouched.

**M3 remains IN_PROGRESS.** Load, minimal UI, complete role/action and demo/test
matrices prevent exit. The next concrete evidence blocker is a fixed repeatable
small-load/error/resource acceptance with transport-disconnect diagnostics:
freeze PLAN's envelope/assertions before execution, including capacity denial
and unrelated-workload isolation. This is next work, not an executed load test.
Keep the first disconnect as an unresolved stability observation; a fresh pass
does not prove its cause or cure. Do not enter M3S or expand ADR-012 based on
these focused passes. Missing stage features are not passing gates.

## Continuation — fixed repeatable small load accepted

The preceding NOT_RUN/next-load statements describe the initial exit review.
The user subsequently authorized only the fixed load gate. Its final three
independent rounds passed on identical source/configuration/image, with actual
two-Job overlap, eighteen queued at initial capacity denial, twenty first-attempt
successes and full owner JSON/CSV checks per round, and zero final occupancy.
See [the authoritative run table, timings, hashes and verifier correction](M3_LOAD_ACCEPTANCE.md).
Exact committed transaction traces establish reservation peaks; Engine intervals
establish execution concurrency. Neither is inferred from polling samples.

The initial three-round batch and duplicate-sentinel verifier correction remain
recorded separately; only the repaired final snapshot closes this load item.
The historical report disconnect did not recur and remains unexplained. No
production/retry policy change or uncertain terminal-request retry was added.

**M3 remains IN_PROGRESS.** Complete role/object/action coverage, remaining phase
failure/demo matrices and minimal polling UI remain open. This closes fixed small
load only and does not authorize another increment or advance M3S.

## Continuation — 2026-12-01 permission matrix prepared, execution blocked

The user authorized this matrix next. [Contract matrix, exact gaps and reproduction](M3_PERMISSIONS_ACCEPTANCE.md)
now distinguish existing user endpoints from ADR-011 reconciliation-only admin
authority. The focused entrypoint prepares same-object eligible-state denial /
owner-success controls and two distinct owner result/diagnostic fixtures, but its
outside-sandbox launch was rejected before any process or run directory creation.
Syntax/import/hash inspection is Static-only, not a real API pass.

GET /jobs is absent, so neither user's list isolation can be verified. Admin
node inspection and queue-reason read APIs and precise read-grant contracts are
also absent. The current scoped admin has no implicit task-content/cancel/retry
grant. Do not substitute missing-route404/405 for permission evidence, or invent
product permissions to fill the matrix. **Permission exit item remains OPEN;
M3 stays IN_PROGRESS.** Fixed small load stays accepted; UI/demo remain later.

## Continuation — owner lists implemented and executed, 2026-12-01

The prior blocked/pre-list statements above describe earlier snapshots. The user
supplied Terminal run `researchdock-api-20261201T003256-360b9d18`, verified11/11
with source hashes matching before the current edit. Its original logs/results
are preserved. Only the missing owner-list capability was then authorized.

`GET /jobs` now uses the existing ordinary-user identity and server owner
predicate, common id/status/request representation and stable creation-time/UUID
order. Current full entrypoint `researchdock-api-20261201T004014-7a93ab09` passed
twelve gates, including empty and exact populated/final A/B lists, auth boundaries
and all prior eligible-object permission scenarios. See [the evidence table and
source attribution](M3_PERMISSIONS_ACCEPTANCE.md). No implemented subitem from
this increment remains waiting for execution.

**Owner-list gap closes. Overall permission matrix remains OPEN:** administrator
node inspection and queue-reason read APIs/contracts are still absent. This does
not grant a reconciliation-only credential user-content or owner mutation rights.
M3 remains IN_PROGRESS; ADR-012 and accepted fixed small-load conclusions remain.
Minimal polling UI and stage demo are not started.

## Continuation — scheduling reads and permission item accepted, 2026-12-01

The remaining node/queue-read contracts were explicitly authorized and frozen
before implementation in [SCHEDULING_READ](../api/SCHEDULING_READ.md), ADR-013.
Distinct scheduling-read credentials can access the two metadata routes only;
reconciliation-only credentials retain their original authority without read
grants. No task content or control privileges are inherited by the read identity.

Current-condition read snapshots are PostgreSQL REPEATABLE READ / READ ONLY,
with explicit fields and no lease/heartbeat/state refresh. Both new endpoints
and all prior twelve gates passed in `researchdock-api-20261201T121222-53dd0974`
(fifteen total). Deterministic actual capacity denial/release/claim, independent
quota-only pressure and FIFO blocking match the shared old admission predicate.
Twelve protected-state digests prove no read mutations. See [current matrix,
field lists, scenario IDs and source audit](M3_PERMISSIONS_ACCEPTANCE.md).

Because claim now shares only its equivalent existing reservation SELECT and
pure admission predicate, affected `verify_worker_loss.sh` was rerun as
`researchdock-api-20261201T121357-ae502fd0`: eleven passed. Current FIFO/user/
capacity, natural expiry/UNKNOWN retention, reconciled release and fencing are
verified on the same63-source snapshot. Neither old run nor original load was
silently recertified as testing new metadata traffic.

**Close the M3 object-permission matrix item. M3 remains IN_PROGRESS.** Minimal
polling UI, stage demo and existing non-permission phase/failure limits remain
open. ADR-012 and accepted fixed small-load conclusion stay bounded and unchanged.
No generic role system, control expansion, sub-agent, commit, push or next feature.

## Continuation — minimal polling UI accepted, 2026-12-01

The user authorized only Vue3 UI plus its real browser/API/Worker acceptance.
Added local ordinary-user and scheduling-read views using unchanged API contracts,
runtime memory-only credentials, serial polling and context/epoch invalidation.
Actual server cancel202 remains CANCEL_REQUESTED until confirmed terminal state;
manual retry stays within ADR-012. Node/queue timestamps remain independent and
heartbeat wording does not claim online/readiness. No backend production changes.

First environment-blocked run `132045-883082e7` and initial browser pass
`135431-fb2789be` remain intact. After non-JSON error red/green repair, final
`researchdock-api-20261201T141351-c8a43f8f` passed8 gates/10 real Chrome assertions/
4 frontend tests on the final source/build snapshot. [UI acceptance](M3_UI_ACCEPTANCE.md)
owns the fixture-versus-page evidence, downloads, screenshots, failure history,
toolchain, source audit and exact reproduction. No mock substitutes for the main
API/Worker path or unobserved ELIGIBLE-screen claim.

**Close the minimal polling UI item. M3 remains IN_PROGRESS.** Stage demo and
existing other phase/failure limits remain open; no v0.1 release or whole-M3
acceptance follows automatically. Permission matrix, ADR-012 and fixed-load
conclusions retain their bounded evidence. No commit, push or next increment.


## Final stage disposition — 2026-12-01

Executed `sh scripts/verify_m3_cancel.sh`: current backend thirteen gates passed,
zero failed/not run, new `researchdock-api-20261201T154030-b2f0e8cd`. Cached
immutable images and existing gates, no production or retry policy change.
Executed `sh scripts/demo_m3.sh`: first network-pool failure retained separately;
new explicit-IPAM isolated demo `researchdock-api-20261201T154304-84a78c26` passes
eight gates/seven visible Chrome assertions. Same A job, independently generated
configuration/input/database, actual IDLE-before-release and explicit fresh
one-shot Worker after release; owner logs and exact JSON/CSV downloads, zero
final queue/active attempts/capacity. Old UI DB and evidence preserved.

[Complete matrix](M3_TEST_MATRIX.md) now accounts for all PLAN M3 gates and
source reuse boundaries, including separate ordinary first success and retry
second success. Current backend matches accepted permissions/loss/UI snapshots;
old retry/load differences are bounded by equivalent admission/read additions
and current affected regression. UI build bytes match its accepted snapshot.
No new missing required gate or confirmed defect was found. Exact publication-
window interleaving remains a coverage suggestion, and historical HTTP report
disconnect remains not reproduced/root unknown. These are not cured by passes.

M3 local engineering exit is accepted through the existing evidence review
process. No additional manual-signoff or M3 recording gate was found; no human
signoff is claimed. User understanding P1-09 remains pending and separate.
M3S is the next planned milestone: define its minimal Service lifecycle/operation
contract and acceptance envelope first, without starting it here. No release,
tag, sub-agent, commit, push, cloud or Service implementation.
