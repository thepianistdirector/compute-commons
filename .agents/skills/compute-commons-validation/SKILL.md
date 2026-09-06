---
name: compute-commons-validation
description: Validate a scoped Compute Commons contribution using its domain invariants and reproducible evidence; apply the checks relevant to the saved task.
---

# Validate compatible placement and measured compute

Read the exact task revision and select the checks that address its acceptance criteria. This skill does not expand a task to the entire roadmap or authorize future implementation. These are validation instructions, not claims of an existing product.

1. Describe model/runtime versions, device capabilities, available memory and workload requirements. Demonstrate compatible placement and a clear refusal of an incompatible job.

2. Measure queue time, start time, throughput, latency and cancellation separately on named hardware. Record workload size and duration; do not compare different workloads as if equivalent.

3. Interrupt a worker during execution. State whether the workload resumes, restarts or fails and test the corresponding result accounting. Do not promise checkpoint recovery when the runtime cannot provide it.

4. For metering, reconcile reported device use with the actual job lifecycle, including failed and cancelled attempts. Keep allocation estimates distinct from measured utilization or bills.

5. For trusted pools and tenants, exercise a refused placement and revoked node. Use only owner-approved hardware; no public marketplace, payment or inference about access to someone else's subscription is implied.

For every selected check, record fixture/setup, actions, expected outcome, observed outcome and reproducible evidence. State which checks were not applicable and why; do not count unrun checks as passing.
