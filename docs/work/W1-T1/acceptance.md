# W1-T1 Acceptance Protocol — Device and Workload Capabilities

## Scope & Fixtures

Two contrasting reference devices and three workload specs are verified by `tests/test_admission.py` and the `compute-commons check-fit` CLI:

- **Devices:**
  - `fixtures/nodes/mac-studio-m2.json` — Apple Silicon M2 Ultra, 64 GiB unified memory (52 GiB available, `provenance=measured`), runtimes `mlx`, `ollama`, `python-batch`, owner policy allows `inference` and `batch`.
  - `fixtures/nodes/linux-rtx4090-box.json` — Ubuntu 24.04 + NVIDIA RTX 4090, 24 GiB discrete VRAM (23 GiB available, `provenance=measured`), runtimes `vllm`, `llama.cpp`, `pytorch-batch`, owner policy allows `inference`, `batch`, and `distributed_finetune`.
- **Workloads:**
  - `fixtures/workloads/inference-llama3-8b.json` — Compatible with `mac-studio-m2`, rejected on `linux-rtx4090-box` (unsupported runtime `ollama` + disallowed license `llama3-community`).
  - `fixtures/workloads/batch-embeddings.json` — Compatible with `linux-rtx4090-box`, rejected on `mac-studio-m2` (unsupported runtime `pytorch-batch`).
  - `fixtures/workloads/incompatible-70b-cuda.json` — Rejected across both nodes before consuming resources with explicit causes (unsupported runtime on Mac; insufficient VRAM, per-job policy cap exceeded, and disallowed license on Linux).

## Acceptance Criteria Mapping

| Criterion | Automated Verification | Status |
|---|---|---|
| Incompatible job rejected with clear explanation before consuming resources | `test_incompatible_job_rejected_with_all_clear_causes_before_execution`, `test_reference_fixtures_and_cli_check_fit` | Verified via pytest in CI |
| Device owner can limit allowed workloads and withdraw future capacity | `test_owner_can_restrict_workloads_and_withdraw_future_capacity` | Verified via pytest in CI |
| Capability facts recorded separately from operator estimates | `test_facts_and_estimates_stay_separate_across_json_roundtrip` | Verified via pytest in CI |

## Notes

All fixtures represent deterministic test specifications (not physical cluster telemetry). Physical hardware measurement begins in W1-T2 (`benchmark.py`).
