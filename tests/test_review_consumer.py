"""Exercise the trusted event adapter and the audit preflight offline."""

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_trusted_entry_points():
    workflow = (ROOT / ".github/workflows/review-bound.yml").read_text()
    assert "pull_request_target" not in workflow
    assert "workflow_run:" in workflow and "workflows: [CI, Review metadata]" in workflow
    assert "types: [completed]" in workflow and "issue_comment:" in workflow
    assert "ref: ${{ github.sha }}" in workflow
    assert "actions: read" in workflow and workflow.count(": write") == 1
    assert "download-artifact" not in workflow and "head_sha" not in workflow
    metadata = (ROOT / ".github/workflows/review-metadata.yml").read_text()
    assert "permissions: {}" in metadata and "types: [edited]" in metadata
    assert "checkout" not in metadata and "write" not in metadata
    assert "persist-credentials: false" in workflow
    assert "statuses: write" in workflow and "contents: read" in workflow
    assert "pull-requests: read" in workflow
    assert "github.event.pull_request.head" not in workflow
    assert "require('./scripts/review_bound.cjs')" in workflow


def test_consumer_and_preflight():
    subprocess.run(
        ["node", "--test", "tests/review_consumer.test.cjs"], cwd=ROOT, check=True, timeout=30
    )


def test_target_wakeups_keep_branch_code_out_of_the_trusted_reader():
    reader = (ROOT / ".github/workflows/review-bound.yml").read_text()
    metadata = (ROOT / ".github/workflows/review-metadata.yml").read_text()
    ci = (ROOT / ".github/workflows/ci.yml").read_text()
    assert "workflow_run.event == 'push'" in reader
    assert "  push:" not in reader
    assert "  push:" in ci and "branches: [main]" in ci
    assert "  push:" in metadata and "branches-ignore: [main]" in metadata
    assert "permissions: {}" in metadata and "uses:" not in metadata
    for workflow in (reader, metadata):
        assert "schedule" not in workflow and "cron:" not in workflow
