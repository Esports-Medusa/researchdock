# Independent M3S Demo/runbook verification — 2026-12-04

Result: **core Demo/runbook reproduction ACCEPTED within the explicitly verified scope below**. Independent reviewer:
`/root/matrix_stage_tester`, acting as stage_tester; no custom-agent
configuration claimed. This reviewer did not author the Demo implementation.

## Review and execution roles

The reviewer read the user request,Demo/runbook,Python wrapper,browser script,
Service contract and accepted stage matrix. Static review found the core
Service UI and Job API-fixture boundary explicit. No new product behavior is
introduced. Optional failure/restart extensions remain separate historical
coverage, not claimed newly demonstrated by the core.

Two exact escalated calls from this sub-agent to
`.local/api-venv/bin/python scripts/demo_m3s.py` waited168 and154 seconds,
respectively,then were interrupted without returned process session or exit.
No run was found attributable to either call. These are uncertain tool outcomes,
not confirmed permission denials or product/test failures. The sub-agent stopped
opening new executions. Main-session tool transport is used for the actual
script execution; this reviewer independently inspects the resulting raw
execution,exit provenance,screenshots and document consistency. Roles must not
be reported as this sub-agent independently starting the final process.

Initial freeze96 files is `/tmp/m3s-demo-stage-freeze.json`, including Demo/
runbook and executable sources. The final source audit distinguishes expected
acceptance-status document edits from changes in invoked code.

## Preserved first real execution and repair — 2026-12-04

Main-session transport executed the exact core Demo entry,session55120,
direct exit1: `researchdock-api-20261204T003025-f8a239bb`. Raw results show
5 PASS/1 FAIL/2 NOT_RUN,including successful teardown. Fresh-demo fixture
initialization reinstalled service_update_ledger.sql after inherited
UpdateRun.migration had already installed it; PostgreSQL rejected duplicate
service_update_curve. No UI interaction was reached. This is a Demo harness
defect,not a product lifecycle failure or environment denial.

The reviewer independently checked the inherited migration and repair:
only duplicate ledger execution is removed from DemoRun.fixtures; production
code and the ledger contract remain unchanged. Original failed record is
preserved. Repaired freeze is /tmp/m3s-demo-stage-freeze-repair1.json.
A fresh complete Demo execution is required; no partial first run is signed off.

## Actual repaired reproduction

Exact repository-root command:
`.local/api-venv/bin/python scripts/demo_m3s.py`.
Main-session transport obtained session22225 and directly reported exit0;
`runs/researchdock-api-20261204T003130-60f32d46`,8 PASS/0 FAIL/0 NOT_RUN.
This was a fresh complete run after the minimal harness repair. It is not an
independent sub-agent process launch; the independent role is explicit here.
The reviewer selected/checked the frozen procedure,independently executed CLI
parameter checks,and reviewed actual raw browser/Engine/DB/Worker evidence and
images. No historical UI36 execution is substituted for this new browser run.

Installed real headless Chrome158.0.8127.91 completed5 browser assertions and
produced5 screenshots. Real page operations are runtime login,DEPLOY,owner HTTP
reads,STOP and DELETE;two Job submissions,ordinary Worker claims/execution and
four owner downloads are explicitly API fixtures,not Job-page clicks. Polling
shows distinct desired/observed/health/current/history fields. Actual owner
root returns v1/service-a;pending and stopped entry reads return503.

Independent raw inspection found every fixture step successful. Small Job
completes while the Service holds1CPU/256MiB;real next claim returns no assignment
and reader reason is NODE_CAPACITY. STOP acceptance event13 retains capacity;
EXIT_VERIFIED19,command completion20,drain21 precede RELEASED22. Ordered ledger
seq4/txid789 records zero holdings after release;waiting Job claimseq5/txid790
then reserves2CPU/256MiB and finally completes. Peak platform reservation is
2CPU/512MiB;final0CPU/0MiB,held runtime0. DELETE produces retained owner history
and CLEANUP_CONFIRMED24. No Service container/network remains before teardown;
final teardown confirms no active deployment-owned container. Stopped diagnostic
DB/artifacts are retained;this is not a claim that all local evidence was deleted.

Four actual artifact-download hashes match the corresponding persisted bytes
and API result hashes. Both synthetic JSON groups match count2,mean3,min2,max4.
The Python verifier and this independent review distinguish actual owner HTTP,
DB transaction evidence and Engine identity;API202 is never readiness proof.

## Independent visual and command checks

All5 screenshot files exist. Using view_image,the reviewer actually viewed
`demo-01-ready-service.png`,`demo-03-stop-pending.png` and
`demo-05-deleted-history.png`. The first shows healthy v1,DEPLOY SUCCEEDED,
held1CPU/256MiB,real root payload and captured logs. Pending STOP shows desired
STOPPED with retained raw RUNNING observation,effective UNKNOWN,operation RUNNING,
HTTP503 and held capacity;it correctly does not claim stopped cleanup. Final
DELETE shows DELETED,held=false/0CPU/0MiB and original successful DEPLOY/STOP/
DELETE history. These are readable and consistent with raw events. Screenshots02
and04 are retained but are not claimed independently visually inspected.

Executed CLI checks,each exit0:
- `.local/api-venv/bin/python -m api.serve --help`
- `.local/api-venv/bin/python -m service_agent.main --help`
- `.local/api-venv/bin/python -m worker.main --help`

Evidence: `runs/m3s-demo-doc-check-20261203T043340`,with command exits and
stdout/stderr. Private api.json/service-agent.json/demo-worker.json paths used
by the retained-environment instructions actually exist. Their configuration
values were not printed. Manual restart of the retained DB/API/agent/Vite/Worker
was **not executed**;those follow-up commands are code/CLI/config-path checked.
The required automated isolated initialization and full core path were actually
executed above. Optional UPDATE/ROLLBACK/failure/restart/foreign-identity
extensions were not rerun in this Demo;their separate accepted behavior remains
in the stage matrix. The spoken5–8 minute target is guidance,not a measured
presentation duration;automation adds no artificial waiting to satisfy it.

## Freeze,privacy and disposition

133-file union of independent repaired freeze and run source manifest has no
current source drift;the run's source_changed_during_run is empty. Invoked
product source is unchanged. All recorded subprocess commands exit0 and all
referenced outputs exist. Independent scan using actual private user/Worker/
agent/scoped credentials found zero matches in107 run evidence files. No values
were copied into this report. Browser trace/HAR/video are disabled.
Audit and union manifest are attached to the successful run as
stage-tester-demo-review.json and stage-tester-demo-freeze.json.

D02 can close for documented core reproduction plus this independently verified
scope. The execution-transport limitation and unexecuted manual/optional branches
remain explicit. Matrix D01 is separately accepted;overall M3S stays IN_PROGRESS,
with final overall EXIT_REVIEW and user/external review still pending. P1-09
remains USER_PENDING. No product behavior,cloud scope,commit,push or release
was introduced or authorized by this signoff.
