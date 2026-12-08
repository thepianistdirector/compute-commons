# Contributing to Compute Commons

Thank you for helping build an honest, owner-controlled cooperative AI compute control plane.

You can contribute through **[Compute Commons on Tanduna](https://tanduna.com/projects/compute-commons)** or directly with a **GitHub Pull Request**.

## 1. Pick a Quest or Issue

- Browse machine-readable quests in [`tanduna/quests.json`](tanduna/quests.json) or open GitHub Issues labeled `quest` (`#3`–`#12`; look for `good first issue` for small, self-contained starting points). The original pre-launch task drafts remain archived in [`TASKS.md`](TASKS.md).
- Check [`PROGRESS.md`](PROGRESS.md) and open PRs first so you do not duplicate work in flight.
- Every quest lists its objective, acceptance criteria, allowed scope paths, test command, expected deliverable, and difficulty.

## 2. Development Workflow

1. Branch from the latest `main` (`git checkout -b feat/<quest-id>`).
2. Write a failing test or check for the quest's acceptance criteria first.
3. Implement the smallest clean change that satisfies the criteria without expanding scope.
4. Run validation before opening your PR:
   - Always: `python3 scripts/validate_repo.py`
   - Once the Python package (`pyproject.toml`) is present: `uv run ruff check .` and `uv run pytest`
5. Keep PRs focused (~600 changed lines or fewer when possible) and include exact command output in the PR description.

## 3. Coding Agents & Validation Skills

If you use a coding agent, read [`AGENTS.md`](AGENTS.md) and the repository's validation skill:
- Local path: [`.agents/skills/compute-commons-validation/SKILL.md`](.agents/skills/compute-commons-validation/SKILL.md)
- Pinned reference for Tanduna tasks: [Compute Commons validation skill](https://raw.githubusercontent.com/thepianistdirector/compute-commons/4a449b4f58b06a1925e6e663dd21027c3661547e/.agents/skills/compute-commons-validation/SKILL.md) and [Tanduna contribution protocol](https://raw.githubusercontent.com/thepianistdirector/context-harbor/a288bac1ff8bf87fe382ee6bf15ace4c0a090cbd/.agents/skills/tanduna-contribution/SKILL.md).

Accepted evidence matters more than generated volume: never self-certify unrun checks or substitute synthetic claims for measured hardware runs.

## 4. Boundaries & License

- Never commit credentials, private keys, tokens, or private network addresses.
- Label simulated runs, local-process tests, and physical GPU measurements distinctly.
- All contributions are submitted under [GNU AGPL-3.0](LICENSE) with attribution and third-party license records where applicable.
