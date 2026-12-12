"""Time a fixed sum of squares when one local child exits partway through a tile."""

import argparse
import json
import random
import statistics
import subprocess
import sys
from pathlib import Path
from time import monotonic_ns

TILES = range(8)
INTERRUPTED = 17


def worker(mode, tile, cutoff):
    # This child accepts only fixed arithmetic. It never loads the scenario or a user program.
    started = monotonic_ns()
    if mode == "retry":
        parts = [tile]
    elif mode == "interrupt":
        parts = [i for i in TILES if i != tile]
    else:
        parts = list(TILES)
    values = [[i, sum(x * x for x in range(i * 32, i * 32 + 32))] for i in parts]
    if mode == "interrupt":
        # Deliberately drop the unfinished sum. Emit only complete tiles.
        sum(x * x for x in range(tile * 32, tile * 32 + cutoff))
    print(json.dumps([values, started, monotonic_ns()]), flush=True)
    return INTERRUPTED if mode == "interrupt" else 0


def launch(mode, tile, cutoff):
    child = subprocess.run(
        [sys.executable, "-I", "-S", __file__, "--worker", mode, str(tile), str(cutoff)],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=5,
    )
    observed = monotonic_ns()
    if child.returncode != (INTERRUPTED if mode == "interrupt" else 0):
        raise RuntimeError(f"Unexpected {mode} worker exit ({child.returncode})")
    rows, began, emitted = json.loads(child.stdout)
    return rows, began, emitted, observed


def accept(ledger, rows, expected):
    if [i for i, _ in rows] != expected:
        raise ValueError("Unexpected tile sequence")
    for i, value in rows:
        if i in ledger or value != sum(x**2 for x in range(i * 32, (i + 1) * 32)):
            raise ValueError("Duplicate or wrong contribution")
        ledger[i] = value


def run(tile, cutoff, allow_retry):
    baseline = monotonic_ns()
    reference, _, _, _ = launch("reference", tile, cutoff)
    check = {}
    accept(check, reference, list(TILES))
    expected = sum(check.values())
    reference_ns = monotonic_ns() - baseline

    start = monotonic_ns()
    partial, _, emitted, observed = launch("interrupt", tile, cutoff)
    accepted = {}
    accept(accepted, partial, [i for i in TILES if i != tile])
    restart = None
    if allow_retry:
        retry, began, _, _ = launch("retry", tile, cutoff)
        restart = began - observed
        accept(accepted, retry, [tile])
    complete = accepted == check
    result = sum(accepted.values()) if complete else None
    return dict(
        reference=expected,
        reference_ns=reference_ns,
        elapsed_ns=monotonic_ns() - start,
        observation_ns=observed - emitted,
        restart_ns=restart,
        discarded_terms=cutoff,
        retry_parts=[tile] if allow_retry else [],
        accepted_tiles=len(accepted),
        completions=int(complete),
        result=result,
    )


def summary(rows, field):
    values = [r[field] for r in rows if r[field] is not None]
    if values:
        return dict(median=statistics.median(values), maximum=max(values))
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, choices=range(1, 21), default=1)
    parser.add_argument("--no-retry", action="store_true")
    args = parser.parse_args()

    from compute_commons.pool import operate

    job = json.loads(Path(__file__).with_name("school.json").read_text())
    simulation = operate(
        "loan.replay",
        dict(
            request=job, loan="overnight", node="campus", disconnect_s=4, revoke_s=7, reconnect_s=22
        ),
    )
    if (
        not simulation["settled"]
        or simulation["completions"] != 1
        or simulation["result"] != sum(x**2 for x in range(256))
    ):
        raise ValueError("Expected one settled school run")
    (tile,) = [r["part"] for r in simulation["owner"] if r["outcome"] == "withdrawn"]
    cuts = random.Random(42).sample(range(1, 32), args.runs)
    rows = [run(tile, cutoff, not args.no_retry) for cutoff in cuts]
    report = dict(
        mode="local-cpu",
        interrupted_tile=tile,
        runs=rows,
        missing_starts=sum(r["restart_ns"] is None for r in rows),
        **{
            key: summary(rows, key)
            for key in ("observation_ns", "restart_ns", "elapsed_ns", "reference_ns")
        },
    )
    print(json.dumps(report, indent=2))
    return 0 if all(r["result"] == simulation["result"] for r in rows) else 2


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        _, _, mode, tile, cutoff = sys.argv
        if mode not in {"reference", "interrupt", "retry"} or int(tile) not in TILES:
            raise SystemExit(2)
        if int(cutoff) not in range(1, 32):
            raise SystemExit(2)
        raise SystemExit(worker(mode, int(tile), int(cutoff)))
    raise SystemExit(main())
