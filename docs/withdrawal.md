# If the GPU owner takes the machine back

From the root of the checkout, pipe the two simulated ledgers into the replay consistency check.

```sh
uv run python examples/revoke.py | uv run python -m compute_commons.pool loan.verify -
uv run python examples/revoke.py | uv run python -c 'import json,sys; print(json.dumps(json.load(sys.stdin)["trial"]))' | uv run python -m compute_commons.pool loan.replay -
uv run pytest tests/test_loan.py
```

The [school](school.md) has eight tiles of 32 integers. Each tile computes a sum of squares with a fixed local function. The job returns the sum of all eight contributions once. No external code or workload runs.

At second 4 the accounting channel disconnects. Dispatch and result delivery still work. At second 7 the campus owner revokes its slot. Tile 3 discards partial progress and restarts on the data center. An unstarted booking moves to the school without incrementing its attempt number. No further work starts on campus. Completion at a boundary precedes withdrawal.

The simulation produces 5,559,680 once at second 18. A missing tile means no final result. At second 22 the receipt channel delivers events out of order and repeats one. The school recomputes transfer and energy estimates from event times and declared rates. Both sides should reconcile nine unique attempts, including the interrupted one. One identical duplicate is harmless. Delete a row or alter its cost and verification must report a difference even if both copies have the same edit.

Buffered rows drain in reverse order at reconnection before subsequent live entries. Both ledgers use one simulated trace. Agreement checks internal consistency only.

The ledger key combines loan, job fingerprint, tile and attempt. Compare only against a trusted original trial. The checker replays that trial and cannot authenticate its origin. A settled account can describe incomplete work. The timestamps and power figures are simulated. This experiment models a single interrupted accounting link, without durable workers, signatures or cross-site trust.

[Measure the cost of a local retry](recovery.md) with the same fixed arithmetic.
