# Environment inspection

Inspection time: **2026-10-30T22:43:00+0800**, from `date '+%Y-%m-%dT%H:%M:%S%z'`. This is the local tool execution environment visible to this session. It is not evidence of a future Linux Worker, cloud host, VM, or all capabilities of the user's laptop. Paths in published records are repository-relative.

| Check command | Observed result | Classification |
| --- | --- | --- |
| `pwd`, `ls -la .` | Dedicated ResearchDock directory, initially empty | Executed |
| `git rev-parse --show-toplevel`, `git status --short --branch` | Initially not a Git repository or inside another repository | Executed |
| Explicit ancestor `AGENTS.md` existence checks, plus target listing | No applicable existing instructions found | Executed |
| `uname -srm` | Darwin 25.5.0 arm64 | Executed |
| `sw_vers` | macOS 26.5.2, build 25F84 | Executed |
| `sysctl -n hw.memsize` | Operation not permitted; memory amount Unknown | Executed; permission blocked |
| `df -h .` | Volume size 460 GiB; available 256 GiB at inspection | Executed; point-in-time capacity |
| `git --version` | Git 2.50.1 (Apple Git-155) | Executed |
| `python3 --version` | Python 3.14.7 | Executed; compatibility with future stack Unverified |
| `command -v docker`, `docker --version` | CLI not found in session PATH | Executed |
| `docker compose version` | Command unavailable because Docker CLI is absent | Executed; Compose version Unknown |
| `docker info --format '{{.ServerVersion}}'` | Command unavailable because Docker CLI is absent | Executed; daemon status Unknown |

A missing CLI differs from an installed CLI unable to connect to its daemon. No daemon connectivity conclusion is possible here. No software was installed. A denied optional memory query was not escalated; the unknown is recorded instead.

Git initialization was a separate authorized write action: the sandbox initially denied `.git` creation; an approved retry succeeded. Subsequent repository checks belong in [DEVELOPMENT_LOG](DEVELOPMENT_LOG.md).

## Unknown / Not checked

Physical memory; CPU core count; VM support and configured capacity; Linux execution node readiness; cloud account/permissions/region/spec/cost; actual AI model IDs, reasoning settings and account access; PostgreSQL, Terraform, Ansible, WireGuard and monitoring versions. These were outside this narrow inspection. No full environment-variable dump or unrelated project contents were read.

The macOS host does not satisfy the future Linux-node deployment acceptance by itself. Confirm dependency and image versions at implementation time; observed Python availability is not a pinned supported runtime. Recheck mutable capacity and versions when work begins.

## Recheck — 2026-10-31T01:57:33+0800

Executed from the same repository. Historical observations above are retained; this session has a different effective access result. Neither an approved retry nor a prior successful check proves present executable access.

| Check | Actual observation | Classification |
| --- | --- | --- |
| `uname -srm`; `sw_vers` | Darwin 25.5.0 arm64; macOS 26.5.2 build 25F84 | Executed / passed identification |
| `sysctl -n hw.memsize`; `sysctl -n hw.ncpu` | Operation not permitted, including outside-sandbox retry | Executed / permission blocked; RAM/core count Unknown |
| `df -h .` | 460 GiB volume; available 257–258 GiB across samples | Executed / point-in-time capacity |
| `type -a python3 git docker` | Python/Git resolve to system launchers; Docker not found | Executed / PATH check; no full PATH values recorded |
| `python3 --version`; `git --version` | Developer-tool launcher reports tools unavailable; same after retry | Executed / launch failure, not proof of uninstallation |
| Direct developer-tools Git/Python | Git cannot read its system gitconfig (permission denied); Python execution denied | Executed / permission blocked, including approved retry |
| Common Homebrew Python 3.13/3.14 executables | Operation not permitted, including approved retry | Executed / permission blocked, versions Unverified |
| Common Docker locations | Docker Desktop and OrbStack application paths absent; Docker executables absent from usual Homebrew/local/application bin paths | Executed / absent at checked locations; not a whole-machine installation inventory |
| `docker --version`; `docker compose version`; `docker info --format '{{.ServerVersion}}'` | Cannot invoke Docker; shell reports operation not permitted (127) | Executed / CLI unavailable; Compose and daemon status Unknown, not classified as installed-but-stopped |
| PostgreSQL direct `postgres --version` | PostgreSQL 16.14 (Postgres.app) | Executed / binary available, Python driver compatibility Unverified |
| Direct `pg_isready` using defaults | No response; exit 2 | Executed / default endpoint unavailable; not proof that no server runs elsewhere |
| `git rev-parse --show-toplevel`, `git status --short`, `git ls-files` | Blocked by launcher/system gitconfig access | Attempted / Blocked; root `.git` directory observed, tracked membership and current diff not verified |
| Minimal temporary container | No usable CLI/engine established | Not run / Blocked; no image pulled, container created or resource cleaned |
| Project venv/dependencies/reference checks | No accessible Python established | Not run / Blocked; no system Python changes |

Checks were limited to PATH resolution and common system/Homebrew/application locations, with no personal-directory scan. No installation, sudo, global configuration change, cloud action or existing resource cleanup occurred. An auxiliary Perl probe also failed because its runtime library was sandbox-blocked; it was not used as a workaround. No actual runtime freeze, model score or B3 race reproduction is claimed.

### Minimal manual recovery

1. In a normal local Terminal, run `git --version` and `python3 --version`. If they work, restore this agent session's access/reopen it; do not reinstall working tools. Only if Terminal also reports missing Apple tools, run `xcode-select --install` interactively. If Python remains unavailable, install an Apple-silicon-compatible Python from python.org. No command here was executed as an installation.
2. If Docker is already installed in another location, launch it and make its CLI available to the session. Otherwise install Docker Desktop **for Apple silicon** from the official Docker Desktop Mac installer and launch it. Verify `docker version`, `docker info` and `docker compose version`; then perform the minimal temporary-container check and record actual image/tag/digest/command/exit code. No image version is claimed tested yet.
3. Optional capacity confirmation: inspect memory in About This Mac or run `sysctl -n hw.memsize` in Terminal. Disk is sufficient for small drafts at inspection, but VM memory feasibility is still Unknown.

After access recovery, recheck Git status/tracked files/ignore behavior before promoting any artifacts; create only the project-local venv and isolated benchmark database. PostgreSQL can use the already observed binary or the authorized container engine later; no system PostgreSQL installation is currently needed.

## Recheck — 2026-11-02T09:12:31+0800

| Command/check | Current output or result | Exit code / classification |
| --- | --- | --- |
| `git status --short` | Apple launcher reports no developer tools found | Failed; Git state still inaccessible |
| `git --version` | Same developer-tools launch error | 1 / cannot execute through current launcher |
| `python3 --version` | Same developer-tools launch error | 1 / cannot execute through current launcher |
| `command -v docker` | No resolved executable | 1 / PATH not found |
| Explicit Docker Desktop application/bin, Homebrew bin and local bin checks | No such file or directory at all four checked locations | 1 / absent at checked locations only |
| Docker daemon and Compose | No CLI available to invoke | Not run / Blocked; no evidence to distinguish stopped daemon from wrong endpoint |
| Known Postgres.app `postgres --version` | PostgreSQL 16.14 (Postgres.app) | 0 / executable available |
| PostgreSQL connectivity | Project example configuration has no database target | Not run; no default-socket or unrelated-instance probing |
| `uname -srm` | Darwin 25.5.0 arm64 | 0 |
| `df -h .` | 460 GiB volume, 262 GiB available | 0 / point-in-time capacity |

Previously denied direct Git/Python paths and memory queries were not retried or bypassed. No global settings, system installation, database initialization, Docker context switch or resource deletion occurred. Terminal success has not been supplied, so a **confirmed session-only problem** cannot yet be distinguished from a machine configuration issue. The old default PostgreSQL no-response observation is historical, not a current endpoint test.

### One manual diagnostic step

From the repository root in a normal local Terminal, run:

```sh
sh scripts/diagnose_local.sh
```

Return its version/path/status/exit-code lines. The [script](../scripts/diagnose_local.sh) redacts personal path prefixes and Docker endpoint/context values, does not load `.env`, and never starts software or connects to PostgreSQL. It uses only the selected local Unix Docker socket; nonlocal or unresolved targets are reported as Not run. It classifies connection failures without assuming the daemon is stopped. Exit 0 means these probes passed, **not** that a task/container acceptance passed. Exit 1 means prerequisites remain blocked; exit 2 means invalid arguments. A successful normal-Terminal check paired with current session failures would establish the session access discrepancy and favor restoring session access rather than reinstalling tools.

Script validation executed: `sh -n scripts/diagnose_local.sh` (0), `sh scripts/diagnose_local.sh --help` (0), invalid-argument handling (2). Its full probe mode was not rerun in this session because it would repeat already observed failures. Docker target branches require later runtime confirmation.

## 2026-11-06 — User Terminal evidence versus agent session

**User local Terminal validation**, supplied in this conversation (not independently
executed by the agent): Git 2.50.1; Conda Python 3.13.12; Docker CLI/Engine 29.9.2;
Docker Desktop 4.97.0, context `desktop-linux`; client darwin/arm64, server
linux/arm64; Compose v5.6.1. The user reports PATH repair and successful
`docker run --rm hello-world`, including image pull and Hello from Docker output.
Reported digest: `sha256:c567b231f65614688711a75f31518a064258a51d442117a3e771a3a8fdba78ef`.
An explicit numeric exit code was not supplied; preserve this as reported success,
not an invented captured command record. This establishes reported local Docker
baseline availability, not statistics-task/P1-06/P1-07 acceptance.

**Agent session check:** `git status --short` and `python3 --version` still emit
the Apple developer-tools launcher error; `docker --version` is not executable
and the shell reports operation not permitted (combined command ends 127).
Individual Git/Python exit codes were not captured in this brief recheck.
No direct-path retries, environment scans, permission bypass or installation
were attempted. The user Terminal evidence and session behavior differ; a local
Docker reinstall is not requested.

**Project runtime choice:** Python 3.13.x, standard library only. The single
[verification entrypoint](../scripts/verify_local.sh) creates a project-local
venv without pip; no Conda-base installation. The image resolution input is
`python:3.13-slim-bookworm`, explicitly `linux/arm64`. Official Python image
[documentation](https://hub.docker.com/_/python) was consulted for the minor/Debian
variant and ARM64 support. The runner must record the actual pulled digest,
image ID, architecture and Python version; no digest or patch version has been
invented for the statistics image. Each build uses the resolved immutable digest.
Dependencies/image compatibility remain execution-gated.

**Executed here:** `sh -n scripts/verify_local.sh` exit 0; invalid-argument guard
exit 2; whitespace scan found no matches. **Not run:** Python syntax/import,
venv creation, CLI tests, image pull/build, mounts/persistence/resource/timeout
probes. At 2026-11-06T14:23:19+0800 no new task run record existed. In the normal
Terminal run `sh scripts/verify_local.sh` from the repository root, then return
the printed `runs/<run_id>/results.json` and any referenced failure logs. If
bootstrap fails before a run record, return the Terminal error instead.

## Reviewed local run — local-20261106T142929-25859708

Read the actual local `results.json` and all referenced command logs on 2026-11-06.
The run used Python 3.13.12 on Darwin arm64, 14:29:29–14:29:36 +08:00.
Before the repair, OpenSSL SHA-256 checks matched **all 11** recorded source/fixture
files, including the runner, wrapper, Dockerfile, probe and task tests. This is
file-level attribution, not a verified Git revision (Git remains inaccessible).

Host contract and publication-failure checks passed: command 1 ran three unit
tests successfully; commands 2–16 returned the specified success/refusal/invalid
input/I/O exit codes. Synthetic cleanup/publication error messages in the unit
test log are expected injected failures, not a failed test suite.

First unexpected failure was **command 21**, exit **1**, empty stdout:

```sh
docker --context desktop-linux pull --platform linux/arm64 python:3.13-slim-bookworm
```

Key stderr from local `0021.stderr.txt`:

```text
failed to authorize: failed to fetch oauth token: Post "https://auth.docker.io/token": EOF
```

This locates the blocker in the registry-token request during image pull.
It does not identify whether the interruption originated in a proxy, VPN,
network path or remote service, and does not prove invalid credentials.
Commands 17–20 successfully resolved the local context and queried Engine
29.9.2, linux/arm64, and Compose v5.6.1: no CLI-path or engine-connectivity
failure is evidenced in this run. Image inspection/build/architecture assertions
were not reached. No task container was created; the cleanup pass is an empty
owned-set check, not container functionality or termination evidence.

Repair: the runner now retries only this specific token-EOF failure, at most
three pulls with 2/4-second waits, retaining command output/exit codes and
attempt metadata. Other failures and exhausted retries still fail the phase;
no cached-image fallback or gate bypass. Only the runner and its test file among
the recorded sources changed; the host task, wrapper, Dockerfile, probe and
fixtures still match the old evidence. Added retry tests are **Not run** because
the session cannot execute the project Python. Network recovery and P1-07 remain
unverified; a new unified-entrypoint run must supply the actual outcome.

## Accepted M1 runtime — 2026-11-06

Reviewed user local Terminal run `local-20261106T155334-e8fada40`, with all six
check groups passed and all 11 recorded source/input files matching current
hashes. [M1 acceptance](M1_ACCEPTANCE.md) owns gate mapping and limits.

- Host: Python 3.13.12, Darwin arm64, project venv.
- Container: Linux ARM64/aarch64, Python 3.13.18, image default UID/GID
  10001:10001; tested host-mapped UID/GID 501:20.
- Resolved base: `python@sha256:a5a7017efc5969e00ae2b91c8eb0631049a569652aa4ffc4501769049ae45c72`.
- Built image: `sha256:e1cb7c655c42424bebde972f331a91eca9acb54ab7d204e73af5968e7521ee0b`.
- Recorded tag: `researchdock-statistics:local-20261106T155334-e8fada40`.
- Effective tested limits: one CPU, 256 MiB/no extra swap; observed CPU
  throttling, memory OOM and separately confirmed deadline termination.

The successful base pull took one attempt. The earlier EOF is preserved; no
cause or retry-based cure is inferred from later availability. No new container
execution occurred during this evidence review. Agent Git access still fails;
previous Python denial is retained without repetitive probing. Read-only
OpenSSL/jq/cmp evidence checks succeeded. M2 PostgreSQL readiness is not implied.

## M2 submission environment preparation — 2026-11-06

P2-01 evidence update: user reports the focused artifact unittest command ran
twice locally, both `Ran 7 tests` / `OK`. No raw run file was supplied and no
current-session test execution or new run record is claimed. Accepted scope is
the seven existing contract cases, not authentication or persistence.

The new `sh scripts/verify_api.sh` entrypoint uses a separate Python 3.13 venv
under `.local/api-venv`. FastAPI/Pydantic 2, psycopg binary and Uvicorn constraints
are declared in `api/requirements.txt`; pip resolution/check/freeze and exact
versions will be recorded during execution. These are not installed/locked or
verified in this session. Consulted primary documentation:
[FastAPI types](https://fastapi.tiangolo.com/python-types/),
[psycopg installation/support](https://www.psycopg.org/psycopg3/docs/basic/install.html),
[official PostgreSQL image](https://hub.docker.com/_/postgres).
Psycopg documents Python 3.13/PostgreSQL 16 within its support ranges, but notes
unofficial distributions such as Conda are not in its tested matrix; actual
project-venv integration must pass, not be inferred from documentation.

Planned executable database target is a new unique labeled Docker container and
named volume per run, official `postgres:16-bookworm` resolved for linux/arm64,
random loopback port and database `researchdock`. Actual image digest/ID/server
version will be captured; none is invented here. No Postgres.app instance,
existing project DB or default host socket is used. Runtime DB role is distinct
from the migration administrator and has no update/delete/DDL privileges.
Per-run credentials stay in private mode-0600 ignored files, never logs.

Implemented but **Not run**: dependency resolution, image pull/start, migrations,
DB constraints, real HTTP, synchronized concurrent submissions, API restart
persistence and confirmed owned-process stop. Agent Git inspection still fails;
known Python/Docker restrictions were not repeatedly probed. Shell syntax and
static review are the only current-session verification. The new entrypoint
retains separate run records, stopped database container/volume and data; it
does not rerun accepted M1/P2-01 tests or delete existing resources.

## User Terminal evidence accepted and Worker preparation — 2026-11-07

The earlier submission-slice Not run statements above describe preparation at
that time. They are superseded for its recorded snapshot by the user's run
`researchdock-api-20261106T230914-62da0b7d`: nine PASSED gates, nine matching
pre-edit source hashes, 15 successful commands and real PostgreSQL/HTTP evidence.
See [acceptance scope and versions](M2_SUBMISSION_ACCEPTANCE.md). The database
remained running during API process restart; no DB restart/crash recovery claim.

This session's Git status attempt still failed through xcode-select. The known
Python/Docker session-access failures were not repeatedly diagnosed or bypassed.
No agent-session Python, SQL migration, Docker or Worker execution occurred.
Shell syntax check of the new verification entrypoint passed; manual code/SQL
review is static-only, not parser/runtime evidence.

The Worker verifier reuses the existing isolated Python 3.13 API environment and
requirements, PostgreSQL 16 Docker isolation, and M1 pinned ARM64 Python base.
It records newly resolved identities rather than assuming an unchanged task or
DB image. It adds separate control-role/Worker credentials and owned task
containers. Normal statistics code, its accepted Dockerfile and benchmark
materials are unchanged. Runtime gates remain **Not run / session blocked**;
no new run directory or synthetic success evidence was created by the agent.
User entrypoint: `sh scripts/verify_worker.sh`; details in the
[Worker runbook](../worker/README.md).

## Worker verifier failure review — 2026-11-10

User local Terminal run `researchdock-api-20261108T101805-434e7c3e` supplies
successful dependency, Docker PostgreSQL, migration/separated-role and cleanup
evidence. Its command 12 `docker --context desktop-linux build ... --tag
researchdock-api-20261108T101805-434e7c3e-statistics tasks/statistics` exited 1:
`repository name must be lowercase`. This is a verifier-generated image-name
error, not evidence of a daemon, network, base-image or API/Worker failure.
No image build steps or API/Worker processes ran. Cleanup commands 13–17 exited
0, with the project database's stopped state confirmed. All 28 pre-edit source
hashes matched; the original evidence directory remains unchanged.

The current repair changes only the verifier, focused tests and records. Known
session restrictions were not probed again; shell syntax passed, while new
Python regression tests and repaired Docker execution remain Not run. No new
environment blocker is inferred from this invalid-name failure.

## Worker acceptance and readback preparation — 2026-11-10

User Terminal run `researchdock-api-20261110T202610-601fb998` passed eleven gates;
all 29 pre-edit hashes matched. Image identity/scope are recorded in
[Worker acceptance](M2_WORKER_ACCEPTANCE.md). Earlier failure remains preserved.
This proves a local single-host loop, not remote nodes or DB restart recovery.
Readback uses the same project environment/dependencies/roles. No new system
software or database was started by the agent. Known access restrictions were
not probed again. Shell syntax passed; new Python/filesystem/HTTP/Docker checks
remain Not run. User entrypoint: `sh scripts/verify_readback.sh`.

## M2 closure and cancellation preparation — 2026-11-10

The user's readback run `researchdock-api-20261110T204625-b34ef7ce` passed eleven
gates with all 34 pre-edit hashes matching and no in-run drift. All 29 commands
exited zero; referenced outputs, affected unit results and API logs were reviewed.
See [M2 acceptance](M2_ACCEPTANCE.md) for original gate mapping and local-only
limits. No agent-session Python/PostgreSQL/Docker execution is claimed.

New cancellation code uses existing dependencies/project venv, roles, Docker
adapter and isolated verifier setup. Migration 003 is new; old migrations and
historical runs remain unchanged. Shell syntax passed; migration/cancellation
and affected runtime regressions are Not run pending `sh scripts/verify_cancel.sh`
in the user Terminal. Known Git/runtime restrictions were not probed again.

### Cancellation evidence review — 2026-11-11

User local Terminal cancellation verification passed all eleven gates; all 37
source hashes matched. See [acceptance](M3_CANCELLATION_ACCEPTANCE.md) for image,
scope and original logs. No agent Python/Docker execution or repeated environment
probe; no cross-node or database restart claim.

### Post-review repair status — 2026-11-11

Independent review completed; [two repairs](M2_M3_REVIEW.md) are implemented but
Python/real PostgreSQL/Docker verification is Not run in this session. Shell
entrypoint syntax passed. The earlier eleven-gate user result applies to the
pre-repair 37-file snapshot; it does not certify modified code. No historical
run was changed and no new runtime result was fabricated.

## Focused M3 repair execution — 2026-11-24

Git and project-local Python executed successfully in this session. The first
focused run was denied access to the local Docker socket; the approved
outside-sandbox retry then found the daemon unreachable. `docker desktop start`
exited 0. The subsequent focused run executed real isolated PostgreSQL, API,
Worker normal completion and queued cancellation; its fault-image build failed
with BuildKit content-lease metadata resolution error. This does not imply
Docker is absent, or that a cancellation assertion failed. No builder reset,
global cleanup or unrelated resource mutation was attempted. See
[execution records and gate counts](M3_DEADLINE_REPAIR.md).

## Build retry and focused runtime — 2026-11-26

Standalone retry of the exact preserved fault-image build succeeded. Current
context and actual builder were desktop-linux, docker driver, BuildKit v0.34.0;
Engine image inspection confirmed local ARM64 image availability. No builder
reset, temporary builder, context change, cache pruning or unrelated volume
cleanup was needed. This does not establish why the old lease error occurred.
The unchanged focused verifier then completed successfully; see
[the authoritative build/runtime audit](M3_DEADLINE_REPAIR.md). Existing failed
records and retained resources are preserved. No whole-M3, remote-node or
database restart-recovery acceptance is implied.

## Manual UNKNOWN reconciliation execution — 2026-11-26

The focused verifier reused the project Python/API dependencies, isolated
PostgreSQL roles, pinned statistics build and accepted immutable timeout fault
image. No new package, system installation or existing-resource cleanup was
needed. First execution failed in a verifier DELETE-exception expectation;
existing DB privilege denial was correct. After correcting only that expectation,
the fresh run passed. See [actual runs and audit](M3_RECONCILIATION_ACCEPTANCE.md).

Adapter-unavailable coverage directed only an isolated API generation to a
nonexistent local Docker socket via a test-side PATH wrapper. This did not stop
the Engine, alter global context or prove physical-node disconnect/recovery.
The control API itself never stopped containers during reconciliation. Operator
termination in the verifier was restricted to that run's owned container.
DB/volume/network and both evidence directories were retained after owned cleanup.

## Bounded retry and shared regression — 2026-11-30

Reused project API dependencies, isolated PostgreSQL and pinned ARM64 image base.
Rebuilt the trusted statistics image with narrow error classification; the real
permission fault affected only verifier-owned output directories. No new external
dependency, global Docker context/builder recovery or unrelated-resource cleanup
was needed. Fresh retry and reconciliation runs retained their DB data/evidence.
The shared unavailable-adapter case remains an isolated missing-socket injection,
not physical node loss. See [actual source/gate audits](M3_RETRY_ACCEPTANCE.md).

## Frontend/browser runtime — 2026-12-01

Observed / Executed: local Vue/Vite build and actual isolated installed Google
Chrome renderer work with the existing real Docker/PostgreSQL/API/Worker target
when launched with approved outside-sandbox execution. Actual toolchain resolution,
Node/npm/browser versions and compatibility sources are in the frozen
[web setup](../web/README.md), run command outputs and [UI acceptance](M3_UI_ACCEPTANCE.md).
The npm-generated lockfile is real; cache remains local under ignored .local.
No global Node/npm or browser installation/profile change, dependency lock guess,
public listener or backend CORS change. Runtime private credentials are not in
frontend build/URL/browser storage or public run evidence.

The first UI run failed before browser startup on Docker Hub anonymous-token EOF;
its command/stderr/results remain. UI setup now explicitly reuses/inspects the
accepted immutable local PostgreSQL image instead of requiring registry freshness.
Default existing verifier pull behavior stays unchanged. Actual database digest/
architecture/server version are still checked, and original resources retained.
See UI acceptance for first failure, final execution and bounded statements; this
is not an availability claim for other sessions or production identity/deployment.

## Phase 0 local recheck — 2026-12-22

Observed on Darwin arm64 in the project workspace. Earlier launcher failures describe earlier sessions.

- Executed version checks for Git 2.50.1, host Python 3.14.7, project Python 3.13.12, Node 26.7.0, npm 11.19.0 and psql 16.14. Project pip check passed with caching disabled by the environment. Installed metadata showed FastAPI 0.162.0, Pydantic 2.14.3, psycopg 3.3.8, Uvicorn 0.54.0, Vue 3.5.46, Vite 8.4.0 and Playwright 1.65.1. API requirements are ranges. The web lockfile is tracked.
- Docker CLI 29.9.2 and Compose v5.6.1 responded. The sandbox denied socket access. An approved read-only server version query returned 29.9.2. A name-filtered container state count for `researchdock-api-` returned 95 exited entries and no running matches. This is a naming observation only. It grants no permission for cleanup.
- The historical mixed demo recorded PostgreSQL 16.16 inside Docker. The host client version does not establish server health. No database connections, container changes, image checks, browser launch, build, dependency installation or end-to-end runtime checks were performed in this recheck. See [verification results](DEVELOPMENT_LOG.md#dl-20261222-001).

## Local delivery — 2026-12-23

Two new ARM64 source exports used separate project environments. The first
package install failed at network access inside the sandbox. The authorized
retry and a second clean install completed. No host package, Docker setting or
global configuration was changed. See the [runbook](M3S_RUNBOOK.md#reproduce-safely-from-a-clean-isolated-starting-point)
for setup and the [batch record](DEVELOPMENT_LOG.md#dl-20261223-001) for verification.

- Python 3.13.15 in the fresh venv. [Local constraints](../api/local-constraints.txt)
  came from the prepared 3.13.12 environment. Both fresh installs passed pip
  dependency checks. These pins describe a tested resolution without package
  hashes or a cross-platform guarantee.
- Node 26.7.0 and npm 11.19.0. The reviewed web lockfile installed 37 packages
  in each fresh directory. The final demo used installed Chrome 159.0.8154.113
  in a headless isolated profile.
- Docker Desktop context `desktop-linux` reported Engine 29.9.2, 10 CPUs and
  8,319,504,384 bytes. PostgreSQL reported 16.16 in the final demo. Both registered
  linux/arm64 base digests were already available. Workloads were built locally.
  Mock checks cover missing images, unexpected platforms and Engine errors.
  No empty-registry-cache download, unprepared machine, other architecture,
  hosted CI runner or cloud environment was tested.
