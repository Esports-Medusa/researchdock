# ResearchDock overall plan

This is the single authoritative overall plan. Each phase owns its actionable checklist. [STATUS](STATUS.md) owns actual progress and links the relevant phase. Scope revision: 2026-10-31, [ADR-007](DECISIONS.md#adr-007). Every capability and milestone below is a product target, not an implementation or deployment claim.

## Problem and users

**A lightweight internal self-service platform for small research and development teams, supporting reproducible batch jobs and controlled deployment of containerized services.**

ResearchDock is a limited internal PaaS: small teams use a controlled entry point instead of managing each task/container by hand. It retains research-computing tasks as its distinctive workload and adds a bounded service-delivery workflow to demonstrate junior DevOps, developer productivity, cloud operations and research support skills. FigColor remains the separate full-stack/AI application portfolio project. ResearchDock will not operate FigColor's real production environment; any linked case uses an isolated demonstration service.

It is not university BEAR, enterprise HPC, a complete private cloud or a large production operations system. A local VM is a local execution node.

User stories:

- As a researcher, I submit a registered statistics template/version and dataset with allowlisted parameters, environment and resource/time limits, then inspect queue/status/logs, cancel work and download my results.
- As a developer in the single example project, I select an approved HTTP image version, necessary configuration, environment and CPU/memory limits; I request deployment, inspect health/logs, update or restore the last stable version, stop or delete it.
- As a second ordinary user, I cannot access or mutate another user's objects, logs, results or operations by guessing IDs. Project membership is explicit, not a complex organization hierarchy.
- As an administrator, I register/drain nodes, reserve control-service capacity, investigate audit/operation records, deliver versions and demonstrate bounded recovery.

## Fixed scope

### Job

Retain the synthetic-data statistics template first: CSV `(group,value)` produces deterministic `summary.json` and `summary.csv` with group count, mean, min and max. Submission, queueing, capacity/per-user concurrency, resource limits, logs, status, timeouts, cancellation and validated persistent downloads remain required. Preserve idempotency, atomic claiming, independent attempts, leases/fencing and lost-node reconciliation. The second batch-chart template is deferred outside the V1 acceptance gate; consider it only after the core gates within a separately budgeted change.

### Service

V1 has **one example project, one test environment and one trusted stateless HTTP template**, with fixed image versions selected from an administrator-maintained allowlist (record immutable digests when implemented). Local/cloud are explicit execution targets of that test environment, not additional staging/production environments. One service instance has exactly one chosen target; no simultaneous cross-environment replica requirement or automatic target migration.

Required controls: allowlisted necessary configuration, CPU/memory caps, deploy, status, logs, stop, delete, controlled authenticated/network-restricted access, health checks, image-version update and recovery to the previous stable release, basic object/project permissions and operation audit. Configuration must not allow arbitrary command, host mount, privilege or image injection. Brief downtime during update/recovery is acceptable; no rolling/zero-downtime guarantee. No end-user secret-management product is added; any actual credential stays outside repository/logs under the existing secret boundary.

### Delivery and operations

Reproducible configuration; automated tests, image build/deploy and rollback; basic metrics/alerts; backups and verified restore; finite executor-exit, node-disconnect and reconnect exercises; English and Chinese project explanations, runbooks and a reproducible demonstration. Repository engineering documents remain English; prepare Chinese user-facing explanation/recording material in M7 without duplicating the authoritative plan.

### Explicit exclusions and independent-project boundary

Large-scale cross-region, cross-cluster or cross-country production operations belong to a **separate independent project**, not ResearchDock's current plan, default next stage or Future Work. This includes multi-cluster management/federation, region-level failover/disaster recovery, an 8000-Agent or massive long-connection experiment, large fault injection targeting international networks, multi-cloud management and global traffic routing. Record only this boundary here: no other repository, detailed plan, interfaces, shared abstraction or implementation is created for that project.

V1 also excludes arbitrary uploaded code/images, arbitrary source builds, database self-service, stateful-service orchestration, complex organization systems, an application market, autoscaling, GPU, distributed training, AI operations assistants, complex scheduling and control-plane HA. Do not add Kubernetes, Slurm, Redis or a message broker because the product is called PaaS. Basic functional, bounded load and recovery testing remains mandatory; excluding large operations does not remove reliability requirements.

## Components and deployment boundaries

| Component | Planned responsibility and boundary |
| --- | --- |
| Vue 3 web | Small Job/Service forms and status/log/result/operation views; polling is sufficient; server enforces access |
| Python/FastAPI API | Shared user/project/environment/image catalog, authentication, permissions, validated requests and audit; separate Job and Service contracts |
| PostgreSQL | Durable Job/attempt authority plus Service desired state, observed reports and deployment-operation records; transactional claims/reservations |
| Python execution process | Pull bounded commands, heartbeat and operate Docker; Job execution and Service reconciliation have distinct semantics, not a universal orchestration framework |
| Docker/Compose | Trusted task images and single-instance HTTP template; workload labels isolate ownership and cleanup; fixed deployment target |
| Artifact and audit storage | Persistent Job outputs/manifests, workload-scoped logs and operation history; control data backed up consistently |
| Delivery/infrastructure | Terraform, Ansible, WireGuard, GitLab CI/CD and Prometheus/Grafana remain the planned baseline |

GitHub is the actual source repository; GitLab CI/CD remains the existing planned delivery choice, not an implemented integration. At M5, document the authorized source-access mechanism before enabling a runner; GitHub hosting does not silently switch the CI product or configure secrets. Choose compatible stable versions at implementation time; no invented locks or launch commands.

M0–M3 and new M3S are local-first. M4 adds one public cloud; Alibaba Cloud remains a preferred evaluation candidate only, with purchase/region/specification unconfirmed. Retain a local Worker. A Job or Service explicitly chooses local or cloud; no automatic cross-environment failover and no requirement for the same Service to run in both. Initial cloud control and execution may share a host only with reserved CPU/memory for control services. PostgreSQL is not public. Authenticate nodes, restrict network access and use the planned WireGuard interconnect. Laptop sleep makes its local node offline; unknown state must be visible.

The provisional **CNY 200–300/month** ceiling is a constraint, not a quote. M4 must evaluate always-on Service capacity plus control reserves, disks, traffic/IP and backup against actual prices and permissions before purchase. Reduce optional demo runtime or defer cloud acceptance if it does not fit; do not drop resource/permission safeguards. No cloud resource is authorized by this planning change.

## Data and lifecycle invariants

Shared concepts stay small: user, single example project/membership, one test environment with explicit execution target, trusted template/image version, resource policy, permissions and audit. Scope every object to its project/owner and target; test with two ordinary users and an admin. Do not build multi-tenant organizations or cross-project dependencies. Jobs and Services share capacity accounting: long-lived Service reservations must not be invisible to Job admission, and cleanup must never release another workload's allocation.

### Job lifecycle


Job-specific records: user, template/version, registered dataset, job, independent attempt, node/capacity, lease/heartbeat and artifact manifest. Submission records a canonical allowlisted request and a user-scoped idempotency key. A unique database constraint covers `(user_id, idempotency_key)`; concurrent same-content submissions return the original job, different content returns a conflict. Request bodies cannot choose their trusted identity.

- A valid submission begins QUEUED. Invalid resource/template/dataset/parameter requests are rejected.
- Within each requested environment, strict FIFO is the default. The oldest eligible queued job waits if capacity or its user's concurrency prevents dispatch; do not silently skip it for younger work. Local and cloud have separate eligibility; never silently migrate local work to cloud. Policy changes need an ADR and tests.
- Atomically claim QUEUED work and create a new independent attempt in a transaction after environment/capacity/concurrency checks; mark RUNNING with an ownership token and lease. Concurrency/capacity reservations must be transactional to prevent over-allocation.
- Workers heartbeat leases and nodes. Lease/heartbeat loss moves unresolved execution to UNKNOWN for reconciliation, not automatic failure or retry. Inspect the old container, ownership and artifacts before resolving; quarantine uncertain capacity until reconciled.
- Normal execution can yield SUCCEEDED or FAILED. Success requires durable outputs and checksum/schema verification. A timeout requires stopping and confirming the process/container exited before TIMED_OUT; inability to confirm termination becomes UNKNOWN.
- QUEUED cancellation can become CANCELLED atomically without a launch. Running cancellation becomes CANCEL_REQUESTED; only confirmed container exit permits CANCELLED. Handle launch/cancel and completion/cancel races using attempt ownership and recorded transition evidence.
- An expired or superseded attempt cannot submit terminal state. Fence every state/artifact publication by current attempt ownership; isolate all output paths as `job_id/attempt_id`. Preserve rejected stale reports for diagnosis.
- Manual retry creates a new attempt after reconciliation of the previous execution; never reuse output paths or allow overlapping unresolved attempts. Automatic retries may be deferred. No exactly-once claim is made.

The state vocabulary is QUEUED, RUNNING, SUCCEEDED, FAILED, TIMED_OUT, CANCEL_REQUESTED, CANCELLED, UNKNOWN. Transition guards, terminal-state immutability and UNKNOWN-resolution permissions require explicit M2/M3 tests. Logs and artifacts carry the same object permissions as jobs. Trusted image/resource settings are selected by the control API, not shell fragments from requests.


### Service lifecycle

A Job's normal exit may be SUCCEEDED. A Service is expected to remain running: even exit code 0 is unexpected while desired state is RUNNING. Neither an accepted API request nor a successful container-create command proves a healthy deployment.

Store three distinct dimensions rather than reusing the Job terminal-state enum:

| Dimension | Planned values/evidence | Meaning |
| --- | --- | --- |
| Desired state | RUNNING, STOPPED, DELETED; desired revision/target/configuration | Authorized intent recorded in the database |
| Observed state | PENDING, STARTING, HEALTHY, UNHEALTHY, EXITED, STOPPED, DELETED, UNKNOWN; observed revision and timestamp | Last executor/container/health observation; freshness always shown |
| Operation result | PENDING, RUNNING, SUCCEEDED, FAILED, UNKNOWN, with type DEPLOY/UPDATE/ROLLBACK/STOP/DELETE | Outcome of an identified command/operation, distinct from ongoing health |

These are planned vocabulary and guard requirements, to refine before implementation. Keep desired revision, observed revision and last stable revision separately. An accepted asynchronous mutation returns an operation identifier (planned 202), not a false deployed/success response. Use a database claim and per-Service operation/revision guard so overlapping update/rollback/delete cannot race; duplicate requests cannot create duplicate containers or access routes. Audit actor/project/target, action, revision/digest, timestamp and outcome, never secret configuration values.

- Deploy: validate allowlist/config/access policy and reserve capacity; executor starts an owned nonroot container with limits and a controlled route. Only observed correct revision plus successful defined health window makes deployment successful and eligible as the last stable version. Auth/access checks must be active before exposing the route.
- Health: keep probe timestamps, thresholds and failure reasons. HEALTHY with stale observations is not current success; node loss or expired observations yields UNKNOWN/stale with last-seen time. A successful past deployment can coexist with current UNHEALTHY; do not erase its history or claim ongoing health.
- Update: serialize changes, preserve the previous stable digest and compatible configuration reference, permit a brief outage, and validate the new revision. Record UPDATE_FAILED separately from HEALTH_CHECK_FAILED; a failed update must not overwrite the last stable version.
- Rollback: explicitly request restoration of that previous stable image/config reference, reserve any necessary capacity, apply and health-verify it. Record ROLLBACK_FAILED independently from the triggering update/health failure. An accepted rollback is not restored health; if the node is lost, record UNKNOWN. Image rollback is **not database or data rollback**. Services are stateless; database/schema migration orchestration is excluded.
- Stop/delete: set intent, remove only this Service's route and stop/confirm its owned container exited; deletion additionally verifies removal of this Service's container/network resources and outstanding operation references before marking observed DELETED. Retain audit/tombstone evidence. Release the exact reservation only after verified cleanup, never on request acceptance. Keep unrelated Job/Service workloads running; namespace ownership checks are mandatory.
- Reconnect/executor restart: inventory labeled containers, operation/revision tokens, access routes and reservations against recorded desired state before resuming. Reject stale reports, do not duplicate unresolved work or fabricate successful cleanup. No automatic relocation to another environment.

Use the [local Service contract](../api/SERVICES.md) for precise health, freshness, error and operation rules. Reassess timing against measured capacity before adding a target. Keep reconciliation bounded to this scale, without generic schedulers or cross-region abstractions.

### P1-09 conceptual review: rules and deferred details

Design material is prepared; learner understanding is **Pending discussion**, not accepted. These are planned product rules, not observed runtime behavior. The guided exercise uses a statistics Job producing validated JSON/CSV and a stateless HTTP Service intended to keep answering requests. Exit status describes a process outcome; workload intent and verified artifacts/health determine its meaning.

| Concern | Job rule already decided | Service rule already decided | Detail to settle during implementation |
| --- | --- | --- | --- |
| Normal objective | Finish a finite calculation; exit 0 alone is insufficient without valid durable artifacts | Continue answering requests while authorized intent is RUNNING | M1 artifact checks; M3S precise health success window |
| Failure evidence | Preserve exit/error, attempt identity and guarded terminal transition | Keep process state, health observation and deployment-operation outcome separate | M3S probe thresholds, error vocabulary and restart/retry bounds |
| State truthfulness | Database state, current attempt and lease ownership govern reports | Desired revision/state differs from timestamped observed state and operation result | M3S exact transition/response schema and stale threshold |
| Read access | Owner/project authorization for status, logs and results | Owner/project authorization for status, logs, operations and controlled HTTP access | M3S route/auth wiring; public HTTP exposure is not implied by project membership |
| Mutation permission | Authorized submit/cancel within resource policy; no body-supplied identity | Authorized deploy/update/rollback/stop/delete within the single project/target and image allowlist | M3S minimal capability matrix; ordinary project membership alone does not grant editing others' objects |
| Administrator boundary | Explicit node/reconciliation privileges; ordinary user cannot impersonate admin | Privileged catalog/node/recovery actions must be explicit and audited | M3S exact administrative endpoints; test two ordinary users and admin |
| Contact lost | Unresolved execution becomes UNKNOWN; no invented failure or duplicate retry | Last-seen observations cannot certify current health or completed operations | M3S freshness display and bounded reconnect procedure |
| Recovery and cleanup | Reconcile attempt/container/artifacts before retry and release | Verify owned container/route/resource cleanup; preserve unrelated workloads and audit | M3S conflict/timeout handling and evidence assertions |
| Version recovery | Independent attempts and isolated outputs are not data restore | Previous stable image/config recovery is separate from database/data restore | M3S stable-revision selection, M6 consistent backup/restore procedure |

Permission invariants above are fixed; the exact role-to-action mapping is still a design task. Test authorization on the server for each object/operation, not just UI visibility. A minimal permission model must retain owner restrictions unless a deliberate sharing rule is recorded; do not silently infer project-wide edit rights.

Guided understanding check (answers deliberately not recorded before the user responds):

- P1-09-Q1: HTTP process exits with code 0 while desired state remains RUNNING, without a stop request. Judge process outcome, whether the Service objective is met, and what observation/action needs evidence.
- P1-09-Q2: deploy is accepted with an operation ID, but no passing health observation exists yet. Distinguish desired state, current observation and operation outcome; explain what changes after a configured deadline versus while checks are pending.
- P1-09-Q3: node contact is lost and an authorized owner requests Service deletion. Judge which intent/evidence can be recorded now, whether cleanup/completion is proved and what must be checked after reconnection.

All three responses and any correction remain pending. Presenting the rules or preparing this table does not complete P1-09. Record reviewed conclusions here only after discussion; log progress separately without storing a raw AI session.

## Milestones and dependencies

Preserve M0–M7 IDs and [Phase 01](phases/PHASE_01.md) links. See [STATUS](STATUS.md) for current milestone progress. Insert **M3S** between M3 and M4 rather than renumbering existing milestones. Previous M3's required second template is deferred; its Job reliability gates remain. Six execution groups map to stable IDs: environment/container = M0–M1 + AI selection; reliable Job = M2–M3; single Service = M3S; hybrid/automation/delivery = M4–M5; operations/recovery = M6; portfolio = M7. Previous logs and version labels remain historical; v0.1 at M3, v0.2 at M4 and v1.0 at M7 are planned demo checkpoints, not created releases.

| ID | Goal and scope | Dependencies | Non-goals / deferrable work | Acceptance and deliverables | Learning focus | Active hours |
| --- | --- | --- | --- | --- | --- | --- |
| M0 | Environment, workflow, scope and Job/Service conceptual design | Dedicated directory; existing evidence retained | Runtime Service code, exhaustive design | Checked documentation/environment plus reviewed lifecycle/permission matrix; plans/ADRs/log | Linux/network, evidence and workload semantics | 10–13 |
| M1 | Reproducible deterministic statistics CPU container | M0; evaluated or recorded provisional AI workflow | Chart template, Service implementation, image optimization | Clean outputs, correct JSON/CSV, immutable input, bad-input errors, nonroot mounts and real resource-limit checks; CLI/image/fixtures/run instructions | Python I/O, Docker, permissions | 16–20 |
| M2 | Lean local API–PostgreSQL–Worker Job loop | M1 | Service executor, automatic retries, convenience filters | Submit/claim/run/download; idempotency races, attempt fencing and artifact checks executed; migrations/API/Worker/tests | SQL transactions, state machines, leases | 28–35 |
| M3 | Reliable Job MVP, planned v0.1, two ordinary users/admin and minimal polling UI | M2 | Second template, styling, real-time log push | Object access/concurrency/resource gates; cancel confirms exit, timeout, lost-node UNKNOWN and manual reconciliation; small repeatable load test; demo and test matrix | Auth, failure semantics, small Vue interface | 18–21 |
| M3S | One stateless HTTP Service in one example project/test environment. [Local engineering accepted](M3S_EXIT_REVIEW.md#formal-engineering-signoff--2026-12-08). | M3 | Stateful orchestration, zero downtime, multiple simultaneous target replicas, general PaaS framework | Fixed-image deploy/health/logs/update/rollback/stop/delete; permissions/audit, stale observations, induced health/update/rollback failures with separate records, cleanup isolation and shared-capacity checks executed; minimal control UI, operation model, tests and runbook | Desired vs observed state, health and release/recovery guards | 32–44 |
| M4 | Local + one-cloud targets, IaC/configuration/private networking; planned v0.2 | M3S and explicit provider/budget approval | Automatic migration/failover; multi-cloud | Recreate target configuration; Job and Service each run on explicitly selected target in separate tests; no unintended cross-target action, DB private, control reserves checked; IaC/config/network/cost evidence | Terraform, Ansible, WireGuard and cloud network | 24–31 |
| M5 | Automated test/image build/deployment, health gates and rollback | M4 | Advanced promotion UI, zero-downtime delivery | GitLab source access documented, artifact digest traceable; bad release fails health gate and previous version restored; platform rollback and Service revision rollback distinguished; pipeline/runbook | CI/CD, health gates, safe delivery | 16–21 |
| M6 | Basic monitoring/alerts, bounded fault handling and verified backup/restore | M5 | Regional DR, massive load/fault campaigns | Metrics for Job attempts and Service freshness/health/operations; alert triggered; DB+artifact/config metadata restored and reconciled; executor exit and node loss/reconnect leave truthful states and no duplicate/foreign cleanup; measured bounded load/recovery report | Prometheus/Grafana, restore consistency and incident diagnosis | 24–32 |
| M7 | Bilingual project explanation, runbooks and reproducible hiring demo; planned v1.0 | M6 | Decorative UI/video polish; unsupported scale claims | Reviewed architecture/ADRs, English runbooks and Chinese explanation/demo, evidence-linked resume claims, failed-update/rollback and Job recovery demonstrations | Technical explanation and honest evidence | 10–17 |

Before M3/M3S/M6 load or recovery tests, record a small fixed workload envelope (host resources, request count/rate, concurrent Jobs/Service and time limit), expected assertions and actual observed latency/error/resource behavior. Include capacity denial without over-allocation and an unrelated workload surviving stop/delete. No scale figure is claimed in advance. Alert delivery and restore validation must be executed, not inferred from configuration.

### Effort recalculation

Hours include learning, implementation and review; they are planning assumptions, not measurements or promises. These are whole-project totals, not a measured remaining-hours balance; no completed effort is silently deducted without a timesheet. Endpoint accounting below compares the corresponding old/new planning scenarios, not statistical confidence intervals.

| ID / work | Previous hours | Deferred credit | Added scope | Revised hours |
| --- | --- | --- | --- | --- |
| M0 | 8–10 | 0 | 2–3 Job/Service design learning | 10–13 |
| M1 | 16–20 | 0 | 0 | 16–20 |
| M2 | 26–32 | 0 | 2–3 minimal shared concepts/access boundaries | 28–35 |
| M3 | 26–32 | 8–11: chart template 6–8 + styling 2–3 | 0 | 18–21 |
| M3S | 0 | 0 | 32–44 bounded Service lifecycle, UI, audit and tests | 32–44 |
| M4 | 22–28 | 0 | 2–3 Service target/capacity validation | 24–31 |
| M5 | 14–18 | 0 | 2–3 Service release/recovery gates | 16–21 |
| M6 | 20–26 | 0 | 4–6 Service metrics, reconciliation/restore exercises | 24–32 |
| M7 | 8–14 | 0 | 2–3 bilingual Job/Service demonstration | 10–17 |
| Base total | 140–180 | 8–11 | 46–65 | **178–234** |

New base = 140–180 minus 8–11 deferred + 46–65 added = **178–234 hours**, a net increase of **38–54 hours**. Deferred work is not counted again as remaining V1 effort. Real-time log push was not separately committed in the old estimate, so deferring it earns **zero additional credit**. The excluded large-scale operations work was not present in the inspected plan, so removing that boundary likewise earns zero fictitious savings. Retained work is re-estimated explicitly by milestone; no reliability gate is traded for Service scope.

Keep AI evaluation **6–10 hours separately**: candidate confirmation/preparation/reference self-check/freeze, sequential attempts and review/scoring. Total revised scope is **184–244 hours**. At 10–12 hours/week, this is approximately **15.3–24.4 weeks**, or **16–25 whole weeks** for planning (10 h/week: 18.4–24.4; 12 h/week: 15.3–20.3). Phase 01 is M0+M1+evaluation = **32–43 hours**, previously 30–40; the increase is the 2–3 hour design task P1-09, not hidden evaluation time. Reassess after M1/M3S evidence; runtime prerequisites, reference preparation or symmetric repeats can require transparent re-estimation.

## Learning route: enough to proceed

| Dependency | ResearchDock experiment | Continue when |
| --- | --- | --- |
| Linux/network | Inspect permissions/process exits/ports and node-offline behavior | Can separate permission/process/network failures without exposing secrets |
| Containers | Statistics with read-only input, persistent output, nonroot UID and CPU/memory limits | Can reproduce valid/invalid cases and prove limits |
| Job vs Service | P1-09 contrast normal completion, desired/observed state and operation result | Can explain exit-0 differences, API acceptance vs readiness and stale state using separate matrices and the implemented local paths |
| Python/API | Deterministic CLI then validated Job submissions | Can test errors, stable output and trusted identity boundaries |
| SQL/state/idempotency | Concurrent submissions/claims, independent attempts and stale reports | Can explain transactions, uniqueness, rollback, fencing and manual reconciliation |
| Permissions | Two-user/admin Job matrix, then equivalent Service operation/access checks | Cannot bypass owner/project rules using IDs, logs, routes or operation endpoints |
| Service health/release | Isolated HTTP template; bad health, failed update and explicit rollback | Can distinguish desired/observed/operation states, diagnose each failure, recover stable image and verify cleanup without harming Jobs |
| Cloud/IaC | Recreate one chosen private-connected target and run explicit-target demos | Can explain routes/firewalls/state/reserves/budget; no cross-target failover claims |
| CI/CD | Build traceable images, fail a health gate, recover previous version | Can distinguish control-platform delivery from Service release and image rollback from data restore |
| Observability/recovery | Kill executor, disconnect/reconnect node, trigger alert and restore backup | Can show honest unknown/stale state, bounded load evidence, reconciled resources and measured recovery limits |
| Communication | Reproduce Job + Service scenario from English runbook and explain it in Chinese | Every hiring claim links to actual evidence, with clear scale limits |

Learn at each dependency boundary; no requirement to finish all courses first. B1/B2/B3 assess container/API/concurrency only, not Service deployment, health, rollback or recovery readiness. Preserve their prompts, gates, freeze rules and results; this change adds no evaluation task or rerun.

## Risks and portfolio delivery

Check [dated environment observations](ENVIRONMENT.md) and available Docker capacity before each runtime campaign. Service always-on capacity and shared reservations add risk: prioritize one template/instance, explicit ownership, bounded reconciliation and polling. Keep permissions, state truthfulness, limits, audit and restore gates if time slips; defer optional chart/UI work first. Neither loss of contact nor health-probe success proves all reliability properties. Verify target-specific budget, permissions and tool compatibility before expansion.

V1 portfolio evidence will cover a deterministic batch task, controlled HTTP Service release/recovery, shared access/resource policy, IaC and pipeline examples, metrics/alert and bounded fault/restore reports, English runbooks and Chinese explanation/recording. No large production operations roadmap, cross-project abstraction or independent-project implementation is implied. M7 readiness requires actual executed gates, not this planning document.
