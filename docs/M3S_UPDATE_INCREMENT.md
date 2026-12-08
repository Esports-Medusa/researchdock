# Healthy fixed local Service update increment — 2026-12-02

Authority:[Phase03S](phases/PHASE_03S.md),[Service contract](../api/SERVICES.md#fixed-healthy-local-v1v2-update--2026-12-02),ADR-014.
Prerequisites:accepted local v1 and [bounded restart closure](M3S_RESTART_ACCEPTANCE.md).
M3S stays IN_PROGRESS;P1-09 awaits the user. This slice is healthy v1→healthy v2,
not failed update,rollback,version-operation recovery,UI,load or phase demo.

## Read-only review and main-session disposition

The delegated reviewer inspected existing code without editing or executing an
environment. Main waited for its key findings before implementing switching.

| Existing mechanism | Reuse / required change | Location |
| --- | --- | --- |
| Brief downtime,no surge,no two live replicas | Adopt stop-first,close route at acceptance,503 until new readiness;no double reservation | SERVICES lifecycle/concurrency and shared resources |
| Agent serialized IO,drain,exit and absence proof | UPDATE old-cleanup subphase reuses these proofs,but cannot complete whole UPDATE | service_agent/main.py,api/services.py report |
| Pinned Docker identity and revision health | Resolve old assignment from runtime revision;old hardcoded v1/current-Service configuration cannot implement version replacement | api/services.py assignment,service_agent/runtime.py |
| Shared node accounting and Job precedence | Old reservation stays through cleanup;release then fresh v2 claim passes original queue/budget;no inherited slot | api/services.py sync,api/scheduling.py unchanged |
| Immutable successful deployment history | New immutable revision and separate UPDATE operation;two fresh desired-runtime probes promote(v2,v1) | migration009,services report;original v1 DEPLOY retained |
| v1 restart inventory | Keep ADR-015 restriction;do not silently certify UPDATE takeover | api/service_recovery.py unchanged |

Contract gaps were implementation details rather than a new delivery policy:
explicit phases CLEANING_OLD→WAITING_CAPACITY→STARTING_NEW→COMPLETE,immutable
revision storage,image catalog,version fields and stage claim times. Old cleanup
gets15s from its claim;new launch gets30s from its resource claim. Waiting does
not consume the latter window. claimed_at is the most recent phase claim;
launch_claimed_at separately identifies the new runtime launch,while the original
cleanup claim remains in the immutable ordered CLAIMED audit event.

## Reproduction and acceptance

Root entry:`sh scripts/verify_service_update.sh`,using existing project Python,
Docker desktop-linux and retained trusted cached images. No dependency install,
cloud or unrelated resource pruning. It creates new config/DB/evidence each run.

Required:one Service ID with before/accepted/one-good-v2-probe/completed snapshots;
owner controlled entry v1/503/503/v2;actual distinct image/CID/runtime identities;
one update operation under replay/concurrency,old-generation report rejection;
old exact cleanup→no held Service→Job FIFO→new allocation;two new v2 probes;
immutable old DEPLOY result,stable(v2,v1);normal final STOP and exact zero release.
Retain a committed ordered resource curve and source hashes. Stop at first
failure,preserve its directory,repair only the diagnosed cause,and independently
retest frozen final code. stage_tester selects affected original Service and
bounded-restart regressions;no generic full M1/M2 rerun by inference.

Main-session observations before independent execution:141506-36188222 failed
Docker sandbox access;164031-69710625 failed new test-only ledger trigger(record
NEW has no field state),rolling back old release. Database logs establish the
cause;ledger-failure-diagnosis.json retains it. Nested table-specific branches
repair the test trigger only. Main fresh170658-731ad6ce passed9/9. Earlier import
preflight failed before run initialization and was corrected by import ordering;
no fake run directory was fabricated for it. These are not independent acceptance.
