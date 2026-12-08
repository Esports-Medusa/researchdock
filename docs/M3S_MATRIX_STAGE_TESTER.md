# Independent M3S stage matrix review — 2026-12-03

Result: **stage engineering coverage matrix ACCEPTED**. Actual independent reviewer:
`/root/matrix_stage_tester`, acting as stage_tester under the user's explicit
request. No custom-agent configuration is claimed. This reviewer did not author
product code, the matrix, or the Demo implementation.

## Executed audit and historical reuse

Exact current command: `.local/api-venv/bin/python scripts/audit_m3s_evidence.py`.
Direct process exit0; new audit record:
`runs/m3s-evidence-audit-20261203T042331-adb9f52a/audit.json`.
This is **Executed / Static-only**: it reads13 archived result records, referenced
stdout/stderr and source manifests. It does not start API,PostgreSQL,agent,
Docker,Worker or Chrome. No historical runtime pass becomes a current runtime
pass because its evidence was read. Audit stdout/stderr and current source
hashes are preserved in the new directory.

The audit script's hardcoded applicability exceptions were independently reviewed:
removing exactly the later service-scoped stable_revisions DTO block reproduces
the archived api/services.py hash. Other production paths match. Archived broad
source inventories also include a later changed rollback verifier; failed-update
and restart entries do not invoke RollbackRun. Current positive restoration is
actually re-executed in historical010522-4362e6af and permissions023649-058fdfd7.
Assertions are not inferred from a script merely existing.

Additional raw checks verified C's queue023633-818ab2ee has no source drift,
three original Job regression records exist and PASSED, and their changed broad
source footprints require the separate dependency analysis in the matrix.
All selected primary13 records have zero failing/not-run gates, no nonzero
recorded subprocess commands and referenced output files present. Original
shell exits remain attributed to their independent reports' direct process
sessions; a PASSED JSON marker alone is not a reconstructed original shell exit.

Independent spot checks opened core14 gate names and raw lifecycle/fault/UNKNOWN
fields, accepted rollback-failure11 result fields, the permissions35 before/after
write proofs (all equal), and real browser Service result13 assertions/PASSED.
Load raw reconciliation is1 Service/2 operations/1 runtime/2 Jobs/2 attempts/
4 artifacts,peak2CPU/512MiB,final0,HTTP100x200+7x503,unexpected0.
The reviewer read the independent rollback66,accepted-failure21,permissions31,
UI36 and load33 reports and checked their selected raw sources. These are separate
overlapping execution groups, never an additive whole-stage count.

## Requirements and review boundary

The matrix's S01–S30 cover all required engineering behavior domains from
Phase03S,PLAN,ADR-014/015 and SERVICES: fixed template; separated dimensions;
lifecycle; shared capacity/FIFO;STOP/DELETE proof;fencing/lease/staleness;
bounded completed-v1 restart;UNKNOWN holdings;health/update/rollback success and
failure;owner reads/proxy/logs;permissions;minimum polling UI;fixed load;original
Job behavior and affected regressions. Registry-to-requirement and requirement-
to-registry mappings provide both traceability directions. Each registry gives
command,original run,raw files,executor and directly reported exit provenance.

No final mandatory broad runtime suite is specified by Phase03S. No product
source changed during this delivery increment. With reviewed historical invoked-
path applicability and already-executed integration evidence, no additional
Docker regression is necessary to sign the matrix itself. This is not a claim
that every historical whole-tree manifest is identical to the current tree.

D01 is matrix delivery, D02 is Demo/runbook delivery; P01 is USER_PENDING.
D02 needs fresh real UI/API/DB/Engine/agent execution and independent verification.
Historical UI36 cannot stand in for this-turn Demo. Overall M3S stays IN_PROGRESS;
P1-09 requires the user's own reviewed answers. No M4,release,commit or push.

## Final disposition

Independent review requested two documentation corrections before acceptance:
G's wider uninvoked/bootstrap/frontend differences are now explicitly classified,
and the recovery table now separately preserves in-flight API/PG restarts,real
host/network loss,handoff commit/receipt crashes and repeated epoch takeover.
G's actual executor is the main session with independent historical inspection;
its original top-level exit is explicitly unknown where no direct exit record
is retained. Current signature does not invent that exit. Current C/P/L/J and
unchanged invoked Job production paths supply complementary integration evidence.

Final review finds30/30 required engineering behavior rows VERIFIED_HISTORICAL,
zero NEEDS_REGRESSION,FAILED,BLOCKED or NOT_COVERED **required behavior rows**.
The separate recovery-window NOT_COVERED labels are deliberate bounded scope,
not converted to passes. D01 can close with this independent Executed/Static-only
review. D02 remains NOT_COVERED until new Demo/runbook actual reproduction;
P01 remains USER_PENDING. Thus after recording this signature there are30
historical behavior rows,one current static-audited delivery row,one pending
Demo delivery row and one user-pending row. No execution-group totals are added.

The matrix exit item may close. Proceed to the separately authorized Demo/
runbook execution. Overall M3S and its final exit review remain IN_PROGRESS/
pending user and external review. This reviewer has not executed or accepted
the new Demo. No new product/runtime regression,cloud action or code change was
needed for matrix signoff.
