"""Tests for W1-T1 device/workload capability contract and admission evaluator."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from compute_commons.admission import evaluate_admission, evaluate_pool
from compute_commons.cli import main as cli_main
from compute_commons.models import (
    NodeCapabilities,
    RejectionCode,
    WorkloadSpec,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_node_fixture(filename: str, **policy_overrides) -> NodeCapabilities:
    data = json.loads((REPO_ROOT / "fixtures/nodes" / filename).read_text(encoding="utf-8"))
    node = NodeCapabilities.from_dict(data)
    if policy_overrides:
        node = replace(node, policy=replace(node.policy, **policy_overrides))
    return node


def make_mac_node(**policy_overrides) -> NodeCapabilities:
    return _load_node_fixture("mac-studio-m2.json", **policy_overrides)


def make_linux_gpu_node(**policy_overrides) -> NodeCapabilities:
    return _load_node_fixture("linux-rtx4090-box.json", **policy_overrides)


def test_compatible_inference_job_is_admitted_with_headroom() -> None:
    node = make_mac_node()
    workload = WorkloadSpec(
        job_id="job-infer-8b",
        workload_type="inference",
        runtime="ollama",
        min_memory_gib=8.0,
        model_id="llama-3.1-8b-q4",
        model_license="llama3-community",
        required_trust_zone="lab-lan",
        data_handling="no_persist",
    )
    decision = evaluate_admission(node, workload)
    assert decision.admitted is True
    assert decision.reasons == ()
    assert decision.headroom_memory_gib == pytest.approx(44.0)
    assert decision.evaluated_facts_provenance == "measured"


def test_incompatible_job_rejected_with_all_clear_causes_before_execution() -> None:
    node = make_linux_gpu_node()
    workload = WorkloadSpec(
        job_id="job-70b-bad",
        workload_type="inference",
        runtime="mlx",
        min_memory_gib=44.0,
        model_id="llama-3.1-70b-q4",
        model_license="proprietary-restricted",
        required_trust_zone="clinical-isolated",
        data_handling="no_persist",
    )
    decision = evaluate_admission(node, workload)
    assert decision.admitted is False
    codes = {r.code for r in decision.reasons}
    assert RejectionCode.RUNTIME_UNSUPPORTED in codes
    assert RejectionCode.INSUFFICIENT_MEMORY in codes
    assert RejectionCode.POLICY_MEMORY_CAP_EXCEEDED in codes
    assert RejectionCode.MODEL_LICENSE_DISALLOWED in codes
    assert RejectionCode.TRUST_ZONE_MISMATCH in codes
    assert all(r.message for r in decision.reasons)


def test_owner_can_restrict_workloads_and_withdraw_future_capacity() -> None:
    node_restricted = make_mac_node(allowed_workload_types=("batch",))
    infer_job = WorkloadSpec(
        job_id="job-infer-1",
        workload_type="inference",
        runtime="ollama",
        min_memory_gib=6.0,
        model_id="qwen2.5-7b",
        model_license="apache-2.0",
        required_trust_zone="lab-lan",
        data_handling="ephemeral_local",
    )
    d1 = evaluate_admission(node_restricted, infer_job)
    assert d1.admitted is False
    assert [r.code for r in d1.reasons] == [RejectionCode.WORKLOAD_TYPE_DISALLOWED]

    node_withdrawn = make_mac_node(accepting_jobs=False)
    d2 = evaluate_admission(node_withdrawn, infer_job)
    assert d2.admitted is False
    assert [r.code for r in d2.reasons] == [RejectionCode.NODE_WITHDRAWN]


def test_concurrency_allocated_memory_and_bandwidth_bounds() -> None:
    busy_node = replace(make_linux_gpu_node(), active_jobs=1, allocated_memory_gib=18.0)
    finetune_job = WorkloadSpec(
        job_id="job-ft-1",
        workload_type="distributed_finetune",
        runtime="pytorch-batch",
        min_memory_gib=10.0,
        model_id="qwen2.5-7b",
        model_license="apache-2.0",
        required_trust_zone="lab-lan",
        data_handling="ephemeral_local",
        min_bandwidth_mbps=10000.0,
    )
    decision = evaluate_admission(busy_node, finetune_job)
    assert decision.admitted is False
    codes = {r.code for r in decision.reasons}
    assert RejectionCode.AT_CONCURRENCY_LIMIT in codes
    assert RejectionCode.INSUFFICIENT_MEMORY in codes
    assert RejectionCode.INSUFFICIENT_BANDWIDTH in codes


def test_pool_selection_picks_compatible_node_and_explains_exclusions() -> None:
    mac = make_mac_node()
    linux = make_linux_gpu_node()
    workload = WorkloadSpec(
        job_id="job-vllm-1",
        workload_type="inference",
        runtime="vllm",
        min_memory_gib=12.0,
        model_id="qwen2.5-7b",
        model_license="apache-2.0",
        required_trust_zone="lab-lan",
        data_handling="ephemeral_local",
    )
    result = evaluate_pool([mac, linux], workload)
    assert result.selected_node_id == "linux-rtx4090-box"
    assert len(result.decisions) == 2
    mac_decision = next(d for d in result.decisions if d.node_id == "mac-studio-m2")
    assert mac_decision.admitted is False
    assert any(r.code == RejectionCode.RUNTIME_UNSUPPORTED for r in mac_decision.reasons)


def test_facts_and_estimates_stay_separate_across_json_roundtrip() -> None:
    node = make_mac_node()
    payload = node.to_dict()
    assert payload["hardware_facts"] == {
        "chip": "Apple M2 Ultra",
        "unified_memory_gib": "64",
    }
    assert payload["operator_estimates"] == {"idle_watts": 45.0, "usd_per_kwh": 0.18}
    assert payload["memory"]["provenance"] == "measured"
    restored = NodeCapabilities.from_dict(payload)
    assert restored == node


def test_reference_fixtures_and_cli_check_fit(capsys: pytest.CaptureFixture[str]) -> None:
    mac_path = REPO_ROOT / "fixtures/nodes/mac-studio-m2.json"
    linux_path = REPO_ROOT / "fixtures/nodes/linux-rtx4090-box.json"
    infer_wl = REPO_ROOT / "fixtures/workloads/inference-llama3-8b.json"
    batch_wl = REPO_ROOT / "fixtures/workloads/batch-embeddings.json"
    bad_wl = REPO_ROOT / "fixtures/workloads/incompatible-70b-cuda.json"

    rc_infer = cli_main(
        [
            "check-fit",
            "--node",
            str(mac_path),
            "--node",
            str(linux_path),
            "--workload",
            str(infer_wl),
            "--json",
        ]
    )
    assert rc_infer == 0
    out_infer = json.loads(capsys.readouterr().out)
    assert out_infer["selected_node_id"] == "mac-studio-m2"

    rc_batch = cli_main(
        [
            "check-fit",
            "--node",
            str(mac_path),
            "--node",
            str(linux_path),
            "--workload",
            str(batch_wl),
            "--json",
        ]
    )
    assert rc_batch == 0
    out_batch = json.loads(capsys.readouterr().out)
    assert out_batch["selected_node_id"] == "linux-rtx4090-box"

    rc_bad = cli_main(
        [
            "check-fit",
            "--node",
            str(mac_path),
            "--node",
            str(linux_path),
            "--workload",
            str(bad_wl),
            "--json",
        ]
    )
    assert rc_bad == 2
    out_bad = json.loads(capsys.readouterr().out)
    assert out_bad["selected_node_id"] is None
    mac_bad = next(d for d in out_bad["decisions"] if d["node_id"] == "mac-studio-m2")
    assert {r["code"] for r in mac_bad["reasons"]} == {
        "runtime_unsupported",
        "model_license_disallowed",
    }


def test_omitted_model_license_rejected_for_inference_and_permitted_for_model_free_batch() -> None:
    node = make_mac_node()
    # Regression for Astra S1: inference omitting BOTH model_id and model_license
    bare_inference = WorkloadSpec(
        job_id="job-bare-inference",
        workload_type="inference",
        runtime="ollama",
        min_memory_gib=4.0,
        model_id=None,
        model_license=None,
        required_trust_zone="lab-lan",
        data_handling="no_persist",
    )
    d_inf = evaluate_admission(node, bare_inference)
    assert d_inf.admitted is False
    assert [r.code for r in d_inf.reasons] == [RejectionCode.MODEL_LICENSE_DISALLOWED]

    # Model-free batch job without model_id/model_license is still permitted
    plain_batch = WorkloadSpec(
        job_id="job-plain-batch",
        workload_type="batch",
        runtime="python-batch",
        min_memory_gib=2.0,
        model_id=None,
        model_license=None,
        required_trust_zone="lab-lan",
        data_handling="ephemeral_local",
    )
    assert evaluate_admission(node, plain_batch).admitted is True

    with pytest.raises(ValueError, match="Duplicate node_id"):
        evaluate_pool([node, node], bare_inference)


def test_malformed_schema_inputs_fail_closed_on_load() -> None:
    base_node = make_mac_node().to_dict()

    # Regression for Opus S1 / Astra S2: string "false" must NOT evaluate truthy
    bad_bool = json.loads(json.dumps(base_node))
    bad_bool["policy"]["accepting_jobs"] = "false"
    with pytest.raises(ValueError, match="accepting_jobs"):
        NodeCapabilities.from_dict(bad_bool)

    # Bare string for list field must NOT split into single characters
    bad_zones = json.loads(json.dumps(base_node))
    bad_zones["network"]["trust_zones"] = "lab-lan"
    with pytest.raises(ValueError, match="trust_zones"):
        NodeCapabilities.from_dict(bad_zones)

    # Literal validation catches schema typos upfront (Opus S2)
    bad_mem = json.loads(json.dumps(base_node))
    bad_mem["memory"]["kind"] = "vram"
    with pytest.raises(ValueError, match="Invalid memory kind"):
        NodeCapabilities.from_dict(bad_mem)

    # Astra R2 S1: null identifiers must not coerce to the string "None"
    null_id = json.loads(json.dumps(base_node))
    null_id["node_id"] = None
    with pytest.raises(ValueError, match="node_id"):
        NodeCapabilities.from_dict(null_id)

    # Astra R2 S2: operator estimates must be finite JSON numbers, not "NaN" strings
    nan_estimate = json.loads(json.dumps(base_node))
    nan_estimate["operator_estimates"] = {"peak_watts": "NaN"}
    with pytest.raises(ValueError, match="peak_watts"):
        NodeCapabilities.from_dict(nan_estimate)

    # Astra R3 S3: operator_estimates must be a JSON object, not an array
    list_estimates = json.loads(json.dumps(base_node))
    list_estimates["operator_estimates"] = [0]
    with pytest.raises(ValueError, match="operator_estimates"):
        NodeCapabilities.from_dict(list_estimates)

    with pytest.raises(ValueError, match="job_id"):
        WorkloadSpec.from_dict(
            {
                "job_id": None,
                "workload_type": "batch",
                "runtime": "subprocess",
                "min_memory_gib": 1.0,
                "required_trust_zone": "lab-lan",
                "data_handling": "no_persist",
            }
        )

    with pytest.raises(ValueError, match="Invalid workload_type"):
        WorkloadSpec.from_dict(
            {
                "job_id": "bad-typo",
                "workload_type": "inferance",
                "runtime": "ollama",
                "min_memory_gib": 4.0,
                "required_trust_zone": "lab-lan",
                "data_handling": "no_persist",
            }
        )
