# Compute Commons — Progress

*Last updated: 2026-12-08*

## Current State

- **Milestone:** W1 in progress — W1-T1 executable capability contract, admission evaluator, reference fixtures, and `compute-commons check-fit` CLI implemented in T2 (`CC-Q01`).
- **License verification:** `gh api repos/thepianistdirector/compute-commons/license --jq .license.spdx_id` confirmed `AGPL-3.0` on `main` without altering verbatim FSF license text.
- **Tracking issue:** [#1](https://github.com/thepianistdirector/compute-commons/issues/1)
- **Contributor quests:** 10 scoped quests published in [`tanduna/quests.json`](tanduna/quests.json) and mirrored to live GitHub Issues [`#3`–`#12`](https://github.com/thepianistdirector/compute-commons/issues?q=is%3Aissue+label%3Aquest) (superseding the initial planning draft in [`TASKS.md`](TASKS.md)).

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
