# M1 engineering acceptance — 2026-11-06

**P1-06, P1-07 and P1-08: accepted for the bounded local statistics task.**
Evidence was executed in the **user's local Terminal**, not the agent session:
`runs/local-20261106T155334-e8fada40/results.json`, 15:53:34–15:58:08 +08:00.
Raw run data remains local/ignored; this is the reviewed summary. P1-09 learner
understanding, model selection and full Phase 01 completion remain pending.

## Evidence audit

- All 11 recorded source/fixture SHA-256 values match current files: task,
  Dockerfile/build ignore, wrapper/runner, probe, original tests and four inputs.
- All 266 command entries have their 532 referenced stdout/stderr files present.
  Six check groups passed; 17 created containers have confirmed termination and
  the final unresolved-container list is empty.
- Six unit tests passed, including publication/cleanup failure injection and
  bounded pull retry behavior. Normal host exits were 0; preexisting-output/I/O
  failures 1; malformed input failures 2 with diagnostics and no final artifacts.
- Independently recomputed completion hashes for both host and both container
  successful outputs. JSON and CSV are byte-identical across all four directories.
  The runner verifies exact expected schema/numbers and unchanged input hashes.

| Acceptance | Observed support |
| --- | --- |
| P1-06 deterministic contract | Host normal/invalid cases, clean outputs, refusal of existing results, six unit tests; unchanged source hashes |
| P1-07 image/runtime | ARM64/default image UID 10001; effective UID/GID 501:20; Python 3.13.18; recorded immutable base and built image identities in ENVIRONMENT |
| Read-only input / persistent output | Write-denial probe, input hashes, private writable output mounts; host-side validation after each named container removal |
| CPU cap | 1 CPU; cgroup `cpu.max=100000 100000`; 30 additional throttled periods under bounded two-process probe (`0227.stdout.txt`) |
| Memory cap | 268435456 bytes, no extra swap; bounded allocation probe exited 137 with OOMKilled true (`0238.stdout.txt`) |
| Timeout | Two-second sleep-probe deadline; kill succeeded; inspect shows exited/not running, OOMKilled false, exit 137; wait agrees (`0259`/`0260` stdout) |
| Cleanup | Ownership-label check, confirmed exit, removal and empty subsequent exact-name query; no unresolved containers |
| P1-08 closure | Reviewed documented entrypoint, assertions, original failure, repaired code, passing run, output hashes, scope and limits; status/log/runbook updated |

The old run `local-20261106T142929-25859708` remains intact: host passed, registry
token EOF blocked pull, container gates Not run. The passing run pulled on its
first attempt; this does not prove that retries repaired the external network.
No old failure was overwritten and no passing suite was rerun during acceptance.

## Reproducibility and boundaries

The [task runbook](../tasks/statistics/README.md) and unchanged
`sh scripts/verify_local.sh` entrypoint match the executed workflow. Each run
records the resolved digest and actual task image; rerunning the floating base
tag may resolve newer content, so equivalence must be judged against recorded
identities. The successful run's image identity is recorded in
[ENVIRONMENT](ENVIRONMENT.md#accepted-m1-runtime--2026-11-06).

Evidence covers macOS/ARM64 + Docker Desktop Linux/ARM64 and synthetic fixtures,
not every filesystem/platform or production load. The timeout probe validates
the local runner termination path, not Worker leases/cancellation/fencing.
Publication is not a two-file atomic transaction or a power-loss durability
guarantee. Git history/tracked membership remain inaccessible in this agent
session; source attribution uses hashes, not an invented commit. No commit,
release tag, cloud deployment, benchmark freeze or comparative model score exists.

New P2-01 files added after this audit do not change any of the 11 accepted
sources and are **not covered by M1's passing test result**. Their focused tests
remain pending separately in [Phase 02](phases/PHASE_02.md).
