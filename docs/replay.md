# The last machine in the lab

Run a small, offline experiment from the repository root with Python 3.11+ and uv.

```sh
uv run python -m compute_commons.lab
uv run python -m compute_commons.lab --json
uv run python -m compute_commons.lab --scenario single
uv run python -m compute_commons.lab --scenario intact
uv run pytest tests/test_lab_replay.py
```

East and West each lend one simulated 6 GiB slot. Team A gets both at tick zero. At tick one East vanishes and Team B arrives. The long job loses its partial hash. As soon as West is free, B gets a turn. Only then can A restart.

## Check the receipt

Read each attempt as a half-open interval. At a boundary, completion wins over cancellation, then loss. A retry waits from the loss tick. The optional retry flag authorizes one fresh start for an idempotent toy job. No checkpoint survives. Every start goes back through the admission evaluator, including the trust-zone check.

For each eligible team divide previous starts by its weight. The lowest share wins, then the earliest ready tick, then queue order. A failed start still counts. This policy shares starts. Long jobs can consume more slot time, so the receipt also records time and memory reservations separately.

1. Inspect `starts_before` at B’s dispatch. Check that the lost attempt has no result and that only one digest appears for the long job in `results`.
2. Multiply each attempt length by its requested GiB. Sum by team, including interrupted attempts. Compare with `reserved_gib_ticks`.
3. Count one available slot-tick per surviving slot per tick. Completed, lost, cancelled and idle slot-ticks must sum to that budget. Divide completed slot-ticks by available slot-ticks to get the useful fraction for this trace.
4. Compare the three JSON receipts. The inputs and accepted digests should match. Inspect B’s wait and the cost of restarting instead of assuming another slot always helps.

The simulator hashes a job name once per tick. Slots, memory and time are logical units. The demo never allocates the declared GiB, starts workers, executes submitted programs or reports hardware efficiency. It has no persistent queue, live lease protocol or distributed recovery. The tests include cancellation, blocked retries, weighted turns and twenty seeded loss traces.
