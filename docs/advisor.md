# A local second opinion

Run `uv run python examples/advise.py`. Compare two objectives, then repeat the first with five synthetic observations of the campus slot. This advisor runs locally using the Python standard library. It has no language model, account, service route or automatic execution.

The school needs eight tiles within twenty seconds. Using the declared timings, the fastest simulated subset finishes in 15 seconds. Minimizing estimated energy selects three slots and finishes in 18. Check `excluded` before trusting the proposal. The phone is ineligible even if its history looks excellent.

## The decision rule

Use `assistant.suggest` with the same request and include list as [offline export](exchange.md). Choose `finish`, `energy` or `transfer`. Use an empty `history` for the declared model. For an adjusted estimate, supply comparable observations per selected node with integer `transfer_mib` and `work_s` excluding transfer. Do not mix kernels, input families or device configurations.

For nodes with at least three samples, a nearest-neighbor regressor takes the median work time of the three closest transfer sizes, breaking ties toward slower observations. It can raise the planning estimate. It cannot reduce the declared time or change any owner's limits. Input size is a weak predictor for some workloads. Samples may be biased. Check `learned` and `work_s` and retain the original comparison. No history is saved.

The advisor searches all eligible subsets containing the local reference, using earliest finish within each subset. It compares only on-time subsets. A null proposal means no qualifying subset under these rules. It searches up to nine selected devices, 256 independent tiles and 1,000 observations. This is a small simulation with no guarantee of global optimality across schedules.

Review the returned proposal against the original profile with `advice.preview`. The preview uses the operator's original declared times. Keep the adjusted forecast alongside it. Only an operator can save a derived file. No inference provider receives the data.
