"""Verify simulated event ordering and independent receipt accounting."""

import json
from copy import deepcopy
from pathlib import Path

import pytest

from compute_commons.pool import operate


@pytest.fixture
def trial():
    case = Path(__file__).parents[1] / "examples/school.json"
    return dict(
        request=json.loads(case.read_text()),
        loan="overnight",
        node="campus",
        disconnect_s=4,
        revoke_s=7,
        reconnect_s=22,
    )


def test_disconnected_withdrawal_reconciles_once(trial):
    report = operate("loan.replay", trial)
    assert report["buffered_receipts"] > 0
    assert report["settled"]
    assert report["result"] == sum(i * i for i in range(256))
    assert report["completions"] == 1
    assert report["deadline_met"]
    rows = report["owner"]
    (lost,) = [r for r in rows if r["outcome"] == "withdrawn"]
    assert lost["start_s"] == 5 and lost["end_s"] == 7
    assert lost["estimated_j"] == 200
    assert not [r for r in rows if r["node"] == "campus" and r["start_s"] >= 7]
    (success,) = [r for r in rows if r["part"] == lost["part"] and r["outcome"] == "accepted"]
    assert success["attempt"] == 2 and success["node"] != "campus"
    assert report["estimated_j"] == sum(r["estimated_j"] for r in rows)
    assert report["transfer_mib"] == sum(r["transfer_mib"] for r in rows)
    assert report["owner"] is not report["school"]


@pytest.mark.parametrize("damage", ["alter", "missing", "both", "conflict"])
def test_settlement_checks_both_ledgers_against_trace(trial, damage):
    report = operate("loan.replay", trial)
    school, owner = report["school"], report["owner"]
    if damage == "missing":
        school.pop()
    elif damage == "both":

        def key(row):
            return tuple(row[k] for k in ("loan", "job", "part", "attempt"))

        (target,) = [r for r in school if key(r) == key(owner[0])]
        owner[0]["estimated_j"] += 1
        target["estimated_j"] += 1
        assert target == owner[0]
    else:
        if damage == "conflict":
            owner.append(deepcopy(owner[0]))
        owner[-1]["end_s"] += 1
    result = operate("loan.verify", dict(trial=trial, school=school, owner=owner))
    assert not result["settled"] and result["differences"]
    if damage == "both":
        assert {d["side"] for d in result["differences"]} == {"school", "owner"}
        assert {tuple(json.loads(d["key"])) for d in result["differences"]} == {key(target)}


def test_duplicate_delivery_and_reordering_do_not_double_count(trial):
    report = operate("loan.replay", trial)
    school = report["school"]
    checked = operate(
        "loan.verify",
        dict(trial=trial, owner=report["owner"], school=list(reversed(school)) + [school[0]]),
    )
    assert checked["settled"] and checked["duplicates"] == 1


def test_no_fallback_and_boundary(trial):
    for d in trial["request"]["nodes"]:
        if d["name"] != "campus":
            d["opt_in"] = False
    trial.update(revoke_s=5)
    result = operate("loan.replay", trial)
    assert result["result"] is None and result["completions"] == 0
    assert len(result["owner"]) == 1
    assert result["owner"][0]["outcome"] == "accepted"
    assert result["settled"] and not result["deadline_met"]


def test_no_silent_retry_for_indivisible_job(trial):
    trial["request"]["partitionable"] = False
    with pytest.raises(ValueError):
        operate("loan.replay", trial)


def test_cost_disagreement_is_detected_before_replay_is_trusted(trial, monkeypatch):
    from compute_commons.pool import loan

    actual = loan._trace

    def distorted(raw):
        event, owner = actual(raw)
        owner[0]["estimated_j"] += 10
        return event, owner

    monkeypatch.setattr(loan, "_trace", distorted)
    report = operate("loan.replay", trial)
    assert not report["settled"]
    assert report["differences"][0]["side"] == "school"


def test_buffer_drains_before_later_live_completions(trial):
    trial["reconnect_s"] = 8
    report = operate("loan.replay", trial)
    assert [r["end_s"] for r in report["school"]] == [7, 6, 5, 9, 12, 13, 14, 16, 18]
    assert report["settled"] and report["duplicates"] == 1
