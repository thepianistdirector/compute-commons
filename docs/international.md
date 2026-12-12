# A school needs an answer before class

A teacher needs the sum of the squares of 0 through 255. Split the numbers into eight independent tiles of 32. Each tile has to fit on one device. A job that cannot split must fit entirely on one machine. Adding RAM across hosts would give the teacher a false promise.

## Read the simulation

This is a worked example of the [proposed school simulator](https://github.com/thepianistdirector/compute-commons/pull/32). For a command available without the simulator, use the [file-based quickstart](../README.md). The remaining commands and exercises apply only to a reviewed checkout containing the pool module and the school, revoke and shortage examples. With Python 3.11+ and uv, run from that checkout’s root.

```sh
uv run python -m compute_commons.pool allocation.propose examples/school.json
uv run python examples/revoke.py | uv run python -m compute_commons.pool loan.verify -
uv run python examples/shortage.py | uv run python -m compute_commons.pool regional.drill -
```

The school CPU needs 48 seconds. The data center queues for 10 and needs another 24, including transfer. Neither meets the 20-second deadline. The simulated CPU, GPU, high-memory server and data center together finish in 15. Six remote tiles move 120 MiB over nine link-seconds. Links can overlap. Slower remote links can push the pool past its deadline. The planner can still use the local slot, so this exercise cannot demonstrate a slowdown against feasible local execution. Declared watts times occupied seconds give an energy estimate. No physical efficiency follows from these inputs.

At second 4 the receipt channel disconnects. Dispatch and results still flow. At second 7 the campus takes its GPU back. Tile 3 restarts from zero on the data center. At second 18 the school gets **5,559,680 once**. Run `uv run python examples/revoke.py` to see the nine attempts. At second 22 a duplicate arrives. The school recalculates the charges. Verification expects `settled: true`. An identical replay is harmless. Delete an attempt and the accounts disagree. Both ledgers live in the same simulation. Real settlement needs independent custody and trusted inputs.

Every seventh day, northern lenders disappear. With 1,800 estimated joules protected per eligible lender, this trace meets 24 of 28 deadlines. Without protection it meets none. Check deferred demand and unused protection alongside those four misses. Budgets reset daily. These numbers depend on the chosen competing demand.

## Ask for advice and correct it

Run `uv run python -m compute_commons.pool.workbench` and open the printed loopback address on the same trusted computer. Compare the fastest plan with the energy objective. The local advisor can adjust estimates from nearby examples. It cannot relax owner policy. Review the selected profiles before saving a brief. In a copy of its proposal, include the phone. Preview the refusal. Remove the phone, inspect the change and apply the correction. If the source changed, export a fresh brief. Reset restores the sample. Stop the server with Ctrl+C.

The [file workflow](https://github.com/thepianistdirector/compute-commons/pull/28) exports selected profiles, editable JSON and Markdown. A second person or an agent can work offline without MCP. Only return a proposal. Keep the source, confirmation and any client sign-in with the operator. The [local advisor](https://github.com/thepianistdirector/compute-commons/pull/29) uses a small nearest-neighbor model. No remote inference or paid access is required. The [CLI, Python module, local API and MCP](https://github.com/thepianistdirector/compute-commons/pull/30) call the same analysis functions. Client compatibility needs separate testing.

## Six review exercises

Use the simulator checkout described above. Each exercise stands alone. Add one failing example in the named suite, keep changes in the simulation and run the given command. The links to the [published tasks](quests.md) identify future integration points. Keep their existing prerequisites and scopes.

### 1 · Find when transfers cost the school its deadline

In [planning](https://github.com/thepianistdirector/compute-commons/pull/26), lower the remote transfer rates to 1 MiB/s. Compare the same eight tiles with the local baseline. Expect 32 seconds for the pool versus 48 locally. Both miss the deadline and the recommendation is `defer`. Restore the rates and require a pool recommendation. Use `uv run pytest tests/test_pool_plan.py`. CC-Q02 and CC-Q03 cover profiles and baseline measurements. Exclude device discovery.

### 2 · Enforce an owner's time and energy limits

Copy the campus profile. End its offer one second before a tile would finish, then lower the energy allowance below one tile. Check each boundary separately and require zero overruns. Use `uv run pytest tests/test_pool_plan.py`. CC-Q04 and CC-Q68 handle reservations and windows. Exclude real reservations.

### 3 · Explain the phone refusal

In the [browser exercise](https://github.com/thepianistdirector/compute-commons/pull/31), start with the phone selected. Inspect charge, heat and metering. Correct two constraints in a test profile. The third must still block placement despite favorable advisor history. Use `uv run pytest tests/test_advisor.py tests/test_exchange.py`. CC-Q67 and CC-Q70 cover diagnostics. Exclude live telemetry.

### 4 · Retry only safe work

Start with the [interrupted loan](https://github.com/thepianistdirector/compute-commons/pull/27). Shorten the surviving windows so the interrupted tile cannot restart. Require no final result, then restore the windows and require one completion. Use `uv run pytest tests/test_loan.py`. CC-Q06 depends on the controller and accounting work. Exclude lease or checkpoint claims.

### 5 · Keep a reclaimed machine out

Move the withdrawal to the exact start of a campus tile. Require no campus start at or after withdrawal and no charge for an unstarted attempt. Then compare the protected quota with zero protection. Use `uv run pytest tests/test_loan.py tests/test_regional.py`. CC-Q77 and CC-Q87 cover withdrawal and queue fairness. A school quota alone cannot prove fair ordering.

### 6 · Resolve a disputed receipt

Copy the school and owner ledgers. Alter the same energy amount on both, then replay against the original trial. Require a mismatch on each side. Restore the rows and compare time, transfers and energy including the failed attempt. Use `uv run pytest tests/test_loan.py tests/test_transports.py`. CC-Q72 and CC-Q78 supply audit and usage records. Exclude signatures, money and live federation.
