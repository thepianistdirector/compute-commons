"""Exercise the actual review-bound script offline with synthetic events."""

import json
import subprocess
from pathlib import Path
from textwrap import dedent

import pytest

ROOT = Path(__file__).resolve().parents[1]
HEAD = "a" * 40
ASTRA = "gpt-6.3-astra"
OLD = "gpt-6.2-astra"
OPUS = "claude-opus-5-5"
NEON = "gemini-4-neon"


def check(builder, reviewers, *, login="fixture", root=ROOT, event="opened", **overrides):
    workflow = (ROOT / ".github/workflows/review-bound.yml").read_text()
    script = dedent(workflow.split("          script: |\n", 1)[1])
    # Run the checked-in JavaScript with local stand-ins for the Actions API.
    harness = """
    const {pr, comments, event} = JSON.parse(require('fs').readFileSync(0, 'utf8'));
    const comment = event.endsWith('comment');
    const context = {repo: {owner: 'fixture', repo: 'local'},
        eventName: comment ? 'issue_comment' : 'pull_request_target',
        payload: {issue: {number: 1}, pull_request: {number: 1},
                  action: comment ? 'created' : event}};
    const github = {rest: {
        pulls: {get: async () => ({data: pr})},
        issues: {listComments: () => {}},
        repos: {createCommitStatus: async status => console.log(JSON.stringify(status))}
    }, paginate: async () => comments};
    const core = {setFailed: () => {process.exitCode = 1}};
    """
    comments = []
    for i, reviewer in enumerate(reviewers):
        record = dict(
            author_model=builder, reviewer_model=reviewer, head_sha=HEAD, round=1, verdict="APPROVE"
        )
        if i == 0:
            record.update(overrides)
        body = "<!-- review-bound v1 -->\n```json\n" + json.dumps(record) + "\n```"
        comments.append(dict(id=i, user={"login": login}, body=body))
    pr = {"body": f"Built-by: {builder}", "head": {"sha": HEAD}}
    pr["state"] = "closed" if event == "closed_comment" else "open"
    result = subprocess.run(
        ["node", "-e", harness + "\n(async () => {\n" + script + "\n})();"],
        cwd=root,
        input=json.dumps(dict(pr=pr, comments=comments, event=event)),
        text=True,
        capture_output=True,
        timeout=10,
    )
    assert not result.stderr, result.stderr
    if event == "closed_comment":
        assert result.returncode == 0 and not result.stdout
        return None
    status = json.loads(result.stdout)
    assert result.returncode == (0 if status["state"] == "success" else 1)
    assert status["sha"] == HEAD and status["context"] == "review-bound"
    return status["state"], status["description"]


def test_current_openai_identity_as_builder_and_reviewer():
    models = json.loads((ROOT / ".github/review-models.json").read_text())["models"]
    assert [model for model, family in models.items() if family == "openai"] == [ASTRA]
    assert check(ASTRA, [OPUS, NEON])[0] == "success"
    assert check(OPUS, [ASTRA, NEON])[0] == "success"


@pytest.mark.parametrize(
    "alias",
    [
        OLD,
        "gpt",
        "gpt-6-astra",
        "gpt-6.3",
        "gpt-6.3-astra-high",
        "gpt-6.3-astra-low",
        "GPT-6.3-Astra",
    ],
)
def test_no_builder_or_reviewer_aliases(alias):
    assert check(alias, [OPUS, NEON])[0] == "failure"
    assert check(OPUS, [alias, NEON])[0] == "failure"


def test_only_independent_current_evidence_counts():
    assert check(ASTRA, [OPUS, NEON], login="other")[0] == "failure"
    assert check(ASTRA, [OPUS, NEON], head_sha="b" * 40)[0] == "failure"
    assert check(ASTRA, [NEON, "gemini-4-neon-high"])[0] == "failure"
    state, reason = check(ASTRA, [ASTRA, OPUS, NEON])
    assert state == "failure" and "same-family" in reason
    state, reason = check(ASTRA, [OPUS, NEON], author_model=OLD)
    assert state == "failure" and "author_model mismatch" in reason


@pytest.mark.parametrize("name", ["constructor", "toString", "__proto__"])
def test_only_declared_model_ids_count(name):
    assert check(name, [OPUS, NEON])[0] == "failure"
    assert check(OPUS, [name, NEON])[0] == "failure"


@pytest.mark.parametrize("reviewer", [[ASTRA], None, 1, {}])
def test_reviewer_identity_must_be_a_string(reviewer):
    assert check(OPUS, [reviewer, NEON])[0] == "failure"


def test_unknown_family_cannot_supply_an_approval_or_build(tmp_path):
    policy = tmp_path / ".github/review-models.json"
    policy.parent.mkdir()
    models = {ASTRA: "openai", OPUS: "anthropic", NEON: "google", "unknown": "invalid"}
    policy.write_text(json.dumps({"models": models}))
    assert check(OPUS, ["unknown", NEON], root=tmp_path)[0] == "failure"
    assert check("unknown", [ASTRA, NEON], root=tmp_path)[0] == "failure"


@pytest.mark.parametrize("builder,reviewers", [(OLD, [NEON, OPUS]), (OPUS, [NEON, OLD])])
def test_closed_comment_leaves_history_intact_and_reopen_checks_current_policy(builder, reviewers):
    assert check(builder, reviewers, event="closed_comment") is None
    assert check(builder, reviewers, event="reopened")[0] == "failure"
    assert check(builder, reviewers, event="open_comment")[0] == "failure"
    assert check(ASTRA, [OPUS, NEON], event="reopened")[0] == "success"
    assert check(ASTRA, [OPUS, NEON], event="open_comment")[0] == "success"
