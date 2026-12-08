# Owner previous-stable rollback increment — 2026-12-02

Authority:[contract](../api/SERVICES.md#explicit-previous-stable-rollback--2026-12-02),
ADR-014,[Phase03S](phases/PHASE_03S.md),healthy/failed update acceptance.
M3S remains IN_PROGRESS;P1-09 awaits user. No cloud,UI,load/demo or interrupted
rollback/update recovery. This task does not authorize replacing 'previous'
with 'last' to make a failed-update restore path succeed.

## Read-only target review and disposition

Main waited for the authorized read-only reviewer before target implementation.
The reviewer executed no environment and modified no file. Both agreed the
existing Stable promotion chain is decisive:

| Starting chain | Admission / target | Chain after success | This increment |
| --- | --- | --- | --- |
| Failed first v2 update:(v1,null) |409 NO_PREVIOUS_STABLE;last v1 cannot be treated as previous |No change |Fresh real failure,held-v2 refusal and original late-health/STOP path |
| Successful healthy v2:(v2,v1) |Owner{},freeze original immutable previous v1 |(v1,v2) |Fresh independent real ROLLBACK,new runtime/CID,actual v1 owner response |

Other state guards remain owner/membership,empty body,key,no active/UNKNOWN,
not deleted and exact inspectable held runtime. Nonhealthy previous-present
starts are not certified merely because their future behavior is specified.

## Implementation boundary and evidence

Additive010 extends kind/revision-pointer guard;001–009 remain unchanged. API
accepts rollback with persisted source/target;sync/report and agent reuse exact
stop-first version phases. Assignment still binds runtime revision/image/config,
never a recomputed version tag. Promotion reuses swap SQL with a distinct
ROLLBACK_SUCCEEDED event;rollback deadline failure has distinct ROLLBACK_FAILED.
ADR-015 completed-v1-DEPLOY recovery stays unchanged and excludes ROLLBACK.

Root:`sh scripts/verify_service_rollback.sh` runs two new isolated environments
serially:refusal after real failed v2,then actual rollback from successful v2.
Each uses generated private config,synthetic data and recorded trusted images.
It preserves original failed-update STOP behavior/evidence instead of relabeling
it as rollback. It never mutates historical run databases or changes deadlines.

Required positive evidence:save original v1 version/image/full config and prior
histories;owner update succeeds;rollback selects same immutable revision with
separate op;old v2 allocation held until exit/drain/scoped cleanup→one release;
queued Job precedes restored allocation;new runtime/CID for saved v1;first valid
probe owner503,second owner200 with saved configuration;old-v2 real-authority
reports409;same-key replay after chain swap cannot reselect v2 or add execution;
normal final STOP ends0. Negative evidence:failed v2 still held at409,counts/
chain/failure unchanged,then original STOP proves release. Preserve first failure.

stage_tester freezes/exercises actual new entry and selects healthy update,
failed update,first-Service and bounded restart regressions by affected shared
version/control/schema changes. Runtime acceptance belongs in its report and
M3S_ROLLBACK_ACCEPTANCE,not the existence of this script/task.
