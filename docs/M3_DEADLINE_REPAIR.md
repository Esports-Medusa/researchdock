# M3 deadline clock-domain repair — 2026-11-24

## Preserved failure and timestamp provenance

Original evidence: `runs/researchdock-api-20261111T032153-30628866/results.json`.
Its first failure references `worker-6ade599e06d24ee0ba8d9f1dddac9114.log`,
`api-1.log` and `failure-06.traceback.txt`. The Worker Docker JSONL and
`control-docker.jsonl` contain the execution observations. These files remain
unchanged. That run has six passed, one failed/blocked and six not-run gates.

| Timestamp | Source | Meaning |
| --- | --- | --- |
| `2026-11-11T03:26:55.736299+08:00` | Worker host log `at` | Diagnostic host observation time; not container elapsed time |
| `2026-11-10T19:26:07.795445172Z` | Docker inspect `State.StartedAt` | Actual Engine execution start |
| `2026-11-10T19:26:07.967457672Z` | Docker inspect `State.FinishedAt` | Engine-confirmed exit after approximately 0.172 seconds |
| New `ObservedAt` | Same Engine's `info --format '{{.SystemTime}}'` | Sample before inspect, used only for running duration |
| DB `clock_timestamp()` | PostgreSQL | Attempt leases and transactional state; unchanged |

The old running check mixed host UTC with Engine start time, incorrectly reaching
the 30-second limit because of approximately 48 seconds of clock offset. Worker
killed the container (exit 137, not OOM). API rejected TIMED_OUT with
`409 / deadline evidence / ValueError`, then accepted UNKNOWN. This was an
implementation clock-domain mismatch, not failed Docker availability in that run.

## Minimal repair and deterministic reproduction

Only `worker/runtime.py` and `tests/test_deadlines.py` change execution/test code.
Running duration now compares Engine `ObservedAt` with Engine `StartedAt`.
Stopped duration remains Engine `FinishedAt - StartedAt`. Start-response delay
never resets the start; host UTC is no longer execution evidence. Engine samples
are taken before inspect to avoid labeling a timely exit late solely because
the clock query completed after it. This is still Engine wall time, not a
guarantee against Engine clock jumps.

API report logic, Worker state ordering, cancellation precedence, heartbeat,
lease fencing, reservation handling, ownership checks and termination
confirmation are unchanged. API independently validates stopped duration and
rejects an unsupported timeout report; success still requires valid artifacts.

Executed `.local/api-venv/bin/python -m unittest discover -s tests -p test_deadlines.py`:

- Before repair: five tests, one expected failure in
  `test_host_clock_ahead_does_not_kill_short_normal_task`; the running duration
  was incorrectly classified as exceeded (`True is not false`). Fixed timestamps
  represent a host about 48 seconds ahead, a 30-second limit and a normal exit
  after approximately 0.17 seconds. No real sleep or Docker is needed.
- After repair: five tests passed. After adding explicit running-boundary and
  missing/backwards Engine-time coverage, all seven tests passed.

## Focused execution

The existing 13-gate entrypoint is `sh scripts/verify_cancel.sh`, documented in
[the cancellation runbook](../api/CANCELLATION.md). Unrelated complete M1/M2
suites were not run.

- `researchdock-api-20261124T025950-aaca76f7`: sandbox Docker socket permission
  denial; two passed, two failed/blocked (setup and cleanup), nine not run.
- `researchdock-api-20261124T030105-c4eb89b3`: approved outside-sandbox retry,
  daemon not reachable at the selected local socket; same gate counts. This does
  not establish that Docker is uninstalled. Both dependency and regression gates
  passed. No application runtime gate was reached in either attempt.
- `docker desktop start` then exited 0. Current focused execution:
  `runs/researchdock-api-20261124T035445-84631f4f/results.json`.
  Final status FAILED_OR_BLOCKED: **eight passed, one failed/blocked, four not run**.
  Command 16 failed while building the timeout fault image, before starting its
  cancellation scenario: BuildKit reported `unable to lease content: lease does
  not exist: not found` resolving the pinned Python base metadata. This is an
  environment/build failure, not a cancellation assertion failure. No builder
  reset, pruning, image substitution or gate bypass was attempted.

| Gate | Current execution |
| --- | --- |
| Project dependencies | PASSED |
| Review regression tests | PASSED: seven deadline tests and four verifier tests |
| Isolated PostgreSQL | PASSED |
| Migration and roles | PASSED |
| Image and API | PASSED |
| Normal completion and readback regression | PASSED |
| Queued cancellation and claim race | PASSED |
| Running cancellation confirms exit | BLOCKED building its fault image |
| Completion and cancellation races | NOT_RUN |
| Failed and timed-out terminal regression | NOT_RUN |
| Late natural exit and delayed start | NOT_RUN |
| Unconfirmed cancellation retains capacity | NOT_RUN |
| Owned cleanup and persistent outputs | PASSED |

Post-run OpenSSL comparison matched all 38 recorded source hashes; in-run source
drift is empty. All 58 referenced command output files exist. Of 29 commands,
28 exited 0 and the fault-image build exited 1. Worker normal completion exited
0 and reported SUCCEEDED; its Engine start/finish timestamps were
`2026-11-23T20:04:23.232113083Z` / `2026-11-23T20:04:23.610580167Z` (about 0.378
seconds), exit 0. Its report returned 200, owner download passed, terminal
immutability passed, and API shutdown is recorded. Earlier evidence is intact.

Current real normal completion is verified; current real timeout, late exit,
delayed start, running cancellation precedence, stale-lease/UNKNOWN capacity
and false cancellation acknowledgement checks remain unverified in this run.
Their existing assertions and production guards are unchanged; historical
baseline evidence is not a new passing result. The seven deterministic tests
support the clock fix and boundary behavior, not these unexecuted scenarios.

After restoring a usable local Docker build environment, run from Mac Terminal:

```sh
sh scripts/verify_cancel.sh
```

Review the new results, all 13 gates, source hashes and process/Docker logs before
closing the runtime repair. Do not rerun unrelated complete M1/M2 suites.

M3 and P1-09 understanding remain incomplete. No sub-agent, commit, push,
Service/cloud implementation, reconciliation or retry capability is introduced.

## Build retry and focused continuation — 2026-11-26

The previous results and script reconstruct command 16 as follows, executed
with the repository root as working directory:

```sh
docker --context desktop-linux build --platform linux/arm64 \
  -t researchdock-api-20261124t035445-84631f4f-timeout \
  .local/api-dev/researchdock-api-20261124T035445-84631f4f/fault-timeout
```

That context contains only `Dockerfile`, `fault.py` (copied from
`tests/worker_fault.py`) and `stats_cli.py` (copied from the trusted task).
The default context-local Dockerfile is:

```dockerfile
FROM python@sha256:a5a7017efc5969e00ae2b91c8eb0631049a569652aa4ffc4501769049ae45c72
COPY fault.py stats_cli.py /app/
USER 10001:10001
ENTRYPOINT ["python","/app/fault.py","timeout"]
```

Executed retry evidence:
`runs/m3-build-retry-20261126T031444-cbbbc789/results.json`. It records the exact
argument list, working directory, context file hashes, command output and exit
codes. `docker context show` returned `desktop-linux`; context-scoped
`buildx inspect` reported builder `desktop-linux`, docker driver, BuildKit
v0.34.0 and automatic Engine image loading. Build stderr independently names
that builder/driver. The same build exited 0. Engine image inspection exited 0
and returned `sha256:759762ec4b375668791f595578f0806c77411916971f35c56781d9a2b6112247`,
linux/arm64. Thus the built image is visible to the Engine used by verification.

The lease error did not recur during this retry. No builder reset, temporary
builder, context change, cache pruning or volume deletion was needed. A successful
retry does not establish the original BuildKit error's cause. Raw output is
retained locally with repository/home prefixes redacted; prior failure records
were not edited. A local ignored recording helper was used, without changing
application code or verifiers.

The authorized next execution is the unchanged `sh scripts/verify_cancel.sh`:
`runs/researchdock-api-20261126T135349-a2615ff6/results.json`.
The execution completed with **13 passed, zero failed/blocked, zero not run**.
This closes only the bounded timeout-repair acceptance, not all M3.

| Gate | Final result |
| --- | --- |
| Project dependencies | PASSED |
| Review regression tests | PASSED: seven deadline and four verifier tests |
| Isolated PostgreSQL | PASSED |
| Migration and roles | PASSED |
| Image and API | PASSED |
| Normal completion and readback regression | PASSED |
| Queued cancellation and claim race | PASSED |
| Running cancellation confirms exit | PASSED |
| Completion and cancellation races | PASSED |
| Failed and timed-out terminal regression | PASSED |
| Late natural exit and delayed start | PASSED |
| Unconfirmed cancellation retains capacity | PASSED |
| Owned cleanup and persistent outputs | PASSED |

### Post-run evidence audit

All 38 source SHA-256 values still match current files; no in-run source drift.
All 66 command entries exited 0 and all 132 referenced output files exist.
The separate `evidence-audit.json` records the actual post-run hash/file checks
and selected Worker/Engine outcomes without modifying `results.json`. No
application or verifier source changed during this continuation. The original
November 11 and November 24 failed records are retained.

| Assertion | Current observed evidence |
| --- | --- |
| Normal task/readback | `worker-0595fe3ccf7649629b9c21bdd13e41dd.log`: SUCCEEDED, process exit 0/report 200; Engine exit 0 after about 0.399 seconds; owner download and terminal immutability passed |
| Running cancellation | `worker-247a4dbc1ab347968ecb1cb3ebda9613.log`: CANCELLED/report 200; live-container false acknowledgement rejected with 409 before confirmed exit; reservation released only after completion |
| Completion/cancellation order | Cancel-first, completion-first and concurrent cases passed; cancelled results expose no success artifacts; repeated terminal reports rejected |
| Nonzero failure | `worker-49c326f8215247c3aca4b3629a8d7868.log`: FAILED; independently observed Engine exit 17 |
| Timeout and heartbeat | `worker-637ed0706a4d41789a1619f52e8fabfb.log`: TIMED_OUT/report 200; confirmed Engine exit 137 after about 6.236 seconds for a six-second limit; periodic heartbeat lease extended to 35.030344 seconds from attempt start |
| Late natural exit/delayed response | Both `deadline_boundary_checks` entries passed: injected three-second response delay, real exit 0, valid outputs, confirmed exit, TIMED_OUT and no success artifact metadata; Engine durations about 2.268/2.254 seconds exceeded the one-second limit |
| Independent API success guard | Direct SUCCEEDED report on the late task was reclassified TIMED_OUT using API-observed Engine start/finish, not Worker assertion |
| UNKNOWN and fencing | Live container remained running when cancellation lease expired; stale reports rejected, UNKNOWN retained reservation and blocked competing capacity; `unknown_capacity_retained_while_container_running` is true |
| Cleanup/persistence | Only this run's owned resources were stopped/removed by existing cleanup; successful artifacts remain valid after task-container removal; isolated stopped DB container, volume and network retained |

`control-docker.jsonl` supplies API-side independent Engine observations for the
normal, cancellation, timeout and late-exit cases; the Worker-specific
`.docker.jsonl` files supply executor observations and Engine clock samples.
`api-1.log` through `api-10.log` record controlled API generations for isolated
image-registry changes and shutdown, not multiple nodes. The Worker process
logs above contain no rejected report for the normal/timeout outcome.

Running deadline checks use Engine `SystemTime - StartedAt`; stopped checks use
Engine `FinishedAt - StartedAt` in both Worker and API. CLI response delays do
not change the execution start. API exit/ownership/resource checks, final
lease fencing and committed cancellation precedence remain enforced. Engine
wall-clock jumps remain an unverified limitation; no monotonic guarantee is made.
The independent review's exact publication-window test suggestion remains a
coverage limitation, not a newly closed feature. Reconciliation, retry policy,
node recovery, admin/load/UI and P1-09 understanding remain pending under
[Phase 03](phases/PHASE_03.md).

## Current ordinary-first regression reference — 2026-11-30

Subsequent migration/retry integration required a fresh ordinary-first check.
[M3 exit review](M3_EXIT_REVIEW.md) records the current normal Worker first claim,
confirmed exit 0, valid owner download and zero reservation separately from
retry-after-fault success. It also preserves the first HTTP-disconnect failure
and limits the fresh passing rerun to its observed scope. This supplements the
historical repair evidence; it does not accept whole M3 or identify that separate
transport interruption's cause.
