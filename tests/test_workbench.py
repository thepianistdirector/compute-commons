"""Only the fixed UI assets and explicit fixture are served."""

import json
import threading
from http.client import HTTPConnection
from pathlib import Path

from compute_commons.pool.workbench import workbench

SOURCE = Path(__file__).parents[1] / "examples/school.json"


def test_static_ui_and_read_only_scenario():
    before = SOURCE.read_bytes()
    with workbench(SOURCE) as app:
        thread = threading.Thread(target=app.serve_forever, args=(0.01,))
        thread.start()
        try:

            def fetch(path, **headers):
                client = HTTPConnection("127.0.0.1", app.server_port, timeout=3)
                try:
                    client.request("GET", path, headers=headers)
                    response = client.getresponse()
                    return response.status, response.headers, response.read()
                finally:
                    client.close()

            code, headers, page = fetch("/")
            assert code == 200 and b"School" in page
            assert "frame-ancestors 'none'" in headers["Content-Security-Policy"]
            for path in ["/app.js", "/screen.css"]:
                assert fetch(path)[0] == 200
            assert json.loads(fetch("/scenario.json")[2]) == json.loads(before)
            assert fetch("/../pyproject.toml")[0] == 404
            assert fetch("/", Host="example.org")[0] == 403
        finally:
            app.shutdown()
            thread.join(timeout=2)
    assert SOURCE.read_bytes() == before


def test_checkout_sample_is_independent_of_working_directory(monkeypatch, tmp_path):
    from compute_commons.pool import workbench as module

    monkeypatch.chdir(tmp_path)
    assert module.SAMPLE.samefile(SOURCE)
