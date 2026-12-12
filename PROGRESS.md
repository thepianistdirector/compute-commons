# Compute Commons progress

## December 12, 2026 · simulation drafts

Eight related drafts build on commit 00b8bbc. [The school walkthrough](docs/international.md) covers seven of them, from planning and receipts to offline review, local advice, shared interfaces, the browser and a quota comparison. The [eighth draft](https://github.com/thepianistdirector/compute-commons/pull/33) times a fixed CPU exercise on one computer. It restarts the interrupted piece and withholds a partial result if retries are disabled. The simulation and local timings do not establish distributed performance. These proposals leave published quests and claims unchanged.

## December 11, 2026 · main at 00b8bbc

[PR #13](https://github.com/thepianistdirector/compute-commons/pull/13) delivered CC-Q01. Its two sample nodes and three jobs support file-based admission. The baseline suite passed 20 tests. That revision contained no worker, benchmark or queue. The [tracker](https://github.com/thepianistdirector/compute-commons/issues/1) and initial issues record intent.

The December 11 snapshot recorded **0 of 40 complete**. CC-Q01 sits outside that denominator. At that inspection all 40 were READY with no public claim. Later changes include new revisions of CC-Q06 and CC-Q66 and a claim on CC-Q80. Check again before starting.

- The foundation publication retains CC-Q02–05. Its planning base is 753972b. The next four main commits left product code unchanged.
- The second-generation quarter publication has 36 active tasks pinned to 00b8bbc. The [index](docs/quests.md) includes 16 prerequisites missing from structured links across 15 tasks. CC-Q74 and CC-Q75 both require merged CC-Q05. Only 02, 03, 04, 65 and 80 have no outstanding written dependencies.
- The retired publication contains 53 cancellations. CC-Q42, 46, 47 and 59 have replacement IDs under the same short names. Use the [task ID map](tanduna/quests.json). CC-Q07 remains an older proposal overlapping 72 and 78. CC-Q06, 08, 09 and 10 now have quarter contracts.
- Reuse work from [the closed benchmark draft](https://github.com/thepianistdirector/compute-commons/pull/14) and [the registry branch](https://github.com/thepianistdirector/compute-commons/tree/task/T4-w2-control-plane) only after checking the live scope.

## Historical notes from December 8

The original plan below predates the replacement publication. Use the current index above for new work.

### December 8 snapshot

- **Milestone:** W1 in progress. W1-T1 (`CC-Q01`) is merged: executable capability contract, fail-closed loaders, admission evaluator, reference fixtures and `compute-commons check-fit` CLI ([#13](https://github.com/thepianistdirector/compute-commons/pull/13), `a2825e0`).
- **Maintainer work (2026-12-08):** the owner's depth rule replaced 'one crucial task': a readable 3-month, 12-month, 3-year and 5-year roadmap and the whole quarter published as quests; maintainers then stop and let contributors pick quests. Unreviewed starting points stay on branches `task/T3-w1-baseline-benchmark` (closed PR #14, quest `CC-Q03`) and `task/T4-w2-control-plane` (quest `CC-Q04`).
- **License verification:** `gh api repos/thepianistdirector/compute-commons/license --jq .license.spdx_id` returns `AGPL-3.0`.
- **Tracking issue:** [#1](https://github.com/thepianistdirector/compute-commons/issues/1)
- **Contributor quests:** 63 quests in [`tanduna/quests.json`](tanduna/quests.json): `CC-Q01` done; the Q1 quarter (Dec 8, 2026 - Mar 1, 2027) is planned as six two-week waves holding `CC-Q02`-`CC-Q05` (published in the wave-1 plan `tpub_9890b3667bfe1dd8f7074c348e3ec49b`) and `CC-Q11`-`CC-Q63` (the quarter plan on [Tanduna](https://tanduna.com/projects/compute-commons)); `CC-Q06`-`CC-Q10` are later-quarter drafts. GitHub Issues [`#3`-`#12`](https://github.com/thepianistdirector/compute-commons/issues?q=is%3Aissue+label%3Aquest) mirror the first ten.
- **Project images:** cover and three illustrations in [`docs/assets/tanduna/`](docs/assets/tanduna/IMAGES.md), made with Codex image generation.

## Milestone Checklist

- [x] Owner alignment interview recorded (`north-star`, `first-users`, `first-release-proof`, `out-of-scope`)
- [x] Contributor-ready docs, quests catalog, repo validator, and CI workflow (T1, PR #2)
- [x] W1-T1: Executable device/workload capability contract & admission evaluator (T2, `CC-Q01`)
- [ ] W1-T2: Reproducible baseline performance benchmark harness (T3, `CC-Q03`)
- [ ] W2-T1: Authenticated node registry & bounded admission control plane (T4, `CC-Q04`)
- [ ] W2-T2: Inference & bounded batch runtime adapters with cancellation (T5, `CC-Q05`)
- [ ] W3-T1/T2: Node-loss recovery semantics & honest resource metering ledger (T6, `CC-Q06`/`CC-Q07`)

## Merged PRs

| PR | Summary | Merge SHA |
|---|---|---|
| [#2](https://github.com/thepianistdirector/compute-commons/pull/2) | Contributor-ready 12-month roadmap, quests, docs, validator, and CI | `0b20e31` |
| [#13](https://github.com/thepianistdirector/compute-commons/pull/13) | W1-T1 capability contract, admission engine, `check-fit` CLI (`CC-Q01`) | `a2825e0` |
