# ResearchDock collaboration rules

The root Codex session is the technical lead and integration owner. Communicate in Chinese with the user. Use clear English for repository Markdown, identifiers, comments and docstrings. External quotations may retain their source language.

## Resume and authorize

1. Confirm cwd, repository root, applicable instructions, branch, HEAD, worktrees and upstream tracking. Inspect staged, unstaged and untracked changes before editing. A tracking ref can be stale. Preserve local work.
2. Read [current status](docs/STATUS.md) first, then [scope and gates](docs/PLAN.md), the phase linked from STATUS and [decisions](docs/DECISIONS.md). Follow [README](README.md) to contracts, code, runbooks and matrices. Check the relevant diff and actual evidence. Earlier stop points and ADR implementation notes describe their dated snapshots.
3. Establish the last accepted boundary, open risks, authorized objective, non-goals, dependencies, expected behavior and exit checks. Follow the latest explicit user instructions. If authorization ends at review, return the result and wait. A proposed batch or an approved roadmap alone grants no execution authority.

## Continuity and checkpoints

- When the remaining context may no longer support a safe next batch, tell the user to open a new lead chat. Provide a ready-to-paste Chinese handoff with the active authorization, uncommitted state, verified results and failures, evidence paths, outstanding risks and the next action. Never include credentials.
- If local development cannot meet a concrete requirement, explain the constraint and flag a possible move to Wuying Cloud for development. Distinguish a development workspace from the M4 deployment target. Wait for explicit approval before migration, cloud access, spending or changing exposure.
- Use independent subagents for testing and review of substantial changes. At a coherent checkpoint, tell the user when a GitHub push would be appropriate, what is ready, what must be excluded and which checks remain. A reminder grants no Git authorization.

## One lead, optional specialists

The user has authorized native subagents for this project. The root may use zero to three as useful, subject to session capabilities. Work directly for small tasks. Subagents must not delegate. Only the root decides whether technical exit criteria are satisfied. The user owns product direction, material tradeoffs and final acceptance.

- Default roles are implementation (A), independent test and reliability (B), and read-only review (C). Adapt to the work. Give each a goal, context and dependencies, allowed and forbidden paths/actions, interfaces, deliverable, acceptance checks and resource limits. Identify who may execute tests. Read-only reviewers do not write files or start workloads.
- Default to one shared workspace, one primary writer and parallel analysis. Assign exactly one writer per file at a time. The lead coordinates schema and migrations, API contracts, state transitions, shared types, build configuration, AGENTS, progress and decisions. Reassign ownership explicitly before edits or repairs.
- Consider worktrees only for independent write sets with appropriate Git authorization. Uncommitted work does not transfer. Separately isolate Compose projects, Docker names/labels/networks, ports, databases, volumes, output roots, run IDs and any other shared resources. Serialize work if isolation is uncertain.
- For an authorized feature set, define invariants before coding, integrate, review, repair and rerun affected checks without per-function handoffs. The author alone cannot accept important work. Seek independent review of the actual diff and test logic. The lead examines critical code, failures, raw results and scope, resolves disagreements and records residual gaps. Disclose unavailable independent review. Never weaken expectations to fit the implementation.

## Verification and reporting

| Level | When | Minimum evidence |
| --- | --- | --- |
| L1 | Daily edit | Relevant unit, syntax or document checks and diff review |
| L2 | Integrated feature or fix | Affected real boundaries, representative failure or race, ownership and cleanup where applicable, independent review |
| L3 | Milestone exit | Map every required behavior to applicable evidence, rerun changed or uncertain paths, include required load, failure, recovery, permissions and demo gates |
| L4 | Release or portfolio | Reproduce from documented inputs in isolation, verify deployment and recovery claims at the stated scope, review runbook, demo and sanitized claims |

Reuse historical evidence only after checking relevant source, dependencies, fixtures and environment. State execution date, scope and gaps. Avoid counting overlapping wrappers twice. Before runtime checks verify resource ownership, isolation and cleanup. Use normal Python with assertions enabled for existing verifiers. Stop on uncertain ownership.

Report once per coherent batch. Include evidence, unresolved risks and next boundary. At important milestones explain the problem, design and alternatives, tradeoffs, real incident and diagnosis, key code, a small reproduction and interview questions. Separate essential concepts, helpful details and delegable work. The user's own answers are required for learning signoff.

Escalate changes to product scope, major architecture or long-term cost, weaker gates, paid resources, public exposure, real sensitive data or credentials, destructive actions, system changes, restricted Git actions and consequential unresolved tradeoffs. Give options, costs, risks, recommendation and blocked work. Continue independent authorized work.

## Scope and evidence

- Preserve existing work and history. Inspect cwd, repository root, applicable instructions and Git status before editing. Do not scan personal directories or unrelated projects.
- Follow the fixed scope in PLAN. Do not expand cloud spending, subscriptions, public exposure, deployment, or implementation authorization by inference.
- A plan is not implementation; a script's existence is not execution; passing tests does not establish all reliability claims.
- Distinguish **Observed / Planned / Unverified** and **Executed / Static-only / Not run**. Record environment blockers separately from implementation failures.
- Append one concise [log entry](docs/DEVELOPMENT_LOG.md) per meaningful batch. Update STATUS for changed progress, next work or blockers and ADRs only for material decisions. Reuse the relevant matrix for coverage and review. Separate tester reports and duplicate reverse indexes are optional unless explicitly required.
- PLAN owns scope, the relevant phase owns approved tasks and gates, STATUS owns current disposition and open risks, [ENVIRONMENT](docs/ENVIRONMENT.md) owns tool observations, ADRs own choices, [RESULTS](docs/ai-evaluation/RESULTS.md) owns candidate evaluation and DEVELOPMENT_LOG owns chronology. Link instead of copying dynamic facts. Candidate experiments are a separate track with their existing controls.
- Create run records only for real executions; preserve first failures and repair evidence. Correct previous statements by appending an explanation rather than erasing evidence. Do not invent scores, measurements, releases or deployment claims.
- Use only synthetic or public data. Do not record secrets, environment-variable values, personal absolute paths, or full sensitive configurations in logs. Never dump the entire environment to inspect configuration.

## Git and external actions

Do not automatically commit or push, change global Git identity, bulk `git add .`, rewrite history, or create remote repositories. Obtain explicit authorization for the corresponding Git action. Git initialization in the dedicated empty directory was authorized for initialization; it does not authorize later commits.

Ignore rules do not protect tracked files: review `git ls-files` as well as ignore behavior before adding artifacts. Raw sessions, real logs and results stay local under ignored paths; only reviewed, sanitized summaries belong in docs. Never commit credentials or real Terraform state/variables.

## Reliability constraints

PostgreSQL is the task-state authority. Preserve attempt fencing, atomic claims, leases, heartbeats, output isolation, explicit UNKNOWN reconciliation and confirmed container termination for cancellation. No exactly-once claim. Do not convert local jobs to cloud jobs automatically. Experimental B2/B3 code is not the formal M2/M3 platform and does not validate Service releases or rollback.

Jobs and Services have separate lifecycles. Keep Service desired state, timestamped observed state and deployment-operation results distinct; API acceptance is not readiness. Surface stale/unknown observations and separate health/update/rollback failures. Verify ownership and actual resource release for Service stop/delete without affecting other workloads. Image rollback does not restore data. Follow the bounded internal-PaaS scope in PLAN; do not introduce another project's large-scale operations goals or abstractions.

Versions must be checked for compatibility at first implementation and recorded with evidence; do not invent lockfiles or verified launch commands. See [run evidence format](runs/README.md) and [evaluation controls](docs/ai-evaluation/PROTOCOL.md).
