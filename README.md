# Compute Commons

**Which job gets the last machine?** A lab has two idle computers. One team queues a night of evaluations. A machine disappears just as a second team needs a short run.

Today you can check where each job fits and see every reason for a refusal. The next goal is a fair queue with a receipt for each attempt, so both teams can tell who got a turn and how much work was lost.

[Try a placement](#try-it) · [Read the lab example](docs/lab.md) · [Find a first test](docs/quests.md) · [Tanduna](https://tanduna.com/projects/compute-commons)

## Try it

Use Python 3.11+ and uv. If you already have a checkout, run the last command at its root.

```sh
git clone https://github.com/thepianistdirector/compute-commons.git
cd compute-commons
uv run compute-commons check-fit \
  --node fixtures/nodes/mac-studio-m2.json \
  --node fixtures/nodes/linux-rtx4090-box.json \
  --workload fixtures/workloads/inference-llama3-8b.json
```

Expect `ADMITTED job 'ref-inference-llama3-8b' -> node 'mac-studio-m2'`. The Mac offers 52 GiB and the request needs 8 GiB. Linux has enough memory too, but lacks Ollama and its owner has not allowed this license.

Append `--json` to inspect the decision. Try `incompatible-70b-cuda.json` in the same workload directory. Both machines refuse it and the command exits 2. A fit check reads files only. It neither reserves memory nor runs a model.

## Give the second team a turn

**Try the draft simulation** · [PR #23](https://github.com/thepianistdirector/compute-commons/pull/23) adds a replay on its own branch. From a clean checkout, use a separate worktree so your current files stay in place.

```sh
git fetch origin feat/lab-replay
git worktree add --detach ../cc-replay FETCH_HEAD
cd ../cc-replay
uv run python -m compute_commons.lab
uv run python -m compute_commons.lab --json
```

Look for B’s first start at tick 2 and A’s retry at tick 3. The JSON records both attempts, including the lost work. [Read the simulation rules](https://github.com/thepianistdirector/compute-commons/blob/feat/lab-replay/docs/replay.md).

![Illustration of an owner reclaiming a laptop during a shared run](docs/assets/tanduna/scene-reclaim.jpg)

*Design illustration.* The [six demos](ROADMAP.md) work toward owner withdrawal, safe retries and evidence of fair service. Networked execution, durable queues, checkpoint recovery and physical performance results remain ahead.

**First contribution** · Check [CC-Q02](https://github.com/thepianistdirector/compute-commons/issues/4) and [open PRs](https://github.com/thepianistdirector/compute-commons/pulls). Review the [fixture draft](https://github.com/thepianistdirector/compute-commons/pull/24). Change only the allowed license in a test copy of the laptop profile and verify that the refusal disappears. [Contribution guide](CONTRIBUTING.md) · [Progress](PROGRESS.md)

Only share machines with the owner's consent. Subscription sharing, pooled credentials and a public paid marketplace are out of scope.

[GNU AGPL-3.0](LICENSE) · [Image provenance](docs/assets/tanduna/IMAGES.md)
