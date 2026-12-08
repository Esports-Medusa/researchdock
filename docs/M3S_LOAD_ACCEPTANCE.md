# M3S fixed small Service workload acceptance

Status: **ACCEPTED for the frozen bounded workload**. M3S remains IN_PROGRESS.
Authority: [frozen protocol](M3S_LOAD_PROTOCOL.md),
[phase](phases/PHASE_03S.md), [exit review](M3S_EXIT_REVIEW.md).

## Scope and reproducibility

Exact per-round command from repository root:
`.local/api-venv/bin/python scripts/verify_service_load.py --round N`
where N is1,2,3, run sequentially. The protocol freezes Service/Job counts,
identities,resource limits,sequence,request count/rate,status expectations,
repetition and final holdings. Three rounds are an experiment choice, not a
stage-prescribed number. Product/API/agent/schema/UI code is unchanged.

Each round reconciles1 Service,2 operations,1 runtime,2 Jobs,2 attempts and4
artifacts from the client submission list against DB and owner API inventories.
Initial and STOP entry503 are expected control behavior, separately counted
from unexpected transport failures. Ordered node-lock ledger,Service exit/
drain/cleanup/release events and actual Worker results establish admission and
release. Owner HTTP and Docker evidence establish serving/running; no readiness
inference is made from API202. Docker resource samples are not physical peaks.

Normal Service holdings are1CPU/256MiB. The configured platform reservation
budget is2CPU/1024MiB; expected mixed peak is2CPU/512MiB. The independent
Docker sentinel0.1CPU/32MiB is outside this accounting and survives owner STOP.
Final platform holdings must be0CPU/0MiB before verifier teardown. Stopped Job
containers retained for diagnostics do not imply active execution/reservation.

## Preserved pre-acceptance executions

- `researchdock-api-20261203T115636-a347e769`: sandbox exit1 due to Docker socket
  access during environment check and teardown; environment blocker. A static
  pre-runtime correction changed a query to the schema's actual finished_at
  column; no fabricated database-query failure is claimed.
- `researchdock-api-20261203T115655-703b1582`: main-session smoke9/9, direct exit0.
  Exact inventories1/2/1/2/2/4,peak2CPU/512MiB,final0,100HTTP200 +7 expected503,
  unexpected0. Client ready2.346s,STOP acceptance0.041s,total STOP1.305s.
  Small Job queue0.073s/Engine execution0.215s;waiting Job queue22.004s/Engine
  execution0.240s. These are observed smoke values, not final independent results.

After the smoke, the verifier was strengthened to compare complete owner API
lists, assert zero active/UNKNOWN attempts and unfinished Jobs, verify configured
node limits, validate all CSV statistics and confirm exit→drain→release order.
The final independent rounds must execute these assertions. Historical M3 load,
Service20,permission31,UI36 and version66/21 are separate evidence,not new totals.

Final independent outcome and exact run links follow after execution.

## Final independent disposition

[Independent sub-agent stage_tester report](M3S_LOAD_STAGE_TESTER.md) signs off
three complete final rounds plus affected queue regression,33/0/0. The actual
executor/reviewer was `/root/load_stage_tester`; no custom-agent configuration
is claimed. All four original process exits were0.

| Round | Full run under runs/ | Submitted Service / Jobs / STOP | Reconciled Service / operations / runtime / Jobs / attempts / artifacts | Peak CPU / MiB | Final CPU / MiB | HTTP200 / expected503 / unexpected | Exit |
| --- | --- | --- | --- | --- | --- | --- | --- |
|1|researchdock-api-20261203T120628-15107d60|1 /2 /1|1 /2 /1 /2 /2 /4|2 /512|0 /0|100 /7 /0|0|
|2|researchdock-api-20261203T120710-f8b2991f|1 /2 /1|1 /2 /1 /2 /2 /4|2 /512|0 /0|100 /7 /0|0|
|3|researchdock-api-20261203T120756-68562400|1 /2 /1|1 /2 /1 /2 /2 /4|2 /512|0 /0|100 /7 /0|0|

Exact load command is above for each N. Affected regression command
`.local/api-venv/bin/python scripts/verify_service_queue.py` passed6/6,exit0,
`researchdock-api-20261203T121059-a8dc6b58`. Main-session
`.local/api-venv/bin/python -m unittest discover -s tests -p test_scheduling.py`
passed7 tests,exit0; not added to independent33. No unaffected broad suite rerun.

See the independent report for measured client Service/STOP durations,DB Job
queue/attempt intervals,Engine execution times and sampled CPU/memory. Queue
waiting includes the intentional ready-request window and explicit owner STOP.
It is not an intrinsic scheduler latency/SLO claim. Reservation peaks come from
committed ordered ledger rows; sampled Docker resource use is distinct.
Each round's events establish accepted STOP while held,actual exit,drain,
cleanup proof,release and later waiting Job claim. The independent sentinel
survived the same Service cleanup and was confirmed removed at teardown.

All117 frozen source/fixture/protocol files match; no run source drift. Actual
Service image IDs differ,while inspected RootFS layers and runtime Config are
identical; exact build metadata cause is unverified. The protocol requires
identical sources/fixtures and recorded actual images,not identical image IDs.
Statistics and PostgreSQL image IDs match across rounds. The independent report
and attached sanitized image-equivalence hashes preserve this distinction.
An initial independent escalation waited319 seconds and was interrupted without
session/exit or attributed run; no fabricated application failure is recorded.
All three actual final load rounds passed without retry.

Fixed small workload gate is closed. M3S stays IN_PROGRESS; phase matrix and
demo/runbook remain next, P1-09 remains for the user. No commit,push,release,
cloud deployment or extra scope was authorized or performed.
