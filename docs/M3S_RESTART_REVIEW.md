# Bounded Service-agent restart review — 2026-12-02

Read-only service_reuse_review inspected the current v1 implementation before
main finalized recovery/release rules. No files/services/tests were changed by
that reviewer. Phase03S step3 groups version work and restart inventory;neither
PLAN nor phase defines completed update/rollback as a prerequisite for inventory.
The accepted v1 slice suffices for this user-authorized bounded restart increment.

| Durable mechanism / source | Current fact / gap | Agreed disposition |
| --- | --- | --- |
| services/operations/runtime/events in migrations006/007 | Intent,revision,operation,result,reservation,lease and command ledger survive agent exit | Reuse same objects/history/reservation;no replacement/deployment replay |
| Agent.created/sequences/probes/uncertain in main.py | All volatile;new process would enter CREATE branch if merely assigned old runtime | Explicit adopted assignment initializes created and new epoch sequence;never CREATE/START |
| API sync/report in services.py | Existing token/lease/current generation fence;sync cannot resume expired runtime | Separate inventory/recover entry,boot session,new epoch/token;old sync/report denied |
| COMMAND_INTENT/COMPLETED events | Healthy startup leaves drained=false despite completed IO | Require exact paired successful CREATE/START ledger;refuse unresolved/unknown/extra commands |
| API CREATE completed proof + runtime.inspect | Actual container ID is in event proof;not a first-class immutable pin;image/deployment currently operator config | Add immutable image/deployment/container pins;legacy without pins stays quarantined |
| migration007 guard | lease_token/agent_id originally immutable | Additive008 narrowly permits expired audited epoch transition;other identity/released guards remain |
| health/operation projection | Historical deployment success separate from live health | Clear current counters/route on adoption;old observation time unchanged;two new probes in current epoch |
| API exit + owned cleanup + release | Existing guarded terminal proof chain | EXITED adoption alone never releases;explicit owner STOP uses original proof chain |

## Bounded rules agreed before implementation

Only held local v1 runtimes with current desired RUNNING,current SUCCEEDED DEPLOY,
naturally expired lease,immutable pins and fully completed CREATE/START commands
qualify. The API independently inspects exact ID,image,labels,resources/network/
port/isolation outside the DB transaction,then rechecks its candidate fingerprint
and command ledger under original node lock. A new process session wins one
unique handoff and token/epoch;same session replay is stable,other competition
fails. Existing observation receipt time is not refreshed by handoff. RUNNING
and EXITED are observation facts,not a new deployment or proof of cleanup.

Missing container/unreachable Engine/identity mismatch/unpinned legacy/unresolved
command cannot be adopted or released. Owner STOP racing inspection invalidates
the candidate. Arbitrary command recovery,missing-resource cleanup,version work,
Service UI,load/demo remain separate. The independent stage_tester will execute
current code only after integration smoke and source freeze;this report itself
is Static-only,not acceptance. Actual run evidence belongs to restart acceptance.
