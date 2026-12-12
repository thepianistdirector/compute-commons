# Compute Commons — Agent & Maintainer Guide

## 12-Month Vision & Owner Decisions (2026-12-08)

- **Ambitious 12-month outcome:** Turn any research group, university lab, or small team's mismatched Apple Silicon Macs and Linux GPU boxes (LAN / Tailscale) into a sovereign, self-healing AI cloud in under 10 minutes — running 70B+ open-weight inference, high-throughput batch evaluation, and fault-tolerant multi-node fine-tuning (LoRA / low-bandwidth distributed training) with transparent placement, automatic owner preemption, honest metering, and optional cross-lab federation. *(owner: `2026-12-08-compute-commons-compute-commons-north-star-60445a`, `2026-12-08-compute-commons-compute-commons-ambition-direc-232855`)*
- **First users & contributors:** Research groups, university labs, and small teams operating owned heterogeneous hardware (Apple Silicon Macs + Linux GPU boxes). *(owner: `2026-12-08-compute-commons-compute-commons-first-users-d67c5c`)*
- **First functional release (Q1 / W1+W2):** A trusted local pool of 2+ heterogeneous nodes that registers capabilities, rejects incompatible jobs with clear causes before consuming resources, runs and cancels 1 inference model plus 1 bounded batch job, and benchmarks honestly against a single-machine baseline. *(owner: `2026-12-08-compute-commons-compute-commons-first-release-da3bcf`)*
- **Scope boundary:** Explicitly excludes consumer AI subscription/credential pooling and public paid marketplaces. Early exploration and prototyping of distributed training and fine-tuning IS in scope. *(owner: `2026-12-08-compute-commons-compute-commons-out-of-scope-e3f0d2`)*

## Stack & Layout

- **Language:** Python 3.11+ (`pyproject.toml`, `uv`, `pytest`, `ruff`). Core domain logic stays stdlib-first and dependency-light so researchers and contributors on macOS and Linux can clone, test, and extend cleanly.
- **Key paths:**
  - `ROADMAP.md`: Full 12-month quarterly arc (Q1–Q4 / W1–W6) with observable user outcomes.
  - `tanduna/quests.json`: Small, well-scoped contributor quests laddering up to the roadmap (mirrored to GitHub Issues labeled `quest`).
  - `src/compute_commons/`: Capability contract, admission engine, control plane, runtime adapters, benchmark harness, metering ledger, and CLI.
  - `tests/`: Automated pytest unit and live multi-node integration tests.
  - `scripts/validate_repo.py`: Repository metadata, license, and quest schema validator.
  - `.agents/skills/compute-commons-validation/SKILL.md`: Domain validation invariants.

## Verification & Workflow

- **CI runners:** This repository is public, so GitHub Actions uses GitHub's free hosted runners (`runs-on: ubuntu-latest`), not InstaBox (`owner: 2026-12-08-compute-commons-compute-commons-ci-runners-f5c704`). Run builds and tests in CI instead of on the Mac.
- Baseline validation: `python3 scripts/validate_repo.py`
- Code checks (once `pyproject.toml` lands in W1): `uv run ruff check . && uv run pytest`
- For current OpenAI builds and reviews, use exactly `gpt-6.3-astra` at high effort or higher. The model map only identifies families. Before integration, verify independent runtime evidence of the builder’s and reviewers’ effort for the current head. Missing evidence or effort below the required minimum blocks integration even if `review-bound` passes. The v2 consumer requires an owner attestation and separate runtime record digests. Preserve historical identities. Only the pinned [historical route](docs/review-bound.md#historical-group) can consume paired v1 records. A digest or a PR description grants no approval.
- Keep historical records and author IDs intact. Comments on closed PRs leave historical statuses untouched. Reopening a PR requires the full current checks. Do not replay old verdicts or edit historical PRs to satisfy a newer allowlist.
- Before launching any audit, run `node scripts/review_preflight.cjs PR BUILDER@high REVIEWER_A@high REVIEWER_B@high` from the trusted default branch using exact model IDs. Stop on any failure. Verify the [receipt path](docs/review-bound.md) and independent runtime records before recording an outcome.
- With Node.js 20 or newer, run `uv run pytest tests/test_review_models.py tests/test_review_consumer.py` to exercise the consumer and preflight offline.
- Every change lands via one focused branch + worktree + PR with a failing test first, cross-family review (`review-bound` against `.github/review-models.json`), and green CI.
- Never commit secrets, credentials, or private host addresses. Preserve verbatim `LICENSE` (`AGPL-3.0`).
