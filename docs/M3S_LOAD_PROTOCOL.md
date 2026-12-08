# Fixed bounded Service workload protocol

Frozen before execution, 2026-12-03. Authority: [PLAN](PLAN.md),
[phase](phases/PHASE_03S.md), [Service contract](../api/SERVICES.md).
Machine-readable envelope: [protocol](../tests/m3s_load_protocol.json).
Stage requires bounded repeatability, shared-capacity denial, measured latency,
resource use and unrelated-workload survival. It specifies no repetition count,
request count/rate or mixed-job arrangement; those below are experiment choices.

Three sequential rounds on fresh isolated PostgreSQL/API/agent installations,
with identical source/fixture hashes. One Service A, 1CPU/256MiB. Two ordinary
Jobs B, submitted in order small(1CPU/256MiB), waiting(2CPU/256MiB), each60s limit.
Node budget2CPU/1024MiB, Job per-user concurrency1, one held Service maximum.
The normal cached immutable statistics image and synthetic two-row dataset
produce exactly summary.json and summary.csv per Job. No retry, no fault image,
no deadline or lease adjustment. Engine/host hardware and actual image versions
are recorded per round; platform budget is distinct from physical host capacity.

1. Submit one Service, bootstrap its actual agent lease with a pre-probe gate.
   Verify one controlled-entry503 before readiness; release gate, wait for two
   real probes and actual owner payload. Readiness duration includes fixture gate.
2. Start a fixed100-request owner GET stream, minimum0.2s between request starts,
   no overlapping requests. All must be200 with exact v1/service-a payload.
   Concurrently submit the two Jobs, launch the small Job, verify successful
   completion. Audit real artifacts in step5. Small must run within this sampling window.
3. With Service still ready and small Job completed, ordinary Worker claim must
   return no assignment; waiting Job must have NODE_CAPACITY, no attempt and
   QUEUED status. This isolates denial by Service's1CPU reservation. No FIFO bypass.
4. After100 ready samples, owner STOP. Gate before cleanup to inspect accepted
   STOP with held1CPU/256MiB, entry503 and no premature release. Release gate.
   Wait for STOPPED/cleanup proof; then five fixed entry503 reads. No unexpected
   disconnect, timeout or HTTP status is allowed. Contract503 is counted separately.
5. Claim and complete waiting Job; its DB started_at must follow Service RELEASED
   event. Both Jobs have exactly one attempt and two validated downloadable
   artifacts. Reconcile client submission IDs against complete DB/API inventories
   for Service,operations,runtimes,Jobs,attempts and artifacts. No unsubmitted work.

Independent Docker sentinel0.1CPU/32MiB runs an immutable trusted Python image
with network none. Verify same container alive before/after Service STOP. It is
explicitly outside platform node accounting; record its allocation separately.
Remove only this fixture at teardown. Docker stats are samples, not physical
peak-memory claims. Ordered node-lock transaction ledger is authoritative for
platform reservation peaks; record1CPU/256MiB normal Service holding separately
from final0CPU/0MiB. Max expected platform peak2CPU/512MiB, at most one Service.

Record monotonic client readiness/STOP durations; DB Job queue and active-attempt
intervals; Docker StartedAt→FinishedAt execution durations; actual HTTP statuses,
latencies and transport errors. No subtraction of host/Engine clocks. Capture
STOP acceptance,exit verification,command drain,owned absence proof,release and
waiting Job claim ordering. Keep raw events,ledger,artifact hashes and failures.

Final independent stage_tester repeats all three rounds on a frozen final code
snapshot. A main smoke is additional, not one of those three rounds. Failed
rounds remain preserved; after repair, all three final rounds must complete.
Only affected-path regression is required: existing Service queue supplement
and relevant scheduling/evidence units; product code is expected unchanged.
No throughput/SLO/general-scale claim or whole M3S signoff follows this test.
