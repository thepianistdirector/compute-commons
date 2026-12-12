# Does waiting erase the gain?

Run both modes at the repository root. Use new output paths to keep earlier trials.

```sh
uv run compute-commons bench --trials 3
uv run compute-commons bench --trials 3 --workload inference --output-json inference.json
uv run pytest tests/test_benchmark.py
```

Both sides run fixed Python CPU stubs on one process. Batch hashes 64 independent items. The inference stand-in chains 64 hashes. No model runs. The simulated pool adds a one-millisecond sleep before dispatch. Scheduling can extend that delay. This is an instrument check, never a physical speed comparison.

1. Verify both labels are `synthetic_local_process`. Check the Python version, mode and canonical SHA-256 fingerprint. Missing hardware memory stays null.
2. Read the raw trials. Queue time ends at dispatch. Startup decodes a fresh request. Execution measures only the stub. Throughput divides completed units by execution seconds.
3. Exclude the cancellation trial from the medians. After 16 of 64 items the running stub polls a cooperative stop request. Cancel time runs from that request until return. Trial latency includes the first 16 items. This cannot predict how long a running model would take to stop.
4. Sum the three phases per completed trial, then divide the pool median by the baseline median. Ratios at or below 0.95 count as faster, at or above 1.05 slower, otherwise comparable. Keep negative results. Different inputs, different work sizes and a physical label on this runner must fail.

The tests inject a queue delay, check both thresholds and exercise each cancellation path. Physical devices, live workers and network overhead remain unmeasured.
