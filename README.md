# Compute Commons

**Run your lab's AI work on the computers you already own.**

![Lab machines of different kinds joined into one shared pool (illustration)](docs/assets/tanduna/cover.png)

Research groups, university labs and small teams usually own a mix of machines: Apple Silicon Macs, Linux workstations, a GPU box or two. Most of the day those machines sit idle on separate desks, while the same team pays a cloud provider to run its AI models and sends its data off-site to do it. Compute Commons is free, open-source software being built to join those machines into one shared pool. The pool will check that a job fits before it uses any machine, refuse with a clear reason when nothing fits, give a machine back the moment its owner needs it, and report honestly whether pooling was faster than one machine alone. Today the first piece works: `compute-commons check-fit` tells you which of your machines can take a job, and why the others cannot.

## Who it is for

- **Labs and small teams** with a few to a few dozen owned machines who want to run open models (chat, embeddings, evaluation batches, later fine-tuning) without renting cloud GPUs or sending private data away.
- **Owners of individual machines** who are happy to share spare capacity as long as they stay in control: when, what, and how much.
- **Contributors** who want to build practical infrastructure for science and small teams.

## What works today

- **Machine and job description files:** a format for describing a machine (memory, chip, installed AI runtimes, the owner's sharing rules) and a job (memory needed, runtime, model license, data rules).
- **A fit check:** `compute-commons check-fit` says which machine can take a job and, for every machine that cannot, the exact reason (not enough memory, wrong runtime, license not allowed, owner not sharing, and so on).

```sh
uv run compute-commons check-fit \
  --node fixtures/nodes/mac-studio-m2.json \
  --node fixtures/nodes/linux-rtx4090-box.json \
  --workload fixtures/workloads/inference-llama3-8b.json
```

## Where it is going, in pictures

These are illustrations of the planned product, not screenshots.

| An owner takes a laptop back; its job moves on | One job checked against five machines | The pool at a glance |
|---|---|---|
| ![An owner reclaims a laptop and its task moves to a tower](docs/assets/tanduna/scene-reclaim.png) | ![A job accepted by two machines and refused by three](docs/assets/tanduna/diagram-admission.png) | ![Pool dashboard mock with machine tiles and capacity bars](docs/assets/tanduna/interface-pool.png) |

## What does not exist yet

There is no networked pool yet. Machines cannot join over the network, jobs cannot run remotely, and nothing measures speed on real hardware. Building that is the plan for the next three months. By March 1, 2027 we aim to ship a 0.2 release with which two machines on a LAN or Tailscale run and cancel real inference and batch jobs, owners can reclaim their machine at any moment, and a benchmark tells you honestly whether the pool helped.

## Roadmap at a glance

- **Next 3 months (Dec 2026 to early Mar 2027):** a two-machine pool you can install, with honest refusals, owner control and measured speed. The work is split into six two-week waves of quests.
- **12 months:** pools of 10 to 50 machines that survive crashes, keep sensitive data on approved machines, fine-tune models across mixed hardware and share spare capacity with a partner lab.
- **3 years:** the usual way labs run their everyday AI work on hardware they own.
- **5 years:** a shared commons of research computing that institutions run together.

The full plan is in [`ROADMAP.md`](ROADMAP.md).

## How to help

1. **Pick a quest.** Each quest is a small, self-contained task with acceptance criteria, the files it may change and the test command. You can find them on [Tanduna](https://tanduna.com/projects/compute-commons) and in [`tanduna/quests.json`](tanduna/quests.json). Quests marked `good-first-issue` need no prior knowledge of the code.
2. **Read** [`CONTRIBUTING.md`](CONTRIBUTING.md) (and [`AGENTS.md`](AGENTS.md) if you work with a coding agent).
3. **Write the failing test first**, make the smallest change that passes it, and open a pull request with the exact output of:

```sh
uv run ruff check . && uv run pytest && python3 scripts/validate_repo.py
```

Hardware reports help too. If you own an Apple Silicon Mac or a Linux GPU box, recorded probe output and real benchmark runs are valuable. Label every number as measured or estimated.

## Boundaries

- **Never in scope:** pooling consumer AI subscriptions or other people's credentials, a public paid compute marketplace, or using any machine without its owner's consent.
- **Honesty rule:** every speed claim is measured against a single machine and labeled as real hardware or a local simulation. We publish slowdowns as plainly as speedups.
- Related work we learn from: [exo](https://github.com/exo-explore/exo). This is a reference only, not an endorsement or partnership.

## License

[GNU AGPL-3.0](LICENSE). Image credits and prompts: [`docs/assets/tanduna/IMAGES.md`](docs/assets/tanduna/IMAGES.md).
