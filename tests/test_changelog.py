"""Keep each changelog item linked to a source pull request."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PR = re.compile(
    r"\[#([1-9]\d*)\]\(https://github\.com/thepianistdirector/compute-commons/pull/\1\)"
)


def check(text):
    assert "## [Unreleased]" in text
    assert re.search(r"^### 0\.2\b", text, re.MULTILINE)
    entries = [line for line in text.splitlines() if line.startswith("- ")]
    assert entries
    for line in entries:
        assert PR.search(line), line


def test_changelog_and_checklist():
    check((ROOT / "CHANGELOG.md").read_text())
    assert "\n#### Added\n" in (ROOT / "CHANGELOG.md").read_text()
    guide = (ROOT / "docs/releasing.md").read_text()
    for word in ("Maintainer", "Reviewer", "Evidence", "workflow_dispatch", "SHA"):
        assert word in guide


def test_unlinked_change_fails():
    with pytest.raises(AssertionError):
        check("## [Unreleased]\n### 0.2 (unreleased)\n- No evidence")
