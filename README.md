# ResearchDock

**Product target:** A lightweight internal self-service platform for small research and development teams, supporting reproducible batch jobs and controlled deployment of containerized services.

ResearchDock is a limited internal PaaS with a research-task focus. It develops and demonstrates junior DevOps, developer productivity, cloud operations and research-computing support skills. This is a product direction, not a claim that these capabilities exist. See [ADR-007](docs/DECISIONS.md#adr-007).

## Local platform

The local single-node implementation runs a trusted statistics Job and a fixed stateless HTTP Service. See [current status and open issues](docs/STATUS.md) for the engineering boundary and [the operator runbook](docs/M3S_RUNBOOK.md) for the supported local environment and reproduction limits.

- The [Vue client](web/README.md) polls the [FastAPI API](api/README.md). PostgreSQL owns state and shared capacity. The API also inspects the local Docker Engine and reads shared Job outputs.
- A [Worker](worker/README.md) claims one attempt, heartbeats, runs the [statistics image](tasks/statistics/README.md) and reports the outcome. The API verifies exit and validates [owner downloads](api/READBACK.md). See the [Job demo](docs/M3_DEMO.md) and [test matrix](docs/M3_TEST_MATRIX.md).
- A [Service agent](service_agent/README.md) continuously observes the approved HTTP container. [Desired state, observations and operations](api/SERVICES.md) are separate. See the [mixed demo](docs/M3S_DEMO.md), [test matrix](docs/M3S_TEST_MATRIX.md) and [formal signoff and limitations](docs/M3S_EXIT_REVIEW.md#formal-engineering-signoff--2026-12-08). Earlier status lines in the demo and matrix describe their delivery dates.

## Product direction

Researchers will submit a trusted statistics Job, select its execution target/resources, follow status/logs, cancel it and download results. Developers will deploy one trusted stateless HTTP Service template for one example project/test environment, choosing allowlisted image versions with health checks, controlled access and recovery to the previous stable version. Administrators will manage permissions, audit, nodes, delivery and bounded recovery. The chart template, UI polish and real-time log push are deferred; core reliability remains required.

The route stays local-first, then local plus one public cloud using Docker/Compose. A workload explicitly chooses its target; no automatic cross-environment failover is planned. A local VM is not a complete private cloud. FigColor's real production environment is excluded; any related example is an isolated demo.

Large-scale cross-region/cluster/country production operations belong to a separate independent project, not this roadmap or Future Work. No independent project is created here. See [scope and exclusions](docs/PLAN.md#fixed-scope) and [lifecycle distinctions](docs/PLAN.md#data-and-lifecycle-invariants).

## Documentation map

| File | Authority |
| --- | --- |
| [PLAN](docs/PLAN.md) | Single overall plan, scope, milestones and learning route |
| [Phase 01](docs/phases/PHASE_01.md) | M0, learning, evaluation and M1 checklist |
| [Phase 02](docs/phases/PHASE_02.md), [03](docs/phases/PHASE_03.md), [03S](docs/phases/PHASE_03S.md) | Job and Service engineering gates and delivery history |
| [STATUS](docs/STATUS.md) | Current facts, blockers and ordered next actions |
| [DECISIONS](docs/DECISIONS.md) | Stable ADRs and changes in reasoning |
| [DEVELOPMENT_LOG](docs/DEVELOPMENT_LOG.md) | Timestamped work actually performed |
| [ENVIRONMENT](docs/ENVIRONMENT.md) | Observed environment and unknowns |
| [Evaluation protocol](docs/ai-evaluation/PROTOCOL.md) | Fairness, scoring and selection rules |
| [Evaluation tasks](docs/ai-evaluation/TASKS.md) | Frozen-task specifications and standalone prompts |
| [Evaluation results](docs/ai-evaluation/RESULTS.md) | Candidate evidence and results |
| [Benchmark preparation](benchmarks/README.md) | Future seed, fixture and evaluator freeze rules |
| [Run records](runs/README.md) | Actual execution evidence and raw-log boundaries |
| [AGENTS](AGENTS.md) | Stable engineering collaboration rules |

## Verification

Use a fresh source directory on an ARM64 Mac with Python 3.13, Node >=22.12.0 and npm. The integrated demo also needs a local Docker Desktop Engine and installed Google Chrome. Follow the [runbook](docs/M3S_RUNBOOK.md#reproduce-safely-from-a-clean-isolated-starting-point) for image sources, networking, teardown and other checks.

```sh
sh scripts/local_delivery.sh setup
sh scripts/local_delivery.sh quick
sh scripts/local_delivery.sh demo
```

The quick suite uses [product-owned synthetic inputs](tests/fixtures/statistics/) and needs no Engine. The demo builds the workloads and web app, checks Service actions in Chrome and drives two Jobs through the API and Worker. Run `sh scripts/local_delivery.sh lifecycle` for controlled failures and recovery. Use normal Python with assertions enabled.

These entries work without Git metadata, previous run records or benchmark drafts. A fresh source export still uses host tools and may reuse verified image layers. This scope excludes the older standalone Job replay scripts, which have their own prerequisites. See [current coverage](docs/STATUS.md#open-risks-and-local-batch), [statistics acceptance](docs/M1_ACCEPTANCE.md) and the [code study index](docs/M3S_EXIT_REVIEW.md#m3m3s-code-reading-index).
