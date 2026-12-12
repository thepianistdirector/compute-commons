"""Reproducible baseline performance benchmark harness (W1-T2).

Separates queue time, start time, latency, throughput, and cancellation timing,
requires equivalent inputs when comparing single-machine vs. pool execution,
and labels synthetic local rehearsals distinctly from physical hardware runs.
"""

from __future__ import annotations

import hashlib
import json
import statistics
import sys
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, replace
from typing import Any, Literal

from compute_commons.models import WorkloadType

BenchmarkMode = Literal["single_machine_baseline", "pool_execution"]
MeasurementProvenance = Literal["synthetic_local_process", "physical_hardware"]
CancelProbe = Callable[[int], bool]
BenchmarkRunner = Callable[[dict[str, Any], CancelProbe], int]


@dataclass(frozen=True)
class HardwareProfile:
    label: str
    os: str
    accelerator: str
    memory_gib: float | None
    runtime_name: str
    runtime_version: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class TrialMetrics:
    trial_index: int
    queue_ms: float
    start_ms: float
    latency_ms: float
    throughput_units_per_sec: float
    cancel_ms: float | None
    cancelled: bool
    units_processed: int
    input_fingerprint: str

    def to_dict(self) -> dict[str, Any]:
        return {**asdict(self), "end_to_end_ms": self.queue_ms + self.start_ms + self.latency_ms}


@dataclass(frozen=True)
class BenchmarkSuiteResult:
    workload_id: str
    workload_type: WorkloadType
    mode: BenchmarkMode
    provenance: MeasurementProvenance
    hardware: HardwareProfile
    input_fingerprint: str
    trials: tuple[TrialMetrics, ...]
    summary: dict[str, float]

    def to_dict(self) -> dict[str, Any]:
        return {
            "workload_id": self.workload_id,
            "workload_type": self.workload_type,
            "mode": self.mode,
            "provenance": self.provenance,
            "hardware": self.hardware.to_dict(),
            "input_fingerprint": self.input_fingerprint,
            "trials": [t.to_dict() for t in self.trials],
            "summary": dict(self.summary),
        }


@dataclass(frozen=True)
class ComparisonReport:
    workload_id: str
    input_fingerprint: str
    baseline: BenchmarkSuiteResult
    pool: BenchmarkSuiteResult
    latency_ratio_pool_vs_baseline: float
    end_to_end_ratio_pool_vs_baseline: float
    throughput_ratio_pool_vs_baseline: float
    speedup_verdict: Literal[
        "faster_than_baseline", "comparable_to_baseline", "slower_than_baseline"
    ]

    def to_dict(self) -> dict[str, Any]:
        return {
            "workload_id": self.workload_id,
            "input_fingerprint": self.input_fingerprint,
            "baseline": self.baseline.to_dict(),
            "pool": self.pool.to_dict(),
            "latency_ratio_pool_vs_baseline": round(self.latency_ratio_pool_vs_baseline, 4),
            "end_to_end_ratio_pool_vs_baseline": self.end_to_end_ratio_pool_vs_baseline,
            "throughput_ratio_pool_vs_baseline": round(self.throughput_ratio_pool_vs_baseline, 4),
            "speedup_verdict": self.speedup_verdict,
        }


def compute_input_fingerprint(input_payload: dict[str, Any]) -> str:
    canonical = json.dumps(input_payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def run_benchmark(
    *,
    workload_id: str,
    workload_type: WorkloadType,
    mode: BenchmarkMode,
    provenance: MeasurementProvenance,
    hardware: HardwareProfile,
    input_payload: dict[str, Any],
    runner: BenchmarkRunner,
    trials: int = 3,
    include_cancel_trial: bool = True,
    queue_hook: Callable[[], None] | None = None,
) -> BenchmarkSuiteResult:
    """Execute repeatable trials measuring queue, start, latency, throughput, and cancel."""
    if trials < 1:
        raise ValueError("trials must be >= 1")

    if provenance != "synthetic_local_process":
        raise ValueError("This stub runner only supports synthetic_local_process")
    serialized = json.dumps(input_payload, allow_nan=False)
    fingerprint = compute_input_fingerprint(input_payload)
    recorded: list[TrialMetrics] = []

    for idx in range(trials):
        t_submit = time.perf_counter()
        if queue_hook is not None:
            queue_hook()
        t_dequeue = time.perf_counter()
        data = json.loads(serialized)
        t_start = time.perf_counter()
        units = runner(data, lambda _: False)
        t_done = time.perf_counter()

        queue_ms = (t_dequeue - t_submit) * 1000.0
        start_ms = (t_start - t_dequeue) * 1000.0
        if units <= 0 or t_done <= t_start:
            raise ValueError("Expected positive work and elapsed time")
        latency_ms = (t_done - t_start) * 1000.0
        throughput = units / (latency_ms / 1000.0) if units > 0 else 0.0
        recorded.append(
            TrialMetrics(
                trial_index=idx,
                queue_ms=queue_ms,
                start_ms=start_ms,
                latency_ms=latency_ms,
                throughput_units_per_sec=throughput,
                cancel_ms=None,
                cancelled=False,
                units_processed=units,
                input_fingerprint=fingerprint,
            )
        )

    if include_cancel_trial:
        shortest = min(t.units_processed for t in recorded)
        if shortest < 2:
            raise ValueError("Need at least two units or include_cancel_trial=False")
        t_submit = time.perf_counter()
        if queue_hook is not None:
            queue_hook()
        t_dequeue = time.perf_counter()
        data = json.loads(serialized)
        # Request cancellation at a reproducible progress boundary inside the stub.
        stop_after = max(1, shortest // 4)
        t_cancel_start = None

        def request_stop(processed: int) -> bool:
            nonlocal t_cancel_start
            if processed >= stop_after and t_cancel_start is None:
                t_cancel_start = time.perf_counter()
            return t_cancel_start is not None

        t_start = time.perf_counter()
        units = runner(data, request_stop)
        t_cancel_done = time.perf_counter()
        if t_cancel_start is None or not stop_after <= units < shortest:
            raise ValueError("Stub did not stop early")
        cancel_ms = max(0.0, (t_cancel_done - t_cancel_start) * 1000.0)
        recorded.append(
            TrialMetrics(
                trial_index=trials,
                queue_ms=(t_dequeue - t_submit) * 1000.0,
                start_ms=(t_start - t_dequeue) * 1000.0,
                latency_ms=(t_cancel_done - t_start) * 1000.0,
                throughput_units_per_sec=0.0,
                cancel_ms=cancel_ms,
                cancelled=True,
                units_processed=units,
                input_fingerprint=fingerprint,
            )
        )

    completed = [t for t in recorded if not t.cancelled]
    summary = {
        "median_queue_ms": statistics.median(t.queue_ms for t in completed),
        "median_start_ms": statistics.median(t.start_ms for t in completed),
        "median_latency_ms": statistics.median(t.latency_ms for t in completed),
        "median_end_to_end_ms": statistics.median(
            t.queue_ms + t.start_ms + t.latency_ms for t in completed
        ),
        "median_throughput_units_per_sec": statistics.median(
            t.throughput_units_per_sec for t in completed
        ),
    }
    cancel_trials = [t.cancel_ms for t in recorded if t.cancelled and t.cancel_ms is not None]
    if cancel_trials:
        summary["cancel_ms"] = cancel_trials[0]

    return BenchmarkSuiteResult(
        workload_id=workload_id,
        workload_type=workload_type,
        mode=mode,
        provenance=provenance,
        hardware=hardware,
        input_fingerprint=fingerprint,
        trials=tuple(recorded),
        summary=summary,
    )


def compare_baseline_vs_pool(
    baseline: BenchmarkSuiteResult, pool: BenchmarkSuiteResult
) -> ComparisonReport:
    """Compare single-machine baseline against pool execution on identical inputs."""
    if baseline.mode != "single_machine_baseline":
        raise ValueError("baseline result must have mode='single_machine_baseline'")
    if pool.mode != "pool_execution":
        raise ValueError("pool result must have mode='pool_execution'")
    if baseline.workload_id != pool.workload_id:
        raise ValueError(f"Workload mismatch: {baseline.workload_id!r} vs {pool.workload_id!r}")
    if baseline.input_fingerprint != pool.input_fingerprint:
        raise ValueError(
            f"Input fingerprint mismatch: {baseline.input_fingerprint} != {pool.input_fingerprint}"
        )

    if baseline.workload_type != pool.workload_type or baseline.provenance != pool.provenance:
        raise ValueError("Different workload types or provenance")
    if (
        len({t.units_processed for run in (baseline, pool) for t in run.trials if not t.cancelled})
        != 1
    ):
        raise ValueError("Unequal completed work")
    base_lat = baseline.summary["median_latency_ms"]
    pool_lat = pool.summary["median_latency_ms"]
    lat_ratio = pool_lat / base_lat
    # The verdict uses submit-to-done time so pool queueing and dispatch overhead count.
    base_e2e = baseline.summary["median_end_to_end_ms"]
    e2e_ratio = pool.summary["median_end_to_end_ms"] / base_e2e

    base_tp = baseline.summary["median_throughput_units_per_sec"]
    pool_tp = pool.summary["median_throughput_units_per_sec"]
    tp_ratio = (pool_tp / base_tp) if base_tp > 0 else 0.0

    if e2e_ratio <= 0.95:
        verdict: Literal[
            "faster_than_baseline", "comparable_to_baseline", "slower_than_baseline"
        ] = "faster_than_baseline"
    elif e2e_ratio >= 1.05:
        verdict = "slower_than_baseline"
    else:
        verdict = "comparable_to_baseline"

    return ComparisonReport(
        workload_id=baseline.workload_id,
        input_fingerprint=baseline.input_fingerprint,
        baseline=baseline,
        pool=pool,
        latency_ratio_pool_vs_baseline=lat_ratio,
        end_to_end_ratio_pool_vs_baseline=e2e_ratio,
        throughput_ratio_pool_vs_baseline=tp_ratio,
        speedup_verdict=verdict,
    )


def render_markdown_report(report: ComparisonReport) -> str:
    """Render an honest, reproducible Markdown benchmark comparison."""
    b = report.baseline
    p = report.pool
    b_hw = f"{b.hardware.label} / {b.hardware.runtime_name} {b.hardware.runtime_version}"
    p_hw = f"{p.hardware.label} / {p.hardware.runtime_name} {p.hardware.runtime_version}"
    lines = [
        f"# Baseline vs. Pool Benchmark Report — `{report.workload_id}`",
        "",
        "Synthetic rehearsal with a stub pool and cooperative stub cancellation.",
        "",
        f"- **Input fingerprint:** `{report.input_fingerprint}`",
        f"- **Baseline provenance:** `{b.provenance}` ({b_hw})",
        f"- **Pool provenance:** `{p.provenance}` ({p_hw})",
        f"- **Verdict:** `{report.speedup_verdict}` "
        f"(pool/baseline end-to-end ratio = `{report.end_to_end_ratio_pool_vs_baseline}`, "
        f"latency ratio = `{report.latency_ratio_pool_vs_baseline:.3f}`, "
        f"throughput ratio = `{report.throughput_ratio_pool_vs_baseline:.3f}`)",
        "",
        "| Metric | `single_machine_baseline` | `pool_execution` |",
        "|---|---:|---:|",
        (
            f"| Median queue (ms) | {b.summary['median_queue_ms']:.3f} | "
            f"{p.summary['median_queue_ms']:.3f} |"
        ),
        (
            f"| Median start (ms) | {b.summary['median_start_ms']:.3f} | "
            f"{p.summary['median_start_ms']:.3f} |"
        ),
        (
            f"| Median latency (ms) | {b.summary['median_latency_ms']:.3f} | "
            f"{p.summary['median_latency_ms']:.3f} |"
        ),
        (
            f"| Median end-to-end (ms) | {b.summary['median_end_to_end_ms']:.3f} | "
            f"{p.summary['median_end_to_end_ms']:.3f} |"
        ),
        (
            f"| Median throughput (units/s) | "
            f"{b.summary['median_throughput_units_per_sec']:.2f} | "
            f"{p.summary['median_throughput_units_per_sec']:.2f} |"
        ),
    ]
    if "cancel_ms" in b.summary or "cancel_ms" in p.summary:
        b_cancel = f"{b.summary['cancel_ms']:.6f}" if "cancel_ms" in b.summary else "n/a"
        p_cancel = f"{p.summary['cancel_ms']:.6f}" if "cancel_ms" in p.summary else "n/a"
        lines.append(f"| Cancel time (ms) | {b_cancel} | {p_cancel} |")
    lines.append("")
    lines.append(
        "> Note: `synthetic_local_process` results validate the measurement harness only and "
        "do not substitute for physical GPU cluster benchmarks."
    )
    return "\n".join(lines) + "\n"


def run_local_rehearsal(trials: int = 3, workload: WorkloadType = "batch") -> ComparisonReport:
    """Exercise two fixed CPU stubs. Neither loads a model or reads user data."""
    if workload not in ("batch", "inference"):
        raise ValueError("Choose batch or inference")
    payload = {"workload": workload, "items": [f"item-{i}" for i in range(64)]}

    def local_work(data: dict[str, Any], cancel_requested: CancelProbe) -> int:
        state = b""
        for index, item in enumerate(data["items"]):
            if cancel_requested(index):
                return index
            # A token depends on the previous token. Batch items are independent.
            prefix = state if data["workload"] == "inference" else b""
            state = hashlib.sha256(prefix + item.encode()).digest()
        return len(data["items"])

    hardware = HardwareProfile(
        label="local-stub",
        os=sys.platform,
        accelerator="cpu-rehearsal",
        memory_gib=None,
        runtime_name="python",
        runtime_version=sys.version.split()[0],
    )

    def measure(mode: BenchmarkMode) -> BenchmarkSuiteResult:
        pool = mode == "pool_execution"
        return run_benchmark(
            workload_id=f"ref-{workload}-rehearsal",
            workload_type=workload,
            mode=mode,
            provenance="synthetic_local_process",
            hardware=replace(hardware, label="pool-stub") if pool else hardware,
            input_payload=payload,
            runner=local_work,
            trials=trials,
            queue_hook=(lambda: time.sleep(0.001)) if pool else None,
        )

    return compare_baseline_vs_pool(measure("single_machine_baseline"), measure("pool_execution"))
