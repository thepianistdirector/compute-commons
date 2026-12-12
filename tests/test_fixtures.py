"""Exercise every checked-in fixture through the public capability contract."""

import json
from pathlib import Path

from compute_commons.admission import evaluate_admission, evaluate_pool
from compute_commons.models import NodeCapabilities, WorkloadSpec

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def profiles(folder, load):
    return {
        path.stem: load(json.loads(path.read_text(encoding="utf-8")))
        for path in sorted((FIXTURES / folder).glob("*.json"))
    }


def test_distinct_nodes_and_separate_estimates():
    nodes = profiles("nodes", NodeCapabilities.from_dict)
    assert len({node.node_id for node in nodes.values()}) == len(nodes) >= 4
    assert len({node.accelerator for node in nodes.values()}) >= 4
    for node in nodes.values():
        assert node.hardware_facts
        assert node.hardware_facts.keys().isdisjoint(node.operator_estimates)
        for name in node.hardware_facts:
            assert not any(term in name.lower() for term in ("watt", "price", "cost", "usd", "kwh"))
        if node.node_id.startswith("sample-"):
            assert node.memory.provenance == node.network.provenance == "estimated"


def test_memory_runtime_and_license_decide_placement():
    nodes = profiles("nodes", NodeCapabilities.from_dict)
    jobs = profiles("workloads", WorkloadSpec.from_dict)
    assert len({job.job_id for job in jobs.values()}) == len(jobs) >= 3
    laptop = nodes["sample-macbook"]
    server = nodes["sample-dual-gpu"]
    assert server.hardware_facts["memory_scope"] == "one GPU"
    assert server.memory.total_gib == int(server.hardware_facts["per_device_gib"])
    batch = jobs["lab-batch"]
    assert evaluate_pool([laptop, server], batch).selected_node_id == laptop.node_id

    def reasons(node, workload):
        return {r.code.value for r in evaluate_admission(node, workload).reasons}

    assert not reasons(laptop, batch)
    assert not reasons(server, batch)
    assert reasons(laptop, jobs["batch-embeddings"]) == {"runtime_unsupported"}
    assert reasons(laptop, jobs["inference-llama3-8b"]) == {"model_license_disallowed"}
    # Admission sees the declared 15 GiB offer. It does not infer a per-card limit.
    assert reasons(server, jobs["large-batch"]) == {"insufficient_memory"}
    assert reasons(laptop, jobs["large-batch"]) == {"insufficient_memory"}
    assert evaluate_pool([server, laptop], jobs["large-batch"]).selected_node_id is None


def test_all_new_combinations_and_refusal_codes():
    nodes = profiles("nodes", NodeCapabilities.from_dict)
    jobs = profiles("workloads", WorkloadSpec.from_dict)
    expected = {
        "sample-macbook": [set(), {"insufficient_memory"}, {"trust_zone_mismatch"}],
        "sample-dual-gpu": [set(), {"insufficient_memory"}, {"trust_zone_mismatch"}],
        "sample-private-studio": [set(), set(), set()],
        "sample-reclaimed": [
            {"node_withdrawn"},
            {"node_withdrawn"},
            {"node_withdrawn", "trust_zone_mismatch"},
        ],
    }
    for name, cases in expected.items():
        for job, codes in zip(("lab-batch", "large-batch", "restricted-batch"), cases, strict=True):
            decision = evaluate_admission(nodes[name], jobs[job])
            assert {r.code.value for r in decision.reasons} == codes
            assert decision.admitted == (not codes)
