"""Run the export race in a browser with Playwright installed locally."""

import json
import shutil
import threading
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from compute_commons.pool import operate
from compute_commons.pool.workbench import workbench


def check_export_race(page, address):
    page.goto(address)
    export = page.locator("#export")
    error = page.locator("#error")
    expect(export).to_be_enabled()
    pending = []
    endpoint = "**/v1/brief.export"
    page.route(endpoint, lambda route: pending.append(route), times=1)
    with page.expect_request(endpoint):
        export.click()
    expect(page.locator("#status")).to_contain_text("2 s to spare")
    page.locator("#deadline").fill("24")
    expect(page.locator("#status")).to_contain_text("6 s to spare")
    with page.expect_response(endpoint) as response:
        pending.pop().fulfill(status=400, body="{}")
    assert response.value.status == 400
    assert response.value.body() == b"{}"
    # Observe after the failed fetch has settled, before the next export.
    page.evaluate(
        "() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))"
    )
    expect(error).to_be_empty(timeout=500)
    expect(export).to_be_enabled()
    page.route(endpoint, lambda route: route.fulfill(status=400, body="{}"), times=1)
    export.click()
    expect(error).to_contain_text("Could not analyze")
    with page.expect_download() as retry:
        export.click()
    assert retry.value.suggested_filename == "school-brief.json"
    expect(error).to_be_empty(timeout=500)
    expect(page.locator("#status")).to_contain_text("6 s to spare")
    page.locator("#reset").click()
    expect(error).to_be_empty()
    expect(export).to_be_enabled()


def check_reversed_exports(page):
    endpoint = "**/v1/brief.export"
    export = page.locator("#export")
    pending = []
    page.route(endpoint, lambda route: pending.append(route), times=1)
    with page.expect_request(endpoint):
        export.click()
    with page.expect_download() as current:
        export.click()
    assert current.value.suggested_filename == "school-brief.json"
    with page.expect_response(endpoint) as response:
        pending.pop().fulfill(status=400, body="{}")
    assert response.value.body() == b"{}"
    page.evaluate("() => new Promise(done => requestAnimationFrame(done))")
    expect(page.locator("#error")).to_be_empty(timeout=500)


def check_late_preview(page, sample):
    request = json.loads(sample.read_text())
    include = [node["name"] for node in request["nodes"]]
    proposal = operate("brief.export", {"request": request, "include": include})["proposal.json"]
    proposal["use"].remove("phone")
    endpoint = "**/v1/advice.preview"
    pending = []
    page.route(endpoint, lambda route: pending.append(route), times=1)
    with page.expect_request(endpoint):
        page.locator("#returned").set_input_files({
            "name": "proposal.json",
            "mimeType": "application/json",
            "buffer": json.dumps(proposal).encode(),
        })
    expect(page.locator("#review")).to_contain_text("Checking")
    page.locator("#reset").click()
    expect(page.locator("#export")).to_be_enabled()
    with page.expect_response(endpoint) as response:
        pending.pop().continue_()
    assert response.value.json()["acceptable"]
    page.evaluate("() => new Promise(done => requestAnimationFrame(done))")
    expect(page.locator("#apply")).to_be_disabled()
    expect(page.locator("#review")).to_be_empty()


if __name__ == "__main__":
    sample = Path(__file__).resolve().parents[1] / "examples/school.json"
    with workbench(sample) as app, sync_playwright() as playwright:
        thread = threading.Thread(target=app.serve_forever, args=(0.01,))
        thread.start()
        try:
            browser = playwright.chromium.launch(executable_path=shutil.which("chromium"))
            page = browser.new_page()
            check_export_race(page, f"http://127.0.0.1:{app.server_port}")
            check_reversed_exports(page)
            check_late_preview(page, sample)
            print("Passed export retry, reversed responses and stale export and preview checks.")
            browser.close()
        finally:
            app.shutdown()
            thread.join(timeout=2)
