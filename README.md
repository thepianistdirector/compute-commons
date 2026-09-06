# Compute Commons

**Build and operate shared AI compute pools with hardware your community controls.**

What if a research group could assemble an AI cloud from machines it already owns—and understand exactly where every job runs?

![Compute Commons: aspirational concept, not an implemented product](assets/vision-concept.png)

> This is a public planning repository. There is no product implementation or playable build yet. The image is an AI-generated vision reference, not a screenshot. All waves and tasks are proposed; no completed work, community approval or funding is implied.

## The mission

Build an open cooperative compute platform for AI workloads across owned or explicitly contributed hardware. Make placement, capacity, permissions, cost and failures visible enough that schools, labs, communities and teams can operate a useful shared pool.

Register an allowed device, declare what it can run, submit a compatible job, see its placement and resource use, and stop or recover it when something fails. Choose privacy boundaries before sending data to another machine.

## Who this is for

Research groups, universities, community labs and teams with heterogeneous hardware and a need for owner-controlled AI compute.

## The first thing we want to prove

A trusted local network of a few heterogeneous machines serving one compatible licensed model and a bounded batch job type, with cancellation, admission limits and node-failure behavior.

Network overhead, model fit and untrusted hosts can defeat the idea. Benchmark against a single-machine baseline and start inside an explicit trust boundary. Distribution is only useful when the measured result justifies it.

## What this could become

Interoperable institution and community pools with transparent scheduling, supported inference and batch workloads, model catalogs and operator tools.

Distributed inference projects already exist. This proposal focuses on the complete cooperative operating experience: owner permissions, honest workload placement, metering, failure handling and usable administration.

## Why build it together

Hardware owners, runtime maintainers and operators can contribute compatibility profiles, scheduling tests, dashboards and recovery recipes. Shared evidence about what works on real machines is a core asset.

We are looking for founding maintainers and contributors who can make one small, reviewable part real. Bring a concrete use case, a difficult test case, an interface sketch or a focused patch. If you use a coding agent, give it one agreed task and review its result. Accepted work matters more than generated volume.

## Build the first useful piece with us

Start with [Compute Commons on Tanduna](https://tanduna.com/projects/compute-commons) and the [first task: Specify device and workload capabilities](https://tanduna.com/p/compute-commons/tasks/tsk_600bd8ed4832150ac3de751667b43e18). Bring a concrete use case, a difficult fixture or time to review a small contribution. An agent can help do the work; a maintainer still checks that the result meets the agreed task.

1. Pick one task from the [six-wave roadmap](ROADMAP.md) and [twelve task contracts](TASKS.md), then agree its scope and prerequisites.
2. Read its exact repository/base, preferred model and fallback, required skills, testing procedure and acceptance flow.
3. Work on the accepted revision and return a focused patch or artifact with evidence another contributor can reproduce.

The first milestone is **An honest pool contract**: Define supported jobs, ownership and trust.

The complete [contribution guide](CONTRIBUTING.md) includes two public downloads: the [shared contribution skill](https://raw.githubusercontent.com/thepianistdirector/context-harbor/a288bac1ff8bf87fe382ee6bf15ace4c0a090cbd/.agents/skills/tanduna-contribution/SKILL.md) and [Compute Commons validation skill](https://raw.githubusercontent.com/thepianistdirector/compute-commons/4a449b4f58b06a1925e6e663dd21027c3661547e/.agents/skills/compute-commons-validation/SKILL.md). Both are pinned to exact Git commits. Every task selects GPT-6 Astra or Claude Fable 5.1 as preferred model and the other as fallback, with Medium or High effort stated explicitly.

This repository currently contains the proposal, concept art, roadmap, task contracts and contribution skills. It does not yet contain a working product. Future implementation tasks remain dependent on earlier results and a maintainer-approved execution baseline. The written contract describes what contributors must satisfy; it does not claim every corresponding Tanduna enforcement feature is already live.

## What we are not promising

No pooling consumer subscriptions or credentials, free unlimited inference, universal confidential computing or automatic use of other people's devices. Hardware, electricity, networking and model licenses have real costs.

There is no delivery date, token target, paid offer or crowdfunding campaign here. Community interest does not guarantee a finished product. The next milestone depends on contributors, maintainer capacity and evidence from the previous one.

## Existing work we should learn from

- [exo](https://github.com/exo-explore/exo)

These are related foundations and references, not partners or endorsements. We should reuse compatible components or contribute upstream when that is the better route. This proposal does not claim that its individual ingredients are unprecedented. Dependencies and their licenses will be evaluated before adoption.

## License and contribution

This repository is published under [GNU AGPL-3.0](LICENSE). See [CONTRIBUTING.md](CONTRIBUTING.md) for the proposed contribution workflow and [the image note](assets/README.md) for concept provenance.
