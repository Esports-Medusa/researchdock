# Local cancellation evidence — 2026-11-11 review

Execution source: user local Terminal, `sh scripts/verify_cancel.sh`.
Original results (local run `researchdock-api-20261110T211250-77591f7d`, [evidence policy](../runs/README.md))
record eleven PASSED gates, 54 commands with exit 0, no source drift, and four
independent Worker processes exiting 0. All 37 recorded source SHA-256 values
matched current files before independent review. This source map is the review
baseline, including new/uncommitted implementation and verifier files; no HEAD-only
or clean-worktree claim is made. Existing agent Git launcher access is blocked.

The gates cover queued cancellation/claim, live cancellation/confirmed exit,
completion orderings, ownership/replay/terminal regressions, real timeout, and
UNKNOWN retaining capacity while its container remains running. The running
Worker log records CANCELLED; image inspection records linux/arm64 and UID
10001:10001. Terminal immutability and persistent outputs after owned cleanup
are explicitly recorded. Cleanup alone is not functional acceptance.

Statistics image: `sha256:fada61e2ec8c93b2cea1451403aaea285e18aa323213513f8c60ecdc0f0f8a09`.
Base: `python@sha256:a5a7017efc5969e00ae2b91c8eb0631049a569652aa4ffc4501769049ae45c72`.

Acceptance covers this bounded local single-node cancellation increment, not
all M3, cross-node operation, production identity, or database restart recovery.
Prior M2 and failed runs remain intact. Independent review may identify gaps
beyond these passing scenarios. P1-09 understanding remains pending.

## Post-review timeout repair acceptance — 2026-11-26

The original baseline above is retained. Current cancellation and timeout-repair
acceptance is supported by the unchanged 13-gate verifier and audited source/log
evidence in [the repair record](M3_DEADLINE_REPAIR.md). That record owns current
gate counts, builder retry evidence and remaining limits. Only the focused
repair is closed; whole M3 and P1-09 understanding remain incomplete.
