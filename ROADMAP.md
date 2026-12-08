# Compute Commons Roadmap

> **License:** GNU AGPL-3.0. Every milestone advances only when its observable user outcomes are demonstrated with reproducible evidence. We benchmark ruthlessly against single-machine baselines and never claim unmeasured speedups.

## The Purpose: What Changes for the People Who Use It

Today, serious AI work — serving large open-weight models, running massive evaluation batches, and fine-tuning domain models — forces universities, independent research labs, hospitals, and small engineering teams onto expensive hyperscaler clouds where they rent hardware they do not control and ship private data off-premise. Meanwhile, those same teams **already own Apple Silicon Macs, Linux workstations, and GPU boxes that sit idle 70–85% of the day**, stranded on separate desks because turning heterogeneous machines into a trustworthy shared pool requires a full-time SRE team.

## 12-Month Vision (December 2026 → December 2027)

**Any university lab, independent research group, or small team can turn a mismatched collection of Apple Silicon Macs and Linux GPU boxes on a LAN or Tailscale mesh into a sovereign, self-healing AI cloud in under 10 minutes.**

With Compute Commons, that team can:
1. **Pool heterogeneous hardware without SRE overhead:** Join a Mac Studio and three Linux GPU boxes with one command, declare exact memory/runtime/license boundaries, and reclaim any workstation instantly when its human owner needs it back.
2. **Run real AI workloads end-to-end:** Serve open-weight inference (including multi-node 70B+ routing/sharding where measured numbers justify it), execute high-throughput bounded batch pipelines, and run **fault-tolerant distributed fine-tuning** (LoRA and low-bandwidth gradient-sync training) across trusted machines.
3. **Trust placement, privacy, and failures:** See *why* every job was placed or rejected before spending a cycle, survive sudden node crashes with zero silent duplicates, keep sensitive datasets inside cryptographic trust zones that retries cannot cross, and read honest measured resource ledgers separated from cost estimates.
4. **Federate across peer labs:** Link two university or open-science pools under explicit signed contracts to share overnight burst capacity with reconciled accounting and zero cloud lock-in.

### What Must Be True to Hit This Vision

- **Honest heterogeneity:** A machine-checkable capability and admission contract that models unified memory (Apple Silicon), discrete VRAM (CUDA/ROCm), interconnects (LAN/Tailscale), model licenses, and owner preemption windows — refusing impossible jobs upfront instead of silently OOMing.
- **Zero-drama lifecycle:** One-command node join, graceful owner drain/reclaim, lease-based dead-node detection, and strict idempotency so killed workers never spawn hidden duplicates.
- **Measured over hyped:** Every multi-node inference or distributed fine-tuning mode is benchmarked against a documented single-machine baseline; where network overhead loses, the scheduler tells the operator honestly.
- **Hard scope discipline:** Consumer subscription/credential pooling and public paid marketplaces stay permanently out of scope. Hardware, power, networking, and model licenses are real and visible.

---

## 12-Month Quarterly Arc

### Q1 (Months 1–3 · W1 + W2) — From Scattered Hardware to a Real 2+ Node Trusted Pool
**What a user can do:** Install `compute-commons`, register an Apple Silicon Mac and a Linux GPU box on a LAN/Tailscale network, verify workload compatibility upfront with clear machine-readable refusal causes, submit/observe/cancel both a reference inference model and a bounded batch job, and compare measured queue time, latency, throughput, and cancellation against a single-machine baseline.

- **W1 — An Honest Pool Contract**
  - **W1-T1:** Executable device/workload capability schemas, owner workload allowlists, capacity withdrawal, and deterministic admission checks separating measured facts from estimates.
  - **W1-T2:** Reproducible baseline performance benchmark harness for 1 reference inference model and 1 bounded batch job on documented hardware.
- **W2 — A Small Trusted Pool (First Functional Release)**
  - **W2-T1:** Token-authenticated control plane, node registration, heartbeats, bounded memory/concurrency admission scheduler, and structured exclusion explanations across 2+ nodes.
  - **W2-T2:** Narrow runtime adapters (OpenAI-compatible inference for `ollama`/`llama.cpp`/`vLLM`/`mlx` + bounded subprocess batch) with live worker execution and cancellation.

### Q2 (Months 4–6 · W3 + W4) — Self-Healing Operations, Owner Preemption & Trust Zones
**What a user can do:** Click or run one command to reclaim their laptop/workstation mid-day without silently dropping lab work; kill a worker box mid-job and watch the pool surface an explicit recoverable or terminal state with zero duplicate runs; audit where every job ran and its exact measured device usage; and isolate sensitive lab datasets to approved machines that retries cannot escape.

- **W3 — Failure Is Part of the Product**
  - **W3-T1:** Lease expiration, node-loss failure semantics, idempotent retry guards, and verified-only checkpoint restoration.
  - **W3-T2:** Placement explanation API and honest metering ledger reconciling completed, failed, and cancelled attempts (measured usage strictly separated from operator cost estimates).
- **W4 — Operate a Real Cooperative**
  - **W4-T1:** Tenant and data-placement trust-zone boundaries with access expiration policies that retries and rescheduling cannot violate.
  - **W4-T2:** Operator health console (CLI + lightweight web/TUI view), graceful node drain, runtime upgrade rollback, and state backup/restore.

### Q3 (Months 7–9 · W5) — Heterogeneous Distributed Fine-Tuning & Runtime Ecosystem
**What a user can do:** Launch a coordinated multi-node LoRA or low-bandwidth distributed fine-tuning job (e.g., gradient-accumulated / DiLoCo-style synchronization) across mixed Linux GPUs and Apple Silicon nodes with verifiable checkpoint restoration; certify new hardware profiles and runtimes via a shared conformance suite; and hand off a bounded job between two cooperating labs with reconciled ownership and accounting.

- **W5 — Compatibility Ecosystem, Distributed Fine-Tuning & Federation**
  - **W5-T1:** Repeatable runtime conformance test suite and community-contributed hardware capability profiles (Apple Silicon M-series, consumer NVIDIA/AMD GPUs, rack servers).
  - **W5-T2:** Coordinated distributed fine-tuning/training job contract, worker synchronization coordinator, checkpoint proof, and single-machine vs. pool benchmark protocol.
  - **W5-T3:** Trusted inter-pool federation prototype with signed job handoff, rejection safety, and dual-operator accounting reconciliation.

### Q4 (Months 10–12 · W6) — Sovereign Community AI Cloud in Real Lab Pilots
**What a user can do:** Deploy a 10–50 node university or research-group pool in under 10 minutes using packaged installers, run real consented inference, batch, and overnight fine-tuning workloads, share burst capacity with a partner lab, and publish an audited benchmark report showing both where the pool beats single-node/cloud baselines and where it does not.

- **W6 — Useful Capacity, Measured Honestly**
  - **W6-T1:** Multi-week institution/lab pilot measuring throughput, latency, energy/cost assumptions, and operator effort against single-machine and cloud baselines — publishing negative results alongside wins.
  - **W6-T2:** Packaged deployment, key-ownership and trust-boundary runbooks, and repeatable chaos/recovery drills verified by an independent operator.

---

See [`tanduna/quests.json`](tanduna/quests.json) for small, well-scoped quests that ladder directly into Q1–Q3, and [`PROGRESS.md`](PROGRESS.md) for current verified state.
