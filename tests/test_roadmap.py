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
