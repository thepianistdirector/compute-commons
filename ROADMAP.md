# A year in the lab queue

A lab can lend an idle machine, take it back and explain every turn in the queue. Two teams should be able to read the same receipt and agree on what ran, what had to restart and how much capacity each attempt reserved.

**Planning targets, December 2026 to November 2027.** Today [check-fit](README.md) evaluates files. Every outcome below needs its own evidence. The [worked example](docs/lab.md) defines the first comparison.

## Six demos for the first quarter

Tanduna publishes two foundation waves and six quarter waves. The first two dates pair foundation work with the corresponding quarter wave. All eight wave IDs remain distinct in the [plan](tanduna/quarter-plan.json). [Find a task and its prerequisites](docs/quests.md).

| Dates | Demo | Show the reviewer |
|---|---|---|
| 2026-12-08 – 2026-12-21 | Can either machine take this job? | Check four contrasting profiles, explain a refusal and compare the same synthetic work with and without queue delay. |
| 2026-12-22 – 2027-01-04 | Who controls the last slot? | Race two requests for one slot, enforce an overnight window and find an edited audit line. Cancel a bounded test job. |
| 2027-01-05 – 2027-01-18 | Can the lab trust the queue after a restart? | Join two test nodes, let one heartbeat lapse, restart the controller and compare the recovered reservations with the log. |
| 2027-01-19 – 2027-02-01 | What happens to a job when a node disappears? | Cancel a stream, reclaim a node and retry only eligible work. Reconcile both attempts and reject a late result. |
| 2027-02-02 – 2027-02-15 | Does the second team get a turn? | Run the two-team trace, force a retry inside the same trust zone and compare identical batches against one node. |
| 2027-02-16 – 2027-03-01 | Can another lab reproduce the run? | Install a clean package, finish the guided demo and explain a failure from help alone. Gate advanced experiments separately. |

Keep the release rehearsal separate from experiments in sharding, power sampling and training. Dates never override a missing prerequisite or physical evidence.

## Q1 · Dec 2026–Feb 2027 · Two teams, one surviving node

By March 1 a newcomer should be able to install 0.2 in 30 minutes and see who gets the next slot when a machine leaves.

- Join two approved nodes, reject an incompatible request, then run and cancel inference and a bounded batch. Start with stand-ins. Require separate owner-approved hardware evidence for the physical milestone.
- With equal weights and 100 queued A jobs, start all five B jobs before A’s 20th start. At 2 to 1, stay within five percentage points over 300 starts with both queues backlogged.
- Across 20 seeded losses, accept at most one result per job. Reconcile every attempt, including loss and cancellation.

## Q2 · Mar–May 2027 · An operator can explain a bad night

By May two pilot labs should be able to restore a ten-node queue and trace a failed job without losing its history.

- Restore a backup after an interrupted save. Compare every reservation, terminal state and usage total against the pre-crash log.
- Replay 50 forced reschedules with a restricted dataset. Permit zero placements outside its zone, including when no trusted node remains.

## Q3 · Jun–Aug 2027 · A training run can survive a handoff

By August a lab should be able to resume a verified adapter training checkpoint on mixed machines.

- Reject a corrupted checkpoint. Compare ten toy rounds with a single worker on the same steps and data, targeting final loss within 5%.
- Trial a 70B-class split only after a memory plan fits. Record time to first token, completion latency and failures against a feasible reference. Report when there is no valid baseline.

## Q4 · Sep–Nov 2027 · Two labs can settle the same ledger

By November partners should be able to lend a signed overnight window and revoke it before morning.

- Reconcile accepted, refused, cancelled and retried attempts across both ledgers with zero unexplained differences over a multi-week pilot.
- Have an independent operator time a fresh install, revoke access mid-run and show that no new placement follows revocation.

## 12 months

By December 2027, a lab can explain every retry in a mixed pool and reconcile an overnight loan with a partner.

- Target 10–50 machines and setup under ten minutes. Time fresh installs and report failed attempts.
- Compare one machine with the same workload on the pool, including queue time, failed attempts and slowdowns.

## 3 years

By 2029, a 30-person lab can run a week of inference, evaluations and fine-tuning on its own equipment.

- Reconstruct a week from receipts, including outages, declined requests and idle time.
- Test overnight lending across regional pools with signed agreements and revocation drills.

## 5 years

By 2031, institutions govern a commons of thousands of machines together.

- Reconcile capacity reports across dozens of institutions and publish disagreements.
- Require an independent annual review of trust boundaries before expanding shared access.
