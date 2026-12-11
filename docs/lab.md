# Who gets the surviving machine?

## Read a decision today

From the checkout, send the lab’s batch to both profiles.

```sh
uv run compute-commons check-fit --node fixtures/nodes/mac-studio-m2.json --node fixtures/nodes/linux-rtx4090-box.json --workload fixtures/workloads/batch-embeddings.json --json
```

Look for `selected_node_id` equal to `linux-rtx4090-box`. With 23 GiB available, a 6 GiB job leaves 17 GiB. The Mac lacks `pytorch-batch`. If Linux disappears, this job cannot simply move to the Mac. Try omitting the Linux node. Exit 2 and `runtime_unsupported` tell you why.

A node's declared memory, network provenance and runtime versions come from the fixture. A label of `measured` in a file does not mean this command measured anything. Among eligible nodes, fewer active jobs win, then tighter remaining memory, then node ID. [Reproduce all three examples](work/W1-T1/acceptance.md).

## Work through the next demo on paper

Imagine **two compatible** 6 GiB slots. A submits a long batch and a short batch. B arrives at tick 1 just as the first node leaves. Each attempt counts toward its team's turn, including a lost start. Prefer the team with fewer starts, preserving arrival order within a team. Check eligibility again before every start.

| Ticks | Slot | Team and job | Attempt | Outcome | Reserved GiB-ticks |
|---|---|---|---|---|---:|
| 0–1 | East | A long | 1 | Node lost | 6 |
| 0–2 | West | A short | 1 | Complete | 12 |
| 2–3 | West | B short | 1 | Complete | 6 |
| 3–6 | West | A long | 2 | Complete | 18 |

B waits one tick. A opted into one idempotent retry, so it starts over. Discard any late result from East. Without that permission the first loss is terminal. This example assumes no checkpoint.

## Check the receipt

The example reserves 42 GiB-ticks. Useful completed work accounts for 36 and the failed attempt for 6. Available slot-ticks equal 1 on East plus 6 on West. Six of seven slot-ticks produced accepted work. These are arithmetic checks for the proposed simulation. They say nothing about CPU utilization, power, cost or hardware speed.

For a repeatable experiment, keep the input, arrival trace, work units, caps and seed fixed. Compare a single surviving slot, an intact pair and the loss case. Report completed unique jobs, eligible waiting time by team, lost work and idle capacity. Require zero double completions and zero unexplained reserved ticks before increasing the load.

For timing experiments keep raw trials, workload fingerprints and runtime versions. Separate queue, startup, execution and cancellation. Divide median end-to-end pool time by the single-node median. At or below 0.95 call it faster, at or above 1.05 slower, otherwise comparable. Never extrapolate a synthetic ratio to machines.

[Roadmap](../ROADMAP.md) · [Review a quest](quests.md)
