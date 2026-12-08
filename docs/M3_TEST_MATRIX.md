# M3 stage test matrix — 2026-12-01

**Engineering ACCEPTED for the bounded local single-node Job MVP.** Requirements
come from PLAN's M3 row and Phase03, not a new reliability/release standard.
All records below are Executed; reuse is explicitly bounded by source attribution.
Run IDs below are under runs/ and point to results.json unless noted.

| Required condition | Applicable execution evidence | Result and coverage boundary |
| --- | --- | --- |
| Accepted M2; normal first claim, exit and owner readback | [M2 acceptance](M2_ACCEPTANCE.md); researchdock-api-20261201T154030-b2f0e8cd,13/13; same-Job demo researchdock-api-20261201T154304-84a78c26,8/8 | PASS. Fresh ordinary job e847e38f-b179-4670-b462-ff00e4e05766 first attempt succeeds/downloads/zero reservations. Separately demo a41fbd82-03c2-4559-bd6b-f17762ba0c0c first attempt succeeds after actual capacity denial. Neither is retry-success evidence |
| Atomic claim, FIFO, user quota, capacity and attempt fencing | researchdock-api-20261201T121357-ae502fd0,11/11; researchdock-api-20261201T121222-53dd0974,15/15 | PASS. Shared admission predicate, concurrent claims, independently induced user/capacity constraints, natural expiry/foreign reports. Engine task limits retain M1/M2 implementation/evidence; not a new hardware benchmark |
| Queued/running cancellation; exit confirmation; completion ordering | researchdock-api-20261201T154030-b2f0e8cd,13/13 | PASS on current backend. Queued race, live cancellation, three completion orderings, cancellation priority, terminal immutability and confirmation rejection. Exact paused-between-publication-transactions interleaving remains a review coverage suggestion, not an established failing requirement |
| Timeout, ordinary short success, late natural exit and delayed startup | Same current13 run; [deterministic clock repair](M3_DEADLINE_REPAIR.md) | PASS. Same-Engine timestamps for duration, Engine now for running comparison; API independently retains stopped-duration proof. Current normal first task, timely failed/timeout terminals, late exit and delayed-start checks passed. Historical host/Engine clock failure preserved |
| Contact loss → UNKNOWN and retained capacity; manual reconciliation | researchdock-api-20261130T154310-c00492af,9/9; current-backend researchdock-api-20261201T121357-ae502fd0,11/11; current13 unconfirmed-cancel gate | PASS. Actual owned Worker termination/natural lease expiry; running/unreachable/wrong-attempt evidence cannot release; concurrent audited resolution once; old reports fenced; next job claimable. Final unresolved test reservation intentionally retained; physical host loss/reconnect/general recovery are not claimed |
| Owner bounded manual retry, immutable attempt history | researchdock-api-20261130T153611-6e43b936,9/9; current-backend permissions15 and UI8 | PASS. First confirmed permission failure→operator fixes fault→owner triggers→attempt2 success; concurrent trigger/claim, second failure exhaustion, exclusions and old-report fencing. Retry module/migrations/Worker/task unchanged. ADR-012 remains owner/manual/output-permission-only/max2; UNKNOWN reconciliation alone never grants retry |
| Fixed repeatable small load and unrelated workload preservation | researchdock-load-batch-20261130T214843-3127cba3/results.json and its three independent round records | PASS for measured frozen snapshot: each20 distinct jobs/first executions/successes/download checks; actual execution peak2,reserve2CPU/512MiB,final0,HTTP0. Exact transactional reservation and Engine intervals, not sampling-only. Current shared admission covered separately; this does not assert a new current-snapshot three-round measurement |
| Two ordinary users plus scoped administrator object permissions | researchdock-api-20261201T121222-53dd0974,15/15; [cell matrix](M3_PERMISSIONS_ACCEPTANCE.md) | PASS, all phase-required cells. Own list/exact sets, foreign content404, operable queued/running cancel and eligible retry owner contrast, independent reconcile/read credentials. Reader node and reason strict fields/current conditions; no delegated owner/content powers |
| Minimal polling UI | researchdock-api-20261201T141351-c8a43f8f,8/8 gates,10 browser assertions,4 frontend tests; new demo builds identical bytes | PASS. Real installed Chrome/API/Worker; A→B with late response, explicit HTTP errors/times, cancel202 then terminal, eligible retry, independent node/reason observations and downloads. Local runtime bearer, not production identity/deployment |
| Reproducible integrated demo and stage matrix | researchdock-api-20261201T154304-84a78c26,8/8 gates,7 real visible-Chrome assertions; this matrix; [operator runbook](M3_DEMO.md) | PASS. Fresh independent DB/config/input; same A page job QUEUED→NODE_CAPACITY→ELIGIBLE→new Worker→RUNNING→SUCCEEDED; complete logs/both downloads; NOT_QUEUED/actual SUCCEEDED/zero capacity. Fixture and page steps explicitly separated |

## Source applicability review

Machine-readable audit:
runs/researchdock-api-20261201T154304-84a78c26/exit-source-audit.json.
Eleven passing run records were opened; all referenced command outputs exist and
all recorded within-run source drift arrays are empty. Current demo81 source/
9 contract hashes match,30 commands exit0; current13 has62 zero-exit commands.
Its only later mapped change is demo_m3.py's new-network IPAM setup, unrelated to
cancellation. No production source changed in this increment.

The old retry/reconciliation/cancellation/load snapshots differ in api/main.py
(owner list/scoped-read registration) and api/control.py (equivalent existing
reservation/admission extraction). The old policy, migrations, Worker, runtime,
statistics and artifact modules remain unchanged. scripts/verify_api.py changed
only setup to optionally reuse inspected immutable PostgreSQL images; the old
retry/reconcile snapshots also predate the normal-first verifier assertion.
These differences are not silently treated as old tests having run new code.
Current-backend15 permission gates,11 admission/loss/reconciliation gates and
fresh13 cancellation/deadline gates cover affected shared paths. Unchanged
retry/exhaustion and measured load retain their original scoped evidence.

Current UI's76 mapped source hashes remain identical; new harness files are
additions, not application edits. New demo built files are byte-identical to the
accepted UI; page downloads also match retained first-attempt output bytes.
No unrelated M1/M2 or three-round load suite was rerun.

## Failure retention, limits and disposition

- New first demo researchdock-api-20261201T154125-1e67f619:2 passed,1 environment
  failure,5 not run. Network-create exit1: automatic Docker address pools fully
  subnetted. No browser/application failure. Final demo selects a nonoverlapping
  explicit /28 for only its new network; no old network/cache/volume removed.
- Historical researchdock-api-20261130T163058-96a2b215 report HTTP disconnect:
  not reproduced, root cause unknown. Later success is not a cure or general
  stability claim. Original November11/24 failures and all UI/load failures stay.
- No exactly-once, high availability, arbitrary host/network recovery, cloud,
  Service readiness, production identity or untested interleavings claimed.
- No separate whole-M3 command, mandatory human-signoff procedure or M3 video
  gate is defined in PLAN/Phase03/current runbooks. PLAN puts recording material
  in M7. Evidence review closes local M3 engineering; automated visible Chrome
  is not human acceptance. P1-09 understanding remains awaiting the user's review.
- All required M3 gates above now have bounded applicable evidence. Earlier vague
  'remaining phase/failure limits' are resolved by the explicit required/bounded
  matrix, not converted into invented M3 requirements. M3S remains planned only;
  its first task is defining the bounded Service operation/desired-observed-state
  contract and acceptance envelope before implementation. No release/tag created.
