# Local statistics task — P1-06/P1-07

P1-06/P1-07 engineering acceptance is confirmed from user local Terminal run
`local-20261106T155334-e8fada40`; P1-08 evidence closure is complete. See
[the acceptance review](../../docs/M1_ACCEPTANCE.md) for source hashes, actual
image identity, gate evidence and limits. No agent-session execution is claimed;
there is no reason to rerun the full suite for this documentation-only closure.

Evidence update: local run `local-20261106T142929-25859708` passed host contracts
and publication-failure tests, then failed during the base pull's Docker Hub token
request (EOF). Container checks were not reached. The repaired runner retries
only that specific failure up to three pulls, waiting 2/4 seconds and retaining
each command's output/exit code. Persistent EOF and all other errors still fail;
no image identity or runtime assertion is removed. The subsequent accepted run
passed all checks; preserve both directories. Its first pull succeeded, so it
does not prove that retry behavior repaired the external network.

## One verification entrypoint

From the repository root in the working local Terminal:

```sh
sh scripts/verify_local.sh
```

Prerequisites: Python **3.13.x** (the user reports Conda 3.13.12), Git for later
change review, and Docker Desktop's local `desktop-linux` context. The wrapper
creates `.local/statistics-venv` using `venv --without-pip`; all code uses the
standard library, so no dependency is installed into Conda base or system Python.
It refuses another Python minor version or an incompatible existing venv instead
of silently rebuilding it. Bootstrap errors exit nonzero in the Terminal before
a run record exists; return that error if no record path is printed.

The runner creates a unique ignored `runs/local-<time>-<random>/` containing
`results.json`, per-command redacted stdout/stderr, exact argv/exit codes/timing,
source/input hashes, image identity and persistent output directories. Failed
runs are retained; rerunning creates a new record. Return `results.json` and the
numbered logs referenced by any failure. Never replace a failed record with a
later success. A nonzero script exit or any non-PASSED check prevents overall
acceptance. Unexpected interruption can leave a RUNNING record; it is not success.

The script never sets a global Docker context. It explicitly uses `desktop-linux`
and refuses a non-Unix endpoint. It pulls `python:3.13-slim-bookworm` for
`linux/arm64`, resolves its actual repo digest, and builds from that immutable
digest for the run. The tag is a resolution input, not a claimed tested image ID.
The official [Python image documentation](https://hub.docker.com/_/python)
lists this Python minor/Debian variant and ARM64 support; actual compatibility,
patch version and image identity still require execution. The unique built image
and base cache are retained for reproduction, not pruned. No server ports or task
network access are enabled.

## Contract

```sh
.local/statistics-venv/bin/python tasks/statistics/stats_cli.py \
  --input tests/fixtures/statistics/valid.csv --output-dir <fresh-empty-directory>
```

The output directory must already exist, be empty and writable. The project owns a separate set of
synthetic test inputs under `tests/fixtures/statistics/`. Benchmark seeds, reference code,
evaluators and candidate results are never modified or imported by the task.
The formal CLI is a reviewed adaptation of the public B1 algorithm, with its own
publication handling and completion marker; this is not promotion of a private
reference or a model-comparison result.

CSV is UTF-8 with exactly `group,value` headers. Reject extra/duplicate/missing
headers, malformed CSV, missing/extra cells, empty groups, nonnumeric/nonfinite
values and zero rows. Produce lexicographically sorted groups with count, mean,
min and max in compact UTF-8/LF `summary.json` and LF `summary.csv` (header:
`group,count,mean,min,max`). Exit 0 means computation/publication/cleanup completed;
exit 2 means invalid input/arguments; exit 1 means I/O/internal publication failure.
Diagnostics go to stderr. Existing results are refused without deletion or overwrite.

Consumers must require **exit 0 AND both validated summaries AND a valid
`_SUCCESS.json`** containing schema version 1 and both file SHA-256 hashes.
Temporary files are fsynced before exclusive hard-link publication. The completion
marker is published last; ordinary errors roll back only files created by this
invocation. Cleanup failure returns nonzero and attempts to invalidate the marker.
An interrupted process may leave partial files; they must never be accepted or
reused as a fresh output directory. This is not a two-file atomic transaction or
a power-loss durability guarantee. The chosen writable filesystem must support
hard links; an unsupported filesystem fails acceptance rather than using unsafe
overwrite behavior. Concurrent writers to one output directory are unsupported.

## Executed acceptance scope

- Host: project venv, publication/cleanup failure injection, missing-marker rejection,
  exact JSON/CSV, normal rerun determinism, existing-output refusal, each invalid
  fixture, missing-file/directory I/O failures, and unchanged input hashes.
- Container: ARM64 image/default nonroot user, explicit nonzero host UID/GID mapping,
  read-only input and private mode-0700 writable host output. No world-writable
  workaround. Docker Desktop bind-mount permission behavior must actually pass.
  All normal/invalid cases run; outputs are checked **after container removal**.
- Resources: inspect one-CPU and 256 MiB/no-extra-swap settings, then read cgroup-v2
  controls and require observed CPU throttling from two bounded three-second
  processes. A bounded 384 MiB allocation probe must exit 137 with OOMKilled true
  under the 256 MiB cap. Unsupported cgroups or absent evidence fail the check.
- Timeout: a sleeping probe using the same task image is given two seconds.
  The runner kills the container, then checks exited state and matching `docker
  wait`/inspect exit codes before removal; a Docker CLI timeout alone is never
  termination evidence. Normal tasks have a 30-second deadline. This validates
  the local runner's termination path, not production Worker lifecycle semantics.
- Cleanup: only unique containers carrying this run's ownership label are removed,
  after confirmed termination. Ambiguous daemon/cleanup failures prevent overall
  success and list unresolved names. No global prune, database or other workload
  changes. Forced termination of the verification process itself can require later
  ownership reconciliation; use the run record rather than a global cleanup.

The accepted run establishes these gates for its recorded files/environment.
P1-09 understanding remains pending independently. The new read-only
[artifact validator](validate_output.py) is a separate M2 increment; its focused
tests and limitations are in [Phase 02](../../docs/phases/PHASE_02.md) and are not
retroactively covered by M1 evidence.

## Bounded output-permission classification — 2026-11-30

Output preparation/publication PermissionError now returns dedicated exit 75
and `RESEARCHDOCK_FAILURE:OUTPUT_PERMISSION_DENIED` on stderr. Input permission
errors and other I/O failures retain exit 1; malformed input retains exit 2.
Cleanup failure overrides a special exit and cannot grant retry. The calculation,
input schema and success artifacts are unchanged. This supports only
[one explicit platform retry](../../api/RETRY.md), not an internal task retry.
[Current acceptance](../../docs/M3_RETRY_ACCEPTANCE.md) separately records affected
tests and real task execution; old M1 evidence stays historical.
