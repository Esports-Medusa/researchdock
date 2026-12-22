# Local v1 Service agent

This is separate from the finite Job Worker. The agent remains alive after a
DEPLOY operation succeeds and continues real container/HTTP observations until
explicitly stopped. A new process performs bounded startup inventory of a fully
completed,pinned v1 deployment after natural lease expiry;it never recreates the
container. Unresolved commands/missing or mismatched resources remain quarantined.
PostgreSQL/API own intent,operations and reservations.

## Reproduce the isolated vertical acceptance

Follow the [local runbook](../docs/M3S_RUNBOOK.md#reproduce-safely-from-a-clean-isolated-starting-point)
to prepare Python and Docker Desktop on ARM64. Run both checks from the root.

```sh
sh scripts/local_delivery.sh service
sh scripts/local_delivery.sh queue
```

The original `sh scripts/verify_service.sh` groups the same two entries.
Each uses a fresh database and private configuration. The verifier resolves
registered base digests and builds the approved workloads from local sources.
Preserve diagnostic resources and first failures. No earlier run directory
is required. Use `sh scripts/local_delivery.sh demo` for normal unseeded
agent startup and `sh scripts/local_delivery.sh lifecycle` for timed faults.
For a known observer loss, read the [startup diagnostics and cleanup limits](../api/SERVICES.md#local-lifecycle-guards-after-m3s)
before starting a replacement.

Generated configs are ignored/private under .local/api-dev/<run-id>. The agent
entrypoint used by the verifier is:

```sh
.local/api-venv/bin/python -m service_agent.main --config <private-agent-config>
```

Use a **fresh provisioned environment** for acceptance. Existing completed runs
have already torn down their test containers;they are not restart candidates.
The private file contains url,token,deployment,image. Optional evidence_log and
execution_log record sanitized events/command status. Do not put credentials
in URL,CLI arguments,public logs or repository files. Stop the foreground agent
with Ctrl-C;this only stops observation,not its Service container. The API then
shows stale/UNKNOWN and retains capacity. An ordinary owner requests stop through the API and waits for complete proof.
For a live original container whose completed-deployment lease naturally expired,
launch a new agent without private initial_assignments;startup inventory verifies
the pinned original identity and obtains a new epoch/token. A real EXITED original
can likewise be observed,but never releases itself. Unfinished/unknown operations
or unpinned legacy runtimes remain outside this bounded recovery.

The public API and precise user-visible lifecycle are [SERVICES](../api/SERVICES.md).
Private API/control provisioning must grant the restricted control DB role
SELECT on service_runtimes for Job admission and SELECT/INSERT/UPDATE on Service
state/event/request/operation tables plus required sequence usage;ordinary
submission role gains no Service table rights. Apply additive migrations006/007
with the existing api.migrate entrypoint against an explicit fresh researchdock
DB. Existing migration checksums remain unchanged.

## Fixed HTTP image and access

Build context is services/http_example;Dockerfile accepts BASE_IMAGE only from
trusted operator configuration. Record its actual immutable resolved image ID.
The image runs as10001:10001,read-only,capabilities dropped,no host mounts,
PID/CPU/memory caps,one owned bridge and host port bound127.0.0.1 only.

The ordinary user accesses only GET /services/{id}/http through the authenticated
API. Raw loopback ports are operator-private;this is not a public gateway.
/healthz is a fixed real probe path. Public configuration is allowlisted synthetic
message only. No arbitrary image,command,probe URL,port or host path selection.

## Test-only fixtures and proof

No fault endpoint exists in the public API. A private fixture_dir enables exact
runtime-scoped gates before_start,before_probe_1/2 (or later numbered probe),and
before_cleanup,with .hold/.reached/.release marker files. Scoped fail_logs and
fail_inspect markers test independent uncertainty;without fixture_dir they have
no effect. SIGUSR1/SIGUSR2 on the fixed container induce503/recovery;SIGTERM
provides an unexpected exit0 fixture. These are verifier actions,not user controls.

API-issued initial_assignments are optional private bootstrap data used to put
gates in place before the first probe. They confer no authority after their
server lease expires. Normal production startup uses no such bootstrap.

Stop sequence:serialize/drain earlier IO,inspect/stop owned container,capture
exit logs,report exit for independent API inspection,remove exact owned container
and network,report drained/absence proof,then API rechecks generation and commits
unique release. A missing Docker response is not absence. Deliberate UNKNOWN
negative cases retain their DB allocation even if verifier teardown later stops
the container;teardown is not product reconciliation or successful STOP.


## Restart acceptance

From repository root:`sh scripts/verify_service_restart.sh` runs the completed-v1
restart paths and conservative refusals in separate fresh isolated databases.
The new process is given no old ownership assignment/token;API inventory and
audited recovery grant its new epoch. First probes never refresh old evidence
by lease renewal alone. Current-epoch two-probe readiness is required. Original
Service/runtime/container/deploy history and allocation are retained,then owner
STOP supplies independent exit,drain and absence proofs before release.
This entry's implementation/execution status is recorded in Phase03S,not inferred
from this README. Update/rollback/UI/phase load/demo are not included.

## Healthy fixed v1→v2 update

From the repository root:`sh scripts/verify_service_update.sh` provisions a fresh
isolated DB and both trusted cached-base image builds,then uses real owner API,
agent,Docker/HTTP probes and an unrelated queued Job. It holds old cleanup and
new-probe windows with exact-runtime private gates;it never rewrites leases or
operation deadlines. resource-curve.json is a committed allocation ledger under
the node lock,not a polling peak estimate. The matrix ends with normal v2 STOP
and zero held Service resources. Execution results belong in phase evidence.

Service operator configuration optionally adds images:{v1:<immutable-ID>,v2:
<distinct-immutable-ID>};legacy image remains the same v1 ID. Owners cannot
choose arbitrary images. New revisions persist version/image/configuration;
assignment to clean the old runtime retains its old revision identity even
after desired changes. Accepted UPDATE closes access until two fresh v2 probes.
Old resources must be proved cleaned/released before a new allocation can wait
behind Jobs and pass normal admission. No overlap or transferred resource slot.

Provision additive009 with unchanged001–008 and grant the control role SELECT,
INSERT on service_revisions,not UPDATE/DELETE. Existing Service control table
and sequence grants remain. v2 uses services/http_example_v2 as a separate fixed
build context;v1 source is preserved. Rollback,failed-update acceptance and
agent restart during/after UPDATE remain outside the accepted v1 recovery rule.

## Owner previous-stable rollback

Root:`sh scripts/verify_service_rollback.sh` serially checks two fresh isolated
environments. First,a real failed v2 with chain(v1,null)receives409
NO_PREVIOUS_STABLE and retains its allocation until the original explicit STOP
path. Second,a healthy successful v2 with(v2,v1)uses owner rollback to freeze
the immutable v1 revision/image/configuration,clean v2,re-enter Job/capacity
admission,and create a new v1 runtime/container. One good probe still denies
access;two restore the saved response and swap stable to(v1,v2). Final STOP
releases exactly. Same-key replay cannot select the now-different previous again.

Provision additive010 with unchanged001–009;no new credentials/table grants are
introduced. This is stop-first with bounded downtime,not image/data rollback
automation or generic operation recovery. ADR-015 still excludes ROLLBACK
takeover. Its actual acceptance and uncovered states belong in Phase03S evidence.
