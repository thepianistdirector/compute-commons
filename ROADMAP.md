# Compute Commons Roadmap

> **What this changes:** a lab or small team runs its AI work (open models, evaluation batches, later fine-tuning) on the mix of Macs and Linux GPU boxes it already owns, instead of renting cloud GPUs and sending its data away, while every machine's owner stays in control.
>
> **Honesty rule:** a milestone counts as done only when its outcome is shown with reproducible evidence. Speed is always measured against a single machine and labeled as real hardware or a local simulation. Slowdowns are published as plainly as speedups.

## Next 3 months (Dec 8, 2026 - Mar 7, 2027)

The quarter is planned as seven waves of one to two weeks. Every quest below is published on [Tanduna](https://tanduna.com/projects/compute-commons) with work instructions, acceptance criteria, allowed paths and test commands; [`tanduna/quests.json`](tanduna/quests.json) holds the same data.

### Month 1 (Dec 8, 2026 - Jan 3, 2027): machines that describe themselves honestly

We make the contract solid before any network code. Machines describe their real memory, chip and AI runtimes with one command instead of hand-typed files. Every refusal comes with a plain explanation. Owners can say which hours their machine is shared. A benchmark harness is ready to compare a pool with a single machine, so no speed claim is made without a measurement.

#### Wave 1: An honest contract (Dec 8-20, 2026)

*Done when:* Every machine and every job can be described in a checked file, and every refusal says why in words a person can act on.

- `CC-Q02` Add community hardware capability fixtures for Apple Silicon and Linux GPUs
- `CC-Q03` Implement reproducible single-machine vs. pool baseline benchmark harness
- `CC-Q11` Let new commands plug into the CLI without editing one shared file
- `CC-Q12` Read an Apple Silicon Mac's real memory and chip from macOS
- `CC-Q13` Read a Linux box's real RAM and NVIDIA GPU memory
- `CC-Q14` Detect which AI runtimes a machine has installed
- `CC-Q15` Publish JSON Schema files for machine and job descriptions
- `CC-Q16` Explain every refusal reason in plain words

#### Wave 2: Machines describe themselves (Dec 21, 2026 - Jan 3, 2027)

*Done when:* One command writes an accurate description of the machine it runs on, and owners decide when and what their machine accepts.

- `CC-Q17` One command that writes this machine's description file
- `CC-Q18` Check a machine or job file and point at the exact mistake
- `CC-Q19` Let owners set the hours their machine is shared
- `CC-Q20` Explain a placement decision in sentences, not codes

### Month 2 (Jan 4 - Jan 31, 2027): two machines, one pool, real jobs

Two owned machines join one pool over a LAN or Tailscale with tokens the operator issued, and anyone in the lab can see what the pool has. Users submit, watch and cancel inference jobs (through Ollama, llama.cpp or MLX) and batch jobs from the command line. Batch jobs stay inside hard memory, time and output limits. Results come back with a manifest, and the 'do not keep' promise is checked.

#### Wave 3: Two machines become one pool (Jan 4-17, 2027)

*Done when:* Two owned machines on a LAN or Tailscale join one pool with tokens the operator issued, and anyone in the lab can see which machines are live.

- `CC-Q04` Build token-authenticated node registry and bounded admission control plane
- `CC-Q21` Issue and store node tokens safely
- `CC-Q22` Join a machine to the pool with one command
- `CC-Q23` See which machines are in the pool and why some are excluded
- `CC-Q24` Keep the pool's registry safe across control-plane restarts
- `CC-Q25` Write the guide for connecting lab machines over LAN or Tailscale

#### Wave 4: Run and cancel real AI jobs (Jan 18-31, 2027)

*Done when:* A user submits, watches and cancels an inference job and a batch job from the command line, served by Ollama, llama.cpp or MLX on the pool.

- `CC-Q05` Implement OpenAI-compatible inference and bounded subprocess batch adapters
- `CC-Q26` Submit, watch and cancel jobs from the command line
- `CC-Q27` Serve models through Ollama on a pool machine
- `CC-Q28` Serve models through llama.cpp's server on a pool machine
- `CC-Q29` Serve models through MLX on Apple Silicon machines
- `CC-Q30` Keep batch jobs inside their memory, time and output limits
- `CC-Q31` Store job results with a manifest, and delete them when asked

### Month 3 (Feb 1 - Mar 7, 2027): owners in charge, honest numbers, first release

Owners reclaim their machine with one command, or automatically when they sit down at it or their sharing hours end. A tamper-evident log records what the pool did. Each job's real resource use is measured and kept apart from energy and cost estimates. A two-machine end-to-end test runs in CI on every change. The month ends with a 0.2 release, a 30-minute quickstart, a troubleshooting guide, a threat model and a one-command local demo.

#### Wave 5: Owners stay in charge (Feb 1-14, 2027)

*Done when:* A machine's owner can take it back at any moment, set quiet hours, and read a tamper-evident record of everything the pool did on it.

- `CC-Q32` Take your machine back from the pool at any moment
- `CC-Q33` Notice when the owner is using their machine
- `CC-Q34` Pause sharing automatically during owner hours and activity
- `CC-Q35` Keep a tamper-evident record of what the pool did
- `CC-Q36` Make the control plane remember its state and log every decision
- `CC-Q37` Change what your machine accepts without editing JSON

#### Wave 6: Measured honestly (Feb 15-28, 2027)

*Done when:* Speed, energy and cost numbers come from real runs, are labeled measured or estimated, and a two-machine smoke test runs in CI on every change.

- `CC-Q38` Measure what each job really used
- `CC-Q39` Estimate energy and cost, clearly labeled as estimates
- `CC-Q40` Benchmark a live pool against a single machine
- `CC-Q41` A standard format for publishing benchmark results
- `CC-Q42` Run a two-machine pool end to end in CI on every change

#### Wave 7: A release strangers can install (Mar 1-7, 2027)

*Done when:* Someone outside the project installs the 0.2 release and runs a two-machine pool from the guide in under 30 minutes.

- `CC-Q43` Build installable release packages in CI
- `CC-Q44` A 30-minute quickstart for a two-machine pool
- `CC-Q45` A troubleshooting guide for the first things that go wrong
- `CC-Q46` Write down the pool's security model and check it
- `CC-Q47` A one-command local demo of a two-machine pool

## 12 months (Dec 2026 - Nov 2027)

### Q1 (Dec 2026 - Feb 2027): a two-machine pool you can install

Today you can only check on paper whether a job fits a machine. By the end of Q1 a lab installs the 0.2 release and joins a Mac and a Linux GPU box into one pool. It runs and cancels real inference and batch jobs, takes a machine back the moment its owner needs it, and reads a benchmark that says honestly whether pooling helped.

### Q2 (Mar - May 2027): a pool that survives real life

By the end of Q2 a lab of 10 or more machines can lose a machine mid-job without losing work or silently running it twice. It keeps sensitive datasets on approved machines that retries cannot escape, sees a ledger of what each job really used, and operates the pool from a health console with drain, upgrade rollback and backups.

### Q3 (Jun - Aug 2027): fine-tuning across mixed machines

By the end of Q3 a lab can fine-tune an open model (LoRA and low-bandwidth synchronised training) across its Linux GPUs and Apple Silicon Macs together, with checkpoints it can verify and resume. It can also certify new hardware and runtimes with a shared conformance suite, and serve large models across machines where measurements show it pays off.

### Q4 (Sep - Nov 2027): labs sharing with labs

By the end of Q4 two labs can lend each other overnight capacity under signed agreements, with accounting both sides reconcile. A 10 to 50 machine pool installs in under 10 minutes from packaged installers. Multi-week pilots in real labs publish an audited report of where the pool beat single machines and the cloud, and where it did not.

Later-quarter quests already drafted: `CC-Q06` Handle sudden worker node loss with lease expiration and non-duplicate recovery, `CC-Q07` Record honest placement explanations and measured resource metering ledger, `CC-Q08` Enforce tenant trust-zone boundaries and one-command owner node drain, `CC-Q09` Publish pluggable runtime conformance test suite, `CC-Q10` Prototype coordinated distributed fine-tuning job contract and worker rounds.

## 3 years (2029)

By the end of 2029 Compute Commons is the usual way a university lab or small team runs its everyday AI work. A 30-person lab serves its chat and embedding models, runs its evaluation batches and does its weekly fine-tuning on the machines it already owns. Its data stays inside the building, and it can show exactly where each job ran and what it cost in energy. Hundreds of lab pools connect into regional federations that lend each other idle capacity overnight under signed, auditable agreements. Every common Mac and GPU model has a certified hardware profile contributed by the community. For routine workloads, a lab's cloud AI bill becomes an exception rather than a fixed cost.

## 5 years (2031)

By 2031 Compute Commons is shared public-interest infrastructure: a commons of research computing that universities, hospitals, schools and open-science groups run together. Thousands of owned machines across institutions form one trusted fabric. Sensitive data provably never leaves its trust zone, and institutions train and adapt open models jointly over ordinary networks instead of renting a data centre. Member institutions govern the commons and publish its capacity, energy use and results openly. Any student or researcher at a member institution can run serious open-model experiments without a credit card, on hardware their community owns.

## What must stay true

- **Honest about hardware:** unified memory on Apple Silicon, GPU memory on Linux boxes, runtimes, model licenses and owner rules are modelled exactly, and impossible jobs are refused before they start.
- **Owners first:** no machine is used without its owner's consent, and an owner can always take it back at once.
- **Measured, not hyped:** every multi-machine mode is benchmarked against one machine, and the pool says so when the network makes things slower.
- **Never in scope:** pooling consumer AI subscriptions or credentials, and public paid compute marketplaces.

Owner decisions behind this roadmap: `2026-12-08-compute-commons-compute-commons-north-star-60445a`, `2026-12-08-compute-commons-compute-commons-ambition-direc-232855`, `2026-12-08-compute-commons-compute-commons-first-users-d67c5c`, `2026-12-08-compute-commons-compute-commons-first-release-da3bcf`, `2026-12-08-compute-commons-compute-commons-out-of-scope-e3f0d2`, `2026-12-08-tanduna-tanduna-oss-roadmap-depth-1ce3a8`, `2026-12-08-tanduna-tanduna-oss-publish-quarter-3dc6f5`.

Current verified state: [`PROGRESS.md`](PROGRESS.md).
