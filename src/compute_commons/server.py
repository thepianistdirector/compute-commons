"""Loopback rehearsal only. Node writes use bearer auth. Local job clients are trusted.

Use http://127.0.0.1:<port> for POST requests. The Host header must match
that literal address and port. A localhost alias is refused.
"""

from __future__ import annotations

import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from compute_commons.control_plane import ControlPlane, DuplicateJob, JobStatus
from compute_commons.models import NodeCapabilities, WorkloadSpec


def _check_id(value: str) -> None:
    """Only accept unambiguous, bounded HTTP path segments."""
    if value in {".", ".."} or not re.fullmatch(r"[a-zA-Z0-9._~-]{1,255}", value):
        raise ValueError("Invalid route ID")


def _bearer_token(handler: BaseHTTPRequestHandler) -> str | None:
    auth = handler.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return auth[len("Bearer ") :].strip()
    return None


class ControlPlaneServer(ThreadingHTTPServer):
    allow_reuse_address = True

    def __init__(self, server_address: tuple[str, int], control_plane: ControlPlane) -> None:
        if server_address[0] != "127.0.0.1":
            raise ValueError("Only IPv4 loopback is supported")
        self.control_plane = control_plane
        super().__init__(server_address, _ControlPlaneHandler)


class _ControlPlaneHandler(BaseHTTPRequestHandler):
    server: ControlPlaneServer

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if not 0 <= length <= 1024 * 1024:
            raise ValueError("Request outside 1 MiB limit")
        raw = self.rfile.read(length) if length > 0 else b"{}"
        data = json.loads(raw.decode("utf-8"))
        json.dumps(data, allow_nan=False)
        if not isinstance(data, dict):
            raise ValueError("JSON body must be an object")
        return data

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        encoded = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def do_GET(self) -> None:  # noqa: N802
        cp = self.server.control_plane
        path = self.path.split("?", 1)[0].rstrip("/") or "/"
        try:
            if path == "/health":
                self._send_json(200, {"status": "ok"})
            elif path == "/nodes":
                self._send_json(200, {"nodes": cp.list_nodes()})
            elif path == "/jobs":
                self._send_json(200, {"jobs": cp.list_jobs()})
            elif path.startswith("/jobs/"):
                job_id = path[len("/jobs/") :]
                self._send_json(200, cp.get_job(job_id).to_dict())
            else:
                self._send_json(404, {"error": "not_found"})
        except KeyError as exc:
            self._send_json(404, {"error": str(exc)})

    def do_POST(self) -> None:  # noqa: N802
        cp = self.server.control_plane
        path = self.path.split("?", 1)[0].rstrip("/") or "/"
        host = f"127.0.0.1:{self.server.server_port}"
        if self.headers.get_all("Host") != [host] or self.headers.get_all("Origin") not in (
            None,
            [f"http://{host}"],
        ):
            self._send_json(403, {"error": "loopback_only"})
            return
        if (
            self.headers.get_content_type() != "application/json"
            or len(self.headers.get_all("Content-Type", [])) != 1
        ):
            self._send_json(415, {"error": "expected_json"})
            return
        token = _bearer_token(self)
        try:
            body = self._read_json()
            if path == "/nodes/register":
                caps = NodeCapabilities.from_dict(body)
                _check_id(caps.node_id)
                reg = cp.register_node(token, caps)
                self._send_json(200, {"node": reg.to_dict()})
                return

            if path == "/jobs":
                workload = WorkloadSpec.from_dict(body)
                _check_id(workload.job_id)
                record = cp.submit_job(workload)
                status = 201 if record.status == JobStatus.ASSIGNED else 422
                self._send_json(status, record.to_dict())
                return

            parts = [p for p in path.split("/") if p]
            if len(parts) == 3 and parts[0] == "nodes" and parts[2] == "heartbeat":
                caps = cp.heartbeat(
                    token,
                    parts[1],
                    accepting_jobs=body.get("accepting_jobs"),
                )
                self._send_json(200, {"node": caps.to_dict()})
                return

            if len(parts) == 3 and parts[0] == "nodes" and parts[2] == "withdraw":
                caps = cp.withdraw_node(token, parts[1])
                self._send_json(200, {"node": caps.to_dict()})
                return

            if len(parts) == 3 and parts[0] == "jobs" and parts[2] == "cancel":
                record = cp.cancel_job(parts[1])
                self._send_json(200, record.to_dict())
                return

            if (
                len(parts) == 5
                and parts[0] == "nodes"
                and parts[2] == "jobs"
                and parts[4] == "complete"
            ):
                record = cp.complete_job(
                    token,
                    parts[1],
                    parts[3],
                    result=body.get("result"),
                    error=body.get("error"),
                )
                self._send_json(200, record.to_dict())
                return

            self._send_json(404, {"error": "not_found"})
        except DuplicateJob as exc:
            self._send_json(409, {"error": str(exc)})
        except PermissionError as exc:
            self._send_json(401, {"error": str(exc)})
        except KeyError as exc:
            self._send_json(404, {"error": str(exc)})
        except (ValueError, TypeError, AttributeError, OverflowError, RecursionError):
            self._send_json(400, {"error": "invalid_request"})
