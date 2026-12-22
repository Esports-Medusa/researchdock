# Preparation inventory — 2026-10-31

**Draft / Static-only, NOT frozen.** No candidate has run. The user explicitly authorized environment and benchmark preparation while P1-09 understanding remains pending; this does not pass that gate or authorize platform implementation.

The initial inventory found only the benchmark README, result template and run README: no existing freeze or results to overwrite or rerun. Git status/tracked-file inspection was attempted but blocked by local developer-tool access; see [ENVIRONMENT](../docs/ENVIRONMENT.md). Existing documents and history are preserved.

This historical inventory describes the preparation workspace on the date above. The public checkout omits seeds, the copy tool and private checkers. The procedure below depends on those local drafts and cannot be run from this checkout alone. See [current status](../docs/STATUS.md) for later engineering progress.

## Contract audit

[TASKS](../docs/ai-evaluation/TASKS.md) supplies B1/B2/B3 prompts, allowed files, I/O and error rules. [PROTOCOL](../docs/ai-evaluation/PROTOCOL.md) supplies the 40/20/15/15/10 rubric, first/repair limits, critical gates, >=80 suitability threshold, equal task mean and tie rule. No scoring or task changes are proposed.

| Package | Prepared here | Remaining before freeze |
| --- | --- | --- |
| B1 | Public CLI, synthetic fixtures, external host acceptance | Execute host checks; build reference image; actual nonroot/mount/persistence and bounded CPU/memory probes; compatible image digest and ownership policy |
| B2 | Neutral FastAPI wiring, trusted dependency, synthetic request; private reference, sequential and synchronized separate-connection acceptance drafts | Compatible dependencies; injected database-error recovery, full assertion mapping, restricted role/schema provisioning and reset verification |
| B3 | Defective seed, SQL fixture, public hooks; private corrected reference and two-process negative/positive/error/drain checker | Execute against isolated real PostgreSQL; verify deterministic defect, rollback and timeout behavior; candidate-regression integration |

All prepared Python is **Not run**: all discovered Python executables were inaccessible in this session. PostgreSQL 16.14 version check succeeded, but default socket readiness returned no response (exit 2); no instance was started. No venv or dependencies were installed. This is an environment blocker, not an implementation failure. Source review cannot establish correctness.

## Isolation and reproduction procedure (Not run)

1. Recover access to a supported Python interpreter. Create `.local/ai-eval-preparation/venv` with `python3 -m venv`; install FastAPI, psycopg[binary], httpx and pytest there only. Resolve compatible versions and record exact installed versions after successful self-check; no invented lockfile is supplied.
2. Give each task/run its own PostgreSQL database and non-superuser role, with no access to other candidate databases. Use synthetic data only. Keep connection secrets local; never print or copy their values into evidence. Verify cross-database denial before freeze. No shared database reset or schema deletion is authorized by these scripts.
3. Private references/checkers live under ignored `.local/ai-eval-preparation/`, outside `benchmarks/seeds/`. Run host checker with the venv interpreter; B3 checker requires a dedicated empty database through `EVAL_DATABASE_URL`. Assemble B2 reference in a private fresh copy of its seed by replacing `app/jobs.py` and its migration with the private reference files; apply the migration only to its dedicated empty database, then run the sequential and concurrency checkers with that private workspace as their sole positional argument. These commands and compatibility are unverified, not a launch guarantee. Record first failures and later repairs separately.
4. Finish runtime assertions and map each critical gate to fixed equal-weight assertion IDs; freeze review-checklist evidence mappings, resource probe and dependency/image versions. Record hashes for the complete public and private file set, exact substituted prompts and rubric. Make an immutable master only after all self-checks pass. No manifest is created now.
5. Create a fresh `.local/ai-eval/<candidate>/<task>/<run>/` using `tools/create_candidate.py` only from that validated master. It refuses existing destinations and copies only public task files. Copying directories is not an access boundary: restrict the actual candidate tool workspace and database credentials; test denial of private-reference/other-candidate access. Otherwise disclose lack of blindness and do not start claiming isolation.

No candidate directory, candidate result, score or comparison is created by this preparation. B1 public algorithm is intentionally supplied by TASKS; B2/B3 answers stay private. The preparation assistant authored drafts and is not an independent evaluator. P1-09, candidate confirmation, all runtime self-checks and final freeze review remain prerequisites to comparison.
