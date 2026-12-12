"""Replay a lab queue in logical ticks with fixed, local hash work."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from dataclasses import asdict, dataclass
from fractions import Fraction

from compute_commons.admission import evaluate_pool
from compute_commons.models import (
    MemorySpec,
    NetworkSpec,
    NodeCapabilities,
    OwnerPolicy,
    Provenance,
    WorkloadSpec,
)


@dataclass(frozen=True)
class Job:
    name: str
    team: str
    arrival: int
    duration: int
    retry: bool = False  # Explicit opt-in for one repeat of this idempotent hash job.
    zone: str = "lab"
    memory: int = 6
    cancel_at: int | None = None

    def spec(self) -> WorkloadSpec:
        return WorkloadSpec(self.name, "batch", "hash", self.memory, self.zone, "no_persist")


@dataclass
class Attempt:
    job: Job
    number: int
    ready: int
    start: int
    turns: dict[str, int]
    digest: bytes = b""


def _slot(name: str) -> NodeCapabilities:
    zones = ("lab", "east-only") if name == "east" else ("lab",)
    return NodeCapabilities(
        node_id=name,
        display_name=name,
        owner="lab",
        os="simulated",
        accelerator="none",
        memory=MemorySpec(6, 6, "system_ram", Provenance.ESTIMATED),
        runtimes={"hash": "sha256"},
        network=NetworkSpec(zones, "loopback", provenance=Provenance.ESTIMATED),
        policy=OwnerPolicy(True, ("batch",), (), 1, 6, ("no_persist",)),
    )


def simulate(
    jobs: list[Job],
    *,
    loss_at: int | None = None,
    single: bool = False,
    weights: dict[str, int] | None = None,
) -> dict:
    """Count starts per weight, using the input order to break simultaneous ties."""
    starts = dict.fromkeys(sorted({j.team for j in jobs}), 0)
    if weights is None:
        weights = dict.fromkeys(starts, 1)
    if set(weights) != set(starts) or any(type(w) is not int or w < 1 for w in weights.values()):
        raise ValueError("Provide one positive integer weight per team")
    if loss_at is not None and (single or type(loss_at) is not int or loss_at < 0):
        raise ValueError("Loss requires an East slot and a nonnegative integer tick")
    if len(set(j.name for j in jobs)) != len(jobs):
        raise ValueError("Duplicate job")
    for job in jobs:
        if (
            any(type(x) is not int for x in (job.arrival, job.duration, job.memory))
            or job.arrival < 0
            or job.duration < 1
            or job.memory < 1
            or (
                job.cancel_at is not None
                and (type(job.cancel_at) is not int or job.cancel_at < job.arrival)
            )
            or type(job.retry) is not bool
        ):
            raise ValueError("Invalid job timing, reservation or retry flag")

    nodes = {key: _slot(key) for key in (["west"] if single else ["east", "west"])}
    waiting = [(j, 1, j.arrival) for j in jobs]
    running: dict[str, Attempt] = {}
    history = []
    blocked = {}
    cancelled_before_start = []
    cancelled_before_retry = []
    results = {}
    reserved = Counter()
    tick = capacity = idle = 0
    while waiting or running:
        # A completion at a boundary precedes a loss at that same boundary.
        if tick == loss_at:
            del nodes["east"]
        for key, attempt in list(running.items()):
            job = attempt.job
            elapsed = tick - attempt.start
            done = elapsed == job.duration
            cancelled = tick == job.cancel_at
            if not done and not cancelled and key in nodes:
                continue
            del running[key]
            result = attempt.digest.hex() if done else None
            if done:
                results[job.name] = result
            elif not cancelled and job.retry and attempt.number == 1:
                waiting.append((job, 2, tick))
            reserved[job.team] += elapsed * job.memory
            history.append(
                dict(
                    job=job.name,
                    team=job.team,
                    node=key,
                    attempt=attempt.number,
                    start=attempt.start,
                    end=tick,
                    wait=attempt.start - attempt.ready,
                    outcome="completed" if done else "cancelled" if cancelled else "lost",
                    result=result,
                    starts_before=attempt.turns,
                    reserved_gib_ticks=elapsed * job.memory,
                )
            )

        for item in waiting.copy():
            if item[0].cancel_at == tick:
                bucket = cancelled_before_start if item[1] == 1 else cancelled_before_retry
                bucket.append(item[0].name)
                waiting.remove(item)

        # This trace has no joins. An incompatible job cannot become eligible later.
        free = [node for key, node in nodes.items() if key not in running]
        while free:
            shares = {team: Fraction(count, weights[team]) for team, count in starts.items()}
            eligible = (item for item in waiting if item[2] <= tick)
            for item in sorted(eligible, key=lambda x: (shares[x[0].team], x[2])):
                job, number, ready = item
                selected = evaluate_pool(free, job.spec()).selected_node_id
                if selected is None:
                    pool = evaluate_pool(list(nodes.values()), job.spec())
                    if pool.selected_node_id is None:
                        blocked[job.name] = {
                            d.node_id: [r.code.value for r in d.reasons] for d in pool.decisions
                        }
                        waiting.remove(item)
                    continue
                waiting.remove(item)
                free.remove(nodes[selected])
                running[selected] = Attempt(job, number, ready, tick, starts.copy())
                starts[job.team] += 1
                break
            else:
                break

        if not waiting and not running:
            break
        capacity += len(nodes)
        idle += len(free)
        for attempt in running.values():
            attempt.digest = hashlib.sha256(attempt.digest + attempt.job.name.encode()).digest()
        tick += 1

    history.sort(key=lambda a: (a["start"], a["node"]))
    usage = Counter()
    for entry in history:
        usage[entry["outcome"]] += entry["end"] - entry["start"]
    if sum(usage.values()) + idle != capacity:
        raise RuntimeError("Receipt does not reconcile")
    return dict(
        mode="simulation",
        jobs=[asdict(j) for j in jobs],
        weights=weights,
        initial_nodes=1 if single else 2,
        loss_at=loss_at,
        elapsed_ticks=tick,
        attempts=history,
        results=results,
        blocked=blocked,
        reserved_gib_ticks=dict(reserved),
        available_slot_ticks=capacity,
        useful_slot_ticks=usage["completed"],
        lost_slot_ticks=usage["lost"],
        cancelled_slot_ticks=usage["cancelled"],
        cancelled_before_start=cancelled_before_start,
        cancelled_before_retry=cancelled_before_retry,
        idle_slot_ticks=idle,
    )


def demo(scenario: str = "loss") -> dict:
    jobs = [Job("long", "A", 0, 3, retry=True), Job("short", "A", 0, 2), Job("urgent", "B", 1, 1)]
    return simulate(jobs, single=scenario == "single", loss_at=1 if scenario == "loss" else None)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", choices=("single", "intact", "loss"), default="loss")
    parser.add_argument("--json", action="store_true", help="Include inputs and result digests")
    args = parser.parse_args(argv)
    receipt = demo(args.scenario)
    if args.json:
        print(json.dumps(receipt, indent=2))
        return 0
    print(f"LAB QUEUE   /   SIMULATION   /   {args.scenario.upper()}")
    if args.scenario == "loss":
        print("East leaves at tick 1. Team B arrives. Each start counts as a turn.")
    print("Ticks   Slot   Team   Job      Try   Wait   GiB-ticks   Outcome")
    for a in receipt["attempts"]:
        print(
            f"{a['start']}–{a['end']}     {a['node']:<7}{a['team']:<7}{a['job']:<9}"
            f"{a['attempt']:<6}{a['wait']:<7}{a['reserved_gib_ticks']:<12}{a['outcome']}"
        )
        if a["job"] == "urgent" and args.scenario == "loss":
            turns = a["starts_before"]
            print(f"        Turns before this start   B {turns['B']}   A {turns['A']}")
    print(
        f"Slot-ticks   {receipt['available_slot_ticks']} available   "
        f"{receipt['useful_slot_ticks']} useful   {receipt['lost_slot_ticks']} lost   "
        f"{receipt['idle_slot_ticks']} idle"
    )
    print(f"Accepted results   {len(receipt['results'])}   /   Use --json for the receipt.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
