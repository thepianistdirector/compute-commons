"""Command-line interface for Compute Commons."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from compute_commons.admission import evaluate_pool
from compute_commons.benchmark import render_markdown_report, run_local_rehearsal
from compute_commons.models import NodeCapabilities, WorkloadSpec


def _load_json(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _cmd_check_fit(args: argparse.Namespace) -> int:
    nodes = [NodeCapabilities.from_dict(_load_json(p)) for p in args.node]
    workload = WorkloadSpec.from_dict(_load_json(args.workload))
    result = evaluate_pool(nodes, workload)

    if args.json:
        print(json.dumps(result.to_dict(), indent=2))
    else:
        if result.selected_node_id:
            print(f"ADMITTED job '{result.job_id}' -> node '{result.selected_node_id}'")
        else:
            print(f"REJECTED job '{result.job_id}' across all {len(result.decisions)} node(s)")
        for decision in result.decisions:
            status = "ADMITTED" if decision.admitted else "REJECTED"
            print(
                f"  - {decision.node_id}: {status} "
                f"(provenance={decision.evaluated_facts_provenance}, "
                f"headroom={decision.headroom_memory_gib:.2f} GiB)"
            )
            for reason in decision.reasons:
                print(f"      [{reason.code.value}] {reason.message}")

    return 0 if result.selected_node_id is not None else 2


def _cmd_bench(args: argparse.Namespace) -> int:
    if args.trials < 1:
        raise SystemExit("Expected a positive trial count")
    report = run_local_rehearsal(trials=args.trials, workload=args.workload)
    md = render_markdown_report(report)
    if args.output_json:
        Path(args.output_json).write_text(
            json.dumps(report.to_dict(), indent=2) + "\n", encoding="utf-8"
        )
    if args.output_md:
        Path(args.output_md).write_text(md, encoding="utf-8")
    if not args.output_json and not args.output_md:
        print(md, end="")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="compute-commons",
        description="Cooperative AI compute pool control plane CLI.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    check_fit = sub.add_parser(
        "check-fit",
        help="Evaluate whether a workload fits one or more node capability files.",
    )
    check_fit.add_argument(
        "--node",
        action="append",
        required=True,
        help="Path to a node capability JSON file (repeatable).",
    )
    check_fit.add_argument(
        "--workload",
        required=True,
        help="Path to a workload spec JSON file.",
    )
    check_fit.add_argument(
        "--json",
        action="store_true",
        help="Emit structured JSON output.",
    )
    check_fit.set_defaults(func=_cmd_check_fit)

    bench = sub.add_parser(
        "bench",
        help="Run a reproducible synthetic local-process baseline vs. pool rehearsal.",
    )
    bench.add_argument(
        "--trials",
        type=int,
        default=3,
        help="Number of completed trials per mode (default: 3).",
    )
    bench.add_argument(
        "--output-json",
        help="Optional path to write JSON benchmark report.",
    )
    bench.add_argument(
        "--output-md",
        help="Optional path to write Markdown benchmark report.",
    )
    bench.add_argument("--workload", choices=("batch", "inference"), default="batch")
    bench.set_defaults(func=_cmd_bench)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
