> Historical proposals. Use the [current task index](docs/quests.md) and published revisions for new work. The original project-plan.json and task-contracts.json belong to this archive.

# Compute Commons: task contracts

Twelve proposed work packages, with named waves and dependency order. None is completed by publishing this document. The linked Tanduna revision is the contribution authority; this repository records the maintainer's intended contract while Tanduna's structured requirement support is being updated.

Every task below names its repository, branch, verified planning commit, preferred model, allowed fallback, immutable public skills, task-specific testing procedure and maintainer acceptance flow. A later implementation task still needs its prerequisite code, a rebased execution revision, narrow file scope and real functional commands. Do not treat the current planning commit as if that future code exists.

The allowed model pair is GPT-6 Astra and Claude Fable 5.1, with the effort stated per task. A model declaration is not independent runtime evidence; unresolved proof remains visible to the maintainer. See [CONTRIBUTING.md](CONTRIBUTING.md) and [the machine-readable authored contracts](task-contracts.json).

## W1-T1 — Specify device and workload capabilities

**Wave:** W1 · **Prerequisites:** None; maintainer scope review first

Model memory, runtime, model license, network and data-handling constraints.

**Saved Tanduna task:** [W1-T1](https://tanduna.com/p/compute-commons/tasks/tsk_600bd8ed4832150ac3de751667b43e18)

**Repository:** [https://github.com/thepianistdirector/compute-commons](https://github.com/thepianistdirector/compute-commons) · **Branch:** `main`

**Planning base commit:** [`4a449b4f58b06a1925e6e663dd21027c3661547e`](https://github.com/thepianistdirector/compute-commons/commit/4a449b4f58b06a1925e6e663dd21027c3661547e)

**Execution gate:** Maintainer accepts the scoped design protocol; this is not product implementation.

**Preferred:** `gpt-6-astra` / medium. **Accepted fallback:** `claude-fable-5-1` / medium. Other models require a maintainer revision before work.

**Required skills:** [contribution protocol](https://raw.githubusercontent.com/thepianistdirector/context-harbor/a288bac1ff8bf87fe382ee6bf15ace4c0a090cbd/.agents/skills/tanduna-contribution/SKILL.md) and [Compute Commons validation](https://raw.githubusercontent.com/thepianistdirector/compute-commons/4a449b4f58b06a1925e6e663dd21027c3661547e/.agents/skills/compute-commons-validation/SKILL.md), at the linked immutable versions.

### Acceptance criteria

- An incompatible job is rejected with a clear explanation before consuming resources.
- A device owner can limit allowed workloads and withdraw future capacity.

### Testing procedure

Describe two contrasting devices and two workload profiles, including memory/runtime requirements. Walk compatible and incompatible placement decisions and record capability facts separately from estimates.

Record setup/fixtures, actions, expected and observed results, relevant logs or artifacts, and PASS / FAIL / NOT RUN for each criterion.

Existing baseline checks (repository root; identity and patch hygiene only):

```sh
git rev-parse HEAD
git status --short
git diff --check 4a449b4f58b06a1925e6e663dd21027c3661547e
```

This task uses the saved reproducible manual protocol. Distinguish paper/synthetic exercises from actual participant or physical observations.

**Evidence artifact:** `docs/work/W1-T1/acceptance.md` plus the actual patch, fixtures and logs within the approved task scope.

### Acceptance workflow

1. Contributor identifies the saved Tanduna task revision, repository/base, accepted prerequisites, selected primary or fallback model and effort, and exact required skill versions.
2. Contributor performs the task-specific testing procedure and maps each original acceptance criterion to setup, expected result, observed result and reproducible evidence. Failed and unrun checks remain visible.
3. Maintainer reproduces the material checks, reviews the scoped patch or design artifact and verifies the stated model/skill evidence. Unsupported model claims or missing evidence remain unresolved rather than accepted automatically.
4. Maintainer records acceptance or requested changes against the reviewed revision. A passing format check, generated patch or completed model invocation does not by itself satisfy the task.

## W1-T2 — Define baseline performance experiments

**Wave:** W1 · **Prerequisites:** W1-T1

Choose one inference model and one batch workload on documented hardware.

**Saved Tanduna task:** [W1-T2](https://tanduna.com/p/compute-commons/tasks/tsk_c6c3ccab990a412b493b32a43224095d)

**Repository:** [https://github.com/thepianistdirector/compute-commons](https://github.com/thepianistdirector/compute-commons) · **Branch:** `main`

**Planning base commit:** [`4a449b4f58b06a1925e6e663dd21027c3661547e`](https://github.com/thepianistdirector/compute-commons/commit/4a449b4f58b06a1925e6e663dd21027c3661547e)

**Execution gate:** Prerequisite results must be accepted and integrated. Maintainer publishes a new task revision against that integrated base before execution; runtime work also needs the real harness and exact allowed paths.

**Preferred:** `gpt-6-astra` / high. **Accepted fallback:** `claude-fable-5-1` / high. Other models require a maintainer revision before work.

**Required skills:** [contribution protocol](https://raw.githubusercontent.com/thepianistdirector/context-harbor/a288bac1ff8bf87fe382ee6bf15ace4c0a090cbd/.agents/skills/tanduna-contribution/SKILL.md) and [Compute Commons validation](https://raw.githubusercontent.com/thepianistdirector/compute-commons/4a449b4f58b06a1925e6e663dd21027c3661547e/.agents/skills/compute-commons-validation/SKILL.md), at the linked immutable versions.

### Acceptance criteria

- Experiments compare local execution and the proposed pool using equivalent inputs.
- Publish measurement methods without promising a speedup in advance.

### Testing procedure

Define a fixed reference model and batch workload, runtime versions and measurement window. Rehearse data collection for queue/start time, latency, throughput and cancellation; identify unavailable hardware explicitly.

Record setup/fixtures, actions, expected and observed results, relevant logs or artifacts, and PASS / FAIL / NOT RUN for each criterion.

Existing baseline checks (repository root; identity and patch hygiene only):

```sh
git rev-parse HEAD
git status --short
git diff --check 4a449b4f58b06a1925e6e663dd21027c3661547e
```

This task uses the saved reproducible manual protocol. Distinguish paper/synthetic exercises from actual participant or physical observations.

**Evidence artifact:** `docs/work/W1-T2/acceptance.md` plus the actual patch, fixtures and logs within the approved task scope.

### Acceptance workflow

1. Contributor identifies the saved Tanduna task revision, repository/base, accepted prerequisites, selected primary or fallback model and effort, and exact required skill versions.
2. Contributor performs the task-specific testing procedure and maps each original acceptance criterion to setup, expected result, observed result and reproducible evidence. Failed and unrun checks remain visible.
3. Maintainer reproduces the material checks, reviews the scoped patch or design artifact and verifies the stated model/skill evidence. Unsupported model claims or missing evidence remain unresolved rather than accepted automatically.
4. Maintainer records acceptance or requested changes against the reviewed revision. A passing format check, generated patch or completed model invocation does not by itself satisfy the task.

## W2-T1 — Register nodes and schedule compatible work

**Wave:** W2 · **Prerequisites:** W1-T1, W1-T2

Build authenticated node registration and bounded admission control.

**Saved Tanduna task:** [W2-T1](https://tanduna.com/p/compute-commons/tasks/tsk_fe5bbeed0aa36db2ca5535dd12c69d48)

**Repository:** [https://github.com/thepianistdirector/compute-commons](https://github.com/thepianistdirector/compute-commons) · **Branch:** `main`

**Planning base commit:** [`4a449b4f58b06a1925e6e663dd21027c3661547e`](https://github.com/thepianistdirector/compute-commons/commit/4a449b4f58b06a1925e6e663dd21027c3661547e)

**Execution gate:** Prerequisite results must be accepted and integrated. Maintainer publishes a new task revision against that integrated base before execution; runtime work also needs the real harness and exact allowed paths.

**Preferred:** `gpt-6-astra` / high. **Accepted fallback:** `claude-fable-5-1` / high. Other models require a maintainer revision before work.

**Required skills:** [contribution protocol](https://raw.githubusercontent.com/thepianistdirector/context-harbor/a288bac1ff8bf87fe382ee6bf15ace4c0a090cbd/.agents/skills/tanduna-contribution/SKILL.md) and [Compute Commons validation](https://raw.githubusercontent.com/thepianistdirector/compute-commons/4a449b4f58b06a1925e6e663dd21027c3661547e/.agents/skills/compute-commons-validation/SKILL.md), at the linked immutable versions.

### Acceptance criteria

- Only approved nodes receive jobs and each job respects its declared resource limits.
- Overloaded or incompatible nodes are excluded with visible reasons.

### Testing procedure

Register compatible and incompatible test nodes, submit jobs and inspect placement reasons. Remove a required capability or memory budget and verify refusal without starting the workload.

Record setup/fixtures, actions, expected and observed results, relevant logs or artifacts, and PASS / FAIL / NOT RUN for each criterion.

Existing baseline checks (repository root; identity and patch hygiene only):

```sh
git rev-parse HEAD
git status --short
git diff --check 4a449b4f58b06a1925e6e663dd21027c3661547e
```

Exact functional commands, fixtures and paths must be ratified in the execution revision once the prerequisite-selected stack/harness exists. Do not claim these future checks ran.

**Evidence artifact:** `docs/work/W2-T1/acceptance.md` plus the actual patch, fixtures and logs within the approved task scope.

### Acceptance workflow

1. Contributor identifies the saved Tanduna task revision, repository/base, accepted prerequisites, selected primary or fallback model and effort, and exact required skill versions.
2. Contributor performs the task-specific testing procedure and maps each original acceptance criterion to setup, expected result, observed result and reproducible evidence. Failed and unrun checks remain visible.
3. Maintainer reproduces the material checks, reviews the scoped patch or design artifact and verifies the stated model/skill evidence. Unsupported model claims or missing evidence remain unresolved rather than accepted automatically.
4. Maintainer records acceptance or requested changes against the reviewed revision. A passing format check, generated patch or completed model invocation does not by itself satisfy the task.

## W2-T2 — Serve the reference model and batch job

**Wave:** W2 · **Prerequisites:** W1-T1, W1-T2, W2-T1

Integrate existing runtimes through a narrow adapter.

**Saved Tanduna task:** [W2-T2](https://tanduna.com/p/compute-commons/tasks/tsk_6ad7b642c8f29a5b25c67a8e31d0fefb)

**Repository:** [https://github.com/thepianistdirector/compute-commons](https://github.com/thepianistdirector/compute-commons) · **Branch:** `main`

**Planning base commit:** [`4a449b4f58b06a1925e6e663dd21027c3661547e`](https://github.com/thepianistdirector/compute-commons/commit/4a449b4f58b06a1925e6e663dd21027c3661547e)

**Execution gate:** Prerequisite results must be accepted and integrated. Maintainer publishes a new task revision against that integrated base before execution; runtime work also needs the real harness and exact allowed paths.

**Preferred:** `gpt-6-astra` / high. **Accepted fallback:** `claude-fable-5-1` / high. Other models require a maintainer revision before work.

**Required skills:** [contribution protocol](https://raw.githubusercontent.com/thepianistdirector/context-harbor/a288bac1ff8bf87fe382ee6bf15ace4c0a090cbd/.agents/skills/tanduna-contribution/SKILL.md) and [Compute Commons validation](https://raw.githubusercontent.com/thepianistdirector/compute-commons/4a449b4f58b06a1925e6e663dd21027c3661547e/.agents/skills/compute-commons-validation/SKILL.md), at the linked immutable versions.

### Acceptance criteria

- A user submits, observes and cancels both supported workload types.
- The same inputs and model version produce comparable measured behavior to the baseline.

### Testing procedure

Serve the declared reference model and execute the bounded batch job on approved hardware. Compare outputs to the baseline, cancel each supported workload and capture actual resource and runtime measurements.

Record setup/fixtures, actions, expected and observed results, relevant logs or artifacts, and PASS / FAIL / NOT RUN for each criterion.

Existing baseline checks (repository root; identity and patch hygiene only):

```sh
git rev-parse HEAD
git status --short
git diff --check 4a449b4f58b06a1925e6e663dd21027c3661547e
```

Exact functional commands, fixtures and paths must be ratified in the execution revision once the prerequisite-selected stack/harness exists. Do not claim these future checks ran.

**Evidence artifact:** `docs/work/W2-T2/acceptance.md` plus the actual patch, fixtures and logs within the approved task scope.

### Acceptance workflow

1. Contributor identifies the saved Tanduna task revision, repository/base, accepted prerequisites, selected primary or fallback model and effort, and exact required skill versions.
2. Contributor performs the task-specific testing procedure and maps each original acceptance criterion to setup, expected result, observed result and reproducible evidence. Failed and unrun checks remain visible.
3. Maintainer reproduces the material checks, reviews the scoped patch or design artifact and verifies the stated model/skill evidence. Unsupported model claims or missing evidence remain unresolved rather than accepted automatically.
4. Maintainer records acceptance or requested changes against the reviewed revision. A passing format check, generated patch or completed model invocation does not by itself satisfy the task.

## W3-T1 — Handle node loss and supported recovery

**Wave:** W3 · **Prerequisites:** W2-T1, W2-T2

Define restart, retry or checkpoint behavior per workload type.

**Saved Tanduna task:** [W3-T1](https://tanduna.com/p/compute-commons/tasks/tsk_9f0e741d80ee2bf6cb59e3f5b53a8d66)

**Repository:** [https://github.com/thepianistdirector/compute-commons](https://github.com/thepianistdirector/compute-commons) · **Branch:** `main`

**Planning base commit:** [`4a449b4f58b06a1925e6e663dd21027c3661547e`](https://github.com/thepianistdirector/compute-commons/commit/4a449b4f58b06a1925e6e663dd21027c3661547e)

**Execution gate:** Prerequisite results must be accepted and integrated. Maintainer publishes a new task revision against that integrated base before execution; runtime work also needs the real harness and exact allowed paths.

**Preferred:** `gpt-6-astra` / high. **Accepted fallback:** `claude-fable-5-1` / high. Other models require a maintainer revision before work.

**Required skills:** [contribution protocol](https://raw.githubusercontent.com/thepianistdirector/context-harbor/a288bac1ff8bf87fe382ee6bf15ace4c0a090cbd/.agents/skills/tanduna-contribution/SKILL.md) and [Compute Commons validation](https://raw.githubusercontent.com/thepianistdirector/compute-commons/4a449b4f58b06a1925e6e663dd21027c3661547e/.agents/skills/compute-commons-validation/SKILL.md), at the linked immutable versions.

### Acceptance criteria

- A killed node produces a visible recoverable or terminal state without hidden duplicate jobs.
- Checkpoint support is claimed only for workloads that demonstrate restoration.

### Testing procedure

Stop a node before start and during execution. Verify the documented resume, restart or failure path and result accounting; retry without claiming checkpoint recovery unsupported by the runtime.

Record setup/fixtures, actions, expected and observed results, relevant logs or artifacts, and PASS / FAIL / NOT RUN for each criterion.

Existing baseline checks (repository root; identity and patch hygiene only):

```sh
git rev-parse HEAD
git status --short
git diff --check 4a449b4f58b06a1925e6e663dd21027c3661547e
```

Exact functional commands, fixtures and paths must be ratified in the execution revision once the prerequisite-selected stack/harness exists. Do not claim these future checks ran.

**Evidence artifact:** `docs/work/W3-T1/acceptance.md` plus the actual patch, fixtures and logs within the approved task scope.

### Acceptance workflow

1. Contributor identifies the saved Tanduna task revision, repository/base, accepted prerequisites, selected primary or fallback model and effort, and exact required skill versions.
2. Contributor performs the task-specific testing procedure and maps each original acceptance criterion to setup, expected result, observed result and reproducible evidence. Failed and unrun checks remain visible.
3. Maintainer reproduces the material checks, reviews the scoped patch or design artifact and verifies the stated model/skill evidence. Unsupported model claims or missing evidence remain unresolved rather than accepted automatically.
4. Maintainer records acceptance or requested changes against the reviewed revision. A passing format check, generated patch or completed model invocation does not by itself satisfy the task.

## W3-T2 — Meter resource use and explain placement

**Wave:** W3 · **Prerequisites:** W2-T1, W2-T2, W3-T1

Record actual runtime, capacity and declared operator cost assumptions.

**Saved Tanduna task:** [W3-T2](https://tanduna.com/p/compute-commons/tasks/tsk_de3d8dffa6feafc4c3d50be18386549b)

**Repository:** [https://github.com/thepianistdirector/compute-commons](https://github.com/thepianistdirector/compute-commons) · **Branch:** `main`

**Planning base commit:** [`4a449b4f58b06a1925e6e663dd21027c3661547e`](https://github.com/thepianistdirector/compute-commons/commit/4a449b4f58b06a1925e6e663dd21027c3661547e)

**Execution gate:** Prerequisite results must be accepted and integrated. Maintainer publishes a new task revision against that integrated base before execution; runtime work also needs the real harness and exact allowed paths.

**Preferred:** `gpt-6-astra` / high. **Accepted fallback:** `claude-fable-5-1` / high. Other models require a maintainer revision before work.

**Required skills:** [contribution protocol](https://raw.githubusercontent.com/thepianistdirector/context-harbor/a288bac1ff8bf87fe382ee6bf15ace4c0a090cbd/.agents/skills/tanduna-contribution/SKILL.md) and [Compute Commons validation](https://raw.githubusercontent.com/thepianistdirector/compute-commons/4a449b4f58b06a1925e6e663dd21027c3661547e/.agents/skills/compute-commons-validation/SKILL.md), at the linked immutable versions.

### Acceptance criteria

- A user can see where a job ran and why that placement was chosen.
- Estimates are labeled separately from measured resource consumption.

### Testing procedure

Run successful, failed and cancelled jobs with recorded lifecycle timestamps. Reconcile resource-use reports with observed device use and show why each placement was made, separating estimates from measurements.

Record setup/fixtures, actions, expected and observed results, relevant logs or artifacts, and PASS / FAIL / NOT RUN for each criterion.

Existing baseline checks (repository root; identity and patch hygiene only):

```sh
git rev-parse HEAD
git status --short
git diff --check 4a449b4f58b06a1925e6e663dd21027c3661547e
```

Exact functional commands, fixtures and paths must be ratified in the execution revision once the prerequisite-selected stack/harness exists. Do not claim these future checks ran.

**Evidence artifact:** `docs/work/W3-T2/acceptance.md` plus the actual patch, fixtures and logs within the approved task scope.

### Acceptance workflow

1. Contributor identifies the saved Tanduna task revision, repository/base, accepted prerequisites, selected primary or fallback model and effort, and exact required skill versions.
2. Contributor performs the task-specific testing procedure and maps each original acceptance criterion to setup, expected result, observed result and reproducible evidence. Failed and unrun checks remain visible.
3. Maintainer reproduces the material checks, reviews the scoped patch or design artifact and verifies the stated model/skill evidence. Unsupported model claims or missing evidence remain unresolved rather than accepted automatically.
4. Maintainer records acceptance or requested changes against the reviewed revision. A passing format check, generated patch or completed model invocation does not by itself satisfy the task.

## W4-T1 — Implement tenant and data placement controls

**Wave:** W4 · **Prerequisites:** W3-T1, W3-T2

Isolate teams and restrict which nodes may receive their data.

**Saved Tanduna task:** [W4-T1](https://tanduna.com/p/compute-commons/tasks/tsk_acae99f51a6c15d9edbadde3cd3c7d2d)

**Repository:** [https://github.com/thepianistdirector/compute-commons](https://github.com/thepianistdirector/compute-commons) · **Branch:** `main`

**Planning base commit:** [`4a449b4f58b06a1925e6e663dd21027c3661547e`](https://github.com/thepianistdirector/compute-commons/commit/4a449b4f58b06a1925e6e663dd21027c3661547e)

**Execution gate:** Prerequisite results must be accepted and integrated. Maintainer publishes a new task revision against that integrated base before execution; runtime work also needs the real harness and exact allowed paths.

**Preferred:** `gpt-6-astra` / high. **Accepted fallback:** `claude-fable-5-1` / high. Other models require a maintainer revision before work.

**Required skills:** [contribution protocol](https://raw.githubusercontent.com/thepianistdirector/context-harbor/a288bac1ff8bf87fe382ee6bf15ace4c0a090cbd/.agents/skills/tanduna-contribution/SKILL.md) and [Compute Commons validation](https://raw.githubusercontent.com/thepianistdirector/compute-commons/4a449b4f58b06a1925e6e663dd21027c3661547e/.agents/skills/compute-commons-validation/SKILL.md), at the linked immutable versions.

### Acceptance criteria

- A job cannot cross its declared trust boundary during retry or rescheduling.
- Expired access prevents new jobs and follows an explicit policy for active jobs.

### Testing procedure

Use two test tenants and nodes with different data-placement policies. Attempt prohibited placement and revoked access; confirm the workload does not start or reveal another tenant's data.

Record setup/fixtures, actions, expected and observed results, relevant logs or artifacts, and PASS / FAIL / NOT RUN for each criterion.

Existing baseline checks (repository root; identity and patch hygiene only):

```sh
git rev-parse HEAD
git status --short
git diff --check 4a449b4f58b06a1925e6e663dd21027c3661547e
```

Exact functional commands, fixtures and paths must be ratified in the execution revision once the prerequisite-selected stack/harness exists. Do not claim these future checks ran.

**Evidence artifact:** `docs/work/W4-T1/acceptance.md` plus the actual patch, fixtures and logs within the approved task scope.

### Acceptance workflow

1. Contributor identifies the saved Tanduna task revision, repository/base, accepted prerequisites, selected primary or fallback model and effort, and exact required skill versions.
2. Contributor performs the task-specific testing procedure and maps each original acceptance criterion to setup, expected result, observed result and reproducible evidence. Failed and unrun checks remain visible.
3. Maintainer reproduces the material checks, reviews the scoped patch or design artifact and verifies the stated model/skill evidence. Unsupported model claims or missing evidence remain unresolved rather than accepted automatically.
4. Maintainer records acceptance or requested changes against the reviewed revision. A passing format check, generated patch or completed model invocation does not by itself satisfy the task.

## W4-T2 — Build operator health and upgrade flows

**Wave:** W4 · **Prerequisites:** W3-T1, W3-T2, W4-T1

Expose node health, drain, compatible upgrades and backup requirements.

**Saved Tanduna task:** [W4-T2](https://tanduna.com/p/compute-commons/tasks/tsk_80cb2bfe100a546246822ff235c12b97)

**Repository:** [https://github.com/thepianistdirector/compute-commons](https://github.com/thepianistdirector/compute-commons) · **Branch:** `main`

**Planning base commit:** [`4a449b4f58b06a1925e6e663dd21027c3661547e`](https://github.com/thepianistdirector/compute-commons/commit/4a449b4f58b06a1925e6e663dd21027c3661547e)

**Execution gate:** Prerequisite results must be accepted and integrated. Maintainer publishes a new task revision against that integrated base before execution; runtime work also needs the real harness and exact allowed paths.

**Preferred:** `claude-fable-5-1` / high. **Accepted fallback:** `gpt-6-astra` / high. Other models require a maintainer revision before work.

**Required skills:** [contribution protocol](https://raw.githubusercontent.com/thepianistdirector/context-harbor/a288bac1ff8bf87fe382ee6bf15ace4c0a090cbd/.agents/skills/tanduna-contribution/SKILL.md) and [Compute Commons validation](https://raw.githubusercontent.com/thepianistdirector/compute-commons/4a449b4f58b06a1925e6e663dd21027c3661547e/.agents/skills/compute-commons-validation/SKILL.md), at the linked immutable versions.

### Acceptance criteria

- An operator can drain a node without silently losing accepted work.
- A failed runtime upgrade can return the node to a supported configuration.

### Testing procedure

Have an operator identify an unhealthy node, drain work, upgrade and recover it. Force an incompatible runtime version and verify a useful diagnostic and a documented return path.

Record setup/fixtures, actions, expected and observed results, relevant logs or artifacts, and PASS / FAIL / NOT RUN for each criterion.

Existing baseline checks (repository root; identity and patch hygiene only):

```sh
git rev-parse HEAD
git status --short
git diff --check 4a449b4f58b06a1925e6e663dd21027c3661547e
```

Exact functional commands, fixtures and paths must be ratified in the execution revision once the prerequisite-selected stack/harness exists. Do not claim these future checks ran.

**Evidence artifact:** `docs/work/W4-T2/acceptance.md` plus the actual patch, fixtures and logs within the approved task scope.

### Acceptance workflow

1. Contributor identifies the saved Tanduna task revision, repository/base, accepted prerequisites, selected primary or fallback model and effort, and exact required skill versions.
2. Contributor performs the task-specific testing procedure and maps each original acceptance criterion to setup, expected result, observed result and reproducible evidence. Failed and unrun checks remain visible.
3. Maintainer reproduces the material checks, reviews the scoped patch or design artifact and verifies the stated model/skill evidence. Unsupported model claims or missing evidence remain unresolved rather than accepted automatically.
4. Maintainer records acceptance or requested changes against the reviewed revision. A passing format check, generated patch or completed model invocation does not by itself satisfy the task.

## W5-T1 — Publish runtime conformance and hardware profiles

**Wave:** W5 · **Prerequisites:** W4-T1, W4-T2

Provide repeatable compatibility tests and a reference adapter.

**Saved Tanduna task:** [W5-T1](https://tanduna.com/p/compute-commons/tasks/tsk_d1dd74a4cf9f8f79e0d2ced4258ac72f)

**Repository:** [https://github.com/thepianistdirector/compute-commons](https://github.com/thepianistdirector/compute-commons) · **Branch:** `main`

**Planning base commit:** [`4a449b4f58b06a1925e6e663dd21027c3661547e`](https://github.com/thepianistdirector/compute-commons/commit/4a449b4f58b06a1925e6e663dd21027c3661547e)

**Execution gate:** Prerequisite results must be accepted and integrated. Maintainer publishes a new task revision against that integrated base before execution; runtime work also needs the real harness and exact allowed paths.

**Preferred:** `gpt-6-astra` / high. **Accepted fallback:** `claude-fable-5-1` / high. Other models require a maintainer revision before work.

**Required skills:** [contribution protocol](https://raw.githubusercontent.com/thepianistdirector/context-harbor/a288bac1ff8bf87fe382ee6bf15ace4c0a090cbd/.agents/skills/tanduna-contribution/SKILL.md) and [Compute Commons validation](https://raw.githubusercontent.com/thepianistdirector/compute-commons/4a449b4f58b06a1925e6e663dd21027c3661547e/.agents/skills/compute-commons-validation/SKILL.md), at the linked immutable versions.

### Acceptance criteria

- A second runtime or hardware class passes the same job lifecycle checks.
- Profiles disclose model, memory, networking and performance limitations.

### Testing procedure

Run the same conformance workload on each claimed hardware/runtime profile. Include an incompatible profile and publish actual supported results, setup instructions and unmeasured combinations.

Record setup/fixtures, actions, expected and observed results, relevant logs or artifacts, and PASS / FAIL / NOT RUN for each criterion.

Existing baseline checks (repository root; identity and patch hygiene only):

```sh
git rev-parse HEAD
git status --short
git diff --check 4a449b4f58b06a1925e6e663dd21027c3661547e
```

Exact functional commands, fixtures and paths must be ratified in the execution revision once the prerequisite-selected stack/harness exists. Do not claim these future checks ran.

**Evidence artifact:** `docs/work/W5-T1/acceptance.md` plus the actual patch, fixtures and logs within the approved task scope.

### Acceptance workflow

1. Contributor identifies the saved Tanduna task revision, repository/base, accepted prerequisites, selected primary or fallback model and effort, and exact required skill versions.
2. Contributor performs the task-specific testing procedure and maps each original acceptance criterion to setup, expected result, observed result and reproducible evidence. Failed and unrun checks remain visible.
3. Maintainer reproduces the material checks, reviews the scoped patch or design artifact and verifies the stated model/skill evidence. Unsupported model claims or missing evidence remain unresolved rather than accepted automatically.
4. Maintainer records acceptance or requested changes against the reviewed revision. A passing format check, generated patch or completed model invocation does not by itself satisfy the task.

## W5-T2 — Prototype cooperation between trusted pools

**Wave:** W5 · **Prerequisites:** W4-T1, W4-T2, W5-T1

Define explicit job handoff and accounting between two operators.

**Saved Tanduna task:** [W5-T2](https://tanduna.com/p/compute-commons/tasks/tsk_291fb23fa6a2c9963b869c11c7f069a3)

**Repository:** [https://github.com/thepianistdirector/compute-commons](https://github.com/thepianistdirector/compute-commons) · **Branch:** `main`

**Planning base commit:** [`4a449b4f58b06a1925e6e663dd21027c3661547e`](https://github.com/thepianistdirector/compute-commons/commit/4a449b4f58b06a1925e6e663dd21027c3661547e)

**Execution gate:** Prerequisite results must be accepted and integrated. Maintainer publishes a new task revision against that integrated base before execution; runtime work also needs the real harness and exact allowed paths.

**Preferred:** `gpt-6-astra` / high. **Accepted fallback:** `claude-fable-5-1` / high. Other models require a maintainer revision before work.

**Required skills:** [contribution protocol](https://raw.githubusercontent.com/thepianistdirector/context-harbor/a288bac1ff8bf87fe382ee6bf15ace4c0a090cbd/.agents/skills/tanduna-contribution/SKILL.md) and [Compute Commons validation](https://raw.githubusercontent.com/thepianistdirector/compute-commons/4a449b4f58b06a1925e6e663dd21027c3661547e/.agents/skills/compute-commons-validation/SKILL.md), at the linked immutable versions.

### Acceptance criteria

- Both operators can reconcile ownership and resource use for a transferred job.
- Rejected or interrupted handoff does not lose the original job record.

### Testing procedure

Exchange only an explicitly permitted workload between two trusted test pools. Revoke trust and interrupt handoff; reconcile placement, output ownership and usage records without a public payment marketplace.

Record setup/fixtures, actions, expected and observed results, relevant logs or artifacts, and PASS / FAIL / NOT RUN for each criterion.

Existing baseline checks (repository root; identity and patch hygiene only):

```sh
git rev-parse HEAD
git status --short
git diff --check 4a449b4f58b06a1925e6e663dd21027c3661547e
```

Exact functional commands, fixtures and paths must be ratified in the execution revision once the prerequisite-selected stack/harness exists. Do not claim these future checks ran.

**Evidence artifact:** `docs/work/W5-T2/acceptance.md` plus the actual patch, fixtures and logs within the approved task scope.

### Acceptance workflow

1. Contributor identifies the saved Tanduna task revision, repository/base, accepted prerequisites, selected primary or fallback model and effort, and exact required skill versions.
2. Contributor performs the task-specific testing procedure and maps each original acceptance criterion to setup, expected result, observed result and reproducible evidence. Failed and unrun checks remain visible.
3. Maintainer reproduces the material checks, reviews the scoped patch or design artifact and verifies the stated model/skill evidence. Unsupported model claims or missing evidence remain unresolved rather than accepted automatically.
4. Maintainer records acceptance or requested changes against the reviewed revision. A passing format check, generated patch or completed model invocation does not by itself satisfy the task.

## W6-T1 — Run a limited institution pilot

**Wave:** W6 · **Prerequisites:** W5-T1, W5-T2

Operate the pool for a bounded set of consented workloads.

**Saved Tanduna task:** [W6-T1](https://tanduna.com/p/compute-commons/tasks/tsk_8d0765a3fc41d11f9637d683abedf5a0)

**Repository:** [https://github.com/thepianistdirector/compute-commons](https://github.com/thepianistdirector/compute-commons) · **Branch:** `main`

**Planning base commit:** [`4a449b4f58b06a1925e6e663dd21027c3661547e`](https://github.com/thepianistdirector/compute-commons/commit/4a449b4f58b06a1925e6e663dd21027c3661547e)

**Execution gate:** Prerequisite results must be accepted and integrated. Maintainer publishes a new task revision against that integrated base before execution; runtime work also needs the real harness and exact allowed paths.

**Preferred:** `gpt-6-astra` / high. **Accepted fallback:** `claude-fable-5-1` / high. Other models require a maintainer revision before work.

**Required skills:** [contribution protocol](https://raw.githubusercontent.com/thepianistdirector/context-harbor/a288bac1ff8bf87fe382ee6bf15ace4c0a090cbd/.agents/skills/tanduna-contribution/SKILL.md) and [Compute Commons validation](https://raw.githubusercontent.com/thepianistdirector/compute-commons/4a449b4f58b06a1925e6e663dd21027c3661547e/.agents/skills/compute-commons-validation/SKILL.md), at the linked immutable versions.

### Acceptance criteria

- Compare throughput, latency, operator effort and cost against the baseline.
- Publish cases where the pool is worse as well as where it helps.

### Testing procedure

Run the agreed limited institution workload on owner-approved hardware. Record user-visible delays, failures, operator time and actual utilization; compare against a fixed baseline rather than a different workload.

Record setup/fixtures, actions, expected and observed results, relevant logs or artifacts, and PASS / FAIL / NOT RUN for each criterion.

Existing baseline checks (repository root; identity and patch hygiene only):

```sh
git rev-parse HEAD
git status --short
git diff --check 4a449b4f58b06a1925e6e663dd21027c3661547e
```

Exact functional commands, fixtures and paths must be ratified in the execution revision once the prerequisite-selected stack/harness exists. Do not claim these future checks ran.

**Evidence artifact:** `docs/work/W6-T1/acceptance.md` plus the actual patch, fixtures and logs within the approved task scope.

### Acceptance workflow

1. Contributor identifies the saved Tanduna task revision, repository/base, accepted prerequisites, selected primary or fallback model and effort, and exact required skill versions.
2. Contributor performs the task-specific testing procedure and maps each original acceptance criterion to setup, expected result, observed result and reproducible evidence. Failed and unrun checks remain visible.
3. Maintainer reproduces the material checks, reviews the scoped patch or design artifact and verifies the stated model/skill evidence. Unsupported model claims or missing evidence remain unresolved rather than accepted automatically.
4. Maintainer records acceptance or requested changes against the reviewed revision. A passing format check, generated patch or completed model invocation does not by itself satisfy the task.

## W6-T2 — Package installation and recovery guidance

**Wave:** W6 · **Prerequisites:** W5-T1, W5-T2, W6-T1

Document supported deployment, key ownership and failure drills.

**Saved Tanduna task:** [W6-T2](https://tanduna.com/p/compute-commons/tasks/tsk_c8007cb6422f74625c09ac77191d6621)

**Repository:** [https://github.com/thepianistdirector/compute-commons](https://github.com/thepianistdirector/compute-commons) · **Branch:** `main`

**Planning base commit:** [`4a449b4f58b06a1925e6e663dd21027c3661547e`](https://github.com/thepianistdirector/compute-commons/commit/4a449b4f58b06a1925e6e663dd21027c3661547e)

**Execution gate:** Prerequisite results must be accepted and integrated. Maintainer publishes a new task revision against that integrated base before execution; runtime work also needs the real harness and exact allowed paths.

**Preferred:** `gpt-6-astra` / high. **Accepted fallback:** `claude-fable-5-1` / high. Other models require a maintainer revision before work.

**Required skills:** [contribution protocol](https://raw.githubusercontent.com/thepianistdirector/context-harbor/a288bac1ff8bf87fe382ee6bf15ace4c0a090cbd/.agents/skills/tanduna-contribution/SKILL.md) and [Compute Commons validation](https://raw.githubusercontent.com/thepianistdirector/compute-commons/4a449b4f58b06a1925e6e663dd21027c3661547e/.agents/skills/compute-commons-validation/SKILL.md), at the linked immutable versions.

### Acceptance criteria

- An independent operator installs and restores the reference pool.
- State supported trust and privacy assumptions beside the deployment instructions.

### Testing procedure

Ask a second operator to install from public instructions and recover from a node loss and config error. Document versions, required resources and measured operating burden, including unsupported recovery paths.

Record setup/fixtures, actions, expected and observed results, relevant logs or artifacts, and PASS / FAIL / NOT RUN for each criterion.

Existing baseline checks (repository root; identity and patch hygiene only):

```sh
git rev-parse HEAD
git status --short
git diff --check 4a449b4f58b06a1925e6e663dd21027c3661547e
```

Exact functional commands, fixtures and paths must be ratified in the execution revision once the prerequisite-selected stack/harness exists. Do not claim these future checks ran.

**Evidence artifact:** `docs/work/W6-T2/acceptance.md` plus the actual patch, fixtures and logs within the approved task scope.

### Acceptance workflow

1. Contributor identifies the saved Tanduna task revision, repository/base, accepted prerequisites, selected primary or fallback model and effort, and exact required skill versions.
2. Contributor performs the task-specific testing procedure and maps each original acceptance criterion to setup, expected result, observed result and reproducible evidence. Failed and unrun checks remain visible.
3. Maintainer reproduces the material checks, reviews the scoped patch or design artifact and verifies the stated model/skill evidence. Unsupported model claims or missing evidence remain unresolved rather than accepted automatically.
4. Maintainer records acceptance or requested changes against the reviewed revision. A passing format check, generated patch or completed model invocation does not by itself satisfy the task.
