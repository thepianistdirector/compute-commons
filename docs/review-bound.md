# Bind evidence to one pull request

The CI workflow tests proposed code. A separate default-branch workflow reacts to completed pull request CI runs, metadata edit notifications and PR comments. The edit notifier has no permissions and checks out nothing. The reader checks out the event’s immutable default-branch SHA without persisting credentials and confirms that SHA is still current. It never loads candidate scripts, policy files or artifacts. It reads the description for identity consistency and its exact digest only. It reads the live head and target branch, computes their merge base through GitHub and writes the review status only on the corresponding open head. A closed PR keeps its historical status. Reopening runs the ordinary CI and review checks again.

## Stop before spending review time

From a trusted checkout of the current default branch, the repository owner runs this read-only check with Node.js 20+ and the existing GitHub CLI session. Substitute the PR number and exact builder and reviewer model IDs.

```sh
node scripts/review_preflight.cjs PR BUILDER@high REVIEWER_A@high REVIEWER_B@high
```

Use the actual effort, either `high` or `xhigh`. Require one exact `Built-by:` line and one `Built-by-effort:` line in a model-authored description. The only current OpenAI identity is `gpt-6.3-astra`. Historical `gpt-6.2-astra` is retained for attribution only. For an undeclared human contributor other than the owner, pass `external` as the first argument after the PR number. Both reviewers still need distinct eligible families and explicit effort.

Require exit zero and retain the returned binding. This checks the installed files, active workflow, eligible model families, owner account and a completed GitHub Actions run that wrote a blocking status awaiting an owner receipt for this precise PR, head, target and merge base. That status is expected before evidence exists. An existing decision, missing consumer, different target, missing owner access or unsupported model stops the preflight. A policy draft cannot install itself. Do not launch an audit to repair a missing receipt path. Confirm the binding again before integration, especially after a target branch moves.

## Owner record

Only the repository owner may attest evidence. Verify the original runtime records, author, effort, independent review reports and test logs privately. Retain the originals for comparison with the digests. GitHub authenticates the publisher through the numeric owner ID and login. The workflow validates the attestation and its structure. It cannot determine a provider's runtime effort from a model name or independently retrieve private execution records.

For ordinary evidence use one owner issue comment per head on that PR. Begin with the literal marker `<!-- review-bound v2 -->` followed by a single JSON object, without Markdown fences. Keep the original comment unedited. Never remove an objection. A later marked owner objection blocks the earlier result. Stop on disputed evidence. Missing, duplicate, changed or malformed current records cannot authorize a pass. Preserve earlier v1 records and model attributions. Reject duplicate JSON keys. Never post private reports, filenames containing personal details, credentials or session links.

| Field | Required evidence |
|---|---|
| `repository`, `pr`, `head_sha`, `base_ref`, `target_sha`, `merge_base_sha`, `pr_body_sha256` | The exact preflight binding, including the SHA-256 of the full UTF-8 description returned by GitHub, without trimming. Use full lowercase Git object IDs and a numeric PR number. |
| `mode` | `REVIEWED` or `BUILDER_FIXED`. |
| `runtime_verified` | Boolean true only after the owner has independently checked the original runtime evidence. |
| `builder` | An actor record for the actual builder. An external human instead uses `model` equal to `external` and a distinct attribution `run_sha256`, without model effort. |
| `approvals` | Two independent actor records with the matching `author_model`, `head_sha`, `merge_base_sha`, numeric `round` from 1 through 3 and `verdict` equal to `APPROVE`. Each must come from a different family outside the builder’s family. |

Each model actor record includes an exact current allowlisted `model`, verified `effort` of `high` or `xhigh`, and a unique `run_sha256` of the original runtime evidence for that role and revision. Use lowercase 64-digit SHA-256 hex for every digest. A declared medium variant cannot qualify. An ID, a digest alone or a technical summary in the PR body cannot grant approval.

## Final correction after three rounds

For `BUILDER_FIXED`, preserve the original outcomes. Supply both arrays below. Record only evidence that exists. Keep missing rounds or unresolved findings pending. Never add a fourth audit or turn a supplementary result into an approval.

- `rounds` contains exactly three entries in order, each with numeric `round`, `author_model`, reviewed `head_sha`, `target_sha`, `merge_base_sha`, distinct `evidence_sha256` of the round record and a `findings` array of stable issue identifiers. Record every adverse result, including missing evidence. A repeated finding refers to its last occurrence. Consecutive reviews may inspect the same commit. GitHub must confirm the recorded bases, ancestry and a subsequent corrected head.
- Each round includes a `technical` actor from another family with the original `verdict` of `APPROVE`, `CHANGES` or `NEEDS_EVIDENCE`, and a `supplementary` actor with `CLEAR`, `FINDINGS` or `UNVERIFIED`. Supplementary work earns no approval credit.
- `corrections` contains exactly one entry per distinct `finding`, a short factual `correction`, and `before` and `after` records. Each contains `head_sha`, the same reproducible `command`, a distinct `log_sha256` and `result`. Require `FAIL` on the affected reviewed revision and `PASS` on the corrected current head. Commands are data only.

For ordinary v2 evidence, with an empty `approvals` array a complete correction produces the step output `BUILDER_FIXED` and a blocking review status. Only two genuine independent approvals on the current revision can make that status successful. The consumer does not post a native GitHub review, merge code, replace CI or grant quest credit.

## Historical group

The [reference contract](https://github.com/thepianistdirector/build-commons/blob/83ac4e327a241276479d77bacda5b25272d54f85/.github/review-bound.md) covers a single documented Neon quota interruption. The trusted registry pins eight unchanged candidates (#22–24 and #26–30) and one corrected candidate (#21). The policy draft #34 is excluded. An empty archive disables this path. Ordinary v2 checks still apply to new work.

Only the owner can attest the original private records after checking each PR’s actual verdicts, efforts, report hashes, finding IDs and supporting logs. Keep the originals private. The consumer cannot infer missing facts from a hash. Use the historical path only for the exact owner-authored Astra candidate in this repository. Wait for the target to settle. Recheck the candidate, target, merge base, body and CI before integration.

Use separate, unedited PR conversation comments beginning with `<!-- review-bound v1 -->` and exactly one fenced `json` object. Use GitHub comment IDs as numbers. The entire sequence of marked owner comments must match, including chronology. Missing or extra records, edits, revocations between results, and later objections block the exception.

1. Bind every record to the exact current `pr_body_sha256` (including whitespace), `author_model`, `author_effort`, pinned PR `evidence_sha256` and `base_sha` (the merge base). Use the relevant `head_sha` and numeric `round`. A shared provider receipt never replaces the PR digest.
2. For each required round, supply the technical result first and the supplementary result second. Each includes `reviewer_model`, `effort`, `review_id` (the full pinned provider digest for that round and role), `verdict` and `findings` (stable IDs). A clean result has an empty array. The technical model is `claude-opus-5-5`. The supplementary model is `gpt-6.3-astra`. Its result never counts as an independent approval.
3. The final owner record uses round 3, the candidate head, `mode` equal to `neon-quota-outage`, `repo`, numeric `pull_number`, live `target_sha`, `quota_evidence_sha256`, `runtime_verified` equal to true and a distinct original `builder_run_sha256`. Omit `reviewer_model`. For an unchanged candidate only the final APPROVE and CLEAR pair qualifies. Set `kind` to `grouped_review`, `verdict` to `RECORDED` and reference those two comments as `technical` and `supplementary`.

For #21, retain all six original results in order. The pairs are CHANGES/FINDINGS, NEEDS_EVIDENCE/FINDINGS and APPROVE/FINDINGS. The final record uses `kind` equal to `builder_correction` and `verdict` equal to `BUILDER_FIXED`. Include the following evidence.

- Three ordered `rounds`, each with `round`, reviewed `head_sha`, `base_sha`, and numeric `technical` and `supplementary` comment IDs. GitHub must confirm each merge base and the ancestry.
- One entry in `fixes` for each distinct finding. Include `id`, factual `finding`, `correction`, `test` and the structured v2 `before` and `after` objects described above. Both commands must equal `test`. Use the last affected revision and the corrected candidate.
- The sole `reviewed_parent`, a nonempty `checks` summary and `check_run_id` (the numeric GitHub Actions workflow run ID). The repository’s `.github/workflows/ci.yml` must have succeeded on a pull request event for this PR and this corrected head.

## Target changes and withdrawn evidence

A push to main completes CI. A push to another branch runs the permissionless metadata notifier. The trusted default-branch reader uses those completion signals to recheck open PRs targeting the branch. A parent PR run also wakes its dependents. The reader fetches the current target and merge base even when the candidate is unchanged. A changed target invalidates the old binding. Neither the push nor a run result grants approval.

An hourly check covers missed events and branches that predate the notifier. It can invalidate an existing success. It never grants approval or republishes an unchanged success. Actions delivery is asynchronous. Verify the live binding again before integration.

For each PR and head, the reader uses the existing `review-bound` status history only to block acceptance. Its status description retains the number and SHA-256 digest of the ordered marked owner comments, including IDs, timestamps and exact bodies. A new comment may extend this sequence. An edited or missing record invalidates the earlier result, even if an objection disappeared before a later run. An owner deletion or edit that removes a marker also leaves an explicit revocation in the same status context. A fresh head still needs its own evidence. Historical statuses cannot grant a vote. If the history cannot be checked, verification fails.

Only the live, open head receives a decision. CI, independent evidence outside this archive, Gauntlet and integration checks remain separate.
