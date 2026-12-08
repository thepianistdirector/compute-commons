"""Tests for the quest-catalog rules in scripts/validate_repo.py."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("validate_repo", ROOT / "scripts/validate_repo.py")
validate_repo = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(validate_repo)


def _quest(qid: str, **extra) -> dict:
    q = {
        "id": qid,
        "title": f"Quest {qid}",
        "milestone": "Q1",
        "objective": "Do a thing.",
        "acceptance_criteria": ["first", "second"],
        "scope_paths": ["src/"],
        "test_command": "uv run pytest",
        "expected_deliverable": "A PR.",
        "difficulty": "small",
        "labels": ["quest"],
        "depends_on": [],
    }
    q.update(extra)
    return q


def _run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, quests: list[dict]) -> list[str]:
    (tmp_path / "tanduna").mkdir(exist_ok=True)
    payload = {"project": "compute-commons", "license": "AGPL-3.0", "quests": quests}
    (tmp_path / "tanduna/quests.json").write_text(json.dumps(payload))
    monkeypatch.setattr(validate_repo, "ROOT", tmp_path)
    errors: list[str] = []
    validate_repo.validate_quests(errors)
    return errors


def test_a_full_quarter_of_quests_is_accepted(tmp_path, monkeypatch):
    quests = [_quest(f"CC-Q{i:02d}", wave=1 + i % 7, size="S") for i in range(1, 48)]
    assert _run(tmp_path, monkeypatch, quests) == []


def test_too_few_or_too_many_quests_are_rejected(tmp_path, monkeypatch):
    assert any("expected" in e for e in _run(tmp_path, monkeypatch, [_quest("CC-Q01")]))
    many = [_quest(f"CC-Q{i:03d}") for i in range(101)]
    assert any("expected" in e for e in _run(tmp_path, monkeypatch, many))


@pytest.mark.parametrize("bad", [0, 8, "1", True])
def test_wave_must_be_an_integer_from_one_to_seven(tmp_path, monkeypatch, bad):
    quests = [_quest(f"CC-Q{i:02d}") for i in range(1, 7)] + [_quest("CC-Q99", wave=bad)]
    assert any("CC-Q99: wave" in e for e in _run(tmp_path, monkeypatch, quests))


@pytest.mark.parametrize("bad", ["XL", [], {}, 1])
def test_size_must_be_s_m_or_l(tmp_path, monkeypatch, bad):
    quests = [_quest(f"CC-Q{i:02d}") for i in range(1, 7)] + [_quest("CC-Q99", size=bad)]
    assert any("CC-Q99: size" in e for e in _run(tmp_path, monkeypatch, quests))


def test_repository_catalog_passes():
    errors: list[str] = []
    validate_repo.validate_quests(errors)
    assert errors == []
