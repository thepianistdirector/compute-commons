# Compute Commons

**Which job gets the last machine?** A lab has two idle computers. One team queues a night of evaluations. A machine disappears just as a second team needs a short run.

On main you can check where each job fits and see every reason for a refusal. The next goal is a fair queue with a receipt for each attempt, so both teams can tell who got a turn and how much work was lost.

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

## Can a school finish before class?

A school has 20 seconds to finish a batch. Its CPU needs 48. Even the fastest single offer needs 34 with its queue and transfers. In the [draft simulator](https://github.com/thepianistdirector/compute-commons/pull/32), four machines split the work and finish in 15 simulated seconds. The phone stays out because of heat, battery and a metered connection. Reclaim the GPU and check how the pool still returns one result.

[Run the school example](docs/international.md) · [Inspect the advisor](https://github.com/thepianistdirector/compute-commons/pull/29) · [Try the browser controls](https://github.com/thepianistdirector/compute-commons/pull/31)

The [2036 goal](ROADMAP.md) is a way for schools, labs and businesses to share spare capacity across borders. Owners choose the limits. A small borrower can check its share even during a shortage. These examples use invented profiles and costs.

## Give the second team a turn

**Try the draft simulation** · [PR #23](https://github.com/thepianistdirector/compute-commons/pull/23) adds a replay on its own branch. From a clean checkout, use a separate worktree so your current files stay in place.

```sh
git fetch origin feat/lab-replay
git worktree add --detach ../cc-replay FETCH_HEAD
cd ../cc-replay
uv run python -m compute_commons.lab
uv run python -m compute_commons.lab --json
```

Look for B’s first start at tick 2 and A’s retry at tick 3. The JSON records both attempts, including the lost work. These ticks illustrate turn order. The CPU benchmark times a stub. To measure recovery, interrupt a running worker and time detection and restart separately. [Read the simulation rules](https://github.com/thepianistdirector/compute-commons/blob/feat/lab-replay/docs/replay.md).

![Illustration of an owner reclaiming a laptop during a shared run](docs/assets/tanduna/scene-reclaim.jpg)

*Design illustration.* The [six demos](ROADMAP.md) work toward owner withdrawal, safe retries and evidence of fair service. Networked execution, durable queues, checkpoint recovery and physical performance results remain ahead.

**First contribution** · Check [CC-Q02](https://github.com/thepianistdirector/compute-commons/issues/4) and [open PRs](https://github.com/thepianistdirector/compute-commons/pulls). Review the [fixture draft](https://github.com/thepianistdirector/compute-commons/pull/24). Change only the allowed license in a test copy of the laptop profile and verify that the refusal disappears. [Contribution guide](CONTRIBUTING.md) · [Progress](PROGRESS.md)

Only share machines with the owner's consent. Subscription sharing, pooled credentials and a public paid marketplace are out of scope.

[GNU AGPL-3.0](LICENSE) · [Image provenance](docs/assets/tanduna/IMAGES.md)
