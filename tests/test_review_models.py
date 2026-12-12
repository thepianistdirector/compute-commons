"""Exercise the actual review-bound script offline with synthetic events."""

import hashlib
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
    # Run the actual Actions entry point with offline GitHub responses.
    workflow = (ROOT / ".github/workflows/review-bound.yml").read_text()
    script = dedent(workflow.split("          script: |\n", 1)[1])
    if root != ROOT:
        module = Path("scripts/review_bound.cjs")
        (root / "scripts").mkdir(exist_ok=True)
        (root / module).write_bytes((ROOT / module).read_bytes())
    harness = """
    const {pr, comments, event} = JSON.parse(require('fs').readFileSync(0, 'utf8'));
    const comment = event.endsWith('comment');
    const context = {
        repo: {owner: 'fixture', repo: 'local'}, runId: 10, sha: 'b'.repeat(40),
        eventName: comment ? 'issue_comment' : 'workflow_run',
        payload: {
            repository: {default_branch: 'main', owner: {id: 1, login:'fixture'}},
            issue: {number: 1, pull_request:{}},
            workflow_run: {event:'pull_request',head_sha:pr.head.sha,pull_requests:[{number:1}]},
        },
    };
    const github = {rest: {
        pulls: {list: () => {}, get: async () => ({data: pr})},
        issues: {listComments: () => {}},
        repos: {
            getBranch: async () => ({data: {commit: {sha: 'b'.repeat(40)}}}),
            compareCommitsWithBasehead: async () =>
                ({data:{merge_base_commit:{sha:'b'.repeat(40)}}}),
            listCommitStatusesForRef: () => {},
            createCommitStatus: async status => console.log(JSON.stringify(status))
        }
    }, paginate: async fn => {
        if (fn === github.rest.pulls.list) return [pr];
        if (fn === github.rest.repos.listCommitStatusesForRef) return [];
        if (fn === github.rest.issues.listComments) return comments;
        throw Error('Unexpected GitHub request');
    }};
    const core = {setFailed: () => {process.exitCode = 1}, setOutput: () => {}};
    """
    approvals = []
    for i, reviewer in enumerate(reviewers):
        entry = dict(
            author_model=builder,
            model=reviewer,
            effort="high",
            run_sha256=str(i + 2) * 64,
            head_sha=HEAD,
            merge_base_sha="b" * 40,
            round=1,
            verdict="APPROVE",
        )
        if i == 0:
            entry.update(overrides)
        approvals.append(entry)
    description = f"Built-by: {builder}\nBuilt-by-effort: high"
    record = dict(
        pr_body_sha256=hashlib.sha256(description.encode()).hexdigest(),
        repository="fixture/local",
        pr=1,
        base_ref="main",
        head_sha=HEAD,
        target_sha="b" * 40,
        merge_base_sha="b" * 40,
        runtime_verified=True,
        mode="REVIEWED",
        builder=dict(model=builder, effort="high", run_sha256="1" * 64),
        approvals=approvals,
    )
    body = "<!-- review-bound v2 -->\n" + json.dumps(record)
    when = "2026-12-12T00:00:00Z"
    comments = [
        dict(id=7, created_at=when, updated_at=when, user={"id": 1, "login": login}, body=body)
    ]
    pr = dict(
        number=1, user={"id": 1}, body=description, head={"sha": HEAD},
        base={"ref": "main", "repo": {"full_name": "fixture/local"}},
    )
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
