# Compute Commons

**12-month target: turn your lab's scattered Macs and Linux GPU boxes into a sovereign, self-healing AI cloud in under 10 minutes.**

Compute Commons is building an open-source cooperative AI compute control plane (LAN / Tailscale) for research groups, university labs, and small teams who already own heterogeneous hardware and refuse hyperscaler lock-in. The goal is to register owner-approved devices, declare exact memory, runtime, and data-privacy boundaries, reject impossible jobs before spending a cycle, run and cancel inference, bounded batch pipelines, and fault-tolerant distributed fine-tuning across mixed machines, and measure every job honestly against a single-machine baseline.

![Compute Commons: aspirational concept, not an implemented product](assets/vision-concept.png)

> **Status (2026-12-08):** W1-T1 shipped ([#13](https://github.com/thepianistdirector/compute-commons/pull/13)): the executable capability contract, admission evaluator and `compute-commons check-fit` CLI run today against reference Mac Studio and Linux RTX 4090 fixtures. There is no networked pool yet; nine open quests (`CC-Q02`–`CC-Q10`, issues `#4`–`#12`) span Q1–Q3, starting with the Q1 release (`CC-Q02`–`CC-Q05`). See [`PROGRESS.md`](PROGRESS.md) for verified state.

## Why Compute Commons Exists

Universities, independent research labs, and small teams already own Apple Silicon Macs, Linux workstations, and GPU boxes sitting idle most of the day — yet serious open-weight inference, batch evaluation, and fine-tuning still force them onto expensive clouds because pooling heterogeneous hardware reliably requires a full-time SRE team. Compute Commons aims to eliminate that gap within 12 months: one-command node join, instant owner preemption when someone needs their laptop back, strict trust zones that retries cannot cross, distributed fine-tuning across mixed hardware, and optional inter-lab federation. Read the full quarterly arc in [`ROADMAP.md`](ROADMAP.md).

## Quickstart & Validation

Verify repository metadata, AGPL-3.0 license invariants, and Tanduna quest schemas locally:

```sh
python3 scripts/validate_repo.py
```

Lint, test, and check which pool node can take a workload (Python 3.11+, [`uv`](https://docs.astral.sh/uv/)):

```sh
uv run ruff check .
uv run pytest
uv run compute-commons check-fit --node fixtures/nodes/mac-studio-m2.json --node fixtures/nodes/linux-rtx4090-box.json --workload fixtures/workloads/inference-llama3-8b.json
```

## How to Contribute

Contribute via **[Tanduna](https://tanduna.com/projects/compute-commons)** or directly through a **GitHub Pull Request**:

1. Pick a well-scoped starter quest from [`tanduna/quests.json`](tanduna/quests.json) or GitHub Issues labeled `quest` / `good first issue`.
2. Read [`ROADMAP.md`](ROADMAP.md), [`CONTRIBUTING.md`](CONTRIBUTING.md), and [`AGENTS.md`](AGENTS.md) for the vision, boundaries, and acceptance standards.
3. Branch from `main`, write a failing test first for the quest's acceptance criteria, implement the smallest clean solution, and open a PR with exact command output.

## Scope & Honest Boundaries

- **Q1 First Functional Release (W1 + W2):** Prove a trusted local pool of 2+ heterogeneous nodes that registers capabilities, rejects incompatible jobs with structured causes, runs and cancels 1 inference model + 1 bounded batch job, and benchmarks honestly against a single-machine baseline.
- **In scope (early exploration → Q3):** Coordinated distributed training and fine-tuning (LoRA / low-bandwidth gradient sync) across trusted owned nodes, plus cross-lab pool federation.
- **Permanently out of scope:** Pooling consumer AI subscriptions or third-party credentials, public paid compute marketplaces, or unconsented hardware use.
- **Related work we learn from:** [exo](https://github.com/exo-explore/exo) (reference only, not an endorsement or partnership).

## License

Published under [GNU AGPL-3.0](LICENSE). See [`assets/README.md`](assets/README.md) for vision-concept provenance.
