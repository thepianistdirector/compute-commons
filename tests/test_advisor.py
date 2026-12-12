"""Use only supplied examples. Learned estimates cannot relax a hard limit."""

import json
from pathlib import Path

import pytest

from compute_commons.pool import operate


@pytest.fixture
def inputs():
    source = Path(__file__).parents[1] / "examples/school.json"
    request = json.loads(source.read_text())
    return dict(
        request=request, include=[d["name"] for d in request["nodes"]], goal="finish", history=[]
    )


def test_explain_two_different_recommendations(inputs):
    fast = operate("assistant.suggest", inputs)
    light = operate("assistant.suggest", inputs | {"goal": "energy"})
    assert fast["proposal"]["use"] != light["proposal"]["use"]
    assert fast["finish_s"] < light["finish_s"] <= 20
    assert light["estimated_j"] < fast["estimated_j"]
    assert fast["excluded"]["phone"] == ["battery", "temperature", "metered"]
    assert fast["estimator"] == "declared"
    assert fast["alternatives_checked"] == 8
    assert operate(
        "advice.preview",
        dict(request=inputs["request"], include=inputs["include"], proposal=light["proposal"]),
    )["acceptable"]


def test_learn_slow_slot_without_changing_source(inputs):
    inputs["history"] = [
        dict(node="campus", transfer_mib=m, work_s=t)
        for m, t in [(19, 22), (20, 21), (21, 23), (80, 1), (70, 1)]
    ]
    result = operate("assistant.suggest", inputs)
    assert result["estimator"] == "local-knn"
    assert result["work_s"]["campus"] == 22
    assert "campus" not in result["proposal"]["use"]
    assert inputs["request"]["nodes"][1]["work_s"] == 3


def test_model_cannot_overrule_policy_or_lower_declared_time(inputs):
    inputs["history"] = [dict(node="phone", transfer_mib=20, work_s=1)] * 3
    result = operate("assistant.suggest", inputs)
    assert result["work_s"]["phone"] == 12
    assert "phone" not in result["proposal"]["use"]
    inputs["request"]["deadline_s"] = 1
    assert operate("assistant.suggest", inputs)["proposal"] is None


def test_restricted_subset_fails_closed(inputs):
    inputs["include"] = ["school"]
    assert operate("assistant.suggest", inputs)["proposal"] is None
    inputs["history"] = [dict(node="campus", transfer_mib=20, work_s=1)]
    with pytest.raises(ValueError):
        operate("assistant.suggest", inputs)


def test_search_limit_and_unknown_objective(inputs):
    with pytest.raises(ValueError):
        operate("assistant.suggest", inputs | {"goal": "unlock"})
    inputs["request"]["parts"] = 500
    with pytest.raises(ValueError):
        operate("assistant.suggest", inputs)
