"""Is an explicit reservation worth its impact on other borrowers?"""

import json
from pathlib import Path

import pytest

from compute_commons.pool import operate


@pytest.fixture
def drill():
    request = json.loads((Path(__file__).parents[1] / "examples/school.json").read_text())
    trial = dict(
        request=request, loan="monthly", node="campus", disconnect_s=4, revoke_s=7, reconnect_s=22
    )
    return dict(
        trial=trial,
        days=28,
        shortage_days=[7, 14, 21, 28],
        region="north",
        protected_j=1800,
        competing_j=30000,
    )


def test_reservation_and_shortage_have_visible_costs(drill):
    report = operate("regional.drill", drill)
    assert report["unreserved"]["on_time"] == 0
    protected = report["reserved"]
    assert protected["newly_on_time"] == 24
    assert protected["settled_days"] == 28
    assert protected["on_time"] == 24
    assert protected["deferred_other_j"] > report["unreserved"]["deferred_other_j"]
    assert protected["unused_protection_j"] > 0
    assert len({d["loan"] for d in protected["days"]}) == 28
    shortage = protected["days"][6]
    assert shortage["day"] == 7 and not shortage["on_time"]
    assert not {"campus", "center"} & set(shortage["lenders"])
    assert protected["days"][0]["restarts"] == 1
    assert protected["days"][0]["overrun_s"] == 0
    assert all(d["new_starts_after_revocation"] == 0 for d in protected["days"])


def test_single_host_counterfactual_is_checked(drill):
    drill["trial"]["request"]["deadline_s"] = 60
    report = operate("regional.drill", drill)
    assert report["reserved"]["newly_on_time"] == 0
    drill.update(competing_j=0)
    report = operate("regional.drill", drill)
    assert report["reserved"]["on_time"] == report["unreserved"]["on_time"]


@pytest.mark.parametrize(
    "change",
    [
        {"days": 90},
        {"days": True},
        {"protected_j": -1},
        {"shortage_days": [2, 2]},
        {"region": "missing"},
    ],
)
def test_invalid_trace_is_rejected(drill, change):
    with pytest.raises(ValueError):
        operate("regional.drill", drill | change)


@pytest.mark.parametrize("withdrawal,finish,gain", [(7, 12, True), (10, 10, False)])
def test_single_slot_faces_the_same_withdrawal(drill, withdrawal, finish, gain):
    drill.update(days=1, shortage_days=[], competing_j=0)
    trial = drill["trial"]
    trial["revoke_s"] = withdrawal
    request = trial["request"]
    request.update(nodes=request["nodes"][:2], parts=2, deadline_s=10)
    day = operate("regional.drill", drill)["unreserved"]["days"][0]
    assert day["shared_finish_s"] == 6
    assert day["single_finish_s"] == finish
    assert day["newly_on_time"] is gain
