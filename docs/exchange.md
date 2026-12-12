# Ask for a second opinion offline

Keep the original request on the operator's machine. Use Python 3.11+ and uv. This example deliberately leaves the data center out of the brief. The local reference, job requirements, permitted region labels and selected device profiles remain visible. Check the files before sharing them. Use fictional names and no private metadata.

```sh
uv run python -m compute_commons.pool.review export examples/school.json review-copy --include school campus server phone
uv run python -m compute_commons.pool.review preview examples/school.json review-copy --include school campus server phone
```

The first command needs a new directory. Open `brief.md`, `scenario.json` and `proposal.json`. Anyone with these files can propose a change without a service account, network or MCP. An agent can run `uv run python -m compute_commons.pool job.simulate review-copy/scenario.json`. Only return the proposal.

1. Try the initial selection. The phone breaches three rules. The preview refuses it even if other devices could cover the work.
2. Edit only `use` in the proposal to read `["school", "campus", "server"]`. Preview again. Check the predicted finish and removed devices. All devices left out of the brief remain outside the derived plan.
3. To save the reviewed subset, repeat preview with `--save-as alternative.json --confirm DIGEST`, substituting the printed digest. Only the human file tool can create this separate file. A digest identifies a proposal. It cannot authenticate its author.
4. A change to the source, including an unselected node, makes the proposal stale. Export a fresh directory and review the new comparison. For recovery, reopen the original. Neither export nor save overwrites existing files.

The program never calls a model or submits work on this path. The operator controls the source path and allowed device list locally. Do not run commands from a returned proposal or replace the trusted source with an agent’s copy.
