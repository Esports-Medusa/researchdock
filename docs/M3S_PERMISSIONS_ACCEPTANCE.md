# M3S Service permission matrix — 2026-12-03

Status: **ACCEPTED — bounded Service permission matrix**. Authority:
[contract](../api/SERVICES.md), [phase](phases/PHASE_03S.md).
No product code changed in this increment. Only synthetic local fixtures apply.

## Registered route inventory and expected matrix

`api/services.py:install` registers public routes and sync/report;
`api/service_recovery.py:install` registers inventory/recover.
The dynamic mutation route accepts exactly start/stop/delete/update/rollback.

| Route/action | Owner A on A (B on B symmetric) | Member B on A | Service agent | Job Worker | Scheduling read | Manual reconciliation | Missing/invalid |
| --- | --- | --- | --- | --- | --- | --- | --- |
| GET /services | Own objects including tombstones only | B's own objects only | 401 | 401 | 401 | 401 | 401 |
| GET /services/{id} | Explicit snapshot DTO | 404 | 401 | 401 | 401 | 401 | 401 |
| GET /services/{id}/logs | Bounded own runtime log snapshot | 404 | 401 | 401 | 401 | 401 | 401 |
| GET /services/{id}/operations | Own ordered operation history | 404 | 401 | 401 | 401 | 401 | 401 |
| GET /services/{id}/http | Fixed root payload when ready; otherwise 503 | 404 | 401 | 401 | 401 | 401 | 401 |
| POST /services | 202 DEPLOY intent | B creates B's object | 401 | 401 | 401 | 401 | 401 |
| POST /services/{id}/start | 202 on STOPPED | 404 | 401 | 401 | 401 | 401 | 401 |
| POST /services/{id}/stop | 202 on running | 404 | 401 | 401 | 401 | 401 | 401 |
| POST /services/{id}/delete | 202 on running | 404 | 401 | 401 | 401 | 401 | 401 |
| POST /services/{id}/update | 202 healthy v1 to v2 | 404 | 401 | 401 | 401 | 401 | 401 |
| POST /services/{id}/rollback | 202 healthy v2, previous v1 | 404 | 401 | 401 | 401 | 401 | 401 |
| POST /service-control/sync | 401 | 401 | Scoped assignments/renewals | 401 | 401 | 401 | 401 |
| POST /service-control/report | 401 | 401 | Fenced runtime reports | 401 | 401 | 401 | 401 |
| POST /service-control/inventory | 401 | 401 | Expired owned candidates | 401 | 401 | 401 | 401 |
| POST /service-control/recover | 401 | 401 | Bounded audited v1 adoption | 401 | 401 | 401 | 401 |

Ordinary authenticated nonmembers receive403 on public routes; membership is
checked before ownership. These are scoped capabilities, not generic admin roles.
A valid capability does not bypass runtime fencing, request validation or409
conflicts. Historical positive recovery is required in addition to auth denial.

List exact item keys: id,project_id,target,desired,effective_state,stale,created_at.
Detail exact keys: id,project_id,target,desired,observed,health,effective_state,
stale,last_stable_revision_id,previous_stable_revision_id,stable_revisions,
current_operation_id,serving,cleanup,reservation,snapshot_at. Nested fields follow
[explicit DTO contract](../api/SERVICES.md#public-api-contract-v1bounded-update-and-explicit-previous-stable-rollback).
Stable last/previous are null or exactly revision_id/version; no image,
configuration,token or private upstream endpoint. Authorization applies to the
entire snapshot, including stable revisions. Tombstones retain owner list,
detail,log and operation visibility; HTTP is503 and foreign objects remain404.

## Execution and applicability

The new entry is `.local/api-venv/bin/python scripts/verify_service_permissions.py`.
Every write rejection uses an owner-eligible object and records equality of
persisted desired state/generation/revision/current operation/route/stable pointers,
operation count,runtime identities/count,held allocation and CPU/memory before
and after. The subsequent owner operation on that same object is the positive
control. Observations and lease renewals may continue; those timestamps are not
mistaken for unauthorized state changes.

The first sandbox execution `researchdock-api-20261203T022116-292fc249`
exited1: Docker socket access denied during environment inspection and teardown.
This is an environment blocker, not an implementation failure; record retained.

Historical evidence is separate from new execution totals:
- Current core `014933-55fe8e73` and queue `015237-a7674a97`: lifecycle, owner
  reads, foreign404, scoped401 and conservative UNKNOWN capacity behavior.
- UI `014711-cdebdf41`: two real identities, deletion history and stable DTO;
  [independent source applicability audit](M3S_UI_STAGE_TESTER.md).
- [Rollback66](M3S_ROLLBACK_STAGE_TESTER.md) and [failure21](M3S_ROLLBACK_FAILURE_STAGE_TESTER.md):
  historical lifecycle/failure/fencing evidence, not newly rerun totals.
- [Restart17](M3S_RESTART_ACCEPTANCE.md): actual Service-agent inventory/recovery,
  narrow refusal/epoch fencing and STOP proof. Current product files must match
  those recorded hashes for reuse; the later stable snapshot DTO is the only
  documented product delta and does not modify recovery authority.

Independent final disposition and exact run identities follow after execution.

Main-session smoke `researchdock-api-20261203T022352-27a37cbe` executed11/11,
exit0,445 recorded Service HTTP requests,37 permission proofs and final held0.
After that execution, only the matrix verifier was strengthened to assert log
service identity,nonempty typed operation history,exact live root payload and
no new Service row after denied deployment. This smoke is not the final freeze
acceptance. Independent execution must exercise these strengthened assertions.

Independent first final-snapshot attempt `researchdock-api-20261203T023038-2026211f`
exited1 with9 PASS,1 FAIL,1 cleanup PASS (10 total PASS). B's real log snapshot
was captured before its health probes and legitimately had empty text. The test
incorrectly required `/healthz` text immediately despite asynchronous capture.
The repair checks service/runtime/revision identity and string type instead;
empty snapshot text is contract-valid. Product logging behavior is unchanged.
The original run and traceback are retained; a fresh final freeze is required.

## Final disposition

**Permission matrix ACCEPTED** following [independent execution and raw audit](M3S_PERMISSIONS_STAGE_TESTER.md).
Final runs: `researchdock-api-20261203T023649-058fdfd7` permissions11,
`researchdock-api-20261203T023315-6f627087` core14 and
`researchdock-api-20261203T023633-818ab2ee` queue6. Both exact entries above
returned0; final31/0/0 is separate from historical36/66/21 and main smoke11.
All131 frozen code files match; all three run records report no source drift.
The final matrix records448 HTTP requests,154 owner snapshots with exact stable
field projection and35 equal before/after write-rejection proofs. Normal matrix
cleanup ends held0; core's designed UNKNOWN case retains1 in its isolated DB.
The failed first matrix separately retains held1 and does not prove release.

Historical positive recovery is reused from actual restart runs
`researchdock-api-20261202T221313-2bbda1c5` (10) and
`researchdock-api-20261202T221641-50885499` (7). The tester verified current
product hashes, with only the documented stable DTO block differing in services.py;
removing that block exactly reproduces the archived API hash. UI coverage remains
historical applicable evidence because no frontend/product code changed.
No required permission cell remains without evidence in this bounded contract.
Next is Service fixed small workload; M3S remains IN_PROGRESS. P1-09 awaits the
user. No commit,push,release or deployment occurred.
