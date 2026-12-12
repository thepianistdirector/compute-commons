"""Compare energy reservations under repeated shortages using the same loan trace."""

from collections import Counter
from copy import deepcopy
from dataclasses import replace

from .loan import Trial, replay, verify
from .plan import Request, _number, compare, inspect


def _day(spec, day, protection):
    trace = deepcopy(spec["trial"])
    trace["loan"] += f"-d{day}"
    raw = trace["request"]
    local = raw["local"]
    shortage = day in spec["shortage_days"]
    protected = {}
    deferred = 0
    initial = inspect(Request.parse(raw))
    for node in raw["nodes"]:
        name = node["name"]
        if name == local:
            continue
        if shortage and node["region"] == spec["region"]:
            node["opt_in"] = False
        if not node["opt_in"] or initial[name]["refusals"]:
            continue
        # Competing demand consumes the owner's daily allowance before the school arrives.
        budget = node["energy_j"]
        protected[name] = min(protection, budget)
        competing = min(budget - protected[name], spec["competing_j"])
        deferred += min(budget, spec["competing_j"]) - competing
        node["energy_j"] -= competing

    job = Request.parse(raw)
    # A tile ending exactly at withdrawal is still accepted, as in loan.replay.
    baseline = replace(
        job,
        nodes=[
            replace(n, stop_s=min(n.stop_s, trace["revoke_s"])) if n.name == trace["node"] else n
            for n in job.nodes
        ],
    )
    single = compare(baseline, inspect(baseline))["fastest_single"]
    run = replay(trace)
    checked = verify(dict(trial=trace, school=run["school"], owner=run["owner"]))
    spent = Counter()
    violations = restarts = 0
    for row in run["owner"]:
        if row["node"] != local:
            spent[row["node"]] += row["estimated_j"]
        restarts += int(row["attempt"] > 1)
        violations += int(row["node"] == trace["node"] and row["start_s"] >= trace["revoke_s"])
    unused = sum(max(0, amount - spent[name]) for name, amount in protected.items())
    return dict(
        day=day,
        loan=trace["loan"],
        shortage=shortage,
        settled=checked["settled"] and run["settled"],
        restarts=restarts,
        lenders=dict(spent),
        transfer_mib=run["transfer_mib"],
        estimated_j=run["estimated_j"],
        new_starts_after_revocation=violations,
        on_time=run["deadline_met"],
        newly_on_time=run["deadline_met"] and not single["meets_deadline"],
        single_finish_s=single["finish_s"],
        shared_finish_s=run["finish_s"],
        overrun_s=None if not run["completions"] else max(0, run["finish_s"] - job.deadline_s),
        deferred_other_j=deferred,
        unused_protection_j=unused,
    )


def _period(spec, protection):
    days = [_day(spec, n + 1, protection) for n in range(spec["days"])]
    totals = {
        key: sum(d[key] for d in days)
        for key in (
            "on_time",
            "newly_on_time",
            "estimated_j",
            "transfer_mib",
            "deferred_other_j",
            "unused_protection_j",
            "new_starts_after_revocation",
        )
    }
    return dict(days=days, settled_days=sum(d["settled"] for d in days), **totals)


def drill(spec):
    if not isinstance(spec, dict) or set(spec) != {
        "days",
        "shortage_days",
        "region",
        "trial",
        "protected_j",
        "competing_j",
    }:
        raise ValueError("Provide the loan trial, days, shortage, region and daily quotas")
    trial = Trial.parse(spec["trial"])
    if len(trial.loan) > 43 or trial.request.parts > 128 or len(trial.request.nodes) > 10:
        raise ValueError("Use a short loan label, at most 10 slots and 128 tiles")
    _number(spec["days"], "days", 1, 31)
    for key in ("protected_j", "competing_j"):
        _number(spec[key], key)
    if spec["region"] not in [
        n.region for n in trial.request.nodes if n.name != trial.request.local
    ]:
        raise ValueError("Specify a lending region")
    days = spec["shortage_days"]
    if not isinstance(days, list):
        raise ValueError("List shortage days")
    for d in days:
        _number(d, "day", 1, spec["days"])
    if len(days) != len(set(days)):
        raise ValueError("Repeated day")
    return dict(
        mode="simulation", unreserved=_period(spec, 0), reserved=_period(spec, spec["protected_j"])
    )
