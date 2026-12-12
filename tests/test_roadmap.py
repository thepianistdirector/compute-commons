"""Cross-check the public snapshot against the contributor plan."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT / "tanduna" / name).read_text())


def test_one_reviewable_card_per_live_task():
    catalog = read("quests.json")
    cards = {q["id"]: q for q in catalog["quests"]}
    plan = read("quarter-plan.json")
    scheduled = [item for wave in plan["waves"] for item in wave["quests"]]
    assert len(scheduled) == len(cards) == len(catalog["quests"])
    ids = {q["task_id"] for q in cards.values()}
    assert len(ids) == len(cards)
    seen = set()
    for item in scheduled:
        card = cards[item["quest"]]
        assert item["taskId"] == card["task_id"]
        assert set(card["depends_on"]) <= seen
        assert card["first_step"] and card["exclusions"]
        assert card["test_command"] in card["required_commands"]
        assert card["revision"] and len(card["revision_hash"]) == 64
        seen.add(card["id"])
    assert seen == set(cards)
    archived = catalog["superseded"]
    assert ids.isdisjoint(archived)
    assert all(entry["replacement_task_id"] in ids for entry in archived.values())
    roadmap = read("roadmap.json")
    page = (ROOT / "ROADMAP.md").read_text()
    assert len(roadmap["quarters"]) == 4
    for section in roadmap["quarters"] + roadmap["horizons"]:
        assert section["summary"] in page
        assert all(goal in page for goal in section["goals"])


def test_scope_and_wave_constraints():
    cards = {q["id"]: q for q in read("quests.json")["quests"]}
    for index, wave in enumerate(read("quarter-plan.json")["waves"], 1):
        for item in wave["quests"]:
            card = cards[item["quest"]]
            assert card["wave"] == index
            assert card["line_budget"] > 0
            assert "LICENSE" in card["prohibited_paths"]
            assert not set(card["prohibited_paths"]).intersection(card["scope_paths"])
            assert card["revision_id"].startswith("trev_")


def test_deadlines_and_extensions_survive_a_roadmap_edit():
    roadmap = read("roadmap.json")
    page = (ROOT / "ROADMAP.md").read_text()
    assert roadmap["vision"] in page
    assert any("2036" in horizon["summary"] for horizon in roadmap["horizons"])
    extensions = (ROOT / "docs" / "international.md").read_text()
    for i in range(1, 7):
        assert extensions.count(f"### {i} · ") == 1
    for command in ("allocation.propose", "loan.verify", "regional.drill"):
        assert f"compute_commons.pool {command}" in extensions
    assert "2036" in (ROOT / "README.md").read_text()


def test_quickstart_does_not_switch_to_unmerged_branches():
    for path in ("README.md", "docs/international.md"):
        page = (ROOT / path).read_text()
        assert "git fetch origin" not in page
        assert "refs/pull/" not in page
    assert "Main remains at" not in (ROOT / "PROGRESS.md").read_text()


def test_review_instructions_cover_each_builder_family():
    instructions = (ROOT / "CONTRIBUTING.md").read_text()
    for builder, reviewers in [
        ("OpenAI", "Anthropic and Google"),
        ("Anthropic", "OpenAI and Google"),
        ("Google", "Anthropic and OpenAI"),
    ]:
        assert f"| {builder} | {reviewers} |" in instructions


def test_progress_links_the_separate_cpu_recovery_draft():
    progress = (ROOT / "PROGRESS.md").read_text()
    assert "https://github.com/thepianistdirector/compute-commons/pull/33" in progress
