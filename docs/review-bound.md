# Bind evidence to one pull request

The CI workflow tests proposed code. A separate default-branch workflow reacts to completed pull request CI runs and to comments on pull requests. It checks out the trusted default branch without persisting credentials. It never loads candidate scripts, policy files, artifacts or PR descriptions. It reads the live head and target branch, computes their merge base through GitHub and writes the review status only on the corresponding open head. A closed PR keeps its historical status. Reopening runs the ordinary CI and review checks again.

## Stop before spending review time

From a trusted checkout of the current default branch, the repository owner runs this read-only check with Node.js 20+ and the existing GitHub CLI session. Substitute the PR number and exact builder and reviewer model IDs.

```sh
node scripts/review_preflight.cjs PR BUILDER REVIEWER_A REVIEWER_B
```

Require exit zero and retain the returned binding. This checks the installed files, active workflow, eligible model families, owner account and a completed GitHub Actions run that wrote a blocking status awaiting an owner receipt for this precise PR, head, target and merge base. That status is expected before evidence exists. An existing decision, missing consumer, different target, missing owner access or unsupported model stops the preflight. A policy draft cannot install itself. Do not launch an audit to repair a missing receipt path. Confirm the binding again before integration, especially after a target branch moves.

## Owner record

Only the repository owner may attest evidence. Verify the original runtime records, author, effort, independent review reports and test logs privately. Retain the originals for comparison with the digests. GitHub authenticates the publisher through the numeric owner ID and login. The workflow validates the attestation and its structure. It cannot determine a provider's runtime effort from a model name or independently retrieve private execution records.

Use one owner issue comment per head on that PR. Begin with the literal marker `<!-- review-bound v2 -->` followed by a single JSON object, without Markdown fences. Correct the existing record in place. Missing, duplicate, changed or malformed current records cannot authorize a pass. Earlier v1 records and earlier model attributions stay intact. Never post private reports, filenames containing personal details, credentials or session links.

| Field | Required evidence |
|---|---|
| `repository`, `pr`, `head_sha`, `base_ref`, `target_sha`, `merge_base_sha` | The exact preflight binding. Use full lowercase Git object IDs and a numeric PR number. |
| `mode` | `REVIEWED` or `BUILDER_FIXED`. |
| `runtime_verified` | Boolean true only after the owner has independently checked the original runtime evidence. |
| `builder` | An actor record for the actual builder. |
| `approvals` | Two independent actor records with the matching `author_model`, `head_sha`, `merge_base_sha`, numeric `round` from 1 through 3 and `verdict` equal to `APPROVE`. Each must come from a different family outside the builder’s family. |

Each actor record includes an exact current allowlisted `model`, verified `effort` of `high` or `xhigh`, and a unique `run_sha256` of the original runtime evidence for that role and revision. Use lowercase 64-digit SHA-256 hex for every digest. A declared medium variant cannot qualify. An ID, a digest alone or a technical summary in the PR body cannot grant approval.

## Final correction after three rounds

For `BUILDER_FIXED`, preserve the original outcomes. Supply both arrays below. Record only evidence that exists. Keep missing rounds or unresolved findings pending. Never add a fourth audit or turn a supplementary result into an approval.

- `rounds` contains exactly three entries in order, each with numeric `round`, `author_model`, reviewed `head_sha`, `target_sha`, `merge_base_sha`, distinct `evidence_sha256` of the round record and a `findings` array of stable issue identifiers. Record every adverse result, including missing evidence. A repeated finding refers to its last occurrence. Consecutive reviews may inspect the same commit. GitHub must confirm the recorded bases, ancestry and a subsequent corrected head.
- Each round includes a `technical` actor from another family with the original `verdict` of `APPROVE`, `CHANGES` or `NEEDS_EVIDENCE`, and a `supplementary` actor with `CLEAR`, `FINDINGS` or `UNVERIFIED`. Supplementary work earns no approval credit.
- `corrections` contains exactly one entry per distinct `finding`, a short factual `correction`, and `before` and `after` records. Each contains `head_sha`, the same reproducible `command`, a distinct `log_sha256` and `result`. Require `FAIL` on the affected reviewed revision and `PASS` on the corrected current head. Commands are data only.

With an empty `approvals` array a complete correction produces the step output `BUILDER_FIXED` and a blocking review status. Only two genuine independent approvals on the current revision can make that status successful. The consumer does not post a native GitHub review, merge code, replace CI or grant quest credit.
