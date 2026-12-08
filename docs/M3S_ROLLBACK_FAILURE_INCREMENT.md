# Accepted ROLLBACK startup-health-failure increment — 2026-12-03

Authority:[existing rollback contract](../api/SERVICES.md#explicit-previous-stable-rollback--2026-12-02),
stable-chain/lifecycle rules,ADR-014 and Phase03S. M3S IN_PROGRESS;P1-09 awaits
the user. Scope is a real accepted ROLLBACK becoming FAILED,not a rollback
request rejected before any operation exists.

## Evidence inventory before new execution

Main read instructions/status/plan/contract/phase and latest rollback reports,
then searched81 existing API results recursively for ROLLBACK FAILED projection
or ROLLBACK_FAILED event and existing run JSON/JSONL/logs for ROLLBACK_FAILED.
No candidate was found. Latest independent66 baseline contains successful
rollback and NO_PREVIOUS_STABLE refusal;its report explicitly leaves induced
rollback failure open. A refused request creates no operation and cannot close
this gate. Original results and their databases remain untouched.

## Existing product behavior, minimal test change

No production fix is initially required. API report handles current matching
ROLLBACK/STARTING_NEW at natural new-runtime DB deadline:known running unhealthy
observation→FAILED/ROLLBACK_FAILED;unknown→UNKNOWN. Two bad probes classify
UNHEALTHY but do not finish an operation. Only success promotes/switches stable;
terminal guard and readiness gating prohibit late-health resurrection. Failed
runtime stays held/observed until explicit owner STOP exit/drain/absence proof.

The only existing executable edit extracts positive RollbackRun's preparation
through the restored runtime's before_probe_1 gate. Positive restore_first_probe
calls the same preparation and keeps its original release/probe/success steps.
The new failure subclass reuses actual healthy-v1→healthy-v2→owner ROLLBACK,
old cleanup/Job FIFO/fresh claim,then signals **only the new restored v1**.

Root:`sh scripts/verify_service_rollback_failure.sh`. Operator fixture proves
the new v1 root actually returns its saved version/config,uses SIGUSR1 and
verifies /healthz503 before the first agent probe. The agent's actual reports
must persist503 until the unchanged DB30s deadline causes the accepted operation
to fail. Owner /services/{id}/http503 is recorded separately;it is not substituted
for health evidence. No clock/lease/deadline edits,local fake report or automatic
rollback/retry are permitted.

Required:full stable chain/config stays(v2,v1),old successful DEPLOY/UPDATE
projections unchanged,one runtime-bound ROLLBACK_FAILED after deadline,same
restored CID still RUNNING/held;original-key replay keeps3 operations/3 runtimes/
1 allocation. After SIGUSR2,actual current-epoch HTTP_OK reports received through
the real control endpoint may update health but never change failure/stable/
access. Original key replays the same failure after late health. Owner STOP must
retain capacity pending proof,then uniquely release after exit/drain/container+
network absence. Failed ROLLBACK history and(v2,v1)remain after STOP.

Freeze final files for stage_tester independent execution. It selects affected
regressions;production-identical baseline66 can retain its bounded applicability,
while the positive rollback helper must be actually rerun. Keep first failure,
raw logs,hashes and source distinction. Interrupted operations,other rollback
failures,UI/load/demo and whole M3S completion remain outside this increment.
