"""A person chooses the evidence and can reject a proposed resource subset."""

import json
from copy import deepcopy
from pathlib import Path

import pytest

from compute_commons.pool import operate

EXAMPLE = Path(__file__).parents[1] / "examples" / "school.json"


@pytest.fixture
def data():
    return dict(
        request=json.loads(EXAMPLE.read_text()), include=["school", "campus", "server", "phone"]
    )


def test_selective_export_and_wrong_phone(data):
    before = deepcopy(data)
    files = operate("brief.export", data)
    assert set(files) == {"brief.md", "scenario.json", "proposal.json"}
    assert "center" not in json.dumps(files)
    proposal = files["proposal.json"]
    assert proposal["schema"] == "subset/v1"
    proposal["use"] = ["school", "phone"]
    review = operate("advice.preview", dict(**data, proposal=proposal))
    assert not review["acceptable"]
    assert "temperature" in review["refusals"]["phone"]
    assert data == before


def test_manual_change_makes_old_suggestion_stale(data):
    proposal = operate("brief.export", data)["proposal.json"]
    data["request"]["deadline_s"] = 17
    with pytest.raises(ValueError, match="stale"):
        operate("advice.preview", dict(**data, proposal=proposal))
    assert data["request"]["deadline_s"] == 17


def test_scope_and_consent_cannot_be_widened(data):
    proposal = operate("brief.export", data)["proposal.json"]
    for edit in ({"use": ["school", "center"]}, {"opt_in": True}, {"use": ["school", "school"]}):
        with pytest.raises(ValueError):
            operate("advice.preview", dict(**data, proposal=proposal | edit))
    data["request"]["nodes"][0]["password"] = "do not export"
    with pytest.raises(ValueError):
        operate("brief.export", data)


def test_review_and_recovery(tmp_path, data):
    from compute_commons.pool.review import main

    source = tmp_path / "source.json"
    source.write_bytes(EXAMPLE.read_bytes())
    folder = tmp_path / "case"
    args = [str(source), str(folder), "--include", *data["include"]]
    main(["export", *args])
    assert {p.name for p in folder.iterdir()} == {"brief.md", "proposal.json", "scenario.json"}
    proposal = json.loads((folder / "proposal.json").read_text())
    proposal["use"] = ["school", "campus", "server"]
    (folder / "proposal.json").write_text(json.dumps(proposal))
    preview = operate("advice.preview", dict(**data, proposal=proposal))
    assert preview["acceptable"] and preview["remove"] == ["center", "phone"]
    assert preview["finish_s"] <= 20
    target = tmp_path / "alternative.json"
    with pytest.raises(SystemExit):
        main(["preview", *args, "--save-as", str(target), "--confirm", "wrong"])
    assert not target.exists()
    save = ["preview", *args, "--save-as", str(target), "--confirm", preview["digest"]]
    main(save)
    assert [n["name"] for n in json.loads(target.read_text())["nodes"]] == proposal["use"]
    with pytest.raises(SystemExit):
        main(save)
    assert source.read_bytes() == EXAMPLE.read_bytes()


def test_export_rejects_opaque_fields_disguised_as_phone_metadata(data):
    data["request"]["nodes"][0]["metered"] = {"unexpected": "payload"}
    with pytest.raises(ValueError):
        operate("brief.export", data)
