"""Unit and live HTTP integration tests for W2-T1 control plane."""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from compute_commons.control_plane import ControlPlane, JobStatus
from compute_commons.models import NodeCapabilities, RejectionCode, WorkloadSpec
from compute_commons.server import ControlPlaneServer

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_node(name: str) -> NodeCapabilities:
    path = REPO_ROOT / "fixtures/nodes" / name
    return NodeCapabilities.from_dict(json.loads(path.read_text(encoding="utf-8")))


def _load_workload(name: str) -> WorkloadSpec:
    path = REPO_ROOT / "fixtures/workloads" / name
    return WorkloadSpec.from_dict(json.loads(path.read_text(encoding="utf-8")))


def _http_json(
    url: str,
    *,
    method: str = "GET",
    payload: dict | None = None,
    token: str | None = None,
) -> tuple[int, dict]:
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"}
    if token is not None:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8"))


def test_only_authenticated_approved_nodes_register_and_bounded_admission_enforced() -> None:
    clock = [100.0]
    cp = ControlPlane(
        node_tokens={"mac-studio-m2": "tok-mac", "linux-rtx4090-box": "tok-linux"},
        heartbeat_ttl_seconds=30.0,
        clock=lambda: clock[0],
    )
    mac = _load_node("mac-studio-m2.json")
    linux = _load_node("linux-rtx4090-box.json")

    with pytest.raises(PermissionError):
        cp.register_node("wrong-token", mac)

    cp.register_node("tok-mac", mac)
    cp.register_node("tok-linux", linux)

    batch = _load_workload("batch-embeddings.json")
    job1 = cp.submit_job(batch)
    assert job1.status == JobStatus.ASSIGNED
    assert job1.assigned_node_id == "linux-rtx4090-box"

    # Linux node has max_concurrent_jobs=1, so a second batch job must be rejected visibly
    batch2 = WorkloadSpec.from_dict({**batch.to_dict(), "job_id": "ref-batch-embeddings-2"})
    job2 = cp.submit_job(batch2)
    assert job2.status == JobStatus.REJECTED
    assert job2.assigned_node_id is None
    linux_dec = next(d for d in job2.placement_decisions if d.node_id == "linux-rtx4090-box")
    assert any(r.code == RejectionCode.AT_CONCURRENCY_LIMIT for r in linux_dec.reasons)

    # Completing job1 releases capacity so a third batch job is admitted
    completed = cp.complete_job("tok-linux", "linux-rtx4090-box", job1.job_id, result={"ok": True})
    assert completed.status == JobStatus.COMPLETED
    batch3 = WorkloadSpec.from_dict({**batch.to_dict(), "job_id": "ref-batch-embeddings-3"})
    job3 = cp.submit_job(batch3)
    assert job3.status == JobStatus.ASSIGNED
    assert job3.assigned_node_id == "linux-rtx4090-box"


def test_stale_heartbeat_and_owner_withdrawal_exclude_nodes_with_clear_reasons() -> None:
    clock = [100.0]
    cp = ControlPlane(
        node_tokens={"mac-studio-m2": "tok-mac"},
        heartbeat_ttl_seconds=10.0,
        clock=lambda: clock[0],
    )
    mac = _load_node("mac-studio-m2.json")
    cp.register_node("tok-mac", mac)
    infer = _load_workload("inference-llama3-8b.json")

    # Advance past heartbeat TTL -> node excluded as offline
    clock[0] = 120.0
    stale_job = cp.submit_job(infer)
    assert stale_job.status == JobStatus.REJECTED
    assert stale_job.to_dict()["stale_nodes"] == list(stale_job.stale_nodes)
    reasons = stale_job.to_dict()["placement_decisions"][0]["reasons"]
    assert reasons[0]["code"] == "stale_heartbeat"

    # Heartbeat restores node, then owner withdraws capacity
    cp.heartbeat("tok-mac", "mac-studio-m2")
    cp.withdraw_node("tok-mac", "mac-studio-m2")
    withdrawn_job = cp.submit_job(
        WorkloadSpec.from_dict({**infer.to_dict(), "job_id": "infer-after-withdraw"})
    )
    assert withdrawn_job.status == JobStatus.REJECTED
    assert any(
        r.code == RejectionCode.NODE_WITHDRAWN for r in withdrawn_job.placement_decisions[0].reasons
    )


def test_live_http_two_node_pool_registration_placement_and_cancel() -> None:
    cp = ControlPlane(
        node_tokens={"mac-studio-m2": "tok-mac", "linux-rtx4090-box": "tok-linux"},
        heartbeat_ttl_seconds=60.0,
    )
    server = ControlPlaneServer(("127.0.0.1", 0), cp)
    port = server.server_address[1]
    base = f"http://127.0.0.1:{port}"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        mac_dict = _load_node("mac-studio-m2.json").to_dict()
        linux_dict = _load_node("linux-rtx4090-box.json").to_dict()

        # Unauthenticated registration rejected
        code, _ = _http_json(f"{base}/nodes/register", method="POST", payload=mac_dict)
        assert code == 401

        for payload, token in [(mac_dict, "wrong"), ({**mac_dict, "node_id": "other"}, "tok-mac")]:
            code, _ = _http_json(
                f"{base}/nodes/register", method="POST", payload=payload, token=token
            )
            assert code == 401
        assert cp.list_nodes() == []

        # Authenticated 2-node pool registration succeeds
        code1, _ = _http_json(
            f"{base}/nodes/register", method="POST", payload=mac_dict, token="tok-mac"
        )
        code2, _ = _http_json(
            f"{base}/nodes/register", method="POST", payload=linux_dict, token="tok-linux"
        )
        assert code1 == 200 and code2 == 200

        code_nodes, nodes_body = _http_json(f"{base}/nodes")
        assert code_nodes == 200
        assert len(nodes_body["nodes"]) == 2

        # Compatible inference routes to Mac Studio
        infer_dict = _load_workload("inference-llama3-8b.json").to_dict()
        code_sub, sub_body = _http_json(f"{base}/jobs", method="POST", payload=infer_dict)
        assert code_sub == 201
        assert sub_body["status"] == "assigned"
        assert sub_body["assigned_node_id"] == "mac-studio-m2"

        # Cancel frees node capacity
        code_cancel, cancel_body = _http_json(
            f"{base}/jobs/{sub_body['job_id']}/cancel", method="POST", payload={}
        )
        assert code_cancel == 200
        assert cancel_body["status"] == "cancelled"

        # Incompatible 70B workload rejected with 422 and per-node causes
        bad_dict = _load_workload("incompatible-70b-cuda.json").to_dict()
        code_bad, bad_body = _http_json(f"{base}/jobs", method="POST", payload=bad_dict)
        assert code_bad == 422
        assert bad_body["status"] == "rejected"
        assert len(bad_body["placement_decisions"]) == 2
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


@pytest.mark.parametrize(
    "slots,memory,reason",
    [
        (1, 23, "at_concurrency_limit"),
        (4, 10, "insufficient_memory"),
    ],
)
def test_race_for_one_remaining_reservation(slots, memory, reason):
    from concurrent.futures import ThreadPoolExecutor
    from dataclasses import replace

    node = _load_node("linux-rtx4090-box.json")
    node = replace(
        node,
        policy=replace(node.policy, max_concurrent_jobs=slots),
        memory=replace(node.memory, available_gib=memory),
    )
    cp = ControlPlane({node.node_id: "demo"})
    cp.register_node("demo", node)
    batch = _load_workload("batch-embeddings.json")
    barrier = threading.Barrier(8)

    def race(i):
        barrier.wait(timeout=5)
        return cp.submit_job(replace(batch, job_id=str(i)))

    with ThreadPoolExecutor(8) as pool:
        jobs = list(pool.map(race, range(8)))
    (winner,) = [j for j in jobs if j.status == JobStatus.ASSIGNED]
    for job in jobs:
        if job != winner:
            assert reason in [r["code"] for r in job.to_dict()["placement_decisions"][0]["reasons"]]
    assert cp.list_nodes()[0]["allocated_memory_gib"] == 6
    with pytest.raises(ValueError):
        cp.register_node("demo", replace(node, memory=replace(node.memory, available_gib=5)))
    cp.register_node("demo", node)
    assert cp.list_nodes()[0]["active_jobs"] == 1
    cp.cancel_job(winner.job_id)
    cp.submit_job(batch)
    assert cp.complete_job("demo", node.node_id, winner.job_id).status == JobStatus.CANCELLED
    assert cp.list_nodes()[0]["allocated_memory_gib"] == 6


def test_existing_reservations_are_counted():
    from dataclasses import replace

    node = _load_node("linux-rtx4090-box.json")
    cp = ControlPlane({node.node_id: "demo"})
    cp.register_node("demo", replace(node, active_jobs=1, allocated_memory_gib=10))
    assert cp.submit_job(_load_workload("batch-embeddings.json")).status == JobStatus.REJECTED


def test_demo_stays_on_loopback():
    with pytest.raises(ValueError), ControlPlaneServer(("0.0.0.0", 0), ControlPlane({})):
        pass


def test_reregister_accounts_for_external_load_and_controller_reservations():
    from dataclasses import replace

    node = _load_node("linux-rtx4090-box.json")
    job = _load_workload("batch-embeddings.json")
    cp = ControlPlane({node.node_id: "demo"})
    cp.register_node("demo", node)
    busy = replace(node, active_jobs=1, allocated_memory_gib=10)
    cp.register_node("demo", busy)
    assert cp.submit_job(job).status == JobStatus.REJECTED

    cp.register_node("demo", node)
    assert cp.submit_job(replace(job, job_id="next")).status == JobStatus.ASSIGNED
    with pytest.raises(ValueError):
        cp.register_node("demo", busy)
    assert cp.list_nodes()[0]["allocated_memory_gib"] == 6
    larger = replace(busy, policy=replace(busy.policy, max_concurrent_jobs=2))
    for _ in range(2):
        updated = cp.register_node("demo", larger)
        assert (updated.active_jobs, updated.allocated_memory_gib) == (2, 16)
    with pytest.raises(ValueError):
        cp.register_node("demo", replace(larger, allocated_memory_gib=18))
    cp.cancel_job("next")
    row = cp.list_nodes()[0]
    assert (row["active_jobs"], row["allocated_memory_gib"]) == (1, 10)


@pytest.fixture
def client():
    cp = ControlPlane({"linux-rtx4090-box": "demo"})
    with ControlPlaneServer(("127.0.0.1", 0), cp) as server:
        thread = threading.Thread(target=server.serve_forever, args=(0.01,))
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", cp
        finally:
            server.shutdown()
            thread.join(timeout=2)


@pytest.mark.parametrize(
    "header,value,status",
    [
        ("Content-Type", "text/plain", 415),
        ("Host", "example.invalid", 403),
        ("Origin", "https://example.invalid", 403),
    ],
)
def test_reject_cross_origin_writes(client, header, value, status):
    base, cp = client
    cp.register_node("demo", _load_node("linux-rtx4090-box.json"))
    job = _load_workload("batch-embeddings.json")
    cp.submit_job(job)
    headers = {"Content-Type": "application/json", header: value}
    for path, body in [("/jobs", job.to_dict()), (f"/jobs/{job.job_id}/cancel", {})]:
        request = urllib.request.Request(base + path, json.dumps(body).encode(), headers)
        with pytest.raises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(request, timeout=3)
        assert error.value.code == status
    assert cp.get_job(job.job_id).status == JobStatus.ASSIGNED


def test_http_ids_remain_addressable_and_conflicts_are_visible(client):
    base, cp = client
    job = _load_workload("batch-embeddings.json").to_dict()
    node = _load_node("linux-rtx4090-box.json").to_dict()

    def post(path, body):
        return _http_json(base + path, method="POST", token="demo", payload=body)

    for bad in ("class/1", "class 1", "class?1", ".", "..", "class%2F1"):
        assert post("/jobs", dict(job, job_id=bad))[0] == 400
        assert post("/nodes/register", dict(node, node_id=bad))[0] == 400
    assert not cp.list_jobs()
    assert post("/jobs", job)[0] == 422
    assert post("/nodes/register", node)[0] == 200
    code, conflict = post("/jobs", job)
    assert code == 409 and "Duplicate job_id" in conflict["error"]
    for action in ("complete", "cancel"):
        name = "class_1." + action
        assert post("/jobs", dict(job, job_id=name))[0] == 201
        assert _http_json(f"{base}/jobs/{name}")[1]["job_id"] == name
        prefix = "/nodes/linux-rtx4090-box" if action == "complete" else ""
        assert post(f"{prefix}/jobs/{name}/{action}", {})[0] == 200
        assert cp.list_nodes()[0]["active_jobs"] == 0


@pytest.mark.parametrize("external_jobs,external_gib", [(2, 1), (1, 18)])
def test_conflict_blocks_admission_until_a_consistent_registration(external_jobs, external_gib):
    from dataclasses import replace

    node = _load_node("linux-rtx4090-box.json")
    node = replace(node, policy=replace(node.policy, max_concurrent_jobs=2))
    job = _load_workload("batch-embeddings.json")
    cp = ControlPlane({node.node_id: "demo"})
    cp.register_node("demo", node)
    first = cp.submit_job(job)
    assert first.status == JobStatus.ASSIGNED
    busy = replace(node, active_jobs=external_jobs, allocated_memory_gib=external_gib)
    with pytest.raises(PermissionError):
        cp.register_node("wrong", busy)
    assert cp.list_nodes()[0]["policy"]["accepting_jobs"]
    with pytest.raises(ValueError, match="reservations"):
        cp.register_node("demo", busy)
    refused = cp.submit_job(replace(job, job_id="second"))
    assert refused.status == JobStatus.REJECTED
    receipt = refused.to_dict()
    reasons = receipt["placement_decisions"][0]["reasons"]
    assert [reason["code"] for reason in reasons] == ["capacity_conflict"]
    assert receipt["capacity_conflict_nodes"] == [node.node_id]
    assert cp.get_job(job.job_id) == first
    assert cp.list_nodes()[0]["capacity_conflict"]
    assert not cp.heartbeat("demo", node.node_id, accepting_jobs=True).policy.accepting_jobs
    cp.cancel_job(job.job_id)
    assert cp.list_nodes()[0]["allocated_memory_gib"] == 0
    assert cp.submit_job(replace(job, job_id="third")).status == JobStatus.REJECTED
    cp.register_node("demo", node)
    assert not cp.list_nodes()[0]["capacity_conflict"]
    assert cp.get_job("second").to_dict() == receipt
    assert cp.submit_job(replace(job, job_id="fourth")).status == JobStatus.ASSIGNED


def test_capacity_conflict_preserves_independent_reasons():
    from dataclasses import replace

    now = [0]
    cp = ControlPlane({"linux-rtx4090-box": "demo"}, clock=lambda: now[0])
    node = _load_node("linux-rtx4090-box.json")
    cp.register_node("demo", node)
    with pytest.raises(ValueError, match="reservations"):
        cp.register_node("demo", replace(node, allocated_memory_gib=24))
    cp.withdraw_node("demo", node.node_id)
    now[0] = 60
    refused = cp.submit_job(_load_workload("inference-llama3-8b.json")).to_dict()
    reasons = {r["code"] for r in refused["placement_decisions"][0]["reasons"]}
    expected = {"capacity_conflict", "node_withdrawn", "runtime_unsupported", "stale_heartbeat"}
    assert expected <= reasons
