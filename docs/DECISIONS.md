# Decision records

Decision statuses are exactly **Proposed / Provisional / Accepted / Superseded / Rejected**. Implementation status and validation evidence are separate fields. Preserve original reasoning and append dated status changes with evidence and the superseding ADR ID. Do not erase history or equate an Accepted requirement with an implemented component.

## ADR-001

- **Title:** AI-assisted development workflow and primary model selection
- **Status:** Provisional
- **Context:** Development needs a reliable, affordable assistant workflow, but actual candidate configurations and comparative results are unknown. The initialization assistant is not a winner by default.
- **Options:** One accessible configuration with suitability checks; at most two accessible configurations with model or tool+model workflow comparison; defer selection if evidence is insufficient.
- **Decision:** Adopt the documented evaluation protocol as the working procedure. Primary model selection is pending evaluation. Temporarily use the currently accessible session for bounded initialization only: **provisional, no comparative evidence**.
- **Rationale:** Controlled tasks and preserved failures are better evidence than model brands or self-description. Avoid subscription requirements and uncontrolled evaluation cost.
- **Consequences:** Confirm actual UI/CLI configurations; prepare/self-check/freeze benchmarks; run sequential fresh sessions; preserve first/repair results; disclose preparer involvement. Single-candidate checks cannot prove superiority.
- **Evidence:** [Protocol](ai-evaluation/PROTOCOL.md), [tasks](ai-evaluation/TASKS.md), [results: Not run](ai-evaluation/RESULTS.md), [Phase 01](phases/PHASE_01.md). No model scores or availability evidence yet.
- **Decision basis:** User-specified evaluation requirements; routine engineering choice to encode prompts and rubric now. Specific model/tool availability and primary choice remain pending observed evidence/user configuration; no purchase is approved.
- **Revisit trigger:** Candidate availability confirmed, complete valid results, model/tool/settings change, critical reliability failures, or changed workload.
- **Date:** 2026-10-30 (UTC+08:00)
- **Implementation status:** Protocol/task/result documents created; seeds/evaluators and runs not implemented.
- **Validation evidence:** Documentation review/static checks only, linked in [development log](DEVELOPMENT_LOG.md); runtime comparison Not run.

## ADR-002

- **Title:** Local-first, then hybrid deployment
- **Status:** Accepted
- **Context:** Learn reliable local execution before adding public-cloud costs and networking.
- **Options:** Cloud-first; local-only indefinitely; local M0–M3 followed by one-cloud M4.
- **Decision:** Follow M0–M3 local, then M4 hybrid with local Worker retained. Alibaba Cloud is the preferred evaluation candidate, not a purchased or final provider. Region/specification/payment are undecided. The provisional budget ceiling is CNY 200–300/month, not a price quote.
- **Rationale:** Stage operational complexity and preserve a useful local path. Initial cloud control/Worker co-location is allowed only with reserved control resources and private DB access.
- **Consequences:** Verify actual provider costs, permission and network choices before purchase; account for laptop sleep; do not call a local VM a private cloud. Initialization authorizes no cloud creation or spend.
- **Evidence:** [Deployment plan](PLAN.md#components-and-deployment-boundaries), [environment unknowns](ENVIRONMENT.md).
- **Decision basis:** User-specified route and budget constraint. Final provider/region/specification/purchase remain user decisions after evidence.
- **Revisit trigger:** M4 planning, budget mismatch, account restrictions or demonstrable networking limits.
- **Date:** 2026-10-30 (UTC+08:00)
- **Implementation status:** Planned only; no deployment or cloud resources.
- **Validation evidence:** Runtime Not run; actual quotes and cloud readiness Unknown.
- **Scope amendment (2026-10-31):** Local-first and later hybrid deployment remain accepted. ADR-007 extends the local stage through M3S and makes Job/Service target selection explicit, without cross-environment failover. See [ADR-007](#adr-007).

## ADR-003

- **Title:** Minimal stack and PostgreSQL as task-state authority
- **Status:** Accepted
- **Context:** A small trusted-template platform needs concurrency correctness without excessive infrastructure.
- **Options:** PostgreSQL-backed state/queue; extra message broker/Redis; full scheduler/Kubernetes/Slurm.
- **Decision:** Use the planned Python/FastAPI, PostgreSQL, Vue 3, Docker/Compose, Terraform, Ansible, WireGuard, GitLab CI/CD and Prometheus/Grafana baseline. PostgreSQL owns state and atomic claims. V1 introduces no Redis, message broker, Kubernetes or Slurm. Check compatible versions during first implementation.
- **Rationale:** Fewer services reduce operational surface while permitting transactional idempotency/claiming. This trades broker convenience for explicit SQL, leases, fencing and reconciliation responsibility.
- **Consequences:** Independent attempts, guarded terminal writes, durable validated artifacts, UNKNOWN reconciliation, strict environment/FIFO policy and permission checks are required. No exactly-once claim; automatic retries may wait.
- **Evidence:** [Lifecycle invariants](PLAN.md#data-and-lifecycle-invariants), [B2/B3 specifications](ai-evaluation/TASKS.md).
- **Decision basis:** User-specified technical/reliability baseline; no unverified version selection or fake lockfile.
- **Revisit trigger:** Measured scale/contention or operational needs justify added infrastructure after V1; change via a new ADR.
- **Date:** 2026-10-30 (UTC+08:00)
- **Implementation status:** Design only; no services/schema/queue implemented.
- **Validation evidence:** Runtime Not run; B2/B3 remain unprepared experiments, not production validation.
- **Scope amendment (2026-10-31):** PostgreSQL/stack and Job invariants remain accepted. ADR-007 replaces the task-only product interpretation with separate Job/Service lifecycles and minimal shared concepts; it does not authorize a broker, Kubernetes or a general orchestrator. See [ADR-007](#adr-007).

## ADR-004

- **Title:** Documentation responsibilities and evidence discipline
- **Status:** Accepted
- **Context:** Plans, dynamic progress and real execution evidence must not drift or imply delivery.
- **Options:** Duplicate roadmap/TODO documents; one overall plan with specialized linked records.
- **Decision:** Use one PLAN, a detailed phase checklist, STATUS for current facts, DECISIONS for choices, DEVELOPMENT_LOG for append-only work, ENVIRONMENT for checks, evaluation docs for protocols/results and runs for local raw evidence. Reserve empty implementation directories with .gitkeep only.
- **Rationale:** Single authoritative locations and explicit evidence labels make progress reviewable without repeated dynamic text.
- **Consequences:** Important work gets proportional checks/log entries; STATUS changes only with progress and ADRs only with material choices. Git requires explicit commit/push authorization; no global identity changes or bulk add. No fake run records.
- **Evidence:** [AGENTS](../AGENTS.md), [documentation map](../README.md#documentation-map), [runs policy](../runs/README.md).
- **Decision basis:** User-specified documentation/evidence requirements; routine engineering choices for relative links and empty-directory retention.
- **Revisit trigger:** Real duplication/drift, a phase needs its own detailed plan, or user changes reporting needs.
- **Date:** 2026-10-30 (UTC+08:00)
- **Implementation status:** Documents and skeleton created; ongoing discipline applies to future work.
- **Validation evidence:** Static initialization checks in [DEVELOPMENT_LOG](DEVELOPMENT_LOG.md).

## ADR-005

- **Title:** Trusted templates, synthetic data and secret boundaries
- **Status:** Accepted
- **Context:** Arbitrary user workloads and sensitive data would exceed this learning platform's scope and evidence controls.
- **Options:** Arbitrary uploaded code/images; fixed trusted CPU templates with registered public/synthetic data.
- **Decision:** V1 accepts only statistics and chart-rendering templates, explicit versions, registered datasets and allowlisted parameters/resources. Use synthetic/public data; keep credentials, Terraform state, real runtime volumes and raw sessions outside tracked artifacts. Object-level permissions apply to jobs/logs/results/cancellation.
- **Rationale:** Narrow workload trust makes reproducibility, isolation and failure semantics tractable without unsupported enterprise claims.
- **Consequences:** No arbitrary code/images or real private research data; at least two ordinary test users; inspect tracked files because ignore rules cannot retroactively protect them. Do not dump the environment or log secrets/personal absolute paths.
- **Evidence:** [Scope](PLAN.md#fixed-scope), [.gitignore](../.gitignore), [run boundaries](../runs/README.md).
- **Decision basis:** User-specified trust/data/security boundaries; ignore patterns are routine engineering choices, not a complete secret-detection system.
- **Revisit trigger:** New workload/data trust requirements; require explicit scope review and a new ADR before expansion.
- **Date:** 2026-10-30 (UTC+08:00)
- **Implementation status:** Documentation/ignore rules created; runtime enforcement unimplemented.
- **Validation evidence:** Representative ignore checks only; runtime permissions Not run.
- **Scope amendment (2026-10-31):** ADR-007 supersedes only the requirement that V1 accept exactly two Job templates: statistics stays mandatory, charts are deferred, and one allowlisted stateless HTTP Service template is added. Data/secret/trust boundaries remain accepted. See [ADR-007](#adr-007).

## ADR-006

- **Title:** Public repository visibility with preserved Git history
- **Status:** Accepted
- **Context:** The repository was initially created private under the user's earlier instruction. The user subsequently requested public portfolio access, contingent on review of current files and full Git history, without replacing the repository or rewriting history.
- **Options:** Keep the repository private; publish the existing repository after review and acceptance of identified personal metadata; defer publication for remediation if other risks appear.
- **Decision:** Change the existing `Esports-Medusa/researchdock` repository to Public. Preserve its identity, files, two existing commits, main/upstream and settings. The user explicitly accepted publication of the personal email already present in author/committer metadata before the visibility change. Do not reproduce the email in documentation.
- **Rationale:** Current content is documentation/scaffolding intended for portfolio review. The only identified personal disclosure was historical commit email metadata, which was surfaced and accepted; no secret or raw-session content was identified by the review.
- **Consequences:** Historical author/committer email becomes publicly accessible and public copies may persist. Preserve history; changing future Git identity would not remove existing metadata. Continue reviewing future diffs/history and exclude secrets, private data and raw sessions. Public visibility does not enable deployment or change the CI/CD technical plan.
- **Evidence:** [Development log](DEVELOPMENT_LOG.md), [current status](STATUS.md), and https://github.com/Esports-Medusa/researchdock. GitHub API reports public visibility, the same repository ID, unchanged checked settings and Pages disabled.
- **Decision basis:** Explicit user instruction to publish after review, followed by explicit acceptance of the identified historical personal-email exposure. No inferred approval to expose other sensitive content or enable hosting.
- **Revisit trigger:** New secret/privacy findings, changed data/workload scope or a user request to change visibility. Stop relevant publication and seek instructions rather than rewriting history automatically.
- **Date:** 2026-10-30T23:02:43+08:00
- **Implementation status:** Existing repository visibility changed to Public; no new repository, history rewrite, Pages or cloud deployment.
- **Validation evidence:** Reviewed 22 current files, both reachable commits and all 33 local Git objects (20 blobs); remote references matched the reviewed main. Queried GitHub before and after the change and verified public visibility, unchanged identity and selected settings. Pattern/manual review is bounded evidence, not a guarantee against every possible secret.

## ADR-007

- **Title:** Scope ResearchDock as an internal PaaS with batch Jobs and stateless Services
- **Status:** Accepted
- **Context:** The user has finalized a small-team internal self-service platform direction. The inspected repository contains documentation/scaffolding only; no Job/Service runtime or executed benchmark exists. Historical task-only planning must evolve without erasing its IDs, evidence or reliability constraints.
- **Options:** Keep a task-only platform; add bounded stateless Service delivery alongside Jobs; expand into a general PaaS or large production operations platform.
- **Decision:** Adopt the exact product target: "A lightweight internal self-service platform for small research and development teams, supporting reproducible batch jobs and controlled deployment of containerized services." Keep statistics Jobs and add one trusted HTTP Service template for one example project/test environment, fixed allowlisted images, explicit local/cloud target, limits, access/health, deploy/update/previous-stable rollback/stop/delete, permissions and audit. Defer charts, visual polish and real-time logs first. Large-scale cross-region/cluster/country operations belong to an independent project, not ResearchDock's current/future stages; create no project or shared dependencies here.
- **Rationale:** Batch work preserves the research-computing identity and strong idempotency/claiming examples. A constrained Service demonstrates health-aware application delivery without turning V1 into a generic orchestration framework. Independent large-scale operations have a different scale/network/failure problem and would obscure this project's achievable scope.
- **Consequences:** Minimal shared user/project/environment/image/permission/audit concepts, separate lifecycles, shared capacity accounting and owned-resource cleanup. Service desired state, observations and operation results are separate; accepted requests and stale reports cannot imply success. Health, update and rollback failures have distinct evidence. Image rollback is not data rollback. Keep Docker/Compose and existing stack, local-first/hybrid route and Job reliability. Preserve M0–M7, insert M3S before M4, append P1-09 without renumbering. Revised base 178–234 hours plus separate 6–10 evaluation = 184–244; scope/estimate breakdown is authoritative in PLAN. B1/B2/B3 are retained and cannot certify Service readiness; no new evaluation task or rerun.
- **Evidence:** [PLAN](PLAN.md), [Phase 01](phases/PHASE_01.md), [protocol applicability](ai-evaluation/PROTOCOL.md#applicability-to-the-revised-product-scope), [STATUS](STATUS.md), [development log](DEVELOPMENT_LOG.md). No large-scale operations commitment was found in the inspected current plan; exclusion does not yield invented hour savings.
- **Decision basis:** Explicit user instruction on 2026-10-31. M3S naming, P1-09 placement and re-estimation are routine planning choices within that instruction. No provider purchase, deployment, implementation, commit or push is authorized by this revision.
- **Revisit trigger:** Actual M1/M3S effort/capacity evidence, failed acceptance, budget/provider constraints or an explicit product-scope change. Reduce optional surface before weakening permission/state/resource/recovery gates.
- **Date:** 2026-10-31T00:53:41+08:00
- **Implementation status:** Planning and stable evidence rules updated only; all new Service capabilities remain Planned / Not implemented. P1-09 learning walkthrough remains pending despite the conceptual design now present.
- **Validation evidence:** Static documentation/link/ID/estimate consistency checks only, recorded in DEVELOPMENT_LOG. No runtime, deployment, health/rollback or load/recovery validation has been performed by this change.

## ADR-008

- **Title:** Isolate the local M2 submission slice and its development identities
- **Status:** Accepted
- **Date:** 2026-11-06
- **Context:** The user explicitly authorized durable PostgreSQL submission/owner lookup and API-restart verification after P2-01, with Worker integration deferred. No next numbered task exists in Phase 02.
- **Decision:** Implement the authorized slice without inventing a task ID. Use a dedicated Docker PostgreSQL 16 database/container/network/volume per verification run, loopback-only published ports, a migration administrator and separate SELECT/INSERT-only runtime role. Bind the API to loopback and derive synthetic principals from server-configured random bearer tokens. Never trust a body/header user ID. Preserve existing statistics/idempotency/resource contracts and store only QUEUED jobs until a later reviewed lifecycle migration.
- **Rationale:** This enables real persistence/constraint/restart checks without touching Postgres.app or other workloads, or introducing a full authentication product before its milestone. Transactional uniqueness handles concurrent replays; database migrations carry checksums and an advisory lock.
- **Consequences:** Private development credentials and database data remain ignored/local; stopped owned resources are retained for inspection. This adapter is not production auth/project-membership enforcement. Runtime role cannot update state; later Worker work needs separate roles/attempt fencing and migrations. Cloud intent is stored only, never executed automatically. No API acceptance/readiness/execution equivalence claim.
- **Evidence:** [Phase 02](phases/PHASE_02.md), [API contract and verification](../api/README.md), [environment](ENVIRONMENT.md).
- **Implementation status:** Submission/query code, migration and isolated verifier prepared. No Worker/Service or DB deployment executed in the agent session.
- **Validation evidence:** Static/shell checks only; real PostgreSQL/HTTP/restart verification Not run pending user Terminal execution. Dependency/image compatibility must be recorded by that execution.
- **Revisit trigger:** Real verification failure, production authentication requirements, Worker integration, or a change to allowed templates/resources/lifecycle.

## ADR-009

- **Title:** Bound the first Worker loop to one local node and retained uncertain attempts
- **Status:** Accepted
- **Date:** 2026-11-07
- **Context:** The user authorized the first independent Worker loop after accepting durable submission/query. Cancellation/retry/recovery remain later work.
- **Decision:** Add a separate restricted control DB role and Worker bearer identities, while preserving the submission role's SELECT/INSERT boundary. One local node row serializes strict FIFO admission and capacity/per-user reservations. Unique job-attempt association prevents retries in this slice. Use 30-second DB-clock leases, five-second heartbeats, ownership tokens and guarded publication. Expired/uncertain attempts become UNKNOWN on the next API interaction and retain reservations. Duplicate terminal reports are rejected with 409; no automatic replay/re-execution.
- **Rationale:** This supplies a bounded executable loop without introducing a general scheduler. Worker talks only to the control API. For this single-host deployment the API independently inspects Docker and the shared artifact directory outside DB transactions, then fences publication again. A later remote node design must revisit this local observation boundary.
- **Consequences:** Trusted operator configuration pins image/dataset/output roots; requests cannot choose them. Development token auth is not production identity. Job budget excludes control resources; no multi-node or Service allocator yet. No background expiry sweeper, automatic retry or UNKNOWN-resolution endpoint; uncertain capacity can intentionally block the queue. Built test-only fault images are isolated verifier registries, never user-selected workload images.
- **Evidence:** [Worker runbook](../worker/README.md), [Phase 02](phases/PHASE_02.md), [submission acceptance](M2_SUBMISSION_ACCEPTANCE.md).
- **Implementation status:** Migration/control/Worker and unified verifier implemented; runtime Not run.
- **Validation evidence:** Static review and shell syntax only. Previous submission acceptance applies only to its recorded snapshot; no exactly-once, DB recovery or whole-M2 claim.
- **Revisit trigger:** Worker verification results, cancellation/manual reconciliation, remote nodes, production identities or shared Service reservations.

### ADR-009 acceptance and readback boundary update — 2026-11-10

The recorded local Worker snapshot is accepted from [user Terminal evidence](M2_WORKER_ACCEPTANCE.md).
The authorized readback increment stores task logs separately from validated
outputs, resolves current attempts from owner-scoped DB records and returns
bounded no-follow file snapshots. The existing artifact algorithm now exposes a
byte-snapshot entrypoint so downloads validate the exact bytes sent and compare
committed hashes. No migration, role expansion or lifecycle changes; log capture
availability is distinct from execution success. New readback runtime verification
is Not run; see [contract](../api/READBACK.md). Remote/shared-host trust boundaries
remain unchanged and are not certified by this local increment.

## ADR-010

- **Title:** Serialize owner cancellation with claims and terminal publication
- **Status:** Accepted
- **Date:** 2026-11-10
- **Context:** Original M2 gates are accepted from user Terminal evidence; the next authorized M3 increment is cancellation, with no retry/reconciliation/UI expansion.
- **Decision:** Reuse the local node transaction lock and existing owner identity. Queued cancellation wins without an attempt. Running cancellation commits CANCEL_REQUESTED while its attempt stays RUNNING/reserved. Worker heartbeat conveys intent; Worker and API both verify container exit before CANCELLED. The transaction ordering defines completion races: committed completion remains immutable; a committed cancellation request wins against later terminal publication after exit verification. Repeated cancel returns the existing cancellation state; other terminals/UNKNOWN return conflict. Lease expiry during cancellation yields UNKNOWN with retained capacity.
- **Rationale:** A request is not evidence of termination. Reusing current lock/attempt fencing preserves capacity safety without holding a transaction during Docker operations or adding a separate scheduler.
- **Consequences:** Cancellation latency follows the existing five-second heartbeat cadence plus termination/observation time. A launch race can briefly start an already-claimed task, but cannot acknowledge cancellation before exit. No automatic retries or UNKNOWN resolution. The control role remains restricted; submission role does not gain UPDATE.
- **Evidence:** [M2 acceptance](M2_ACCEPTANCE.md), [Phase 03](phases/PHASE_03.md), [cancellation contract](../api/CANCELLATION.md).
- **Implementation status:** Migration 003, cancel route, heartbeat/report/Worker changes and focused real verifier implemented.
- **Validation evidence:** Static review and shell syntax only. New cancellation runtime checks Not run; no M3 completion.
- **Revisit trigger:** Observed cancellation failures, remote-node execution, retry/manual reconciliation or changed cancellation policy.

## ADR-011

- **Title:** Explicitly audited local UNKNOWN resolution without retry
- **Status:** Accepted for the user-authorized bounded increment
- **Date:** 2026-11-26
- **Context:** The accepted cancellation/timeout baseline quarantines UNKNOWN
  capacity. The phase calls for manual reconciliation, but existing code had
  neither an application administrator nor any UNKNOWN exit transition. The
  user now authorizes one capacity-retention/release scenario and its boundaries.
- **Decision:** Reuse development bearer identity mapping with a distinct,
  explicit reconciliation-admin allowlist mapped to registered principals;
  ordinary/Worker credentials cannot acquire this permission. Reuse attempt IDs,
  expired-lease fencing, node lock and attempt_events. Add only a read-observe-
  reconcile endpoint and forward migration 004; no production-auth product or
  general admin system. Independently validate the exact local attempt container
  and confirmed exit outside DB transactions. Derive existing terminal outcomes
  from cancellation intent, Engine duration, exit and validated artifacts; never
  accept a requested terminal state. Unverifiable evidence retains UNKNOWN.
- **Atomicity:** Insert one unique operator/evidence/transition audit and update
  job/attempt in the same final node-locked transaction after snapshot recheck.
  The existing RUNNING/UNKNOWN reservation sum then excludes that exact attempt.
  A failed write rolls everything back. Replays return the original event;
  stale Worker reports cannot mutate a terminal attempt. Audit is append-only.
- **Limits:** One trusted local Engine/shared storage/configured image. A host
  administrator can mutate containers outside the API; remote recovery and
  Engine wall-clock jumps are not solved. Missing-container absence does not
  prove termination. No auto stop, automatic/manual retry endpoint, lease renewal,
  new old-job attempt, node recovery, load/UI or Service feature is introduced.
- **Evidence:** [Phase 03](phases/PHASE_03.md), [contract](../api/RECONCILIATION.md),
  [actual acceptance](M3_RECONCILIATION_ACCEPTANCE.md).
- **Revisit trigger:** Retry semantics, remote targets, changed image/storage
  trust boundaries or production identity requirements need their own decisions.

## ADR-012

- **Title:** One owner-requested retry for a verified statistics output-permission failure
- **Status:** Accepted for the user-authorized bounded increment
- **Date:** 2026-11-30
- **Context:** PLAN specifies manual retry after verified prior execution and
  isolated attempts, but neither count nor eligible failure had been defined.
  ADR-011's UNKNOWN resolution alone grants no retry permission. The user now
  authorizes a fixed-template increment with at most two executions if unset.
- **Decision:** Maximum two attempts per job, with owner-triggered retry only
  for normally published, confirmed FAILED statistics/v1/local execution with
  dedicated exit 75 and independently captured output-permission marker.
  Input errors, generic failure, UNKNOWN/reconciled failure, timeout, OOM and
  cancellation do not qualify. This is a deliberately narrow policy after an
  operator corrects a temporary output-directory fault, not a generic promise
  that permission errors resolve themselves.
- **State/capacity:** Atomically audit FAILED→QUEUED at queue tail without
  reserving capacity; existing FIFO claim creates independent attempt 2 and
  its reservation. Preserve terminal attempts and result evidence. Add ordinal
  and unresolved-attempt uniqueness plus a two-attempt DB bound. Anchored replay
  returns the original event; no automatic retries and no attempt 3.
- **Evidence/limits:** [Contract](../api/RETRY.md) and Phase 03 own the scoped
  verification route; [actual retry and reconciliation runs](M3_RETRY_ACCEPTANCE.md)
  establish bounded acceptance, not whole-M3 completion.
  Reuse current ownership/lease/exit checks, audit and validated downloads. No
  role-system expansion, generic node recovery, UI or exactly-once claim.
- **Revisit trigger:** Another failure class/template, changed side effects,
  retry count, remote node or automatic trigger requires a separate decision.

## ADR-013

- **Title:** Separate scheduling-read capability and current snapshot diagnostics
- **Status:** Accepted for the user-authorized bounded M3 permission increment
- **Date:** 2026-12-01
- **Context:** The accepted twelve-gate matrix leaves admin node and queue-reason
  reads undefined/unimplemented. The user authorizes minimal scheduling reads,
  preserving the independent reconciliation-only credential and all content/
  control boundaries, without a generic role-management product.
- **Decision:** Add distinct fail-closed scheduling_read_tokens and two whitelisted
  read APIs under [the contract](../api/SCHEDULING_READ.md). Use DB-only REPEATABLE
  READ/READ ONLY snapshots and shared existing admission/resource predicates;
  return current conditions rather than storing last rejection events. Expose
  only node budgets/reservations/heartbeat observation and minimal Job/FIFO IDs/
  status/reason metadata. Heartbeat freshness is not host readiness or a new
  claim eligibility condition. Capacity explanation precedes user quota when
  both fail; strict FIFO and claim's existing rejection behavior are unchanged.
- **Boundaries:** No inherited read rights for reconciliation-only credentials,
  no read credential mutation/content rights, new schema, lease refresh, remote
  node recovery or generic admin system. ADR-012 and accepted load scope stay.
- **Verification:** Run the original permission entrypoint with all twelve prior
  gates plus explicit read-authority, capacity transition and independent user-
  quota/FIFO scenarios; run affected admission/UNKNOWN regression. Implementation
  and execution evidence are recorded separately, never inferred from this ADR.
- **Revisit trigger:** Additional read fields/targets, delegated controls, online
  admission, role management or historical rejection semantics need a new review.

## ADR-014

- **Title:** Separate continuous local Service observation from one-shot Job execution
- **Status:** Accepted for the bounded implemented local v1 slice; remaining M3S gates are not accepted
- **Date:** 2026-12-01
- **Context:** M3 local engineering is accepted. PLAN/ADR-007 require a bounded
  stateless Service with desired state,observations,health and operation history.
  Actual worker.main performs one finite Job and exits;existing API/node reads
  are DB snapshots/lazy expiry,not an HTTP/container monitoring loop.
- **Decision:** Specify a separate persistent local Service agent and capability,
  guarded operation/runtime generations and typed timestamped observations.
  Keep user intent,container state,HTTP health and historical operation result
  independent. API reads derive current UNKNOWN from DB-age without claiming a
  background monitor exists. No automatic restart/rollback/migration. Reuse
  PostgreSQL/node-lock and safe inspect/read patterns,not Job terminal enums or
  its fixed CSV/network-none adapter. [Service contract](../api/SERVICES.md)
  owns exact fields,conflicts,timing defaults and cleanup proofs.
- **Capacity/access:** Service allocations join Job accounting from the first
  executable slice. Existing Job FIFO and quota semantics remain;Service waits
  behind local queued Jobs,with one held Service in the example project. No
  fairness or general scheduler claim. Authenticated owner-only fixed-path HTTP
  proxy plus loopback restricted upstream;no implicit content rights for existing
  admin/read/reconcile capabilities. No public exposure or generic role system.
- **Consequences:** New Service schema/adapter/agent and explicit execution entry
  are required;none implemented here. Defaults are specified/unmeasured until
  first isolated real API/Engine/HTTP acceptance. Stop/delete release only after
  owned exit,route/network cleanup and resolved in-flight launch evidence;unknown
  keeps capacity. Image rollback never restores data. Full phase update/rollback,
  restart inventory and minimal UI remain subsequent gated increments.
- **Evidence:** [Independent read-only reuse review](M3S_CONTRACT_REVIEW.md),
  [first executable task definition](M3S_FIRST_INCREMENT.md),[phase](phases/PHASE_03S.md).
  Contract review is not Service execution or a phase-completion claim. P1-09
  remains awaiting the user's responses;ADR-012 Job policy unchanged.
- **Implementation evidence:** [First executable slice acceptance](M3S_FIRST_ACCEPTANCE.md)
  supersedes the original documentation-only implementation status;it does not
  extend the decision to full takeover,update/rollback,UI or whole-stage closure.
- **Revisit trigger:** First-run measured capacity/timing,another template/target,
  changed sharing/fairness/access model,automatic retries or broader recovery.


ADR-014 implementation follow-up(2026-12-01):the fixed local v1 first slice has
[actual independent acceptance](M3S_FIRST_ACCEPTANCE.md). No decision scope or
Job ADR-012 policy changed. Full M3S gates remain in Phase03S;the earlier
contract-only implementation status describes its original review snapshot.

## ADR-015

- **Title:** Audited epoch handoff for completed local v1 Service observation
- **Status:** Accepted for bounded completed-v1 restart;independent17 plus current regression20 passed
- **Date:** 2026-12-02
- **Context:** v1 runtime/operation/command state persists,but agent's local created/
  sequence state does not. Token immutability originally prevented all adoption.
  Phase03S places inventory beside version work,without a hard update dependency.
- **Decision:** Only a naturally expired,held,fully completed successful v1 DEPLOY
  with immutable verified container/image/deployment pins can be adopted by a new
  process session. Require exact paired successful startup command evidence and
  API-independent inspect/recheck. Atomically rotate epoch/token with unique audit;
  initialize adopted local state without CREATE/START. Fresh probes required;old
  samples/history/reservation remain honest. See [normative contract](../api/SERVICES.md#bounded-v1-agent-start-reconciliation--2026-12-02).
- **Consequences:** Additive008 narrows the lease-identity exception;all other
  runtime identity/released-row guards remain. Legacy unpinned,missing,unreachable,
  mismatched or unresolved commands stay quarantined. EXITED is observed fact,
  not permission to release;owner STOP follows existing proof chain. No automatic
  relocation,relaunch,update,rollback or general uncertain-command recovery.
- **Evidence:** [Read-only implementation review](M3S_RESTART_REVIEW.md),
  [independent execution and regression closure](M3S_RESTART_ACCEPTANCE.md).
  Preserved HTTP/DB incidents remain root-cause unknown;current diagnostics did
  not reproduce them. Passing regression does not establish a reliability cure.
  M3S remains IN_PROGRESS;P1-09 awaits the user's answers.

## ADR-016

- **Title** — Local technical lead and risk-based acceptance
- **Status** — Accepted on 2026-12-22 by explicit user direction for this repository.
- **Context** — External prompt relays separated reviewers from code and original runs. Repeated status summaries diverged. The [matrix reconciliation](M3S_TEST_MATRIX.md#final-bidirectional-reconciliation--2026-12-04) documents the cost of maintaining two coverage indexes.
- **Decision** — Use [AGENTS](../AGENTS.md) for the operating rules. The local lead owns integration and technical exit. Use optional specialists, explicit file ownership, independent review and verification proportional to the affected behavior. The user retains product decisions, new phase authorization and final acceptance.
- **Alternatives and tradeoffs** — A manual relay offers another viewpoint but loses source context. Always running a full team and every historical suite adds contention and duplicate work. Selective reuse risks missing indirect changes, so the lead must check dependency reach, original evidence and changed assumptions.
- **Effect on earlier decisions** — This replaces ADR-001's temporary initialization-only workflow limit. Model selection remains provisional. The existing candidate protocol and P1-09 learning requirements still apply to that track. ADR-004's evidence responsibilities, product scope and reliability gates remain intact.
- **Evidence and limits** — The [development log](DEVELOPMENT_LOG.md#dl-20261222-001) records a read-only three-agent audit and lead verification. Parallel code integration and cycle-time improvements remain unmeasured. Revisit after ownership conflicts, missed regressions or a material change in project scope.
