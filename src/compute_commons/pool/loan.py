"""Simulate one withdrawal and an interrupted receipt channel for a fixed school job."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from dataclasses import dataclass, replace

from .plan import Request, _label, _number, inspect, schedule


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


@dataclass(frozen=True)
class Trial:
    request: Request
    loan: str
    node: str
    disconnect_s: int
    revoke_s: int
    reconnect_s: int

    @classmethod
    def parse(cls, obj):
        if not isinstance(obj, dict):
            raise ValueError("Expected a loan scenario")
        request = Request.parse(obj.get("request"))
        try:
            trial = cls(**{**obj, "request": request})
        except TypeError as exc:
            raise ValueError("Expected loan, node and three event times") from exc
        _label(trial.loan)
        _label(trial.node)
        if trial.node not in {d.name for d in request.nodes} or not request.partitionable:
            raise ValueError("Use a listed node and independent tiles")
        for field in ("disconnect_s", "revoke_s", "reconnect_s"):
            _number(getattr(trial, field), field)
        if not trial.disconnect_s <= trial.revoke_s < trial.reconnect_s:
            raise ValueError("Revoke while the receipt channel is offline")
        return trial


def _trace(raw):
    trial = Trial.parse(raw)
    job = trial.request
    graph = inspect(job)
    devices = {d.name: d for d in job.nodes}
    plan = schedule(job, graph, job.nodes)
    fingerprint = hashlib.sha256(canonical(raw["request"]).encode()).hexdigest()
    rows = []
    returns = []
    consumed = Counter()
    ready = {d.name: max(d.ready_s, trial.revoke_s) for d in job.nodes}

    def record(slot, index, attempt, end):
        name = slot["node"]
        device = devices[name]
        elapsed = end - slot["start_s"]
        work = range(32 * index, 32 * (index + 1))
        accepted = end == slot["end_s"]
        rows.append(
            dict(
                loan=trial.loan,
                job=fingerprint,
                part=index,
                attempt=attempt,
                node=name,
                start_s=slot["start_s"],
                end_s=end,
                outcome="accepted" if accepted else "withdrawn",
                value=sum(i * i for i in work) if accepted else None,
                estimated_j=elapsed * device.watts,
                transfer_mib=min(graph[name]["transfer_mib"], elapsed * device.rate_mib_s),
            )
        )
        consumed[name] += elapsed * device.watts
        ready[name] = max(ready[name], end)

    for slot in plan["parts"]:
        end = slot["end_s"]
        index = slot["part"]
        if slot["node"] == trial.node and end > trial.revoke_s:
            started = slot["start_s"] < trial.revoke_s
            returns.append((index, 2 if started else 1))
            if not started:
                continue
            end = trial.revoke_s
        record(slot, index, 1, end)

    if returns:
        # Keep every surviving reservation. Only the withdrawn slot loses its booking.
        survivors = [
            replace(d, ready_s=ready[d.name], energy_j=d.energy_j - consumed[d.name])
            for d in job.nodes
            if d.name != trial.node
        ]
        rest = schedule(replace(job, parts=len(returns)), graph, survivors)
        for slot in rest["parts"]:
            index, attempt = returns[slot["part"]]
            record(slot, index, attempt, slot["end_s"])
    rows.sort(key=lambda r: (r["end_s"], r["part"]))
    return trial, rows


def _key(row):
    if not isinstance(row, dict):
        raise ValueError("Expected a receipt row")
    return canonical([row.get(k) for k in ("loan", "job", "part", "attempt")])


def _check(expected, school, owner):
    truth = {_key(r): canonical(r) for r in expected}
    differences = []
    duplicates = 0
    for side, ledger in (("school", school), ("owner", owner)):
        if not isinstance(ledger, list):
            raise ValueError("Expected two receipt lists")
        seen = {}
        for row in ledger:
            key = _key(row)
            value = canonical(row)
            if key in seen and seen[key] == value:
                duplicates += 1
                continue
            if truth.get(key) != value:
                differences.append(dict(side=side, key=key, issue="unexpected or altered"))
            seen[key] = value
        for key in sorted(truth.keys() - seen.keys()):
            differences.append(dict(side=side, key=key, issue="missing"))
    return dict(
        mode="simulation", settled=not differences, differences=differences, duplicates=duplicates
    )


def verify(data):
    if not isinstance(data, dict) or set(data) != {"trial", "owner", "school"}:
        raise ValueError("Supply trial, school and owner")
    _, expected = _trace(data["trial"])
    return _check(expected, data["school"], data["owner"])


def replay(raw):
    trial, owner = _trace(raw)
    before, delayed, after = [], [], []
    devices = {d.name: d for d in trial.request.nodes}
    for row in owner:
        # Reconstruct charges from event times and the school's agreed rate card.
        device = devices[row["node"]]
        seconds = row["end_s"] - row["start_s"]
        mib = 0 if device.name == trial.request.local else trial.request.transfer_mib
        receipt = dict(
            row,
            estimated_j=seconds * device.watts,
            transfer_mib=min(mib, seconds * device.rate_mib_s),
        )
        if row["end_s"] < trial.disconnect_s:
            before.append(receipt)
        elif row["end_s"] < trial.reconnect_s:
            delayed.append(receipt)
        else:
            after.append(receipt)
    # Reconnect and drain the buffer (one duplicate) before live delivery resumes.
    messages = before + delayed[::-1] + delayed[:1] + after
    school = list({_key(r): r for r in messages}.values())
    partials = {r["part"]: r["value"] for r in owner if r["outcome"] == "accepted"}
    complete = len(partials) == trial.request.parts
    finish = max((r["end_s"] for r in owner), default=0) if complete else None
    return {
        **_check(owner, messages, owner),
        "owner": owner,
        "school": school,
        "buffered_receipts": len(delayed),
        "estimated_j": sum(r["estimated_j"] for r in owner),
        "transfer_mib": sum(r["transfer_mib"] for r in owner),
        "result": sum(partials.values()) if complete else None,
        "completions": int(complete),
        "finish_s": finish,
        "deadline_met": complete and finish <= trial.request.deadline_s,
        "settled_s": max([trial.reconnect_s] + [r["end_s"] for r in owner]),
    }
