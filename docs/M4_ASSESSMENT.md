# M4 feasibility and cost review

Reviewed on 2026-12-23 for [the hybrid milestone](PLAN.md#milestones-and-dependencies).
This is a planning comparison. No provider, region, subscription, spend, public
endpoint or deployment has been selected. Use synthetic data throughout.

## Recommendation

Keep the development workspace local. Compare a single Linux ECS host in
each candidate region. Select only one region if a reviewed quote, access
checks and capacity measurements pass. Keep the local Worker available for
explicit local work. Do not move existing Jobs or Services.

| Candidate | Why price it | Required comparison |
| --- | --- | --- |
| Hangzhou, cn-hangzhou | Baseline for the public examples below | Obtain a current quote including renewal and actual eligible zones |
| Shanghai, cn-shanghai | Second East China option | Compare identical SKUs, storage and connection quality from the intended local node |
| Qingdao, cn-qingdao | North China alternative | Check stock, price and latency with the same workload and egress assumptions |

These are alternatives for a single target. [Region identifiers](https://help.aliyun.com/zh/user-center/developer-reference/common-region-id-reference)
do not guarantee SKU availability. No regional latency, discount or price
advantage has been measured.

## Budget sensitivity

All amounts are CNY per month. The Alibaba Cloud documentation provides
illustrative billing examples. The following calculation uses their example
rates and assumed volumes. A purchase needs a current itemized quote.

| Component | Working assumption | Monthly amount |
| --- | --- | ---: |
| [System disk](https://help.aliyun.com/zh/ecs/block-storage-devices) | 50 GiB ESSD PL0 at 0.50 per GiB | 25.00 |
| [Outbound traffic](https://help.aliyun.com/zh/ecs/public-bandwidth/) | 20 GB at 0.80 per GB, including tunnel transfers | 16.00 |
| [Standard snapshot storage](https://help.aliyun.com/zh/ecs/snapshots-1/) | 50 GB billed at 0.12 per GB | 6.00 |
| Subtotal before compute and other charges | Assumed 20 GB outbound | 47.00 |

| Monthly ceiling | Remaining at 20 GB outbound | Remaining at 100 GB outbound |
| ---: | ---: | ---: |
| 200 | 153 | 89 |
| 250 | 203 | 139 |
| 300 | 253 | 189 |

The remaining amount must cover compute, any additional IP or network fees,
extra storage, backup copies, image fees and contingency. Snapshot storage
alone provides no evidence of a consistent database and artifact restore.
Set an explicit retention and transfer envelope before estimating the high
case. Include failed runs, image distribution, logs and downloads. Recalculate
every line in the selected region and check renewal cost and upfront payment.

For scale, the [Hangzhou compute example](https://help.aliyun.com/zh/ecs/instance-types)
uses ecs.g7.large at 251.16 on monthly subscription or 376.56 for 720 on-demand
hours. At 20 GB outbound the subscription example totals 298.16, leaving only 1.84 under the highest ceiling. At 100 GB it reaches 362.16. The on-demand
compute line alone exceeds all three ceilings. According to the
[instance table](https://help.aliyun.com/zh/ecs/user-guide/overview-of-instance-families),
this example has two vCPUs and 8 GiB. Allowing two workload CPUs on this host
would leave no dedicated CPU reserve for the control plane. Reject that sizing
for full local workload parity even if a discount fits the budget.

Price a four-vCPU, 8 GiB candidate first. Model two workload CPUs and 1 GiB
for the [tested admission budget](../tests/m3s_load_protocol.json). This leaves a nominal two vCPUs and 7 GiB for the host and control plane. Validate that capacity under API,
database, Docker, backup and tunnel activity before treating it as sufficient.
If no suitable quote fits, defer deployment. A time-limited pilot can measure
connectivity after separate approval but cannot establish continuous Service
availability. A second persistent host would add compute, storage and operational
cost and should be evaluated only if measured control contention requires it.

## Engineering prerequisites

| Existing local assumption | Proposed boundary and exit evidence |
| --- | --- |
| [Job validation](../api/main.py) recognizes cloud, while [claim](../api/control.py) selects local work. [Service requests](../api/services.py) require local. | Inventory pre-existing queued cloud requests before enabling any executor. Require explicit approval for old work. Bind target to authenticated node and request, enforce target-specific FIFO and capacity, and test wrong-target claims and replay. |
| The API directly inspects the local Engine and reads [attempt outputs](../api/readback.py). [Worker](../worker/main.py) expects loopback. | Review a narrow authenticated target-side inspection and artifact transfer interface over WireGuard. Verify independent exit and absence evidence and owner-only downloads before enabling remote success or release. Never expose the Docker socket or PostgreSQL publicly. |
| Docker Desktop and ARM64 digests are assumed by [the local verifier](../scripts/local_images.py). | Confirm Linux architecture, compatible pinned images and runtime behavior on the selected host. Rebuild and rerun the Job and each approved Service revision for the chosen platform. |
| A single local node shares [reservations](../api/scheduling.py) across Jobs and Services. | Preserve control reserves independently of workload admission. Test saturation, a sleeping laptop, expired leases, stale routes, ownership mismatch and reconnection. Keep uncertain resources held. No cross-target failover. |

Before provisioning, review permissions, private routes, restricted ingress,
key rotation, cost alerts and a spending stop procedure. Establish a reproducible
Terraform and Ansible plan with a scoped teardown inventory. Require explicit
provider, region, budget and exposure approval before any paid or external
change. M4 acceptance requires a rebuild and separate Job and Service tests
on both targets, with no unintended cross-target side effects.
