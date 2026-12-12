"""Check a two-team lab receipt without starting workers."""

import json
import random
from collections import Counter
from dataclasses import replace

import pytest

from compute_commons.lab import Job, demo, main, simulate


def test_loss_turn_and_restart_are_all_visible(capsys):
    assert main(["--json"]) == 0
    receipt = json.loads(capsys.readouterr().out)
    assert receipt["mode"] == "simulation"
    assert [
        (a["job"], a["attempt"], a["start"], a["end"], a["outcome"]) for a in receipt["attempts"]
    ] == [
        ("long", 1, 0, 1, "lost"),
        ("short", 1, 0, 2, "completed"),
        ("urgent", 1, 2, 3, "completed"),
        ("long", 2, 3, 6, "completed"),
    ]
    assert receipt["attempts"][2]["wait"] == 1
    assert receipt["attempts"][2]["starts_before"] == {"A": 2, "B": 0}
    assert receipt["attempts"][3]["node"] == "west"
    assert receipt["attempts"][0]["result"] is None
    assert receipt["reserved_gib_ticks"] == {"A": 36, "B": 6}
    assert receipt["available_slot_ticks"] == 7
    assert receipt["useful_slot_ticks"] == 6
    assert receipt["lost_slot_ticks"] == 1
    assert receipt["idle_slot_ticks"] == 0
    assert receipt["results"] == demo("intact")["results"] == demo("single")["results"]


def test_unsafe_job_never_restarts():
    report = simulate([Job("one", "A", 0, 3)], loss_at=1)
    assert [a["outcome"] for a in report["attempts"]] == ["lost"]
    assert report["results"] == {}


def test_retry_does_not_escape_zone_or_starve_eligible_work():
    private = Job("private", "A", 0, 4, retry=True, zone="east-only")
    report = simulate([private, Job("public", "B", 1, 1)], loss_at=1)
    assert report["blocked"]["private"]["west"] == ["trust_zone_mismatch"]
    assert set(report["results"]) == {"public"}


def test_oversize_fails_with_reasons_and_consumes_no_capacity():
    report = simulate([Job("big", "B", 0, 1, memory=7)])
    assert "insufficient_memory" in report["blocked"]["big"]["east"]
    assert not report["attempts"]
    assert report["available_slot_ticks"] == 0


def test_replay_is_deterministic_for_twenty_loss_traces():
    for seed in range(20):
        rng = random.Random(seed)
        jobs = [
            Job(str(i), rng.choice("AB"), i // 2, rng.randint(1, 5), retry=True) for i in range(12)
        ]
        tick = rng.randint(1, 5)
        report = simulate(jobs, loss_at=tick)
        assert report == simulate(jobs, loss_at=tick)
        assert report["results"] == simulate(jobs)["results"]
        completed = [a["job"] for a in report["attempts"] if a["outcome"] == "completed"]
        assert len(completed) == len(jobs)
        assert report["available_slot_ticks"] == sum(
            report[key + "_slot_ticks"] for key in ("useful", "lost", "idle")
        )


def test_second_team_and_weighted_turns():
    jobs = [Job(f"{team}{i}", team, 0, 1) for team in "AB" for i in range(300)]
    starts = simulate(jobs[:100] + jobs[300:305], single=True)["attempts"]
    order = [a["job"] for a in starts]
    assert order.index("B4") < order.index("A19")
    weighted = simulate(jobs, single=True, weights={"A": 2, "B": 1})
    assert Counter(a["team"] for a in weighted["attempts"][:300]) == {"A": 200, "B": 100}


def test_invalid_trace_fails_before_start():
    job = Job("one", "A", 0, 1)
    for jobs in ([job, job], [replace(job, duration=0)], [replace(job, memory=-1)]):
        with pytest.raises(ValueError):
            simulate(jobs)


def test_cancel_releases_the_slot_and_never_retries():
    jobs = [Job("stop", "A", 0, 5, retry=True, cancel_at=2), Job("next", "B", 1, 1)]
    report = simulate(jobs, single=True)
    assert report["attempts"][0]["outcome"] == "cancelled"
    assert report["attempts"][1]["start"] == 2
    assert report["cancelled_slot_ticks"] == 2
    assert report["reserved_gib_ticks"] == {"A": 12, "B": 6}
    assert set(report["results"]) == {"next"}


def test_cancel_before_dispatch_consumes_nothing():
    report = simulate([Job("stop", "A", 0, 3, cancel_at=0)])
    assert report["cancelled_before_start"] == ["stop"]
    assert report["available_slot_ticks"] == 0


def test_cancelling_a_waiting_retry_preserves_the_failed_start():
    jobs = [Job("lost", "A", 0, 5, retry=True, cancel_at=2), Job("busy", "B", 0, 4)]
    report = simulate(jobs, loss_at=1)
    assert report["attempts"][0]["outcome"] == "lost"
    assert report["cancelled_before_start"] == []
    assert report["cancelled_before_retry"] == ["lost"]
