# M3S local core demonstration

Follow the [operator runbook](M3S_RUNBOOK.md#reproduce-safely-from-a-clean-isolated-starting-point)
for setup. The [formal milestone decision](M3S_EXIT_REVIEW.md#formal-engineering-signoff--2026-12-08)
and the [current local checks](STATUS.md) have separate evidence.

```sh
sh scripts/local_delivery.sh demo
```

Optional visible isolated Chrome: `UI_HEADED=1 .local/api-venv/bin/python scripts/demo_m3s.py`.
The normal entry uses installed Chrome headless. It never uses the normal Chrome
profile. A fresh ignored run directory and private local configuration are
created for each actual execution. No cloud, public endpoint or user database
is involved. First-time dependency/image setup is outside the intended5–8 minute
spoken core walkthrough. The automation does not add artificial delays to meet
that presentation target.

Core walkthrough and expected evidence:

1. Check the empty Service, Job and runtime tables and scoped container inventory.
   Start a fresh agent with normal inventory and sync. Serve Vue on loopback.
   Chrome signs in with synthetic A and deploys fixed v1 through the Service page.
   Explain desired version versus observed version, health and DEPLOY result.
2. Page polling reaches DEPLOY SUCCEEDED and health HEALTHY. Page owner HTTP
   read returns actual v1/service-a. Bounded logs carry the selected Service ID.
   Screenshot `demo-01-ready-service.png`.
3. Explicit **API fixture**, not a Job-page action: submit small1CPU Job then
   large2CPU Job. A real independent Worker completes the small Job alongside
   Service1CPU/256MiB. Another real claim returns no assignment; scheduling-read
   API shows NODE_CAPACITY for the waiting Job. Browser confirms Service HTTP200.
4. Page STOP is accepted; a test-only pre-cleanup gate makes held capacity and
   current STOP RUNNING inspectable. Actual HTTP503 is required while stopping.
   Screenshot `demo-03-stop-pending.png`. Release the gate, inspect owned exit/
   drain/absence/release proof, and let polling reach STOPPED/SUCCEEDED/held=false.
5. Explicit API/Worker fixture executes the waiting Job after release and downloads
   both JSON/CSV artifacts for both Jobs, checking hashes and synthetic results.
   Browser confirms stopped entry503. Page DELETE produces retained owner
   tombstone and successful operation history, screenshot `demo-05-deleted-history.png`.
   Teardown stops only this run's processes and labeled resources.

This core deliberately uses the real Service page plus clearly labeled Job API
fixtures. It does not claim Job submission/download clicks through the page.
The browser raw `operations`, `network`, `assertions`, `fixtures` and Python
`fixture_steps` distinguish UI actions from fixture orchestration. No fabricated
successful health, Job result or capacity state is published. PostgreSQL is the
state authority. `results.json`, `service-browser-results.json`, screenshots,
agent/Worker logs, Docker command records, `demo_events`, `demo_curve` and four
artifact hashes preserve evidence. Normal final platform holdings must be0.

Optional separate extensions use existing actual acceptance entrypoints:

| Extension | Command | Scope |
| --- | --- | --- |
| Healthy UPDATE and previous-stable rollback | `sh scripts/verify_service_rollback.sh` | Saved v1 target, stop-first no surge, fresh probes; no data restore |
| Accepted rollback health failure | `sh scripts/verify_service_rollback_failure.sh` | Natural startup failure and late-health no revival |
| Bounded completed-v1 agent restart | `sh scripts/verify_service_restart.sh` | Pinned successful DEPLOY only, no command replay |
| Two identities and scoped permissions | `.local/api-venv/bin/python scripts/verify_service_permissions.py` | Eligible owner controls, foreign404, capability401 |

These are separate, longer verifier demonstrations. They are not part of a short
core run and are not claimed newly executed by this document. Current phase
requires their behavior covered in the matrix, not one monolithic demo of every
failure/recovery window. See the independent reproduction report for actual
commands, exits, run IDs, source hashes and scope.

## Actual reproduction — 2026-12-04

The original direct entry `.local/api-venv/bin/python scripts/demo_m3s.py` passed 8/8 with exit 0 in
`runs/researchdock-api-20261204T003130-60f32d46`,real Chrome5 assertions/5 PNGs.
[Independent scoped review](M3S_DEMO_STAGE_TESTER.md) records the actual division:
root tool transport launched the process; `/root/matrix_stage_tester` independently
verified raw results,screenshots and CLI parameters. Manual follow-up and optional
extensions were not rerun. First run003025-f8a239bb exited1 because the Demo
reinstalled an inherited test ledger;its original failure/cleanup evidence is
preserved. Removing only that duplicate fixture statement enabled the fresh
complete reproduction. No product code changed. Final peak2CPU/512MiB,held0;
waiting Job claim follows confirmed Service release,4 downloaded artifacts match.
The5–8 minute spoken walkthrough is a presentation target,not a measured run time.
