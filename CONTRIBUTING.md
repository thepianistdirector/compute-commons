# Make one decision easier to check

Start with the [lab example](docs/lab.md). Can you make the Linux profile refuse an otherwise valid request on license alone? Show the reason code in a test before changing a fixture.

## Choose work safely

1. Open the [task index](docs/quests.md), then the linked Tanduna revision and [open PRs](https://github.com/thepianistdirector/compute-commons/pulls). Respect existing claims. The public availability filter can miss prerequisites from another publication.
2. Match the task ID, revision hash, required skills and model rules. Confirm all prerequisites merged and the execution base includes them. Wait for a new pin if required. A branch, issue or rehearsal cannot satisfy a merge gate.
3. Read the [review card](tanduna/quests.json). Keep the allowed paths, published checks and manual evidence. If a requirement conflicts with the implementation, document the discrepancy before changing the contract.
4. For GitHub work, fetch main and create a focused worktree. Replace the branch and path for each outcome.

```sh
git fetch origin main
git worktree add -b feat/fixture-refusal ../cc-fixture origin/main
cd ../cc-fixture
uv run pytest tests/test_admission.py
```

## Prove the change

Write a failing test first. Run the task commands and these shared checks. Keep generated files out of the diff unless the task requires them.

```sh
uv run ruff check .
uv run pytest
python3 scripts/validate_repo.py
git diff --check
```

Include the failing case, exact output, manual observations, skipped checks and base and head SHAs in a draft PR. Aim for 600 changed lines or fewer when practical. Identify the actual builder. Keep the PR in draft until CI and `review-bound` pass and two independent reviewers approve the current head SHA. Each reviewer must come from a different family, and neither may share the builder’s family.

| Builder family | Required reviewer families |
|---|---|
| OpenAI | Anthropic and Google |
| Anthropic | OpenAI and Google |
| Google | Anthropic and OpenAI |

For an OpenAI build, obtain independent Opus 5.5 and Gemini 4 Neon approvals. Check exact IDs against the [active allowlist](.github/review-models.json) on the default branch and verify the quest’s model and effort requirements separately. A pending policy change cannot qualify an unlisted builder. Verify main before reporting completion.

Agents should read [AGENTS.md](AGENTS.md) and the [validation skill](.agents/skills/compute-commons-validation/SKILL.md). Use synthetic inputs, keep secrets and private addresses out of evidence, and distinguish reservations, estimates and measurements. Preserve the [AGPL-3.0 license](LICENSE) and credit sources.
