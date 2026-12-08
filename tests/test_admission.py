"""Tests for W1-T1 device/workload capability contract and admission evaluator."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from compute_commons.admission import evaluate_admission, evaluate_pool
from compute_commons.cli import main as cli_main
from compute_commons.models import (
    MemorySpec,
    NetworkSpec,
    NodeCapabilities,
    OwnerPolicy,
    Provenance,
    RejectionCode,
    WorkloadSpec,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


def make_mac_node(**policy_overrides) -> NodeCapabilities:
    policy = OwnerPolicy(
        accepting_jobs=True,
        allowed_workload_types=("inference", "batch"),
        allowed_model_licenses=("apache-2.0", "mit", "llama3-community"),
        max_concurrent_jobs=2,
        max_job_memory_gib=48.0,
        data_handling_modes=("ephemeral_local", "no_persist"),
    )
    if policy_overrides:
        policy = replace(policy, **policy_overrides)
    return NodeCapabilities(
        node_id="mac-studio-01",
        display_name="Lab Mac Studio M2 Ultra",
        owner="alice",
        os="macos-15",
        accelerator="apple-m2-ultra",
        memory=MemorySpec(
            total_gib=64.0,
            available_gib=52.0,
            kind="unified",
            provenance=Provenance.MEASURED,
        ),
        runtimes={"mlx": "0.21.0", "ollama": "0.5.4", "python-batch": "3.12"},
        network=NetworkSpec(
            trust_zones=("lab-lan", "tailscale-core"),
            interconnect="lan",
            bandwidth_mbps=1000.0,
            provenance=Provenance.MEASURED,
        ),
        policy=policy,
        hardware_facts={"chip": "Apple M2 Ultra", "cpu_cores": "24"},
        operator_estimates={"idle_watts": 45.0, "usd_per_kwh": 0.18},
    )


def make_linux_gpu_node(**policy_overrides) -> NodeCapabilities:
    policy = OwnerPolicy(
        accepting_jobs=True,
        allowed_workload_types=("inference", "batch", "distributed_finetune"),
        allowed_model_licenses=("apache-2.0", "mit"),
        max_concurrent_jobs=1,
        max_job_memory_gib=22.0,
        data_handling_modes=("ephemeral_local", "no_persist", "shared_pool_storage"),
    )
    if policy_overrides:
        policy = replace(policy, **policy_overrides)
    return NodeCapabilities(
        node_id="linux-rtx4090-01",
        display_name="Rack Box RTX 4090",
        owner="bob",
        os="ubuntu-24.04",
        accelerator="nvidia-rtx-4090",
        memory=MemorySpec(
            total_gib=24.0,
            available_gib=23.0,
            kind="discrete_vram",
            provenance=Provenance.MEASURED,
        ),
        runtimes={"vllm": "0.6.4", "llama.cpp": "b4300", "pytorch-batch": "2.5.1"},
        network=NetworkSpec(
            trust_zones=("lab-lan",),
            interconnect="lan",
            bandwidth_mbps=2500.0,
            provenance=Provenance.MEASURED,
        ),
        policy=policy,
        hardware_facts={"gpu": "NVIDIA RTX 4090 24GB", "cuda": "12.4"},
        operator_estimates={"peak_watts": 450.0, "usd_per_kwh": 0.18},
    )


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
    assert result.selected_node_id == "linux-rtx4090-01"
    assert len(result.decisions) == 2
    mac_decision = next(d for d in result.decisions if d.node_id == "mac-studio-01")
    assert mac_decision.admitted is False
    assert any(r.code == RejectionCode.RUNTIME_UNSUPPORTED for r in mac_decision.reasons)


def test_facts_and_estimates_stay_separate_across_json_roundtrip() -> None:
    node = make_mac_node()
    payload = node.to_dict()
    assert payload["hardware_facts"] == {"chip": "Apple M2 Ultra", "cpu_cores": "24"}
    assert payload["operator_estimates"] == {"idle_watts": 45.0, "usd_per_kwh": 0.18}
    assert payload["memory"]["provenance"] == "measured"
    restored = NodeCapabilities.from_dict(payload)
    assert restored == node


def test_reference_fixtures_and_cli_check_fit(capsys: pytest.CaptureFixture[str]) -> None:
    mac_path = REPO_ROOT / "fixtures/nodes/mac-studio-m2.json"
    linux_path = REPO_ROOT / "fixtures/nodes/linux-rtx4090-box.json"
    ok_workload = REPO_ROOT / "fixtures/workloads/inference-llama3-8b.json"
    bad_workload = REPO_ROOT / "fixtures/workloads/incompatible-70b-cuda.json"

    rc_ok = cli_main(
        [
            "check-fit",
            "--node",
            str(mac_path),
            "--node",
            str(linux_path),
            "--workload",
            str(ok_workload),
            "--json",
        ]
    )
    assert rc_ok == 0
    out_ok = json.loads(capsys.readouterr().out)
    assert out_ok["selected_node_id"] == "mac-studio-m2"

    rc_bad = cli_main(
        [
            "check-fit",
            "--node",
            str(mac_path),
            "--node",
            str(linux_path),
            "--workload",
            str(bad_workload),
            "--json",
        ]
    )
    assert rc_bad == 2
    out_bad = json.loads(capsys.readouterr().out)
    assert out_bad["selected_node_id"] is None
    assert all(d["admitted"] is False and len(d["reasons"]) >= 1 for d in out_bad["decisions"])


def test_omitted_model_license_cannot_bypass_allowlist_and_duplicate_node_rejected() -> None:
    node = make_mac_node()
    unlicensed = WorkloadSpec(
        job_id="job-missing-license",
        workload_type="inference",
        runtime="ollama",
        min_memory_gib=4.0,
        model_id="mystery-model",
        model_license=None,
        required_trust_zone="lab-lan",
        data_handling="no_persist",
    )
    decision = evaluate_admission(node, unlicensed)
    assert decision.admitted is False
    assert [r.code for r in decision.reasons] == [RejectionCode.MODEL_LICENSE_DISALLOWED]

    with pytest.raises(ValueError, match="Duplicate node_id"):
        evaluate_pool([node, node], unlicensed)
