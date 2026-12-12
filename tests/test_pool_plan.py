"""School deadline and lender policy, with no device access."""

import json
from copy import deepcopy
from pathlib import Path

import pytest

from compute_commons.pool import operate

CASE = Path(__file__).parents[1] / "examples" / "school.json"


@pytest.fixture
def case():
    return json.loads(CASE.read_text())


def test_pool_beats_an_infeasible_single_host(case):
    original = deepcopy(case)
    report = operate("allocation.propose", case)
    assert case == original
    assert report["choice"] == "pool"
    assert report["local"]["finish_s"] == 48
    assert report["fastest_single"]["finish_s"] > case["deadline_s"]
    assert report["pool"]["finish_s"] <= case["deadline_s"]
    assert len({a["node"] for a in report["pool"]["parts"]}) >= 2
    assert report["pool"]["transfer_mib"] > 0
    assert report["pool"]["estimated_j"] > 0
    assert report["mode"] == "simulation"


def test_network_wait_and_energy_are_in_the_plan(case):
    graph = operate("capacity.inspect", case)["nodes"]
    assert graph["campus"]["transfer_s"] == 2
    assert graph["campus"]["duration_s"] == 5
    assert graph["campus"]["estimated_j"] == 500
    assert graph["server"]["ready_s"] == 4
    assert {"battery", "temperature", "metered"} <= set(graph["phone"]["refusals"])
    case["nodes"][1]["rate_mib_s"] = 1
    assert operate("capacity.inspect", case)["nodes"]["campus"]["duration_s"] == 23
    case["deadline_s"] = 1
    assert operate("allocation.propose", case)["choice"] == "defer"


def test_no_pooling_of_memory_or_implicit_partitioning(case):
    case["engine"] = "gpu"
    case["memory_gib"] = 100
    assert operate("allocation.propose", case)["choice"] == "defer"
    case["engine"] = "portable"
    case["memory_gib"] = 4
    case["partitionable"] = False
    assert operate("allocation.propose", case)["choice"] == "defer"


def test_consent_hours_and_caps(case):
    for node in case["nodes"]:
        node["opt_in"] = False
    assert operate("job.simulate", case)["pool"]["parts"] == []
    node = case["nodes"][0]
    node.update(opt_in=True, energy_j=6 * node["watts"])
    pool = operate("job.simulate", case)["pool"]
    assert len(pool["parts"]) == 1 and pool["finish_s"] is None
    node.update(energy_j=10000, stop_s=5)
    assert operate("job.simulate", case)["pool"]["parts"] == []


def test_small_opted_in_phone_can_help(case):
    phone = case["nodes"][-1]
    phone.update(battery_pct=90, temperature_c=28, metered=False)
    case.update(memory_gib=1, disk_gib=1, parts=1, nodes=[phone], local="phone")
    assert operate("job.simulate", case)["pool"]["finish_s"] is not None


@pytest.mark.parametrize(
    "field,value",
    [
        ("parts", True),
        ("parts", 10001),
        ("deadline_s", -1),
        ("memory_gib", 0),
        ("nodes", []),
        ("engine", "unknown"),
        ("extra", "ignored"),
    ],
)
def test_invalid_input_fails_closed(case, field, value):
    with pytest.raises(ValueError):
        operate("job.simulate", {**case, field: value})


def test_duplicate_unknown_and_unapproved_nodes(case):
    case["nodes"].append(case["nodes"][0])
    with pytest.raises(ValueError):
        operate("job.simulate", case)
    case["nodes"].pop()
    del case["nodes"][1]["opt_in"]
    with pytest.raises(ValueError):
        operate("capacity.inspect", case)


def test_queue_before_partition_and_residency(case):
    case["deadline_s"] = 40
    assert operate("allocation.propose", case)["choice"] == "fastest_single"
    case["deadline_s"] = 48
    assert operate("allocation.propose", case)["choice"] == "local"
    case["regions"] = ["south"]
    assert "residency" in operate("capacity.inspect", case)["nodes"]["campus"]["refusals"]
