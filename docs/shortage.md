# Does reserving a share help the school?

```sh
uv run python examples/shortage.py | uv run python -m compute_commons.pool regional.drill -
uv run pytest tests/test_regional.py
```

The simulation compares 28 daily [loan replays](withdrawal.md) under two policies. Each day starts with fresh owner budgets. Other borrowers request 30,000 J of the modeled allowance per eligible lender before the school arrives. One policy reserves nothing. The other protects up to 1,800 J per lender for the school. The local machine is exempt. Northern lenders are unavailable every seventh day.

For each day, check the fastest single machine and shared finish under identical competing demand and withdrawal times. A tile finishing at withdrawal counts in both cases. A newly feasible day meets the deadline when even the best individual slot in that scenario would miss it. Every day has a distinct loan ID. Both simulated ledgers must verify even on late days. Each comparison checks consistency against the same trace. Independent custody remains untested.

| Fixture result | No protection | Protected |
|---|---:|---:|
| On-time days | 0 | 24 |
| Days with matching ledgers | 28 | 28 |
| New starts on a revoked loan after withdrawal | 0 | 0 |
| Other eligible demand deferred by the reservation | 0 J | 136,800 J |
| Protected allowance left unused | 0 J | 68,800 J |

On a shortage day the shared plan needs 24 seconds against a 20-second deadline. An operator should examine both unused protection and deferred demand before choosing a quota. The model does not release unused protection within a day. It assigns energy budgets, never money. Competing demand is an input, so deferred joules cannot establish how long anyone waited. These figures describe repeated synthetic traces. There are no physical hosts, signed contracts or independent institutions in this experiment.
