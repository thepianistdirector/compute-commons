# Compute Commons: proposed work packages

These are planning briefs. No task is complete or approved for automatic execution. Before implementation, maintainers must publish a scoped task revision with the actual repository, paths, tools and validation commands.

## W1-T1 — Specify device and workload capabilities

**Wave:** W1 · **Status:** Planned · **Prerequisites:** None; begin with maintainer scope review

Model memory, runtime, model license, network and data-handling constraints.

Start only after the listed prerequisites and scope are accepted by a maintainer. Work in the project's own repository. Document assumptions, unresolved questions and reproducible evidence. This is a proposed work package, not a claim that the implementation already exists.

Acceptance criteria:

- An incompatible job is rejected with a clear explanation before consuming resources.
- A device owner can limit allowed workloads and withdraw future capacity.

## W1-T2 — Define baseline performance experiments

**Wave:** W1 · **Status:** Planned · **Prerequisites:** W1-T1

Choose one inference model and one batch workload on documented hardware.

Start only after the listed prerequisites and scope are accepted by a maintainer. Work in the project's own repository. Document assumptions, unresolved questions and reproducible evidence. This is a proposed work package, not a claim that the implementation already exists.

Acceptance criteria:

- Experiments compare local execution and the proposed pool using equivalent inputs.
- Publish measurement methods without promising a speedup in advance.

## W2-T1 — Register nodes and schedule compatible work

**Wave:** W2 · **Status:** Planned · **Prerequisites:** W1-T1, W1-T2

Build authenticated node registration and bounded admission control.

Start only after the listed prerequisites and scope are accepted by a maintainer. Work in the project's own repository. Document assumptions, unresolved questions and reproducible evidence. This is a proposed work package, not a claim that the implementation already exists.

Acceptance criteria:

- Only approved nodes receive jobs and each job respects its declared resource limits.
- Overloaded or incompatible nodes are excluded with visible reasons.

## W2-T2 — Serve the reference model and batch job

**Wave:** W2 · **Status:** Planned · **Prerequisites:** W1-T1, W1-T2

Integrate existing runtimes through a narrow adapter.

Start only after the listed prerequisites and scope are accepted by a maintainer. Work in the project's own repository. Document assumptions, unresolved questions and reproducible evidence. This is a proposed work package, not a claim that the implementation already exists.

Acceptance criteria:

- A user submits, observes and cancels both supported workload types.
- The same inputs and model version produce comparable measured behavior to the baseline.

## W3-T1 — Handle node loss and supported recovery

**Wave:** W3 · **Status:** Planned · **Prerequisites:** W2-T1, W2-T2

Define restart, retry or checkpoint behavior per workload type.

Start only after the listed prerequisites and scope are accepted by a maintainer. Work in the project's own repository. Document assumptions, unresolved questions and reproducible evidence. This is a proposed work package, not a claim that the implementation already exists.

Acceptance criteria:

- A killed node produces a visible recoverable or terminal state without hidden duplicate jobs.
- Checkpoint support is claimed only for workloads that demonstrate restoration.

## W3-T2 — Meter resource use and explain placement

**Wave:** W3 · **Status:** Planned · **Prerequisites:** W2-T1, W2-T2

Record actual runtime, capacity and declared operator cost assumptions.

Start only after the listed prerequisites and scope are accepted by a maintainer. Work in the project's own repository. Document assumptions, unresolved questions and reproducible evidence. This is a proposed work package, not a claim that the implementation already exists.

Acceptance criteria:

- A user can see where a job ran and why that placement was chosen.
- Estimates are labeled separately from measured resource consumption.

## W4-T1 — Implement tenant and data placement controls

**Wave:** W4 · **Status:** Planned · **Prerequisites:** W3-T1, W3-T2

Isolate teams and restrict which nodes may receive their data.

Start only after the listed prerequisites and scope are accepted by a maintainer. Work in the project's own repository. Document assumptions, unresolved questions and reproducible evidence. This is a proposed work package, not a claim that the implementation already exists.

Acceptance criteria:

- A job cannot cross its declared trust boundary during retry or rescheduling.
- Expired access prevents new jobs and follows an explicit policy for active jobs.

## W4-T2 — Build operator health and upgrade flows

**Wave:** W4 · **Status:** Planned · **Prerequisites:** W3-T1, W3-T2

Expose node health, drain, compatible upgrades and backup requirements.

Start only after the listed prerequisites and scope are accepted by a maintainer. Work in the project's own repository. Document assumptions, unresolved questions and reproducible evidence. This is a proposed work package, not a claim that the implementation already exists.

Acceptance criteria:

- An operator can drain a node without silently losing accepted work.
- A failed runtime upgrade can return the node to a supported configuration.

## W5-T1 — Publish runtime conformance and hardware profiles

**Wave:** W5 · **Status:** Planned · **Prerequisites:** W4-T1, W4-T2

Provide repeatable compatibility tests and a reference adapter.

Start only after the listed prerequisites and scope are accepted by a maintainer. Work in the project's own repository. Document assumptions, unresolved questions and reproducible evidence. This is a proposed work package, not a claim that the implementation already exists.

Acceptance criteria:

- A second runtime or hardware class passes the same job lifecycle checks.
- Profiles disclose model, memory, networking and performance limitations.

## W5-T2 — Prototype cooperation between trusted pools

**Wave:** W5 · **Status:** Planned · **Prerequisites:** W4-T1, W4-T2

Define explicit job handoff and accounting between two operators.

Start only after the listed prerequisites and scope are accepted by a maintainer. Work in the project's own repository. Document assumptions, unresolved questions and reproducible evidence. This is a proposed work package, not a claim that the implementation already exists.

Acceptance criteria:

- Both operators can reconcile ownership and resource use for a transferred job.
- Rejected or interrupted handoff does not lose the original job record.

## W6-T1 — Run a limited institution pilot

**Wave:** W6 · **Status:** Planned · **Prerequisites:** W5-T1, W5-T2

Operate the pool for a bounded set of consented workloads.

Start only after the listed prerequisites and scope are accepted by a maintainer. Work in the project's own repository. Document assumptions, unresolved questions and reproducible evidence. This is a proposed work package, not a claim that the implementation already exists.

Acceptance criteria:

- Compare throughput, latency, operator effort and cost against the baseline.
- Publish cases where the pool is worse as well as where it helps.

## W6-T2 — Package installation and recovery guidance

**Wave:** W6 · **Status:** Planned · **Prerequisites:** W5-T1, W5-T2

Document supported deployment, key ownership and failure drills.

Start only after the listed prerequisites and scope are accepted by a maintainer. Work in the project's own repository. Document assumptions, unresolved questions and reproducible evidence. This is a proposed work package, not a claim that the implementation already exists.

Acceptance criteria:

- An independent operator installs and restores the reference pool.
- State supported trust and privacy assumptions beside the deployment instructions.
