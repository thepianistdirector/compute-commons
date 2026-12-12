# What did the restart cost?

The [loan simulation](withdrawal.md) uses a logical clock. To observe a real local process exit, run this fixed CPU exercise from the checkout. The only computation is the school's sum of squares. No workload, device or executable can be supplied.

```sh
uv run python examples/recovery.py --runs 20
uv run python examples/recovery.py --no-retry
```

First, check that each recovered result equals the uninterrupted reference and that the retry contains only tile 3. The second command deliberately exits 2. It must report seven complete tiles, one missing restart, zero useful completions and a null result. Rerun without the flag to allow a fresh attempt.

The example uses the interrupted tile identified by the simulated loan but executes the tiles sequentially on this computer. For each paired trial an isolated Python child first evaluates all eight tiles. A second child completes the other seven, computes a seeded prefix of the eighth, discards that prefix and exits with code 17. If permitted, a fresh child starts the missing tile from zero. Each child has a five-second timeout. A timeout or unexpected exit stops the experiment.

Compare the paired rows. The clock is monotonic, in nanoseconds.

- `reference_ns` and `elapsed_ns` span process launch through validation and aggregation, including startup and any retry.
- `observation_ns` runs from the child's final timestamp before output to the parent's observation after exit. It includes message delivery and shutdown.
- `restart_ns` runs from that observation to entry into the retry function in the new process. It includes validation of retained tiles and interpreter startup. Missing starts are counted separately.

Use the median and maximum to describe this sample. The reference runs first, scheduling noise varies, and process startup dominates such a small calculation. Keep raw results local. This voluntary exit cannot establish heartbeat detection latency, distributed capacity, energy consumption or lease safety. There is no worker launch operation in the API or MCP.
