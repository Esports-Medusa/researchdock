# M3S first local Service slice — execution evidence

**First executable local v1 slice ACCEPTED.** The final repository entry was
independently executed with top-level exit0:20 passed,0 failed,0 not run. **Whole M3S
remains IN_PROGRESS.** This is not update/rollback/UI/general recovery or a release.
P1-09 understanding awaits the user's answers. Scope: [task](M3S_FIRST_INCREMENT.md),
[contract](../api/SERVICES.md),[independent report](M3S_STAGE_TESTER_REVIEW.md).

## Delivered implementation

- Additive migrations006/007:distinct Service intent,immutable v1 revision,
  operation history,runtime ownership/reservation,observations,idempotency/audit
  and identity/release guards. Accepted Job migrations001–005 unchanged.
- API owner/project authorization,strict v1 allowlist,asynchronous operation IDs,
  list/detail/log/operation views,authenticated fixed-path HTTP proxy,start/stop/
  delete,idempotency and generation fencing. Separate Service-agent capability;
  existing Job/reconciliation/read grants unchanged. No UPDATE/ROLLBACK stubs.
- Persistent service_agent process and isolated fixed HTTP v1 image;real bounded
  HTTP probes continue after deployment success. Runtime identity,isolation,
  resource limits and loopback access verified. API independently checks exit
  before removal,and checks resource absence before atomic exact release.
- Shared admission/diagnostic sums include all held Service reservations and
  unresolved Job attempts under the same node lock. STOP/DELETE and observation
  bypass launch queue/free-capacity gates. Job FIFO/quota/ADR-012 unchanged.
- Repeatable root entry `sh scripts/verify_service.sh`:14 lifecycle gates then
  6 queued-Job/never-claimed cleanup gates in separate fresh isolated databases.
  All code/dependency/image/context inputs are attributed in each result.

## Independent executed matrix

Run IDs below live under runs/<run-id>/results.json.

| Entry / requirement | Executed record | Result / boundary |
| --- | --- | --- |
| Final repository entry,core14 +queue6 | researchdock-api-20261201T173651-922212bb; researchdock-api-20261201T173954-d851a5a3 |20 passed,0 failed,0 not run;top-level sh exit0 directly observed;88-file freeze unchanged,62 zero-exit subprocess commands/all124 outputs |
| Independent current lifecycle matrix | researchdock-api-20261201T172653-2d693bbb |14 passed,0 failed,0 not run;13 meaningful adapter/state/evidence unit tests. Original top-level tool handle was lost;completed PASSED plus38 zero-exit subprocesses/all76 outputs verified,not an invented shell code |
| Independent queued-Job precedence / never-claimed STOP/DELETE | researchdock-api-20261201T173057-cfea971e |6 passed,0 failed,0 not run;direct entry exit0. Extra script subsequently promoted into repository entry,with final recheck below |
| Existing M3 object/scheduling permissions | researchdock-api-20261201T171123-7e8693c0 |15/15 on Service-aware query,no Service capability enabled in this isolated M3 regression |
| Existing M3 loss/admission/UNKNOWN/reconciliation/fencing | researchdock-api-20261201T173058-b249f7dc |11/11;natural lease expiry and actual Worker death,not a new host recovery claim |
| Existing M3 cancel/deadline/normal first readback | researchdock-api-20261201T171319-6c20a231 |13/13;confirmed exit,races,late exit/delayed startup retained |

Current production hashes for all three shared regressions matched the Service
snapshot independently. No unaffected full M1/M2,AI evaluation or fixed-load
suite rerun. The84-file freeze before/after first independent execution matched;
final entry promotion changes only shell/test harness/documentation,not production.
Detailed assertions/source audits are in the independent report and its run's
stage-tester-audit.json/source-freeze attachment.

## One correlated Service, deployment and runtime

Canonical final entry: runs/researchdock-api-20261201T173651-922212bb/results.json.
Service:f9e80890-57f1-4381-acb4-9c30c14de0c7.
DEPLOY:eb4cd2bf-b45e-4db3-89e4-be9f9ef350c1.
Runtime:6c792786-03fe-4041-b18e-bfd46adc4e43.
Container:010899d3e5b5a005f69a10da23a2b0fbb652461293457a39af05d5c7602f53fd.
STOP:3884f91b-12cc-4bfe-9644-a4f2c2bef979.
Waiting Job:096f596e-ecdf-4924-b0f1-5a50f0861c14.

| DB time (Asia/Shanghai,2026-12-01) | Actual ordered evidence |
| --- | --- |
|17:36:55.181160 | A deployment accepted;identified operation,not ready |
|17:36:55.893871 | First agent HTTP200,success1,PROBING;held second probe. API STARTING/operation RUNNING,proxy503 |
|17:36:57.539631 | Second valid probe causes DEPLOY_SUCCEEDED;owner proxy returns exact synthetic v1 JSON and runtime-linked logs |
|17:36:59.438539 →17:37:01.437327 | Same live container responds503,first failed probe then threshold2→UNHEALTHY. Historical deployment remains SUCCEEDED |
|17:37:05.613515 | Two actual recovery probes restore current health;no new deploy |
|17:37:05.821954 | STOP accepted while Service1CPU/256MiB blocks otherwise eligible2CPU Job. Route immediately disabled;reservation retained |
|17:37:07.776168 | Prior commands drained;STOP progresses despite queued Job. New-generation evidence follows old raw RUNNING sample |
|17:37:08.149224 | API independently verifies exact stopped container before removal |
|17:37:08.366995 | Final command-drained acknowledgment after owned container/network removal |
|17:37:08.422298 | Record exact RELEASED under node lock after verified absence;STOP succeeds. Subsequent claim waits for this transaction commit |
|17:37:08.690792 | Same node lock admits waiting Job;normal Worker completes SUCCEEDED. Old Service proxy503 |

Agent sampled/probe times,Engine start/finish and DB receipt/event timestamps are
separate in raw evidence. The table converts DB event times from UTC to+08:00;
these are event times,not directly measured commit timestamps. No Mac/Engine
subtraction. Fixture gates expose first/second probes and pre-cleanup boundaries;
fixture GET / only checks server readiness,not the counted health window. Signals
induce actual health503/recovery without replacing the container. Real user/API
requests,independent agent process,HTTP probes and Docker actions are identified
separately. No UI/browser Service acceptance is claimed.

## Boundary coverage and remaining work

Observed in first slice:two-user/capability denials on the same operable object,
concurrent same-key deployment/stop,conflicting actions,one runtime/reservation/
release,new runtime on explicit restart,delete/tombstone/no-op mappings,durable
cleanup beyond freshness/lease windows,created-but-not-started supersession and
old-publication409,log snapshot failure,private observation-uncertainty fixture,
identity mismatch guard,startup30s failure followed by late healthy/no promotion,
actual unexpected exit0,no automatic restart,unrelated live Job preservation,
bidirectional budget blocking,queued-Job precedence,natural observer death/expiry.

Known limits:the supersession fixture pauses before Docker start,not every
possible in-flight Engine interleaving. Unknown external command outcomes stay
quarantined;no blanket exactly-once or arbitrary delayed-command proof. Engine
uncertainty is an explicit private observation fault,not physical network loss.
Successful cleanup does not certify every induced stop-timeout failure branch.
Full agent restart inventory,update/previous-stable rollback and failure matrix,
Service UI,whole-phase repeatable workload and demo remain later M3S gates.

Normal confirmed-cleanup paths release capacity. The core suite intentionally
ends with **one UNKNOWN Service reservation(1CPU/256MiB)** in its isolated DB.
Verifier teardown stops/removes that owned container but does not impersonate
product reconciliation or clear its allocation. The queue supplement ends with
zero held Service reservations. Do not summarize the entire core as final-zero.
Existing UI DB/runs and unrelated resources are preserved;no prune/global reset.

## First failures and corrections retained

| Record suffix | Actual outcome / correction |
| --- | --- |
|165425-fe0ac1d7 |4 pass,1 environment blocked,1 not run. BuildKit Python-digest metadata resolution timed out at120s. Reuse inspected accepted local Python-containing image as explicitly recorded build base;no new dependency download/global builder change |
|165648-4fc025c6 |5 pass,1 fail. Agent event method argument conflicted with report kind;minimal event parameter rename |
|165849-1a6f0eaf |5 pass,1 fail. Internal bridge lacked usable host publication;use owned ordinary bridge with strict127.0.0.1 binding,fixed trusted HTTP template |
|170039-7828932c | First complete6/6 smoke;not certification of subsequently extended verifier |
|170541-2bba62c4 | Main extended14/14 before final Pending/log-period/evidence refinements;preserved snapshot,not substituted for independent final run |
|171205-dfb6fc3f | Loss regression bootstrap selected normal short image,so Worker completed before loss injection;restore existing timeout/unreachable fixture semantics |
|172654-b302201a | Concurrent new-DB IPAM selection collided;retain network-create error and rerun setup serially. No existing network removed |

Ownership lease_token fields were initially captured by the verifier. Their
original result files are retained in private mode0600 local config directories;
public evidence copies redact only those fields and carry ownership-redaction-
note.json. A dedicated redaction test and actual final field scan confirm no
ownership/Bearer credentials in evidence. Nonsecret failure facts remain intact.
The old M3 report HTTP disconnect stays not reproduced/root unknown;none of these
repairs is claimed as its cause/cure. No commit,push,release or P1-09 signoff.


## Final reproducibility/source audit

The independent final root entry sequentially executes the same lifecycle code
and the promoted queue supplement. No application change occurred during review.
Final source manifest and stage-tester-final-entry-audit.json are retained in
the canonical core directory;the supplementary record has its own source/image
attribution. Final core uses Python3.13.12 on host,inspected Linux/arm64 Service
image/nonroot10001:10001 and the existing dependency environment (pip check passes).
Thirteen meaningful adapter/projection/ownership-redaction unit tests pass.
No new library installation or unverified dependency resolution is claimed.

Documentation status/link updates after this run do not alter API/agent/schema/
verifier behavior;the frozen contract/task copies remain in evidence. Final
production and executable-harness hashes remain identical. Earlier independent
records are preserved,including the tool-handle limitation now superseded for
entry exit-code evidence by this final directly observed exit0.
