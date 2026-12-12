# Choose a contribution

The first column groups six demo dates. Read dependencies as CC-Q numbers, including prerequisites in the written acceptance workflow. A dash means no preceding active quest. Check the linked revision and [open PRs](https://github.com/thepianistdirector/compute-commons/pulls) before starting.

Each link opens the public task. Find the same key in the [review cards](../tanduna/quests.json) for scope, exclusions, acceptance checks, commands and manual evidence. These are planned checks. Many paths and commands only exist after implementation. Each row is a separate review.

For related simulator tests, use the [six school exercises](international.md). A passing exercise leaves every published task and its review requirements intact.

## Which evidence counts?

- **Timing (CC-Q03)** measures local CPU stubs. The draft replay illustrates who starts next.
- **Fairness (CC-Q87)** checks B’s wait and weighted starts on a simulated clock. Preserve recent usage across a controller restart.
- **Recovery (CC-Q06)** requires worker interruption traces, including a rejected late result and a job that cannot retry. Report detection time against the lease plus one heartbeat.
- **Two-lab reconciliation (Q4)** needs audit events (CC-Q72), withdrawal (CC-Q77), attempt records (CC-Q06) and usage (CC-Q78). These are inputs. No current quest covers the disconnected loan and independent ledger comparison.

| Demo | Task | Outcome | Needs | First check |
|---|---|---|---|---|
| 1 | [CC-Q02](https://tanduna.com/projects/compute-commons/quests/tsk_e75adf4be3d3cbea8b1f5575ce370afb) | Find a home for a batch on four different machines | — | Load a fourth node and assert a memory refusal as well as a successful batch. |
| 1 | [CC-Q03](https://tanduna.com/projects/compute-commons/quests/tsk_5c10e50caaf33433fac36052cb923bee) | Find out when queueing erases a gain | — | Compare identical payloads with a delay only before pool dispatch. |
| 2 | [CC-Q04](https://tanduna.com/projects/compute-commons/quests/tsk_d88a4b7216ab8f508fef939f76a24048) | Reserve the last slot exactly once | — | Race two submissions for one slot and inspect the losing decision. |
| 2 | [CC-Q05](https://tanduna.com/projects/compute-commons/quests/tsk_4c9fe7e0b882a9eb7d79d33028762303) | Cancel an inference request and a bounded batch | 04 | Cancel a running test job and check the last child exits. |
| 1 | [CC-Q65](https://tanduna.com/projects/compute-commons/quests/tsk_2d986ce4efb00800b066baa37bbd678b) | Read one machine without guessing its memory | — | Parse a recorded dual-GPU sample and reject a malformed line. |
| 2 | [CC-Q64](https://tanduna.com/projects/compute-commons/quests/tsk_4a461ed740270135547736cacb365b70) | Turn probe results into a usable node file | 65, 03 | Load recorded runtimes and round-trip the resulting node through the loader. |
| 2 | [CC-Q66](https://tanduna.com/projects/compute-commons/quests/tsk_edf1fa779ecd6221653a7eaed42214ac) | Point to the exact error in a job file | 64 | Break min_memory_gib and check path, expected type and line. Also cover the published memory_gb example as a wrong key. |
| 2 | [CC-Q68](https://tanduna.com/projects/compute-commons/quests/tsk_8f6d5443cbcefb3bb9d52bac6125c65e) | Respect an overnight sharing window | 66, 64 | Try just before and inside a window that crosses midnight. Cover the published license code and preserve model_license_disallowed compatibility. |
| 2 | [CC-Q67](https://tanduna.com/projects/compute-commons/quests/tsk_68e6a1c7cbe6f8db5a16cdf9a5f71f65) | Explain a refusal to the person who can fix it | 64, 68 | Render a memory shortfall with available and required GiB. |
| 2 | [CC-Q72](https://tanduna.com/projects/compute-commons/quests/tsk_b2a92506884ddf7176f4b3c0effd9482) | Find the first broken audit entry | 64 | Alter the middle of a three-entry chain and verify the line number. |
| 3 | [CC-Q69](https://tanduna.com/projects/compute-commons/quests/tsk_150a413e585fe3b1c06f868832ea86bc) | Join an approved node without exposing its token | 64, 04 | Reject a readable-by-others token file before contacting a test server. |
| 3 | [CC-Q70](https://tanduna.com/projects/compute-commons/quests/tsk_a2e9334ba3bf962446447088d4e586b2) | Show why an idle node is unavailable | 64, 04 | Advance a fake heartbeat clock while watching three nodes. |
| 3 | [CC-Q71](https://tanduna.com/projects/compute-commons/quests/tsk_814e0d609d00034f286b9b96773697a1) | Restore the queue after an interrupted save | 72, 05 | Interrupt a snapshot write and reload the previous valid state. |
| 3 | [CC-Q74](https://tanduna.com/projects/compute-commons/quests/tsk_2a4a64e3dc5a638af733403f6c2c7b62) | Stop a batch at its limit and account for results | 05 | Exceed the output limit with a fixed local test helper and inspect teardown. |
| 3 | [CC-Q85](https://tanduna.com/projects/compute-commons/quests/tsk_7cd69bd8f99d4e10c3f7abab3a1decb7) | Reuse only verified models within a disk budget | 64, 68, 67 | Serve the same bytes twice from a stub and count requests. |
| 4 | [CC-Q75](https://tanduna.com/projects/compute-commons/quests/tsk_e83a91dcff11768835c1f553a721ced2) | Stream and stop an answer from two stand-ins | 05 | Close a test stream early and check the stub stops. |
| 4 | [CC-Q76](https://tanduna.com/projects/compute-commons/quests/tsk_060b0cc7d3f1e6e3c5bfbd87f0fbb389) | Refuse a model the runtime cannot serve | 75, 05 | Ask a stub for the wrong model and check both names appear. |
| 4 | [CC-Q77](https://tanduna.com/projects/compute-commons/quests/tsk_3997ebe5c3fb5698f734139f6ece7534) | Return a machine to its owner | 70, 69, 68, 04 | Simulate owner activity between two heartbeats and inspect the next placement. |
| 4 | [CC-Q78](https://tanduna.com/projects/compute-commons/quests/tsk_d0759f9b3b4652ca704b9924a92da86a) | Reconcile a job receipt with the worker record | 72, 64, 05 | Compare a small job after a large one and check the smaller job’s own peak. |
| 4 | [CC-Q73](https://tanduna.com/projects/compute-commons/quests/tsk_09d2db84bbe8960277693011d6a30113) | Follow a job from submission to cancellation | 67, 70, 64, 68, 75, 05 | Create an embeddings request in dry-run mode and follow a stub cancellation. |
| 4 | [CC-Q06](https://tanduna.com/projects/compute-commons/quests/tsk_bb73304ccdf935fd216e83e79dad276c) | Lose a worker and reject its late result | 71, 73, 78, 04, 05 | Expire an attempt then submit its stale result after a retry. |
| 4 | [CC-Q09](https://tanduna.com/projects/compute-commons/quests/tsk_d9f459aceea06033db538ddda5e8049b) | Catch a runtime that ignores cancellation | 64, 75, 76, 05 | Run the suite against one intentionally broken test adapter. |
| 5 | [CC-Q08](https://tanduna.com/projects/compute-commons/quests/tsk_060779817f07fe01224d0e29d032ad28) | Keep retries inside the approved zone | 66, 68, 67, 70, 85, 06, 04 | Test required_trust_zone on a forced retry. Preserve network.trust_zones and refuse any conflicting alias before dispatch. |
| 5 | [CC-Q87](https://tanduna.com/projects/compute-commons/quests/tsk_3cb860b30d8b6541ace21965239b9eac) | Give the second team its turn | 71, 73, 06, 08 | Queue 100 requests for A and five for B with a simulated clock. Persist recent usage, advance the decay window, then restart. |
| 5 | [CC-Q86](https://tanduna.com/projects/compute-commons/quests/tsk_a538981a3eccf72b18b0104de79f5132) | Retry one failed shard and merge in input order | 73, 74, 06 | Compare a four-shard result byte for byte with one serial run. |
| 5 | [CC-Q88](https://tanduna.com/projects/compute-commons/quests/tsk_d10552fe5d435957578e48d3eb83d82b) | Read the same job from Python and the CLI | 70, 73 | Compare a refused submission through both clients. |
| 5 | [CC-Q42](https://tanduna.com/projects/compute-commons/quests/tsk_c3c7251cb2d0aa4158312a38ed9dcb97) | Catch a lost job in two-node CI | 69, 73, 71, 75 | Force a cancellation in a loopback smoke test and check teardown. |
| 5 | [CC-Q79](https://tanduna.com/projects/compute-commons/quests/tsk_ee1aac45a56e60282ca9b23fe9e13d5a) | Compare the same work on one node and a pool | 73, 75, 76, 74, 03 | Feed the checker a stub report mislabeled as physical and expect rejection. |
| 5 | [CC-Q59](https://tanduna.com/projects/compute-commons/quests/tsk_3482e1548c80c1b4ac4c67068045efe8) | Document where the pool failed to help | 79 | Validate the report format against an invalid synthetic sample before requesting independent physical evidence. |
| 5 | [CC-Q83](https://tanduna.com/projects/compute-commons/quests/tsk_ab9d14f318fe447b83a9135226fec58e) | Route a chat request to the right model | 69, 73, 75, 76, 05 | Expose two distinct model lists on local stubs and request an absent model. |
| 6 | [CC-Q80](https://tanduna.com/projects/compute-commons/quests/tsk_95bceaf145d082c274edb4cc7ae2a076) | Verify a clean install without publishing | — | Build a temporary wheel and check the installed entry point outside the checkout. |
| 6 | [CC-Q46](https://tanduna.com/projects/compute-commons/quests/tsk_6abebea630c97ebaecd64c7e93f18718) | Trace every security claim to evidence | 69, 71 | Remove a referenced test in a temporary copy and check the guide fails validation. |
| 6 | [CC-Q47](https://tanduna.com/projects/compute-commons/quests/tsk_19803e2b83412a45f72742458ae162c0) | Rehearse a whole pool on one laptop | 69, 73, 71, 75 | Check the synthetic demo exits cleanly without leaving a listener. |
| 6 | [CC-Q81](https://tanduna.com/projects/compute-commons/quests/tsk_57c52b26cc2b614d88b030b8e8b1e903) | Help a newcomer set up two nodes | 69, 73, 68 | Parse each documented flag with the installed CLI and fail on a typo. |
| 6 | [CC-Q89](https://tanduna.com/projects/compute-commons/quests/tsk_29a26ac28acc6f2cb76ce9cf4a03ebba) | Preview a restart policy before installing | 69, 77 | Compare a dry-run unit to a golden file using a temporary home. |
| 6 | [CC-Q90](https://tanduna.com/projects/compute-commons/quests/tsk_cc551bdb058c4cdde30f96ddd0b692ff) | Refuse a pool with the wrong certificate | 46, 69, 70, 71, 77, 80, 83 | Connect a local test agent with a mismatched fingerprint and check refusal. |
| 6 | [CC-Q82](https://tanduna.com/projects/compute-commons/quests/tsk_405568dcda2661bdd1efb9b90c2d4d42) | Diagnose a stuck job from command help | 67, 69, 70, 73, 64, 66, 68, 72, 77, 78, 79, 85, 08, 09, 83, 86, 87, 89, 90 | Parse each example and trace one refusal link to its heading. |
| 6 | [CC-Q84](https://tanduna.com/projects/compute-commons/quests/tsk_a1e203b990a4a823cb267ff750933163) | Show where the layers of a large model fit | 69, 73, 75, 79 | Try a 40 GB model with budgets of 30 and 20 GB, then reduce both below the combined need. |
| 6 | [CC-Q10](https://tanduna.com/projects/compute-commons/quests/tsk_57d3f7700313273179fea2d854a9d0b5) | Resume a toy training round from a verified checkpoint | 73, 74, 06 | Corrupt one checkpoint and require both test workers to stop. |
| 6 | [CC-Q91](https://tanduna.com/projects/compute-commons/quests/tsk_ad5b52655eeecf573d9172f824b3ee33) | Distinguish missing power samples from zero use | 78, 06 | Integrate a recorded minute by hand and interrupt the sample stream. |
