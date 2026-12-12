"""Bounded local search over resource subsets, with optional in-memory regression."""

from dataclasses import replace
from itertools import combinations
from statistics import median

from .exchange import export
from .plan import Request, _label, _number, inspect, schedule

OBJECTIVES = {"energy": "estimated_j", "finish": "finish_s", "transfer": "transfer_mib"}


def _estimate(job, history):
    if not isinstance(history, list) or len(history) > 1000:
        raise ValueError("At most 1000 observations")
    samples = {node.name: [] for node in job.nodes}
    for h in history:
        if not isinstance(h, dict) or set(h) != {"node", "transfer_mib", "work_s"}:
            raise ValueError("Expected a node, transfer_mib and work_s per observation")
        _label(h["node"])
        if h["node"] not in samples:
            raise ValueError("Only include history for shared profiles")
        _number(h["transfer_mib"], "transfer_mib")
        _number(h["work_s"], "work_s", 1)
        target = 0 if h["node"] == job.local else job.transfer_mib
        samples[h["node"]].append((abs(h["transfer_mib"] - target), h["work_s"]))

    nodes = []
    learned = []
    for node in job.nodes:
        observations = samples[node.name]
        if len(observations) >= 3:
            # Nearest input sizes for this tile kernel. Prefer slower times on a tie.
            neighbors = sorted(observations, key=lambda p: (p[0], -p[1]))[:3]
            prediction = median(t for _, t in neighbors)
            node = replace(node, work_s=max(node.work_s, prediction))
            learned.append(node.name)
        nodes.append(node)
    return replace(job, nodes=nodes), learned


def suggest(data):
    if not isinstance(data, dict) or set(data) != {"request", "include", "history", "goal"}:
        raise ValueError("Provide request, include, history and goal")
    goal = data["goal"]
    if not isinstance(goal, str) or goal not in OBJECTIVES:
        raise ValueError("Choose finish, energy or transfer")
    files = export(dict(request=data["request"], include=data["include"]))
    base = Request.parse(files["scenario.json"])
    if len(base.nodes) > 9 or base.parts > 256 or not base.partitionable:
        raise ValueError("Local search accepts up to 9 devices and 256 independent parts")
    job, learned = _estimate(base, data["history"])
    graph = inspect(job)
    excluded = {name: g["refusals"] for name, g in graph.items() if g["refusals"]}
    options = [n for n in job.nodes if n.name not in excluded and n.name != job.local]
    local = next(n for n in job.nodes if n.name == job.local)
    candidates = []
    checked = 0
    if local.name not in excluded:
        for size in range(len(options) + 1):
            for extra in combinations(options, size):
                checked += 1
                devices = [local, *extra]
                run = schedule(job, graph, devices)
                if not run["meets_deadline"]:
                    continue
                names = [n.name for n in devices]
                score = (run[OBJECTIVES[goal]], run["finish_s"], len(names), names)
                candidates.append((score, names, run))

    result = dict(
        mode="simulation",
        goal=goal,
        estimator="local-knn" if learned else "declared",
        learned=learned,
        work_s={n.name: n.work_s for n in job.nodes},
        excluded=excluded,
        alternatives_checked=checked,
        proposal=None,
    )
    if not candidates:
        return result | {
            "reason": "No permitted subset including the local slot meets the deadline."
        }
    _, names, run = min(candidates)
    proposal = files["proposal.json"] | {"use": names}
    return result | dict(
        proposal=proposal,
        estimated_j=run["estimated_j"],
        transfer_mib=run["transfer_mib"],
        finish_s=run["finish_s"],
        slack_s=job.deadline_s - run["finish_s"],
        reason=f"Lowest {OBJECTIVES[goal]} among {len(candidates)} on-time subsets. "
        "Ties prefer earlier completion, then fewer slots.",
    )
