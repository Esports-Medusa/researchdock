# First local Worker loop — user Terminal acceptance

Reviewed 2026-11-10: `runs/researchdock-api-20261110T202610-601fb998/results.json`.
Execution source is the **user local Terminal**, not the agent session.

- Eleven gates PASSED. All 29 source hashes matched before the readback changes;
  no in-run source drift. All 130 command-output files exist; all 65 command
  exits are zero. Reviewed regression output, API lifecycle and success/timeout
  Worker logs alongside structured results.
- Real PostgreSQL migrations/separated roles, independent Worker success/owner
  lookup, failure/invalid-artifact rejection, confirmed timeout, competition,
  FIFO/capacity/user limits and expired/duplicate fencing passed.
- Eight Worker processes exited 0, including the IDLE competitor. Heartbeat
  extended the deadline attempt lease to 35.030354 seconds from start. Terminal
  DB immutability and valid artifacts after container removal passed. Six API
  generations reflect isolated test registry changes, not cross-node execution.
- Task image: `sha256:755fc23c510df9cf0e35a17fd47330f7a0b21f02c0115efa5aeb7b7af47ca039`,
  linux/arm64, image user `10001:10001`, nonroot host UID/GID at runtime. Base:
  `python@sha256:a5a7017efc5969e00ae2b91c8eb0631049a569652aa4ffc4501769049ae45c72`.
- Earlier failure `researchdock-api-20261108T101805-434e7c3e` remains unchanged.

Accepted: first **single-host local** execution loop at that snapshot. Not
accepted: new logs/download APIs, remote nodes, database restart recovery, whole
M2, cancellation, retries or UNKNOWN reconciliation. P1-09 remains pending.
