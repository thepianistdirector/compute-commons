# Compute Commons roadmap

This is a public planning repository. There is no product implementation or playable build yet. The image is an AI-generated vision reference, not a screenshot. All waves and tasks are proposed; no completed work, community approval or funding is implied.

The order reflects dependencies, not calendar commitments. Each wave advances only when its stated outcome is demonstrated and a maintainer accepts the next scope. Capacity targets are hypotheses to test.

## W1 — An honest pool contract

Define supported jobs, ownership and trust.

- **W1-T1: Specify device and workload capabilities.** Model memory, runtime, model license, network and data-handling constraints.
- **W1-T2: Define baseline performance experiments.** Choose one inference model and one batch workload on documented hardware.

## W2 — A small trusted pool

Implement placement and a complete first job.

- **W2-T1: Register nodes and schedule compatible work.** Build authenticated node registration and bounded admission control.
- **W2-T2: Serve the reference model and batch job.** Integrate existing runtimes through a narrow adapter.

## W3 — Failure is part of the product

Make cancellation and node loss understandable.

- **W3-T1: Handle node loss and supported recovery.** Define restart, retry or checkpoint behavior per workload type.
- **W3-T2: Meter resource use and explain placement.** Record actual runtime, capacity and declared operator cost assumptions.

## W4 — Operate a real cooperative

Add ownership, quotas and privacy boundaries.

- **W4-T1: Implement tenant and data placement controls.** Isolate teams and restrict which nodes may receive their data.
- **W4-T2: Build operator health and upgrade flows.** Expose node health, drain, compatible upgrades and backup requirements.

## W5 — Grow the compatibility ecosystem

Make contributed hardware and runtimes supportable.

- **W5-T1: Publish runtime conformance and hardware profiles.** Provide repeatable compatibility tests and a reference adapter.
- **W5-T2: Prototype cooperation between trusted pools.** Define explicit job handoff and accounting between two operators.

## W6 — Useful capacity, measured honestly

Validate economics and usability with operators.

- **W6-T1: Run a limited institution pilot.** Operate the pool for a bounded set of consented workloads.
- **W6-T2: Package installation and recovery guidance.** Document supported deployment, key ownership and failure drills.

See [TASKS.md](TASKS.md) for observable acceptance criteria.
