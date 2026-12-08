# Fixed v2 startup health-failure increment — 2026-12-02

Authority:[Service contract](../api/SERVICES.md#fixed-v2-startup-health-failure--2026-12-02),
ADR-014,[Phase03S](phases/PHASE_03S.md),[healthy update](M3S_UPDATE_ACCEPTANCE.md).
Scope:healthy v1→fixed v2 with demonstrated persistent health503 until natural
startup deadline,late health and explicit owner STOP. No explicit rollback,
version-operation recovery,UI,phase load/demo or new retry/cleanup policy.

## Independent read-only review before implementation

Main and the authorized read-only reviewer inspected code,then merged key
findings before changes. The reviewer ran no process and edited no file.

| Question | Existing implementation / contract | Disposition |
| --- | --- | --- |
| Failure terminal | services report STARTING_NEW/current revision/RUNNING plus DB now>=deadline;known observation→FAILED/HEALTH_CHECK_FAILED with UPDATE_FAILED;unknown→UNKNOWN | Verify real503 through existing30s deadline;two failures alone only UNHEALTHY |
| Stable writes | services report success branch alone promotes(v2,v1);009 immutable revisions;006 terminal-history guard | Save/compare entire last+previous revision/image/config and original DEPLOY |
| Failed runtime cleanup | agent cycle cleans only STOP/DELETE or UPDATE/CLEANING_OLD;failed new startup remains observed/held | Verify same v2 running and held at failure,then real owner STOP exact proof/release |
| Late health | report can update observations but route requires SUCCEEDED;service_state FAILED→NOT_READY,serving=false | SIGUSR2 after failure yields real HTTP_OK reports;prove no operation/promotion/access change |

No mandatory product gap was found. Production API/agent/schema/images remain
unchanged. The only shared test change extracts the existing healthy verifier's
pre-first-v2-probe preparation into prepare_v2;healthy clean_old calls it with
the same sequencing. This permits fault injection before **any** v2 agent probe,
not after an already successful health window.

## Executable entry and evidence requirements

From repository root:`sh scripts/verify_service_update_failure.sh`,existing
project Python,Docker desktop-linux and trusted cached images. Each actual run
uses new isolated DB/config,evidence directory and synthetic data. No dependency
install,lease/deadline/clock edit or existing-data cleanup.

The exact new v2 runtime is held before probe1. Fixed root readiness is proven,
SIGUSR1 is sent,and direct /healthz503 with revision=v2 is established before
the gate is released. Persisted agent OBSERVED events provide the actual probe
outcomes;separately traced owner /services/{id}/http503 proves readiness gating,
not an upstream health request. The original startup window is allowed to expire.

Check before/accepted/one bad/two bad/FAILED/late HEALTHY/STOP pending/STOP done
snapshots;full stable chain/configuration unchanged;original CID/network absent;
failed operation deadline/completion and runtime-bound event;original-key replay
keeps counts;two actual HTTP_OK reports received **after** failure cannot revive.
Only owner STOP's exit/drain/absence evidence allows final release. Keep ordered
resource curve,API/agent/Docker raw logs,source hashes and original failures.

stage_tester independently runs this failure10 matrix and healthy9 positive
control. It determines original20/restart17 applicability from actual changes;
do not equate a new verifier with a product change or automatically rerun unrelated
suites. M3S remains IN_PROGRESS;P1-09 awaits the user. Runtime claims belong in
acceptance and independent execution reports,not this task description.
