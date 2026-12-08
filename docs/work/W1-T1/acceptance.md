# W1-T1 Acceptance Protocol — Device and Workload Capabilities

## Setup & Reference Fixtures

Two contrasting reference devices and three workload specs are verified by `tests/test_admission.py` and `compute-commons check-fit`:

- **Devices:**
  - `fixtures/nodes/mac-studio-m2.json` — Apple Silicon M2 Ultra, 64 GiB unified memory (52 GiB baseline available budget, `provenance=measured`), runtimes `mlx`, `ollama`, `python-batch`, owner policy allows `inference` and `batch`, licenses `apache-2.0`, `mit`, `llama3-community`.
  - `fixtures/nodes/linux-rtx4090-box.json` — Ubuntu 24.04 + NVIDIA RTX 4090, 24 GiB discrete VRAM (23 GiB baseline available budget, `provenance=measured`), runtimes `vllm`, `llama.cpp`, `pytorch-batch`, owner policy allows `inference`, `batch`, `distributed_finetune`, licenses `apache-2.0`, `mit`.
- **Workloads:**
  - `fixtures/workloads/inference-llama3-8b.json` — 8 GiB `ollama` inference (`llama3-community`).
  - `fixtures/workloads/batch-embeddings.json` — 6 GiB `pytorch-batch` embeddings (`mit`).
  - `fixtures/workloads/incompatible-70b-cuda.json` — 44 GiB `vllm` inference (`proprietary-restricted`).

## Actions, Expected vs. Observed Outcomes

1. **Compatible inference placement (`inference-llama3-8b.json`)**
   - **Action:** `compute-commons check-fit --node fixtures/nodes/mac-studio-m2.json --node fixtures/nodes/linux-rtx4090-box.json --workload fixtures/workloads/inference-llama3-8b.json --json`
   - **Expected:** Exit code `0`, `selected_node_id == "mac-studio-m2"` (`headroom_memory_gib == 44.0`), `linux-rtx4090-box` rejected with `runtime_unsupported` and `model_license_disallowed`.
   - **Observed:** Verified by `test_reference_fixtures_and_cli_check_fit` (`rc=0`, `selected_node_id="mac-studio-m2"`).

2. **Compatible batch placement (`batch-embeddings.json`)**
   - **Action:** `compute-commons check-fit --node fixtures/nodes/mac-studio-m2.json --node fixtures/nodes/linux-rtx4090-box.json --workload fixtures/workloads/batch-embeddings.json --json`
   - **Expected:** Exit code `0`, `selected_node_id == "linux-rtx4090-box"` (`headroom_memory_gib == 17.0`), `mac-studio-m2` rejected with `runtime_unsupported`.
   - **Observed:** Verified by `test_reference_fixtures_and_cli_check_fit` (`rc=0`, `selected_node_id="linux-rtx4090-box"`).

3. **Incompatible 70B workload rejected across all nodes (`incompatible-70b-cuda.json`)**
   - **Action:** `compute-commons check-fit --node fixtures/nodes/mac-studio-m2.json --node fixtures/nodes/linux-rtx4090-box.json --workload fixtures/workloads/incompatible-70b-cuda.json --json`
   - **Expected:** Exit code `2`, `selected_node_id == null`; `mac-studio-m2` rejected with `runtime_unsupported` and `model_license_disallowed`; `linux-rtx4090-box` rejected with `model_license_disallowed`, `insufficient_memory`, and `policy_memory_cap_exceeded`.
   - **Observed:** Verified by `test_reference_fixtures_and_cli_check_fit` (`rc=2`, `selected_node_id=None`, `mac-studio-m2` reasons `{"runtime_unsupported", "model_license_disallowed"}`).

4. **Owner restriction, withdrawal, and fail-closed schema validation**
   - **Action:** `uv run pytest tests/test_admission.py`
   - **Expected:** Owner policy blocks disallowed workload types (`workload_type_disallowed`) and withdrawn nodes (`node_withdrawn`); inference/fine-tuning jobs omitting `model_license` fail closed (`model_license_disallowed`); malformed JSON types (`"accepting_jobs": "false"`, bare-string `trust_zones`, invalid `Literal` values) raise `ValueError` on load.
   - **Observed:** All tests pass in GitHub Actions `ubuntu-latest` CI (`uv run ruff check . && uv run pytest`).

## Acceptance Criteria Mapping

| Criterion | Automated Verification | Result |
|---|---|---|
| An incompatible job is rejected with a clear explanation before consuming resources | `test_incompatible_job_rejected_with_all_clear_causes_before_execution`, `test_reference_fixtures_and_cli_check_fit`, `test_omitted_model_license_rejected_for_inference_and_permitted_for_model_free_batch` | **PASS** |
| A device owner can limit allowed workloads and withdraw future capacity | `test_owner_can_restrict_workloads_and_withdraw_future_capacity`, `test_malformed_schema_inputs_fail_closed_on_load` | **PASS** |
| Capability facts are recorded separately from operator estimates | `test_facts_and_estimates_stay_separate_across_json_roundtrip` | **PASS** |

## Scope Note

All fixtures represent deterministic test specifications, not physical cluster telemetry. Physical hardware measurement begins in W1-T2 (`benchmark.py`).
