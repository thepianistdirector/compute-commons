# Can the school finish on time?

A teacher has eight independent pieces of a calculation and a twenty-second deadline. Test the decision with Python 3.11+ and uv at the checkout root.

```sh
uv run python -m compute_commons.pool capacity.inspect examples/school.json
uv run python -m compute_commons.pool job.simulate examples/school.json
uv run python -m compute_commons.pool allocation.propose examples/school.json
uv run pytest tests/test_pool_plan.py
```

Pass the same object to `compute_commons.pool.operate(operation, request)`. Each operation returns JSON-compatible data. Nothing is scheduled on a host. All rates and times below are fixture inputs or simulation outputs.

| Choice | Finish including wait | Explanation |
|---|---:|---|
| School CPU | 48 s | Eight pieces take six seconds each. |
| Fastest single host | 34 s | The data center queues for ten seconds and takes three seconds per piece. |
| Pool | 15 s | The CPU, GPU, high-memory server and data center work in parallel. |

The planner prefers local work if it meets the deadline, then the fastest single host, then the pool. Otherwise it recommends deferral. A partial schedule has no finish time. The phone owner opted in but a low battery, high temperature and metered link each rule it out. Try changing only the deadline to 40 in a copy. The queued single host now qualifies. Set `partitionable` to false with the original deadline and the recommendation becomes deferral.

## Interpret the resource graph

Each node offers one serial slot between ready and stop times. RAM is local to one host. A GPU profile declares one device’s VRAM. A GPU-only job requires that kind. Portable work can run on either. Every part must fit the memory and disk limits, approved region, owner window and remaining energy. Phones require at least 40% charge, temperature below 40 °C and an unmetered connection in this example policy.

A remote part transfers 20 MiB in total, rounded up to whole seconds at the stated rate. The planner assigns the earliest available finish for equal independent parts with dedicated links. The fixture transfers 120 MiB across six remote attempts. Nine link-seconds can overlap. Estimated joules equal declared watts times occupied seconds, including transfer. No shared bottleneck, contention, measured energy or billing is modeled. Keep a separate baseline for real machines.
