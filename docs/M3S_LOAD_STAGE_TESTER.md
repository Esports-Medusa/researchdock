# Independent M3S fixed Service workload acceptance — 2026-12-03

Result: **ACCEPTED for the frozen bounded workload**. M3S remains IN_PROGRESS.
The actual reviewer/executor was independent sub-agent `/root/load_stage_tester`,
acting as stage_tester under the user request; no custom-agent configuration is
claimed. It read the protocol, implementation, shared ledger and contracts,
executed entries serially and inspected raw results. It did not edit implementation.

Authority: [protocol](M3S_LOAD_PROTOCOL.md), [machine-readable envelope](../tests/m3s_load_protocol.json).

## Actual commands and direct exits

All run names below are under `runs/`; full prefix `researchdock-api-20261203T`.

| Exact repository-root command | Run suffix | PASS / FAIL / NOT RUN | Direct process exit |
| --- | --- | --- | --- |
| `.local/api-venv/bin/python scripts/verify_service_load.py --round 1` |120628-15107d60|9 / 0 / 0|0 (session33862)|
| `.local/api-venv/bin/python scripts/verify_service_load.py --round 2` |120710-f8b2991f|9 / 0 / 0|0 (session5111)|
| `.local/api-venv/bin/python scripts/verify_service_load.py --round 3` |120756-68562400|9 / 0 / 0|0 (session45944)|
| `.local/api-venv/bin/python scripts/verify_service_queue.py` |121059-a8dc6b58|6 / 0 / 0|0 (session23370)|

Final independent total33 PASS/0 FAIL/0 NOT RUN. Main-session scheduling units
were separately reported as7 tests OK, exit0; they are not independent executions
or added to33. Every load round also directly executes existing Service units.

Before these runs, static review requested confirmed sentinel removal and API
artifact manifest equality; main agent repaired those assertions before freezing.
No product code changed. Main smoke115655-703b1582 and sandbox-blocked115636-
a347e769 retain their own scope, not part of final three rounds. A first escalated
independent tool call waited319 seconds then was interrupted with no returned
session/exit and no new run found. It is an uncertain tool call, not a fabricated
application failure or permission denial. The repeated exact call obtained a
real session and ran normally. No final load round failed or was retried.

## Per-round reconciliation and measurements

Each client manifest contains Service DEPLOY, two Jobs and STOP. Every round
reconciles exactly1 Service/2 operations/1 runtime/2 Jobs/2 attempts/4 downloadable
artifacts against DB and API inventories. Job JSON/CSV contents, disk/download
bytes and API-result artifact hashes match. No extra queued/active/UNKNOWN Job
attempt remains. Runtime held=false and final Service held count0.

Each round: normal Service holding1CPU/256MiB; platform peak2CPU/512MiB with
one Service; final0CPU/0MiB. Independent sentinel0.1CPU/32MiB is outside platform
accounting, survives STOP under the same actual CID and is confirmed removed at
teardown. Contract HTTP100x200 +7x503, unexpected status/disconnect/timeout0.

| Round | Ready s | STOP acceptance s | STOP confirmation s | Max sampled HTTP latency s |
| --- | --- | --- | --- | --- |
|1|2.490442|0.040709|2.534597|0.116851|
|2|2.408805|0.043109|2.849217|0.138436|
|3|2.345461|0.024409|2.981000|0.169018|

Ready/STOP use client monotonic time and include disclosed fixture gates.
Job queue/attempt intervals use only DB timestamps; container execution uses
Engine StartedAt→FinishedAt. Waiting includes the intentionally fixed sampling
window and owner STOP, not an intrinsic scheduler-latency benchmark.

| Round/Job | Queue s | Active attempt s | Container execution s |
| --- | --- | --- | --- |
|1/small|0.089434|0.712068|0.198326|
|1/waiting|23.269744|0.834293|0.181015|
|2/small|0.084873|0.743495|0.189719|
|2/waiting|23.604947|0.766789|0.170229|
|3/small|0.079240|0.419893|0.166827|
|3/waiting|23.752491|0.761836|0.168496|

Ordered committed reservation-ledger.json rows use the same node lock and txid/seq,
not asynchronous polls. The small Job finishes while Service answers the ready
stream; the large Job remains QUEUED without an attempt and real ordinary claim
returns no assignment, queue-reason NODE_CAPACITY. STOP202 keeps the Service
reservation held while cleanup is gated. Actual exit verification, command drain,
owned container/network absence proof and RELEASED precede the waiting Job claim.
All rounds have EXIT_VERIFIED event26 and RELEASED29, with a drain between them;
release event evidence includes independently verified cleanup. Full IDs/times
are in service-events.json, reconciled-records.json and stage-tester-load-audit.json.

Docker resource observations are samples, not physical maxima:

| Round | Service CPU / memory sample | Sentinel CPU / memory sample |
| --- | --- | --- |
|1|0.38% /21.05MiB|0.00% /12.07MiB|
|2|0.27% /14.4MiB|0.00% /4.246MiB|
|3|0.30% /14.45MiB|0.00% /4.301MiB|

## Freeze and applicability

Initial independent113-file manifest plus run source coverage produces a117-file
union including Dockerfiles, protocol and fixtures; no drift. All three source
manifests equal and source_changed_during_run=[]; actual synthetic initial.csv
SHA256 is `2aa58058f26bf98733ecb5a06e28908c1adfbca597afa0a774731db07a68242d`.
Final manifests and independent audits are attached to each load run.

Service image IDs differ between isolated builds:
- Round1: `sha256:b83da88a6707464784c581174004cc0dc1782a82d54263e0c63b21c3d9238a8c`
- Round2: `sha256:e57a8d6dfe1d06a78a142ec24b724aa0f5cb42949badd431153ed34124583a39`
- Round3: `sha256:4a4be3579baab45c432184acfaa075d140b636656db73a687e602869cc4a9f56`

Actual read-only Engine inspection confirms identical RootFS layers and runtime
Config across all three. Sanitized hashes are attached as stage-tester-image-
equivalence.json; no complete environment is copied. Different top-level IDs
are not claimed identical; exact metadata cause is unverified. The frozen protocol
requires identical source/fixture and recorded actual images, not one image ID.
Statistics image and PostgreSQL image IDs are identical across the three runs.

Host observed arm64/10 CPUs/16GiB; Engine29.9.2/10 CPUs/8319504384 bytes. Platform
budget is only2CPU/1024MiB. PostgreSQL16-bookworm immutable recorded digest;
Python3.13.18 base, nonroot10001:10001. Independent installed-version check:
FastAPI0.162.0, Pydantic2.14.3, psycopg3.3.8, uvicorn0.54.0. No installation,
clock/lease/deadline modification, cloud action or parallel load execution.

The bounded fixed workload item can close. Permissions/UI/failure/restart
records remain historical compatible evidence, not newly executed totals. No
scale/SLO, broader reliability, whole-stage matrix/demo or M3S completion claim.
No commit,push,release or deployment occurred.
