# W1-T2 Acceptance Protocol — Baseline Performance Experiments

## Reference Measurement Method

`src/compute_commons/benchmark.py` and `compute-commons bench` implement a repeatable harness for comparing `single_machine_baseline` against `pool_execution` on identical inputs:

- **Input equivalence guard:** Both runs hash their canonical JSON input payload (`compute_input_fingerprint`). Comparing mismatched inputs raises `ValueError`.
- **Separated timings:** Every trial records `queue_ms`, `start_ms`, `latency_ms`, `throughput_units_per_sec`, and (for cancellation trials) `cancel_ms`.
- **No pre-promised speedup:** `compare_baseline_vs_pool` reports `slower_than_baseline`, `comparable_to_baseline`, or `faster_than_baseline` from the measured median submit-to-done (end-to-end) ratio, so pool queueing and dispatch overhead count against the pool.
- **Provenance separation:** CI and developer laptop rehearsals are tagged `synthetic_local_process`; physical GPU measurements are tagged `physical_hardware` with explicit OS, accelerator, memory, and runtime versions.

## Acceptance Criteria Mapping

| Criterion | Automated Verification | Status |
|---|---|---|
| Experiments compare local execution and pool using equivalent inputs | `test_comparison_requires_identical_inputs_and_reports_negative_speedup_plainly` | Verified via pytest in CI |
| Publish measurement methods without promising a speedup in advance | `test_benchmark_separates_queue_start_latency_throughput_and_cancel`, `test_cli_bench_exports_json_and_markdown` | Verified via pytest in CI |

## Unavailable Hardware Disclosure

GitHub Actions `ubuntu-latest` CI has no discrete GPU or Apple Silicon accelerator; therefore CI verifies the measurement pipeline with `provenance="synthetic_local_process"`. Physical multi-node GPU/Mac measurements are deferred until W2 live adapters run on real lab hardware.
