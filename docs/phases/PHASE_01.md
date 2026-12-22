# Phase 01: M0 + AI selection experiment + M1

The phase ends at a reproducible minimal statistics container, not a platform. Initialization completes only part of preparation. [STATUS](../STATUS.md) is authoritative for current progress; [PLAN](../PLAN.md) owns milestone scope. Revised estimate is 32–43 active hours including learning: M0 10–13 (P1-01 8–10 plus new P1-09 2–3) + separate evaluation 6–10 + M1 16–20. The original 30–40 estimate remains in historical logs. Stable IDs P1-01–P1-08 are retained; execution order is P1-01 → P1-09 → P1-02–P1-08. Individual estimates below subdivide that total; they are assumptions.

## Checklist with stable IDs

### P1-01 — Initialize documentation and inspect environment (8–10 h, M0)

- [ ] Complete M0 preparation. **Partial:** documentation/skeleton, initial read-only inspection and GitHub setup were performed; runtime prerequisites and candidate workflow still require confirmation.
- Purpose: establish boundaries and an honest evidence trail.
- Inputs: user requirements, dedicated directory, applicable instructions and existing Git state.
- Actions: inspect safely; initialize documents and Git if appropriate; check required tools without installing; review scope/invariants and confirm the working procedure.
- Expected files: README, AGENTS, PLAN, this phase, STATUS, ADRs, ENVIRONMENT, DEVELOPMENT_LOG, evaluation docs and directory READMEs.
- Acceptance: required files/local links/static checks pass; no unsupported completion claims; remaining tool/workflow questions explicitly recorded.
- Dependencies: none; dedicated path must be confirmed.

### P1-02 — Confirm candidates and protocol (0.5–1 h, evaluation)

- [ ] Verify available AI configurations and review a common protocol.
- Purpose: make the comparison attributable and affordable.
- Inputs: actual UI/CLI model selectors/version displays and existing account access; [PROTOCOL](../ai-evaluation/PROTOCOL.md).
- Actions: capture actual model ID/alias, reasoning configuration, tool version and availability; Unknown if invisible. Choose at most A/B without buying subscriptions. Classify model vs tool+model workflow comparison; if only A exists, plan a single-candidate suitability check.
- Expected files: sanitized candidate registry in [RESULTS](../ai-evaluation/RESULTS.md), ADR-001 update if needed.
- Acceptance: configurations and restrictions explicit, budget/time/rubric agreed and no brand-based winner; no runs yet.
- Dependencies: P1-01 documentation baseline and P1-09 design walkthrough.

### P1-03 — Prepare, self-check and freeze neutral benchmarks (2–3 h, evaluation)

- [ ] Prepare B1–B3 packages, synthetic fixtures, references and independent acceptance programs.
- Purpose: ensure the fixed tests evaluate the contract before a candidate generates code.
- Inputs: [TASKS](../ai-evaluation/TASKS.md), [benchmark rules](../../benchmarks/README.md), uniform environment/dependency choices.
- Actions: implement neutral seeds; verify B1 reference CLI and permission expectations; build B2 reference API and isolated PostgreSQL setup; prove B3 defective seed fails deterministic contention and reference passes. Self-check invalid-input, permissions and concurrency tests. Keep evaluator/reference outside candidate access. Review fixtures and freeze seeds, prompts, evaluator, rubric and dependencies with SHA-256 manifest. Optional user review reduces preparer bias.
- Expected files: `benchmarks/seeds/` with task-local fixtures/contracts, reviewed freeze manifest; private references/evaluators under `.local/ai-eval-preparation/`. See the [preparation inventory](../../benchmarks/PREPARATION.md); drafts do not satisfy acceptance.
- Acceptance: reference checks actually pass; B3 negative control actually fails for the intended reason; dependency/schema isolation works; immutable pre-generation hashes recorded; no reference leaks. If prerequisites fail, mark Blocked and do not announce ready benchmarks.
- Dependencies: P1-02; authorized Docker engine for B1 self-check and PostgreSQL for B2/B3.
- Authorized preparation exception (2026-10-31): the user requested environment checks and independent benchmark preparation while learning P1-09. This permits draft preparation only; P1-09 understanding acceptance, candidate confirmation, executed reference checks and freeze remain required before model comparison. No checklist completion is implied.

### P1-04 — Run candidates sequentially in isolation (2–3 h, evaluation)

- [ ] Execute one fresh session per candidate/task with preserved first output and at most one repair.
- Purpose: gather comparable observed evidence.
- Inputs: frozen packages and configurations from P1-02/P1-03.
- Actions: copy the same read-only snapshot to `.local/ai-eval/<candidate>/<task>/<run>/`; restrict session access; run sequentially via user-selected candidate settings. Budget 20 minutes first + at most 10 minutes repair per task, identical for all; repair receives real failure output only. Preserve first code and evaluation before repair; separate dependency setup time. Capture environment blockers and leakage limitations.
- Expected files: real local `runs/<run_id>/` records, isolated sandboxes, sanitized rows in RESULTS; no fake records if not executed.
- Acceptance: timestamps, commands/exit codes, hashes, first/repair outputs, interventions and limitations present; fixed evaluator unchanged; environment failures handled symmetrically.
- Dependencies: P1-03 frozen and verified; runtime prerequisites available.

### P1-05 — Score and record a decision (1.5–3 h, evaluation)

- [ ] Compare observed results and update ADR-001.
- Purpose: choose only on the prespecified evidence.
- Inputs: frozen rubric, valid runs, intervention and visible cost records.
- Actions: report first/final scores separately, three-task equal mean, mandatory gates and limits; use >=80 plus all critical gates for suitability; <=5-point difference is near tie. Repeat only disputed tasks symmetrically if allowance permits. If evidence is insufficient or neither qualifies, retain provisional use with smaller work units and human review.
- Expected files: RESULTS summaries, ADR-001 evidence/status update, DEVELOPMENT_LOG and changed STATUS.
- Acceptance: no winner from unavailable data; costs Unknown if invisible; preparer involvement and low sample count disclosed.
- Dependencies: P1-04. A single candidate supports suitability only, not superiority.

### P1-06 — Review and integrate the minimal statistics task (6–8 h, M1)

- [x] Integrate a reviewed implementation into the project. **Engineering accepted:** user Terminal run `local-20261106T155334-e8fada40`; [evidence review](../M1_ACCEPTANCE.md).
- Purpose: turn useful experimental learning into an auditable M1 component.
- Inputs: B1 evidence, trusted reference CLI, ADR-001; provisional workflow is acceptable if explicitly recorded.
- Actions: human-review code/licenses/dependencies/error handling and project fit. Implement CSV `(group,value)` to `summary.json` and `summary.csv`, with group count/mean/min/max, deterministic sorting/formatting and documented errors. Add meaningful project fixtures/tests; keep baseline reference separate from candidate ranking. Do not copy B2/B3 into the platform by assumption.
- Expected files: actual task implementation under `worker/` (final location recorded when implemented), reviewed synthetic fixtures in `tests/` or `examples/`, documentation.
- Acceptance: clean-output runs reproduce expected artifacts; input hash unchanged; malformed header/non-numeric/empty input exits nonzero without success-looking outputs; artifact schema and numbers checked.
- Dependencies: P1-05 or recorded evidence gap and provisional workflow. Evaluation code remains experimental until reviewed.
- 2026-11-02 authorization/status: proceed with bounded local engineering under the provisional workflow without waiting for model comparison or P1-09 understanding. Runtime access is still blocked. Static review found only the experimental B1 algorithm, not an integrated project CLI/container. Its strict CSV parsing, deterministic output, fresh-output refusal and finite-number checks are present but unexecuted. Before promotion, validate hard-link publication on the chosen output filesystem, cleanup-error exit behavior, and interruption between the two output publications (two files are not an atomic pair). Preserve the benchmark source and private acceptance separation; do not claim a reviewed/validated production task from source inspection.
- 2026-11-06 implementation: [standalone task](../../tasks/statistics/README.md) lives under `tasks/statistics/` (not a formal Worker). It adapts the public B1 algorithm without editing evaluation files, adds last-published completion hashes and failure-aware cleanup, and has project tests plus a venv-based verification entrypoint. Runtime acceptance remains **Not run / agent-session Blocked**, pending user Terminal execution. Python 3.13.x/standard-library choice and actual-image recording policy are in ENVIRONMENT; no candidate result is implied.
- Subsequent evidence review: local run `local-20261106T142929-25859708` passed the host contract and publication-failure checks against matching source hashes. Keep overall completion unchecked as requested; newly added pull-retry tests have not run. See ENVIRONMENT for evidence scope.

### P1-07 — Validate container execution and reproduction (8–10 h, M1)

- [x] Complete real container success/failure and resource checks. **Engineering accepted:** same user Terminal run; [verified scope and limits](../M1_ACCEPTANCE.md).
- Purpose: establish repeatable execution, not merely a plausible Dockerfile.
- Inputs: reviewed CLI/fixtures, actual container engine and recorded compatible image/runtime versions.
- Actions: build nonroot image; mount input read-only and persistent output writable with explicit UID/permissions. Run CPU/memory limits; inspect configured limits and verify resource behavior with a bounded probe. Validate exit codes, invalid-input cleanup, input hashes and persistence after container removal. Document exact executed commands and prerequisites in README.
- Expected files: real Dockerfile, run instructions, checks and sanitized execution summary; raw evidence under runs.
- Acceptance: from a clean output directory, both artifacts validate; source is unchanged; invalid cases fail; no root process; resource configuration/enforcement evidence recorded; output survives removal. Without Docker, script/static checks may pass but container acceptance is **Blocked / Not run**, and M1 remains incomplete.
- Dependencies: P1-06 and container prerequisites. No fake Compose launch flow.
- 2026-11-06 implementation: Dockerfile and [unified acceptance runner](../../scripts/verify_local.py) cover ARM64 image identity, nonroot/mounts, normal/error results, persistence after removal, cgroup CPU/OOM evidence and timeout with confirmed container exit. Implemented but **Not run**; hello-world is only user-reported environment evidence. Keep this checklist unchecked until the actual run record is reviewed.
- Subsequent evidence review: the local run reached Docker/Compose successfully but failed on the first base-image pull with token-request EOF (exit 1). Image build/identity and container tests remain Not run. Bounded retry preserves every failed command and all gates; actual recovery is pending a new run. Cleanup passed without any created containers and is not functional acceptance.

### P1-08 — Close M1 with evidence (2 h, M1)

- [x] Review gates, record limits and update status/logs. **Completed:** source/log/artifact audit and runbook/status/evidence updates in [M1 acceptance](../M1_ACCEPTANCE.md). No full-suite rerun or release tag.
- Purpose: establish a defensible M1 completion boundary.
- Inputs: run records and acceptance checklist from P1-06/P1-07.
- Actions: inspect reproducibility from documented commands, link failures and fixes, update STATUS only to supported completion; retain ADR history.
- Expected files: DEVELOPMENT_LOG, STATUS, reviewed README and artifact/evidence references.
- Acceptance: all M1 gates backed by execution evidence; unresolved container blocks prevent completion; no fabricated release tags or claims about M2/M3.
- Dependencies: P1-07 runtime acceptance.

### P1-09 — Learn and design the Job/Service distinction (2–3 h, M0)

- [ ] Review separate lifecycles and boundaries without implementing the Service module. **In progress:** the concept/rule/permission comparison and three scenario questions are prepared in PLAN; user answers and reviewed corrections remain pending.
- [x] Prepare conceptual design and rule/permission comparison (documentation only).
- [ ] Discuss P1-09-Q1–Q3 with the user, correct gaps and record understanding acceptance from actual answers.
- Purpose: avoid treating a successful finite Job exit, accepted API mutation and healthy long-running Service as the same event.
- Inputs: accepted ADR-007, [shared concepts and lifecycle design](../PLAN.md#data-and-lifecycle-invariants), existing Job invariants and the one-project/one-test-environment Service limit.
- Actions: walk through a small transition/permission table for Job normal completion versus Service unexpected exit, deploy acceptance versus health readiness, desired/observed/operation state, stale node reports, health/update/rollback failures, controlled access and ownership-safe stop/delete. Explain image rollback versus data restore. Retain separate models with minimal shared user/project/environment/image/permission/audit concepts; do not design generic orchestration or another project's interfaces.
- Expected files: refine the relevant PLAN lifecycle tables in place if gaps emerge; append an actual walkthrough record to DEVELOPMENT_LOG when performed. No new competing architecture/roadmap document or implementation files.
- Acceptance: can trace each scenario without fabricated success, explain release of exact owned resources without affecting a Job/other workload, map later implementation/tests to M3S and distinguish B1–B3 evidence limits. The current document edit alone does not pass this learning gate.
- Dependencies: P1-01 documentation baseline is available; full M0/runtime readiness remains incomplete. After discussion, prioritize confirming a usable container execution environment under P1-01 before runtime benchmark preparation or M1 container checks. Complete this walkthrough before candidate preparation/implementation. Existing P1-02 dependency is extended by this execution-order note; no ID is renumbered.

## Scope guard

The chart-rendering template is deferred outside required V1 scope under [ADR-007](../DECISIONS.md#adr-007); it is no longer a mandatory M3 deliverable. M3 remains the reliable Job MVP. New M3S follows M3 and precedes M4 for one bounded HTTP Service; Phase 01 performs conceptual design only. B2's small submission API and B3's claim reproducer are isolated experiments; they do not implement the formal M2/M3 API/Worker, production leases, authentication lifecycle or network-partition behavior. M1 completion does not imply any formal platform service is running. B1/B2/B3 do not validate Service deployment, health, update or rollback. Their fixed prompts, acceptance, scores/results and freeze rules are preserved; no new evaluation or rerun is authorized by this revision.
