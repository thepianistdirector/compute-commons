"""Exercise real loopback HTTP, subprocess stdio, CLI and callable paths."""

import json
import subprocess
import sys
import threading
from http.client import HTTPConnection
from pathlib import Path

import pytest

from compute_commons.pool import OPERATIONS, operate
from compute_commons.pool.transport import server

CASE = Path(__file__).parents[1] / "examples/school.json"
REQUEST = json.loads(CASE.read_text())
MODULE = "compute_commons.pool"


@pytest.fixture
def http():
    with server(0) as api:
        thread = threading.Thread(target=api.serve_forever, args=(0.01,))
        thread.start()
        try:

            def send(operation, body, **headers):
                client = HTTPConnection("127.0.0.1", api.server_port, timeout=4)
                try:
                    client.request(
                        "POST",
                        "/v1/" + operation,
                        json.dumps(body),
                        {"Content-Type": "application/json", **headers},
                    )
                    response = client.getresponse()
                    return response.status, json.loads(response.read())
                finally:
                    client.close()

            yield send
        finally:
            api.shutdown()
            thread.join(timeout=2)


def rpc(index, method, **params):
    msg = dict(jsonrpc="2.0", method=method, params=params)
    if index is not None:
        msg["id"] = index
    return json.dumps(msg)


def stdio(messages):
    result = subprocess.run(
        [sys.executable, "-m", MODULE + ".transport", "mcp"],
        input="\n".join(messages) + "\n",
        text=True,
        capture_output=True,
        timeout=5,
        check=True,
    )
    return [json.loads(line) for line in result.stdout.splitlines()]


INIT = rpc(
    1,
    "initialize",
    protocolVersion="2025-06-18",
    capabilities={},
    clientInfo={"name": "local-test", "version": "1"},
)
READY = rpc(None, "notifications/initialized")


def test_api_cli_and_mcp_agree(http):
    op = "allocation.propose"
    expected = operate(op, REQUEST)
    assert http(op, REQUEST) == (200, expected)
    assert (
        json.loads(subprocess.check_output([sys.executable, "-m", MODULE, op, str(CASE)]))
        == expected
    )
    init, listing, answer = stdio(
        [
            INIT,
            READY,
            rpc(2, "tools/list"),
            rpc(3, "tools/call", name=op, arguments={"data": REQUEST}),
        ]
    )
    assert init["result"]["protocolVersion"] == "2025-06-18"
    tools = listing["result"]["tools"]
    assert all(t["annotations"]["readOnlyHint"] for t in tools)
    assert {t["name"] for t in tools} == set(OPERATIONS)
    assert answer["id"] == 3 and json.loads(answer["result"]["content"][0]["text"]) == expected


def test_malformed_input_has_no_side_effects(http):
    for op in ["review.save", "owner.grant", "jobs.run"]:
        assert http(op, REQUEST)[0] == 404
    assert http("job.simulate", {"filename": "arbitrary"})[0] == 400
    assert http("job.simulate", REQUEST, Origin="https://example.org")[0] == 403
    assert http("job.simulate", REQUEST, Host="example.org")[0] == 403
    assert http("job.simulate", REQUEST, **{"Content-Type": "text/plain"})[0] == 415
    assert http("job.simulate", {"a": "x" * 300000})[0] == 413


def test_protocol_errors_and_call_isolation():
    messages = stdio(
        [
            "{",
            rpc(0, "tools/list"),
            INIT,
            READY,
            rpc(2, "tools/call", name="review.save", arguments={}),
            rpc(3, "tools/call", name="capacity.inspect", arguments={"data": {}}),
            rpc(4, "ping"),
        ]
    )
    assert messages[0]["error"]["code"] == -32700
    assert "error" in messages[1]
    assert messages[3]["error"]["code"] == -32602
    assert messages[4]["result"]["isError"]
    assert messages[-1]["result"] == {}


def test_every_operation_crosses_all_transports(http):
    brief = {"request": REQUEST, "include": ["school", "campus", "server"]}
    trial = dict(
        request=REQUEST, loan="overnight", node="campus", disconnect_s=4, revoke_s=7, reconnect_s=22
    )
    receipt = operate("loan.replay", trial)
    proposal = operate("brief.export", brief)["proposal.json"]
    examples = {
        "regional.drill": dict(
            trial=trial,
            days=2,
            region="north",
            shortage_days=[2],
            protected_j=1800,
            competing_j=30000,
        ),
        "job.simulate": REQUEST,
        "capacity.inspect": REQUEST,
        "allocation.propose": REQUEST,
        "brief.export": brief,
        "advice.preview": brief | {"proposal": proposal},
        "assistant.suggest": brief | {"goal": "energy", "history": []},
        "loan.replay": trial,
        "loan.verify": dict(trial=trial, owner=receipt["owner"], school=receipt["school"]),
    }
    assert set(examples) == set(OPERATIONS)
    for name, request in examples.items():
        expected = operate(name, request)
        assert http(name, request) == (200, expected)
        cli = subprocess.check_output(
            [sys.executable, "-m", MODULE, name, "-"],
            input=json.dumps(request),
            text=True,
            timeout=5,
        )
        assert json.loads(cli) == expected
        msg = rpc(2, "tools/call", name=name, arguments={"data": request})
        item = stdio([INIT, READY, msg])[-1]["result"]
        assert json.loads(item["content"][0]["text"]) == expected


def test_mcp_line_boundary_and_duplicate_handshake():
    size = 256 * 1024
    ping = rpc(3, "ping")
    _, duplicate, exact, large, last = stdio(
        [INIT, READY, INIT, ping.ljust(size), ping.ljust(size + 1), ping]
    )
    assert exact["result"] == last["result"] == {}
    assert large["error"]["code"] == -32600
    assert duplicate["error"]["code"] == -32600


def test_duplicate_initialize_is_a_session_error():
    assert stdio([INIT, READY, INIT])[-1]["error"]["code"] == -32600


def test_large_receipt_cannot_be_stranded(http):
    from copy import deepcopy

    request = deepcopy(REQUEST)
    for node in request["nodes"]:
        node.update(energy_j=10**9, stop_s=10**6)
    trial = dict(
        request=request, loan="overnight", node="campus", disconnect_s=4, revoke_s=7, reconnect_s=22
    )

    def call(name, data):
        message = rpc(2, "tools/call", name=name, arguments={"data": data})
        return stdio([INIT, READY, message])[-1]["result"]

    for size in (256, 257, 1000):
        request["parts"] = size
        code, report = http("loan.replay", trial)
        mcp = call("loan.replay", trial)
        if size > 256:
            assert code == 400 and mcp["isError"]
            continue
        assert code == 200 and json.loads(mcp["content"][0]["text"]) == report
        proof = dict(trial=trial, owner=report["owner"], school=report["school"])
        status, check = http("loan.verify", proof)
        assert status == 200 and check["settled"]
        assert json.loads(call("loan.verify", proof)["content"][0]["text"]) == check
