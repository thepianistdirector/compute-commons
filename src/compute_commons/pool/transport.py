"""Read-only loopback HTTP or MCP over local standard input and output."""

from __future__ import annotations

import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

from . import OPERATIONS, operate

LIMIT = 256 * 1024
VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")
DESCRIPTIONS = {
    "regional.drill": "Compare a month of loan trials with and without a protected quota.",
    "capacity.inspect": "Explain eligible and refused slots for a school/v1 request.",
    "job.simulate": "Compare local, single and pooled schedules for a school/v1 request.",
    "allocation.propose": "Choose a deadline plan for a school/v1 request.",
    "loan.replay": "Up to 256 tiles. Supply request, loan, node and the three event times.",
    "loan.verify": "Check trial, owner and school receipt lists for missing or altered entries.",
    "brief.export": "Return file contents for request and include (selected device names).",
    "advice.preview": "Check request, include and a subset/v1 proposal without writing a file.",
    "assistant.suggest": "Use request, include, history and goal (finish, energy, transfer).",
}


def _analyze(name, data):
    # Bound the two returned ledgers so a caller can send them back to loan.verify.
    if name == "loan.replay" and isinstance(data, dict):
        request = data.get("request")
        if isinstance(request, dict):
            parts = request.get("parts")
            if type(parts) is int and parts > 256:
                raise ValueError("Use at most 256 tiles for a transport replay")
    return operate(name, data)


def _tools():
    return [
        dict(
            name=name,
            description=DESCRIPTIONS[name],
            annotations=dict(readOnlyHint=True, destructiveHint=False, openWorldHint=False),
            inputSchema=dict(
                type="object",
                properties={"data": {"type": "object"}},
                required=["data"],
                additionalProperties=False,
            ),
        )
        for name in OPERATIONS
    ]


class Session:
    initialized = False
    ready = False

    def handle(self, raw):
        try:
            message = json.loads(raw)
        except (ValueError, RecursionError):
            return _error(None, -32700, "Parse error")
        if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
            return _error(None, -32600, "Invalid request")
        method = message.get("method")
        params = message.get("params", {})
        index = message.get("id")
        if not isinstance(method, str) or not isinstance(params, dict):
            return _error(None, -32600, "Invalid request")
        if "id" not in message:
            if method == "notifications/initialized" and self.initialized:
                self.ready = True
            return None
        if type(index) not in (int, str):
            return _error(None, -32600, "Invalid request id")
        if method == "initialize":
            if self.initialized:
                return _error(index, -32600, "Already initialized")
            requested = params.get("protocolVersion")
            result = dict(
                protocolVersion=requested if requested in VERSIONS else VERSIONS[0],
                capabilities={"tools": {"listChanged": False}},
                serverInfo={"name": "compute-commons-simulator", "version": "0.1.0"},
            )
            self.initialized = True
        elif method == "ping":
            result = {}
        elif not self.ready:
            return _error(index, -32600, "Initialize the session first")
        elif method == "tools/list":
            result = {"tools": _tools()}
        elif method == "tools/call":
            name = params.get("name")
            args = params.get("arguments")
            if name not in OPERATIONS or not isinstance(args, dict) or set(args) != {"data"}:
                return _error(index, -32602, "Unknown tool or arguments")
            try:
                text = json.dumps(_analyze(name, args["data"]), allow_nan=False)
                result = dict(content=[{"type": "text", "text": text}], isError=False)
            except (ValueError, RecursionError):
                result = dict(
                    content=[{"type": "text", "text": "Invalid simulation input"}], isError=True
                )
        else:
            return _error(index, -32601, "Method not found")
        return dict(jsonrpc="2.0", id=index, result=result)


def _error(index, code, message):
    return dict(jsonrpc="2.0", id=index, error=dict(code=code, message=message))


def stdio():
    session = Session()
    stream = sys.stdin.buffer
    while line := stream.readline(LIMIT + 2):
        if len(line.removesuffix(b"\n").removesuffix(b"\r")) > LIMIT:
            while line and not line.endswith(b"\n"):
                line = stream.readline(LIMIT)
            answer = _error(None, -32600, "Request too large")
        else:
            answer = session.handle(line)
        if answer is not None:
            print(json.dumps(answer), flush=True)


class Handler(BaseHTTPRequestHandler):
    timeout = 5

    def log_message(self, *args):
        pass

    def _send(self, status, value):
        body = json.dumps(value, allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        host = f"127.0.0.1:{self.server.server_port}"
        if self.headers.get("Host") != host or self.headers.get("Origin") not in (
            None,
            "http://" + host,
        ):
            return self._send(403, {"error": "loopback only"})
        if self.headers.get_content_type() != "application/json":
            return self._send(415, {"error": "JSON required"})
        name = self.path.removeprefix("/v1/")
        if name not in OPERATIONS or self.path != "/v1/" + name:
            return self._send(404, {"error": "unknown operation"})
        try:
            length = int(self.headers.get("Content-Length", "-1"))
            if not 0 <= length <= LIMIT:
                return self._send(413, {"error": "invalid size"})
            data = json.loads(self.rfile.read(length))
            result = _analyze(name, data)
        except (ValueError, RecursionError):
            return self._send(400, {"error": "invalid simulation input"})
        self._send(200, result)


def server(port=0):
    return HTTPServer(("127.0.0.1", port), Handler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["mcp", "http"])
    parser.add_argument("--port", type=int, default=0)
    args = parser.parse_args()
    if args.mode == "mcp":
        stdio()
    else:
        with server(args.port) as api:
            print(f"Local analysis at http://127.0.0.1:{api.server_port}", flush=True)
            api.serve_forever()


if __name__ == "__main__":
    main()
