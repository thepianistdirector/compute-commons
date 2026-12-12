# Compute Commons

**Which job gets the last machine?** A lab has two idle computers. One team queues a night of evaluations. A machine disappears just as a second team needs a short run.

The file-based check below shows where each job fits and explains each refusal. The project aims for a fair queue with a receipt for each attempt, so both teams can tell who got a turn and how much work was lost.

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

In the [worked school example](docs/international.md), a batch has a 20-second deadline. The CPU needs 48 simulated seconds and the fastest single offer needs 34. Four machines together finish in 15 including transfers. The phone stays out because of heat, battery and a metered connection. Follow the retry after the GPU owner withdraws. These are simulation inputs and results.

The [2036 goal](ROADMAP.md) is a way for schools, labs and businesses to share spare capacity across borders. Owners choose the limits. A small borrower can check its share even during a shortage. These examples use invented profiles and costs.

## Give the second team a turn

Follow the [lab queue on paper](docs/lab.md). Team B starts at tick 2 and A retries at tick 3. Count the lost work as well as the useful work. Ticks illustrate turn order. Recovery time needs separate observations of interruption, loss detection and restart.

![Illustration of an owner reclaiming a laptop during a shared run](docs/assets/tanduna/scene-reclaim.jpg)

*Design illustration.* The [six demos](ROADMAP.md) work toward owner withdrawal, safe retries and evidence of fair service. The file check alone cannot demonstrate live execution, checkpoint recovery or physical performance.

**First contribution** · Check [CC-Q02](https://github.com/thepianistdirector/compute-commons/issues/4) and [open PRs](https://github.com/thepianistdirector/compute-commons/pulls). In a test copy of the Linux profile, allow the requested license. Verify that the license refusal disappears while the runtime refusal remains. [Contribution guide](CONTRIBUTING.md) · [Progress](PROGRESS.md)

Only share machines with the owner's consent. Subscription sharing, pooled credentials and a public paid marketplace are out of scope.

[GNU AGPL-3.0](LICENSE) · [Image provenance](docs/assets/tanduna/IMAGES.md)
