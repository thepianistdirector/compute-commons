"""Exercise the opt-in CPU demo as a user, including the fail-closed path."""

import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "examples/recovery.py"


def execute(*arguments, status=0):
    p = subprocess.run(
        [sys.executable, str(SCRIPT), *arguments], capture_output=True, timeout=25, text=True
    )
    assert p.returncode == status, p.stderr
    return json.loads(p.stdout)


def test_withheld_consent_never_returns_a_partial_total():
    report = execute("--no-retry", status=2)
    assert report["missing_starts"] == 1
    assert report["restart_ns"] is None
    (row,) = report["runs"]
    assert row["accepted_tiles"] == 7
    assert row["result"] is None and row["completions"] == 0
    assert row["restart_ns"] is None


def test_new_worker_receives_only_the_interrupted_tile():
    report = execute("--runs", "2")
    assert report["missing_starts"] == 0
    assert report["restart_ns"]["maximum"] >= report["restart_ns"]["median"] >= 0
    assert len(report["runs"]) == 2
    assert len({r["discarded_terms"] for r in report["runs"]}) == 2
    for row in report["runs"]:
        assert row["retry_parts"] == [3]
        assert row["accepted_tiles"] == 8 and row["completions"] == 1
        assert row["result"] == row["reference"] == sum(i * i for i in range(256))
        assert row["observation_ns"] >= 0 and row["restart_ns"] >= 0
        assert row["elapsed_ns"] >= row["restart_ns"] + row["observation_ns"]
        assert row["reference_ns"] > 0
