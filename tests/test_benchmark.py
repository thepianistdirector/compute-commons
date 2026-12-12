"""Tests for W1-T2 reproducible baseline performance experiment harness."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from compute_commons.benchmark import (
    HardwareProfile,
    compare_baseline_vs_pool,
    compute_input_fingerprint,
    render_markdown_report,
    run_benchmark,
)
from compute_commons.cli import main as cli_main


def _sample_hardware(label: str) -> HardwareProfile:
    return HardwareProfile(
        label=label,
        os="ubuntu-24.04",
        accelerator="cpu-ci-rehearsal",
        memory_gib=8.0,
        runtime_name="python-local-rehearsal",
        runtime_version="3.12",
    )


def test_benchmark_separates_queue_start_latency_throughput_and_cancel() -> None:
    payload = {"prompt": "Summarize cooperative compute.", "max_tokens": 16}

    def runner(data: dict, cancel_requested) -> int:
        for i in range(data["max_tokens"]):
            if cancel_requested(i):
                return i
        return int(data["max_tokens"])

    result = run_benchmark(
        workload_id="ref-inference-8b",
        workload_type="inference",
        mode="single_machine_baseline",
        provenance="synthetic_local_process",
        hardware=_sample_hardware("single-box"),
        input_payload=payload,
        runner=runner,
        trials=2,
        include_cancel_trial=True,
    )

    assert len(result.trials) == 3
    normal = [t for t in result.trials if not t.cancelled]
    cancelled = [t for t in result.trials if t.cancelled]
    assert len(normal) == 2
    assert len(cancelled) == 1
    assert cancelled[0].cancel_ms is not None and cancelled[0].cancel_ms >= 0.0
    assert all(t.queue_ms >= 0.0 and t.start_ms >= 0.0 and t.latency_ms > 0.0 for t in normal)
    assert all(t.throughput_units_per_sec > 0.0 for t in normal)
    assert result.provenance == "synthetic_local_process"
    assert result.summary["median_latency_ms"] > 0.0
    assert result.summary["median_throughput_units_per_sec"] > 0.0


def test_comparison_requires_identical_inputs_and_reports_negative_speedup_plainly(
    monkeypatch,
) -> None:
    clock = [0.0]

    def advance(seconds):
        clock[0] += seconds

    monkeypatch.setattr(
        "compute_commons.benchmark.time",
        SimpleNamespace(perf_counter=lambda: clock[0], sleep=advance),
    )
    payload = {"batch_items": [1, 2, 3, 4]}

    def fast_local(_data: dict, _cancel) -> int:
        advance(0.002)
        return 4

    def slow_pool(_data: dict, _cancel) -> int:
        advance(0.015)
        return 4

    baseline = run_benchmark(
        workload_id="ref-batch-embeddings",
        workload_type="batch",
        mode="single_machine_baseline",
        provenance="synthetic_local_process",
        hardware=_sample_hardware("local-node"),
        input_payload=payload,
        runner=fast_local,
        trials=2,
        include_cancel_trial=False,
    )
    pool = run_benchmark(
        workload_id="ref-batch-embeddings",
        workload_type="batch",
        mode="pool_execution",
        provenance="synthetic_local_process",
        hardware=_sample_hardware("2-node-pool"),
        input_payload=payload,
        runner=slow_pool,
        trials=2,
        include_cancel_trial=False,
    )

    report = compare_baseline_vs_pool(baseline, pool)
    assert report.input_fingerprint == compute_input_fingerprint(payload)
    assert report.latency_ratio_pool_vs_baseline > 1.0
    assert report.speedup_verdict == "slower_than_baseline"

    md = render_markdown_report(report)
    assert "slower_than_baseline" in md
    assert "synthetic_local_process" in md
    assert "single_machine_baseline" in md
    assert "pool_execution" in md

    different_pool = run_benchmark(
        workload_id="ref-batch-embeddings",
        workload_type="batch",
        mode="pool_execution",
        provenance="synthetic_local_process",
        hardware=_sample_hardware("2-node-pool"),
        input_payload={"batch_items": [1, 2, 3, 4, 5]},
        runner=slow_pool,
        trials=1,
        include_cancel_trial=False,
    )
    with pytest.raises(ValueError, match="Input fingerprint mismatch"):
        compare_baseline_vs_pool(baseline, different_pool)


def test_cli_bench_exports_json_and_markdown(tmp_path: Path) -> None:
    json_out = tmp_path / "bench.json"
    md_out = tmp_path / "bench.md"
    rc = cli_main(
        [
            "bench",
            "--trials",
            "2",
            "--output-json",
            str(json_out),
            "--output-md",
            str(md_out),
        ]
    )
    assert rc == 0
    data = json.loads(json_out.read_text(encoding="utf-8"))
    assert data["baseline"]["provenance"] == "synthetic_local_process"
    assert data["pool"]["provenance"] == "synthetic_local_process"
    assert data["input_fingerprint"]
    assert "Baseline vs. Pool Benchmark Report" in md_out.read_text(encoding="utf-8")


def test_verdict_counts_pool_queue_overhead_not_only_execution_latency(monkeypatch) -> None:
    clock = [0.0]

    def advance(seconds):
        clock[0] += seconds

    monkeypatch.setattr(
        "compute_commons.benchmark.time",
        SimpleNamespace(perf_counter=lambda: clock[0], sleep=advance),
    )
    payload = {"batch_items": [1, 2]}

    def same_speed(_data: dict, _cancel) -> int:
        advance(0.002)
        return 2

    common = dict(
        workload_id="ref-batch-queue",
        workload_type="batch",
        provenance="synthetic_local_process",
        input_payload=payload,
        runner=same_speed,
        trials=2,
        include_cancel_trial=False,
    )
    baseline = run_benchmark(
        mode="single_machine_baseline", hardware=_sample_hardware("local"), **common
    )
    pool = run_benchmark(
        mode="pool_execution",
        hardware=_sample_hardware("pool"),
        queue_hook=lambda: advance(0.03),
        **common,
    )

    report = compare_baseline_vs_pool(baseline, pool)
    assert report.end_to_end_ratio_pool_vs_baseline > 1.05
    assert report.speedup_verdict == "slower_than_baseline"


@pytest.mark.parametrize("workload", ["batch", "inference"])
def test_stub_really_stops_early_and_records_total(tmp_path, workload):
    output = tmp_path / "report.json"
    assert cli_main(["bench", "--workload", workload, "--output-json", str(output)]) == 0
    report = json.loads(output.read_text())
    for mode in ("baseline", "pool"):
        run = report[mode]
        assert run["workload_type"] == workload
        normal, *_, cancelled = run["trials"]
        assert 0 < cancelled["units_processed"] < normal["units_processed"] == 64
        assert cancelled["cancelled"]
        assert cancelled["units_processed"] == 16
        assert 0 <= cancelled["cancel_ms"] <= cancelled["latency_ms"]
        assert normal["end_to_end_ms"] == pytest.approx(
            normal["queue_ms"] + normal["start_ms"] + normal["latency_ms"]
        )


@pytest.mark.parametrize(
    "ratio, verdict",
    [
        (0.95, "faster_than_baseline"),
        (1.0, "comparable_to_baseline"),
        (0.95001, "comparable_to_baseline"),
        (1.04999, "comparable_to_baseline"),
        (1.05, "slower_than_baseline"),
    ],
)
def test_inclusive_thresholds(ratio, verdict):
    from dataclasses import replace

    from compute_commons.benchmark import run_local_rehearsal

    sample = run_local_rehearsal(1)
    a = replace(sample.baseline, summary={**sample.baseline.summary, "median_end_to_end_ms": 100})
    b = replace(sample.pool, summary={**sample.pool.summary, "median_end_to_end_ms": 100 * ratio})
    report = compare_baseline_vs_pool(a, b)
    assert report.speedup_verdict == verdict
    raw = report.end_to_end_ratio_pool_vs_baseline
    assert report.to_dict()["end_to_end_ratio_pool_vs_baseline"] == raw
    assert f"end-to-end ratio = `{raw}`" in render_markdown_report(report)


def test_stub_cannot_claim_hardware():
    with pytest.raises(ValueError, match="synthetic"):
        run_benchmark(
            workload_id="demo",
            workload_type="batch",
            mode="pool_execution",
            hardware=_sample_hardware("demo"),
            input_payload={},
            runner=lambda *_: 1,
            provenance="physical_hardware",
        )


def test_one_unit_requires_an_explicit_opt_out_of_cancellation():
    args = dict(
        workload_id="one", workload_type="batch", mode="single_machine_baseline",
        provenance="synthetic_local_process", hardware=_sample_hardware("cpu"),
        input_payload={"items": [1]}, runner=lambda data, stop: len(data["items"]), trials=1,
    )
    with pytest.raises(ValueError, match="at least two units"):
        run_benchmark(**args)
    result = run_benchmark(**args, include_cancel_trial=False)
    assert result.trials[0].units_processed == 1 and "cancel_ms" not in result.summary
