# Independent healthy v1→v2 update acceptance — 2026-12-02

**Healthy fixed local update accepted within this slice.** Independent update9,
current original Service20 and bounded restart17 all passed:46 PASSED,0 FAILED,
0 NOT_RUN across three serial root entries. Each top-level exit0 was directly
observed. This does not accept failed-update/rollback/version-operation recovery,
Service UI or whole M3S. M3S stays IN_PROGRESS;P1-09 awaits the user.

## Review, execution and attribution

Read AGENTS,Service fixed-update contract,ADR-014,Phase03S,restart closure and
M3S_UPDATE_INCREMENT. No static blocker to this healthy slice was found before
execution. Reviewed UPDATE phase separation,runtime-revision assignments,closed
entry,old cleanup proof,new Job-FIFO/resource claim and two-probe promotion.
The tester did not modify any frozen source,install dependencies,adjust clocks/
leases,prune resources,delegate again or run suites concurrently.

The114-file source/contract freeze matched before/after all five fresh run
records. Every mapped source hash matches current files;all in-run source drift
arrays are empty. Full manifests copied into each actual run as
stage-tester-source-freeze.json. Independent aggregate proof is
runs/researchdock-api-20261202T202708-3a91a67d/stage-tester-update-audit.json.
All155 recorded subprocess commands exited0;all310 stdout/stderr references
exist. The isolated test-trigger curve is part of the actual update evidence,
not an implementation claim about production metrics.

| Actual root command | Direct exit | Actual record under runs/ | Passed/failed/not run |
| --- | --- | --- | --- |
| sh scripts/verify_service_update.sh |0(session33684) | researchdock-api-20261202T202708-3a91a67d |9/0/0 |
| sh scripts/verify_service.sh |0(session73429) | researchdock-api-20261202T202820-37fb0ead;researchdock-api-20261202T203134-1296687b |14+6/0/0 |
| sh scripts/verify_service_restart.sh |0(session82460) | researchdock-api-20261202T204750-dc140388;researchdock-api-20261202T205115-662632ac |10+7/0/0 |

First two suites completed before starting the next one;no parallel IPAM/test
contention was introduced. An execution-tool approval wait before restart was
reported,not mistaken for an application failure or grounds to launch duplicates.

## Nine update gates

| Requirement / actual gate | Result |
| --- | --- |
| Source and adapter units | PASSED |
| Isolated PostgreSQL | PASSED |
| Revision schema and committed allocation ledger | PASSED |
| Distinct fixed v1/v2 images and API | PASSED |
| Healthy owner v1 and genuinely queued capacity-blocked Job | PASSED |
| Owner update,identity controls,idempotent replay/conflict and closed entry | PASSED |
| Old cleanup,FIFO,new runtime and first v2 probe | PASSED |
| Second v2 probe,promotion,history,normal stop and capacity curve | PASSED |
| Owned cleanup and retained evidence | PASSED |

## Same-Service identities and observed API points

Service3d8665b9-276b-4b4f-8ee2-17d1e38474fc;
original DEPLOY8f17200c-cbac-4363-9e63-79cde66b6d4f;
UPDATEefa556c2-caf8-4bd4-91fa-fb0eb80fa060.

| Identity | v1 | v2 |
| --- | --- | --- |
| Runtime |6faccac9-b734-4535-adf5-a771e095634f |00df9132-8845-40d9-911b-4b733e5b0a8f |
| Actual CID |f8b44b3aa9f0473a1bcd5bca5fc3868e253cae2c5781405f5a6c7a2aa2051935 |5be715571d98320a8f6ed171b85f4351e125561446d21af756950439a93fdebd |
| Immutable image |sha256:de8678a04c8b984b58bb867f1fa6b085131c8eab4f9631bb6df2a18f23c25d71 |sha256:fb00c78f9c630f267b663edbd2298091b874bd23061aa7824e41d51d0a4bc23b |

Both nonroot image identities are actually built/inspected;the request selects
only allowlisted version/configuration. All following reads are normal owner
API requests,not direct upstream responses substituted for controlled access.

| Snapshot | Desired / observed | Owner entry | Capacity and operation proof |
| --- | --- | --- | --- |
| Before update |v1/v1 |200 exact v1/service-a payload | Original DEPLOY SUCCEEDED,one held v1 runtime,two good probes |
| Request accepted |v2/v1 |503 | UPDATE CLEANING_OLD,old reservation held,old generation cannot reopen route |
| Old cleaned;Job waits ahead |v2/retained old v1 raw |503 | No held Service runtime;UPDATE PENDING/WAITING_CAPACITY and WAITING_JOB_QUEUE;old raw snapshot is not readiness |
| First new valid probe |v2/v2/new runtime |503 | UPDATE RUNNING/STARTING_NEW,success count1,exactly one new reservation |
| Update complete |v2/v2 |200 exact v2/service-b payload | Same UPDATE SUCCEEDED/COMPLETE,success count2;stable pointers(v2,v1),old DEPLOY still SUCCEEDED |
| Final normal STOP |v2/v2 retained raw |503 | STOPPED,held=false;both runtimes released once,old resources already absent |

B requests are rejected404 on the same healthy operable object before owner
success;Worker/reader/reconcile/missing credential401. After initial accepted
update,two concurrent same-key replays and later post-success replay return the
same operation with applied=false;operation/runtime counts stay unchanged.
Different key while active409 and same-key changed body409. Old-generation
reports are delivered before/after completion and rejected409. These are actual
replay races after acceptance,not proof of every possible simultaneous first-
creation interleaving. No new actor rights are inferred.

## Capacity, FIFO and Docker-time cross-check

resource-curve.json contains six committed records under the same node lock,
with seq/txid/source identity. Node reservations are observed exactly,not a
sampling peak;these values are reserved budgets,not measured hardware utilization.

| Committed transition | Held Services | Node CPU/MiB |
| --- | --- | --- |
| v1 reservation |1 |1/256 |
| v1 confirmed cleanup/release |0 |0/0 |
| Earlier queued Job claims |0 |2/256 |
| Job terminal release |0 |0/0 |
| Fresh v2 reservation after FIFO/resource checks |1 |1/256 |
| v2 final STOP cleanup/release |0 |0/0 |

Old RELEASED event precedes new RESERVED;the intermediate Job
bcdc0372-848f-4122-9a02-3e3210d9487b actually executes successfully. A mere
transfer/relabel of the old slot could not produce the observed zero-Service
WAITING_JOB_QUEUE point and independent Job claim/release between runtime IDs.
Peak reservations:one held Service,2CPU/256MiB node. Final normal update case0.

Independent same-Engine StartedAt/FinishedAt evidence from API-verified exits,
agent observations and Job Docker inspect:

| Workload | Engine start UTC | Engine finish UTC |
| --- | --- | --- |
| v1 |12:27:18.388949003 |12:27:24.498472881 |
| Intervening2CPU Job |12:27:25.646486382 |12:27:25.97206934 |
| v2 |12:27:29.124192467 |12:27:32.992652510 |

The complete three intervals do not overlap:actual Service execution peak1,
node execution-budget peak2CPU/256MiB for this envelope. No double-live Service
or surge reservation occurred. Engine intervals are compared only within that
Engine;DB reservation/audit times are separate,not cross-clock subtractions.
DB seq/event ordering is not a claim of directly measured commit timestamps.

## Affected regressions and limitations

Both current Service and restart entries were rerun because revision assignment,
observations,agent flow and additive009 changed. Original20 covers v1 health,
permissions,conflicts,stop/delete,late-health,unknown retention,logs,cleanup
isolation and mixed Job capacity. Restart17 covers completed pinned v1 adoption,
new process/two fresh probes,offline exit,epoch/replay/races and conservative
refusal. This is current execution,not blanket reuse of old passing results.
Existing Job scheduler/Worker algorithms were unchanged;unrelated full M1/M2
suites were not rerun.

Update case ends held0;original core20 deliberately retains one UNKNOWN record;
queue supplement held0;each restart/refusal suite deliberately retains one1CPU/
256MiB quarantine. Verifier-owned teardown is not product reconciliation. These
separate isolated DBs/evidence remain retained;do not sum them as one live node.

The main-session first164031-69710625 trigger failure remains preserved. Its DB
diagnostic identifies a test-only polymorphic-record field error rolling back
release;current nested table-specific trigger branches were read and actual
curve now executes. Earlier sandbox failure and main smoke remain distinct;
the tester did not relabel them as independent passes or erase original records.

Acceptance is only healthy fixed local v1→v2,with measured no-surge switching and
current affected regressions. Failed v2 update,explicit rollback,failure isolation
specific to version replacement,agent interruption during UPDATE,legacy populated-
DB upgrade coverage,UI,phase load/demo and arbitrary timing/race schedules are not
certified. Prior HTTP/DB incidents did not invalidate this actual pass,but neither
this pass nor extra diagnostics establishes their root causes were cured.
M3S IN_PROGRESS;P1-09 remains pending. No commit,push,release or next feature.
