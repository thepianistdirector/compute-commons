# Compute Commons Roadmap

> **What this changes:** a lab or small team runs its AI work (open models, evaluation batches, later fine-tuning) on the mix of Macs and Linux GPU boxes it already owns, instead of renting cloud GPUs and sending its data away, while every machine's owner stays in control.
>
> **Honesty rule:** a milestone counts as done only when its outcome is shown with reproducible evidence. Speed is always measured against a single machine and labeled as real hardware or a local simulation. Slowdowns are published as plainly as speedups.

## Next 3 months (Dec 8, 2026 - Mar 1, 2027)

The quarter is planned as six two-week waves. Every quest below is published on [Tanduna](https://tanduna.com/projects/compute-commons) with work instructions, acceptance criteria, allowed paths and test commands; [`tanduna/quests.json`](tanduna/quests.json) holds the same data.

### Month 1 (Dec 8, 2026 - Jan 4, 2027): machines describe themselves, owners set the rules

We make the contract solid before any network code. A Mac or Linux box (NVIDIA or AMD) reports its real memory, chip and AI runtimes with one command instead of a hand-typed file, and every refusal is explained in plain words. Owners decide with simple commands when their machine is shared, what it accepts and which model licenses they allow. Operators can issue node tokens that are stored safely.

#### Wave 1 · Dec 8–21: machines describe themselves honestly

*Done when:* A Mac or Linux box reports its real memory, chip and AI runtimes, and every refusal reason is explained in plain words.

- `CC-Q02` Add community hardware capability fixtures for Apple Silicon and Linux GPUs
- `CC-Q03` Implement reproducible single-machine vs. pool baseline benchmark harness
- `CC-Q11` Let new commands plug into the CLI without editing one shared file
- `CC-Q12` Read an Apple Silicon Mac's real memory and chip from macOS
- `CC-Q13` Read a Linux box's real RAM and NVIDIA GPU memory
- `CC-Q14` Detect which AI runtimes a machine has installed
- `CC-Q15` Publish JSON Schema files for machine and job descriptions
- `CC-Q16` Explain every refusal reason in plain words
- `CC-Q48` Read an AMD GPU's real memory on Linux
- `CC-Q49` Guide for contributing recorded hardware samples safely

#### Wave 2 · Dec 22–Jan 4: owners set the rules for their machine

*Done when:* One command writes a machine's description, and its owner decides when, what and how much it shares, without editing JSON.

- `CC-Q04` Build token-authenticated node registry and bounded admission control plane
- `CC-Q17` One command that writes this machine's description file
- `CC-Q18` Check a machine or job file and point at the exact mistake
- `CC-Q19` Let owners set the hours their machine is shared
- `CC-Q20` Explain a placement decision in sentences, not codes
- `CC-Q21` Issue and store node tokens safely
- `CC-Q24` Keep the pool's registry safe across control-plane restarts
- `CC-Q25` Write the guide for connecting lab machines over LAN or Tailscale
- `CC-Q37` Change what your machine accepts without editing JSON
- `CC-Q50` Write a job description file by answering a few questions
- `CC-Q51` A catalog of open-model licenses owners can allow

### Month 2 (Jan 5 - Feb 1, 2027): two machines, one pool, real jobs

Two owned machines join one pool over an office network or Tailscale, anyone in the lab can see what the pool has, and every decision lands in a tamper-evident log. Users then submit, watch and cancel inference jobs (Ollama, llama.cpp, MLX or vLLM) and batch jobs from the command line. Batch jobs stay inside hard memory, time and output limits, results come back with a manifest, and owners can take their machine back at once.

#### Wave 3 · Jan 5–18: two machines become one pool

*Done when:* Two owned machines join one pool with operator-issued tokens, anyone can see what the pool has, and every decision is logged.

- `CC-Q05` Implement OpenAI-compatible inference and bounded subprocess batch adapters
- `CC-Q22` Join a machine to the pool with one command
- `CC-Q23` See which machines are in the pool and why some are excluded
- `CC-Q30` Keep batch jobs inside their memory, time and output limits
- `CC-Q31` Store job results with a manifest, and delete them when asked
- `CC-Q33` Notice when the owner is using their machine
- `CC-Q35` Keep a tamper-evident record of what the pool did
- `CC-Q39` Estimate energy and cost, clearly labeled as estimates
- `CC-Q52` One config file for running the control plane
- `CC-Q53` Logs that never leak tokens
- `CC-Q54` Stand-in AI servers for tests and demos

#### Wave 4 · Jan 19–Feb 1: run and cancel real AI jobs

*Done when:* A user submits, watches and cancels inference and batch jobs from the command line, served by Ollama, llama.cpp, MLX or vLLM.

- `CC-Q26` Submit, watch and cancel jobs from the command line
- `CC-Q27` Serve models through Ollama on a pool machine
- `CC-Q28` Serve models through llama.cpp's server on a pool machine
- `CC-Q29` Serve models through MLX on Apple Silicon machines
- `CC-Q32` Take your machine back from the pool at any moment
- `CC-Q36` Make the control plane remember its state and log every decision
- `CC-Q38` Measure what each job really used
- `CC-Q55` Serve models through vLLM on Linux GPU boxes
- `CC-Q56` Example: embed a folder of documents on the pool

### Month 3 (Feb 2 - Mar 1, 2027): owners in charge, honest numbers, first release

Machines step back on their own when their owner sits down or their sharing hours end, and owners can read what the pool did with their machine. The first benchmark from a real Mac and Linux GPU box is published, slowdowns included, and a two-machine end-to-end test runs in CI on every change. The quarter ends with the 0.2 release: packages, a 30-minute quickstart, troubleshooting, a threat model, a local demo and a changelog.

#### Wave 5 · Feb 2–15: owners stay in charge and numbers stay honest

*Done when:* Machines step back on their own when their owner needs them, and the pool's speed and usage are measured on real hardware and checked in CI.

- `CC-Q34` Pause sharing automatically during owner hours and activity
- `CC-Q40` Benchmark a live pool against a single machine
- `CC-Q41` A standard format for publishing benchmark results
- `CC-Q42` Run a two-machine pool end to end in CI on every change
- `CC-Q57` Show each owner what the pool did with their machine
- `CC-Q58` Read and verify the audit log from the command line
- `CC-Q59` Publish the first benchmark from a real two-machine pool
- `CC-Q63` Watch the pool live from a terminal

#### Wave 6 · Feb 16–Mar 1: a release strangers can install

*Done when:* Someone outside the project installs the 0.2 release and runs a two-machine pool from the guide in under 30 minutes.

- `CC-Q43` Build installable release packages in CI
- `CC-Q44` A 30-minute quickstart for a two-machine pool
- `CC-Q45` A troubleshooting guide for the first things that go wrong
- `CC-Q46` Write down the pool's security model and check it
- `CC-Q47` A one-command local demo of a two-machine pool
- `CC-Q60` A changelog and release checklist for 0.2
- `CC-Q61` A documentation home page that answers 'where do I start?'
- `CC-Q62` Every command explains itself with an example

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

By the end of 2029 Compute Commons is the usual way a university lab or small team runs its everyday AI work. A 30-person lab serves its chat and embedding models, runs its evaluation batches and does its weekly fine-tuning on the machines it already owns. Its data stays inside the building, and it can show exactly where each job ran and what it used, with energy and cost labeled as estimates. Hundreds of lab pools connect into regional federations that lend each other idle capacity overnight under signed, auditable agreements. Every common Mac and GPU model has a certified hardware profile contributed by the community. For routine workloads, a lab's cloud AI bill becomes an exception rather than a fixed cost.

## 5 years (2031)

By 2031 Compute Commons is shared public-interest infrastructure: a commons of research computing that universities, hospitals, schools and open-science groups run together. Thousands of owned machines across institutions form one trusted fabric. Sensitive data provably never leaves its trust zone, and institutions train and adapt open models jointly over ordinary networks instead of renting a data centre. Member institutions govern the commons and publish its capacity, energy use and results openly. Any student or researcher at a member institution can run serious open-model experiments without a credit card, on hardware their community owns.

## What must stay true

- **Honest about hardware:** unified memory on Apple Silicon, GPU memory on Linux boxes, runtimes, model licenses and owner rules are modelled exactly, and impossible jobs are refused before they start.
- **Owners first:** no machine is used without its owner's consent, and an owner can always take it back at once.
- **Measured, not hyped:** every multi-machine mode is benchmarked against one machine, and the pool says so when the network makes things slower.
- **Never in scope:** pooling consumer AI subscriptions or credentials, and public paid compute marketplaces.

Owner decisions behind this roadmap: `2026-12-08-compute-commons-compute-commons-north-star-60445a`, `2026-12-08-compute-commons-compute-commons-ambition-direc-232855`, `2026-12-08-compute-commons-compute-commons-first-users-d67c5c`, `2026-12-08-compute-commons-compute-commons-first-release-da3bcf`, `2026-12-08-compute-commons-compute-commons-out-of-scope-e3f0d2`, `2026-12-08-tanduna-tanduna-oss-roadmap-depth-1ce3a8`, `2026-12-08-tanduna-tanduna-oss-publish-quarter-3dc6f5`.

Current verified state: [`PROGRESS.md`](PROGRESS.md).
