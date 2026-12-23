# Current status

Updated 2026-12-23 (Asia/Shanghai). This section supersedes the dated notes below. Use [AGENTS](../AGENTS.md) to resume. Follow [PLAN](PLAN.md) for scope and [ADRs](DECISIONS.md) for decisions.

## Handoff and authorization

**Local reliability and reproducible delivery passed targeted technical acceptance on 2026-12-23.** On 2026-12-23 the user accepted the handoff and authorized the full local A–D batch, including implementation, isolated testing, independent review and documentation. This is a workflow change under [ADR-016](DECISIONS.md#adr-016). It does not renumber milestones. The last accepted engineering milestone is [local single-node M3S](M3S_EXIT_REVIEW.md#formal-engineering-signoff--2026-12-08). The user subsequently authorized grouped commits, GitHub source synchronization, local reliability follow-up and M4 assessment. Provider selection and a spending limit remain open. No hosted release or deployment is claimed.

| Track | Current disposition | Authoritative evidence or task |
| --- | --- | --- |
| M0 and learning | Partial. P1-09 requires the user's own reviewed Q1–Q3. This remains a learning and candidate prerequisite, separate from engineering acceptance. | [Phase 01](phases/PHASE_01.md), [questions](PLAN.md#p1-09-conceptual-review-rules-and-deferred-details) |
| Candidate evaluation | Deferred. Drafts exist. No validated freeze, comparison or winner. | [Inventory](../benchmarks/PREPARATION.md), [results](ai-evaluation/RESULTS.md) |
| M1 and M2 | Local engineering accepted on their recorded snapshots. Statistics container, durable submission, independent execution and owner readback. | [M1](M1_ACCEPTANCE.md), [Phase 02](phases/PHASE_02.md), [M2](M2_ACCEPTANCE.md) |
| M3 | Local Job reliability, scoped permissions, polling UI and measured workload accepted. Manual retry is restricted by ADR-012. | [Phase 03](phases/PHASE_03.md), [matrix](M3_TEST_MATRIX.md), [exit](M3_EXIT_REVIEW.md) |
| M3S | Formally closed 2026-12-08. Permissions, three fixed mixed rounds and core demo are included. Restart adoption is restricted to ADR-015. | [Phase 03S](phases/PHASE_03S.md), [matrix and recovery limits](M3S_TEST_MATRIX.md#recovery-window-inventory--deliberately-bounded), [signoff](M3S_EXIT_REVIEW.md#formal-engineering-signoff--2026-12-08) |
| M4–M7 | The [M4 assessment](M4_ASSESSMENT.md) compares three regions and spending ceilings. Implementation awaits explicit provider, region and budget approval. M5–M7 remain unstarted. No CI/CD, IaC deployment, alert or restore acceptance. | [Dependencies](PLAN.md#milestones-and-dependencies) |

Start with the [implemented architecture and verification entries](../README.md#local-platform), [operator runbook](M3S_RUNBOOK.md), [study index](M3S_EXIT_REVIEW.md#m3m3s-code-reading-index), [environment](ENVIRONMENT.md) and [audit record](DEVELOPMENT_LOG.md#dl-20261222-001). Archived stage status labels apply at their execution dates. Raw records stay local under [runs](../runs/README.md).

## Open risks and local batch

Use the [local entry points](../scripts/local_delivery.sh), [operator runbook](M3S_RUNBOOK.md#reproduce-safely-from-a-clean-isolated-starting-point),
[coverage and exercise](M3S_TEST_MATRIX.md#post-signoff-local-regression) and
[execution record](DEVELOPMENT_LOG.md#dl-20261223-001). The final export passed the quick suite and seven local integrations. The observer-loss test deliberately retained one UNKNOWN reservation in its stopped database. The [identity and proof regression](DEVELOPMENT_LOG.md#dl-20261223-003) adds two fault checks. Update the API and agent together for the [creation handshake](../api/SERVICES.md#creation-identity-and-cleanup-proof-timeout).
The historical signoff applies to its original snapshot.

- **Verification.** Product tests now have [independent synthetic inputs](../tests/fixtures/statistics/). Publication faults require evidence that the injected step ran. Optimized Python is rejected before verification. Local checks validate container ownership and exit, scope inventories and separate teardown from authoritative release.
- **Lifecycle.** [Guard details](../api/SERVICES.md#local-lifecycle-guards-after-m3s) cover credential separation, stable revision history, stale probes, cleanup authority and explicit startup diagnostics. The proof buffer is volatile. A failed or superseded agent cannot assume permission to release. ADR-015 still governs adoption. The [earlier transport and DB incidents](M3S_FAILURE_DIAGNOSIS.md) and the new interrupted lifecycle poll remain unexplained. A lost or superseded CREATE confirmation can leave the runtime quarantined.
- **Delivery.** The fresh ARM64 source export uses host tools and verified local base images. Browser Service actions and explicit Job API fixtures are separate. No hosted runner, uncached registry, other platform, arbitrary crash recovery or release certification is implied.
- **Follow-up.** Measure list/sync cost before optimizing inactive rows. Review the older standalone M3 Job load and UI harnesses before reusing them, particularly sentinel cleanup by name and process-stop failures. Retained diagnostic databases, volumes, networks, build caches and private configs consume local space. Inventory separately before any authorized removal. No current local requirement calls for a Wuying workspace.
- **Git checkpoint.** GitHub main was verified at `c4967d9` after the first six commits. The published [inventory](../benchmarks/PREPARATION.md) excludes local benchmark drafts. Keep raw evidence, private files and generated artifacts local. See the [publication review](DEVELOPMENT_LOG.md#dl-20261223-002).

## Historical status archive

<details>
<summary>Superseded entries through 2026-12-08, retained for provenance only</summary>

Updated: 2026-12-08 (Asia/Shanghai, UTC+08:00).

### Observed

- The dedicated directory was empty and outside a Git repository. Local Git initialization succeeded after sandbox approval. The GitHub repository at https://github.com/Esports-Medusa/researchdock is configured as origin and is now Public after a full-history review and explicit user acceptance of the historical commit email exposure. See [ADR-006](DECISIONS.md#adr-006) for the visibility decision, verified on 2026-10-30; remote metadata was not rechecked in this planning-only session. The first safe push to main is verified; local main tracks origin/main. See the synchronization evidence in DEVELOPMENT_LOG.
- Required documents and reserved directories have been created. Initialization is part of M0, not completion of M0, M1, or Phase 01.
- Read-only tool checks are recorded in [ENVIRONMENT](ENVIRONMENT.md); initialization validation is recorded in [DEVELOPMENT_LOG](DEVELOPMENT_LOG.md).
- Product scope revised under [ADR-007](DECISIONS.md#adr-007): internal self-service platform with Jobs and bounded stateless Services. This is an accepted target, not delivered functionality. M3S is inserted without renumbering M0–M7; original evidence is retained.
- The earlier planning changes are preserved. This session added unexecuted benchmark preparation drafts and renewed environment inspection under explicit user authorization. No staging, commit, push, dependency installation, candidate execution or business implementation was performed. Git state verification is currently blocked by developer-tool access; no clean-worktree claim is made.
- On 2026-11-02, renewed checks still found Git/Python launcher failures and no Docker CLI at checked locations. Added a read-only [Terminal diagnostic script](../scripts/diagnose_local.sh), validated shell syntax/help/argument handling, and reviewed the existing statistics seed without promoting evaluation code. No task/container loop has executed. See [current environment evidence](ENVIRONMENT.md#recheck--2026-11-02t0912310800).
- On 2026-11-06, the user supplied successful local Terminal Docker hello-world evidence; the agent session still cannot execute Git/Python/Docker. Implemented the standalone [statistics task and runbook](../tasks/statistics/README.md), Dockerfile and unified host/container acceptance runner. These are implemented but Not run, apart from shell/static checks; no task gate is marked passed.

### Planned / Unverified

| Area | Current fact |
| --- | --- |
| M0 | Partial: local container baseline now evidenced; P1-09 understanding/workflow completion still pending; agent access remains limited |
| AI evaluation | Candidate evaluation Not run; public seeds/fixtures and private reference/evaluator drafts prepared; self-checks Blocked, no freeze manifest. See [inventory](../benchmarks/PREPARATION.md) |
| M1 | Engineering accepted: P1-06/P1-07 passed in user Terminal run `local-20261106T155334-e8fada40`; P1-08 evidence closure complete. See [acceptance](M1_ACCEPTANCE.md). Phase 01 learning/model evaluation remain incomplete |
| M2 | Engineering accepted for the local single-node snapshot: submit/claim/run/log/download and original transaction/attempt/artifact gates; [consolidated evidence](M2_ACCEPTANCE.md) |
| M3 | **Engineering ACCEPTED, bounded local single-node scope**: all required gates linked in [stage matrix](M3_TEST_MATRIX.md); fresh same-Job visible Chrome demo8/8 +7 browser assertions and current cancellation/deadline regression13/13 passed. [Final exit review](M3_EXIT_REVIEW.md). No release or human-understanding acceptance inferred |
| M3S | **Engineering ACCEPTED**, formally closed on 2026-12-08 for the bounded local single-node scope. [Formal signoff](M3S_EXIT_REVIEW.md#formal-engineering-signoff--2026-12-08). P1-09 remains USER_PENDING. |
| M4–M7 | Not started; no cloud resources, deployment, CI, monitoring or release |
| Primary model | Provisional workflow only; no winner or comparative evidence |

### Blockers and unknowns

M1, P2-01 and the original submission/query slice have user Terminal acceptance.
The reviewed API run matched all nine pre-edit source hashes; its API-process
restart evidence does not establish database restart recovery. The user run
`researchdock-api-20261110T202610-601fb998` passed all eleven Worker gates;
29 pre-readback hashes matched. The earlier image-name failure is retained.
The readback run `researchdock-api-20261110T204625-b34ef7ce` then passed eleven
gates and matched all 34 pre-cancellation source hashes, closing original M2
engineering conditions. This remains local single-node acceptance. New M3
cancellation code/migration passed eleven user Terminal gates; all 37 recorded source hashes match the review baseline. See [acceptance](M3_CANCELLATION_ACCEPTANCE.md).
Agent Git execution still fails through the developer-tools launcher; known
Python/Docker restrictions were not repeatedly probed. No clean-worktree claim.
See [Worker runbook](../worker/README.md) and [environment evidence](ENVIRONMENT.md).
Model comparison is deferred and P1-09 understanding remains pending.

### Next actions, in dependency order

2026-12-08 current disposition: M3S engineering is formally closed following
user authorization, external review of the submitted evidence package, and a
local freeze integrity check. P1-09 remains in the Phase 01 learning and
candidate workflow. M4 is unstarted and separately requires explicit provider
and budget approval. The entries below record earlier dispositions.


2026-12-04 current disposition: the [overall M3S engineering exit review](M3S_EXIT_REVIEW.md)
and [independent verification](M3S_EXIT_STAGE_TESTER.md) passed. The corrected
matrix and final evidence freeze are ready for user/external final signoff.
M3S remains IN_PROGRESS and P1-09 remains USER_PENDING. M4 depends on formal M3S
closure and explicit provider/budget approval. The entries below are chronology.

2026-12-04 current disposition: **matrix and core Demo/runbook delivery accepted**.
[30-behavior matrix](M3S_TEST_MATRIX.md),[independent matrix review](M3S_MATRIX_STAGE_TESTER.md),
[real Demo verification and scope](M3S_DEMO_STAGE_TESTER.md). This-turn static
source/evidence audit exits0;historical runtime groups are not summed. New real
Chrome core Demo003130-60f32d46 passes8/0/0,exit0,5 browser assertions,final held0.
Root transport executes;independent reviewer checks raw evidence/images/CLI.
Initial DuplicateTable harness failure is preserved,only test fixture repaired.
Manual retained-environment restart/optional demos not rerun. Next is overall
M3S exit review and user/external review;stop after this delivery increment.
M3S IN_PROGRESS;P1-09 USER_PENDING. Earlier entries retain historical scope.

2026-12-03 current disposition: **fixed Service small workload independently
accepted**. [Protocol and results](M3S_LOAD_ACCEPTANCE.md),[tester](M3S_LOAD_STAGE_TESTER.md).
Three isolated rounds plus queue regression pass33/0/0,four direct exits0;
117 frozen files unchanged. Each round reconciles1/2/1/2/2/4 Service/operations/
runtime/Jobs/attempts/artifacts,peak2CPU/512MiB,final0,unexpected HTTP errors0.
Service image IDs differ but actual RootFS/runtime Config match; exact metadata
cause remains unverified. Next is phase test matrix and demo/runbook,not started
in this increment. M3S IN_PROGRESS;P1-09 awaits the user. Earlier entries below
retain their chronological scope.

2026-12-03 current disposition: **Service permissions independently accepted**.
[Matrix](M3S_PERMISSIONS_ACCEPTANCE.md),[tester](M3S_PERMISSIONS_STAGE_TESTER.md).
Final permissions11 + core14 + queue6 pass31/0/0; two direct entry exits0,
131-file code freeze unchanged. Historical restart17 is reused with verified
product-path compatibility, not newly rerun. First invalid asynchronous-log
assertion and sandbox/tool blockers are preserved. Next is Service fixed bounded
workload, followed by phase matrix/demo/runbook. M3S IN_PROGRESS;P1-09 pending.
Earlier next-action entries below retain their historical scope.

2026-12-03 current disposition: **minimum Service polling UI independently
accepted**. [UI evidence](M3S_UI_ACCEPTANCE.md),[tester](M3S_UI_STAGE_TESTER.md).
Final ServiceUI8 + Service20 + original Job/readerUI8 passed36/0/0,three direct
shell exits0,final145-file source freeze unchanged. Preserved earlier wrapper
source-guard exit1 is superseded only by the final re-execution. Historical66
and later21 are not added as current executions. The phase-required next work
remains permissions consolidation,Service fixed workload and phase demo/matrix;
no particular version-interruption window was found as a UI prerequisite.
M3S IN_PROGRESS;P1-09 awaits the user. The earlier entries below are chronology,
not a claim that the now-accepted minimum Service UI remains missing.


2026-12-03 current increment:an **accepted ROLLBACK startup-health failure** is
independently accepted. [Evidence](M3S_ROLLBACK_FAILURE_ACCEPTANCE.md),
[independent execution](M3S_ROLLBACK_FAILURE_STAGE_TESTER.md).
Pre-run search81 API records found no such operation;old66's409 refusal created
none. New restored-v1 actual503 persists until natural deadline→same ROLLBACK
FAILED/ROLLBACK_FAILED. Stable/config stays(v2,v1),owner entry503;late actual
healthy reports and original-key replay cannot revive it. Failed runtime stays
held until explicit owner STOP proof releases0. New failure11+positive10 pass
21/0/0,both entry exit0. Production unchanged;prior66 is historical applicable
evidence,not rerun. The changed positive test helper is actually re-executed.
Only startup503 failure closes;cleanup/uncertain-command failure,interruption,
other starts/UI/load/demo remain open and are not started here. Prior HTTP/DB
causes remain unknown;no clock/lease relaxation or reliability cure claimed.
M3S IN_PROGRESS,P1-09 pending. Earlier v1 records below retain their snapshot scope.

Current M3 local engineering work is complete. [Exit review](M3_EXIT_REVIEW.md),
[stage matrix](M3_TEST_MATRIX.md) and [fresh demo/runbook](M3_DEMO.md) close all
required local gates with bounded source-attributed evidence. M3S is now
IN_PROGRESS:the [first executable local v1 slice](M3S_FIRST_ACCEPTANCE.md) is
accepted after independent real API/agent/Docker/HTTP execution and affected Job
regressions. The root entry `sh scripts/verify_service.sh` is now implemented
and directly observed exit0,20 gates passed. Normal cleanup releases exactly;
its isolated UNKNOWN negative case deliberately retains1CPU/256MiB in the DB.
The next phase work follows [Phase03S](phases/PHASE_03S.md):fixed-version update/
previous-stable rollback and bounded inventory,then Service UI/phase evidence.
None starts automatically here;whole M3S is not closed. P1-09 remains
pending; no release/tag, deployment or generic recovery is inferred. Historical
HTTP report disconnect remains not reproduced/root unknown. Prior runtime and
missing-feature blockers below are dated history, superseded where explicitly
accepted above. Earlier fixed-load/permissions/UI evidence keeps its own scope.

Current-session correction: Git and project Python execute successfully. The
older Git/runtime access statements above are historical. Docker socket access
needed an approved outside-sandbox retry; Docker Desktop was started, and real
PostgreSQL/API/Worker execution succeeded before the fault-image BuildKit error.
P1-09 remains pending and is not a prerequisite for this engineering verification.

2026-11-26 correction: the preserved fault-image build succeeded on standalone
retry with the same desktop-linux builder, without reset/pruning or a temporary
builder. The full focused run then passed. The earlier BuildKit blocker remains
historical evidence; its underlying cause was not established by the success.

1. Discuss P1-09-Q1–Q3 with the user; concept/rule/permission tables are prepared, but understanding acceptance remains pending. Do not mark P1-09 complete before reviewed answers.
2. Prioritize P1-01 container environment confirmation: recheck CLI, engine/daemon and Compose separately, then establish an authorized usable execution target; no installation is assumed. Docker runtime acceptance stays blocked until verified.
3. Confirm actual availability and settings of at most two candidates; record evidence without exposing account details (P1-02).
4. Finish and execute draft evaluators and references, including all positive/negative controls, dependency and access isolation, before freezing hashes (P1-03). Preparation is authorized while P1-09 learning continues; understanding acceptance remains pending and is required before candidate comparison.
5. Resolve required execution prerequisites with authorization, then run isolated fresh sessions sequentially, preserving first and repair results (P1-04).
6. Score against the frozen rubric and update ADR-001; retain provisional status if evidence is insufficient (P1-05).
7. Review and integrate a minimal statistics task, then validate M1 container behavior and update evidence (P1-06–P1-08).

</details>
