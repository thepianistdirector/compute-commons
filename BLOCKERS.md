# Blockers

## December 11 · Check the current gates

The [public plan](https://tanduna.com/projects/compute-commons) now has 40 active tasks. The [local index](docs/quests.md) includes written dependencies missing from the public graph. Recheck claims and the execution base on Tanduna before starting. A local plan edit cannot change public dependencies.

The review workflow checks its own builder allowlist. An unlisted builder cannot pass by substituting another model name. Verify the actual CI runs and both independent approvals on the latest commit. Earlier exceptions do not apply.

## Earlier observations

## 2026-12-08 — `review-bound` gate never starts on `pull_request_target`
- **Blocked on:** every `pull_request_target` run of `.github/workflows/review-bound.yml` ends in `startup_failure` with no jobs, here and in sibling Tanduna OSS repos (lore-commons, wonder-relay, renewal-engine, drift-concord). The `issue_comment` path does run, so posting a verdict record still sets the status. Likely an account- or org-level Actions policy; changing repo or account settings is the owner's call.
- **Effect:** no automatic `review-bound` status on push; the root checks CI and verdict records by hand before merging (no branch protection on `main`).

## 2026-12-08 — Neon post-merge review of #13
- **Blocked on:** Gemini 4 Neon quota. Per owner rule `2026-12-08-global-neon-quota-outage-reviews-e09fe8`, #13 merged on GPT-6.2 Astra's APPROVE (head `08aaabe`) and green CI; Neon reviews the merged change after its reset.

## Historical · December 8 publication notes (superseded)
- **Blocked on:** the `tanduna` MCP creates task drafts but does not publish them. Publication needs a task plan bound to a project poll (proposal), a passing review, and approval of that poll option; opening a poll and approving it are the owner's calls.
- **State:** project story (vision and roadmap) saved on the Tanduna page; open quests `CC-Q02`–`CC-Q10` saved as unpublished task drafts mirroring `tanduna/quests.json`.
