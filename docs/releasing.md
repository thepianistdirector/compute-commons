# Rehearse a package build

This checklist ends with an inspected artifact. It creates no tag, package registry release or deployment.

| Who | Action | Evidence |
|---|---|---|
| Maintainer | Record the branch, full commit SHA and version in pyproject.toml. Keep 0.2 marked unreleased until a separate release decision. | Commit link and version |
| Reviewer | Follow every changelog PR link. Confirm each merged into main and is included in this commit. The test checks link syntax only. | PR numbers and merge SHAs |
| Maintainer | Run the checks below. Confirm the new environment installs the wheel without an index and the CLI selects the sample Mac. | Full output and Python version |
| Maintainer | Once the manual workflow exists on the default branch, select Package rehearsal in Actions and choose the candidate branch for workflow_dispatch. | Run URL, head SHA and artifact name |
| Reviewer | Download the artifact within one day. In the extracted directory run `sha256sum -c SHA256SUMS`. Match the version and commit against the recorded run. | Both filenames and digest checks |
| Reviewer | Stop on missing evidence, an expired artifact, a changed commit or a failed check. Record any gap in the review. | Review on the exact commit |

```sh
uv run pytest tests/test_packaging.py
uv run pytest tests/test_changelog.py
uv run ruff check .
uv run pytest
python3 scripts/validate_repo.py
```

A local build is useful before the workflow reaches main. Record the missing dispatch separately. Repeat independent review and CI after any change.

## Separate release decisions

The maintainer proposes a version bump and moves reviewed Unreleased items under the dated version in a separate PR. The reviewer repeats the wheel smoke test and verifies the changelog before any tag decision. An independently authorized maintainer can later tag the verified SHA. A `v*` tag repeats the build and artifact checks only. A release announcement and any manual PyPI publication require their own authorization and a recorded artifact digest. Neither is part of this rehearsal.
