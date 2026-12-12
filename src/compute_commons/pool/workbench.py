"""Serve a local school simulation using the read-only analysis API."""

import argparse
from http.server import HTTPServer
from pathlib import Path

from .plan import Request
from .transport import Handler

SAMPLE = Path(__file__).resolve().parents[3] / "examples/school.json"

ASSETS = {
    "/": ("index.html", "text/html"),
    "/screen.css": ("screen.css", "text/css"),
    "/app.js": ("app.js", "text/javascript"),
}


def workbench(source: Path, port=0):
    import json

    scenario = json.loads(source.read_text(encoding="utf-8"))
    job = Request.parse(scenario)
    if not job.partitionable or "campus" not in {d.name for d in job.nodes}:
        raise ValueError("Use the school example with the campus slot")

    class SchoolHandler(Handler):
        def do_GET(self):
            if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
                return self._send(403, {"error": "loopback only"})
            if self.path == "/scenario.json":
                return self._send(200, scenario)
            if self.path not in ASSETS:
                return self._send(404, {"error": "unknown page"})
            name, mime = ASSETS[self.path]
            body = (Path(__file__).parent / "web" / name).read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
            )
            self.end_headers()
            self.wfile.write(body)

    return HTTPServer(("127.0.0.1", port), SchoolHandler)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=0)
    args = parser.parse_args()
    if not SAMPLE.is_file():
        parser.error("School example missing. Use an editable checkout.")
    with workbench(SAMPLE, args.port) as app:
        print(f"http://127.0.0.1:{app.server_port}", flush=True)
        app.serve_forever()
