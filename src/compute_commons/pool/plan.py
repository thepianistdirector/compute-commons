"""Fixed-size independent tiles. All clocks and capacities are supplied by the caller."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


def _number(value, name, minimum=0, maximum=10**9):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"Expected integer {name} in [{minimum}, {maximum}]")


def _label(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,47}", value):
        raise ValueError("Use short lowercase labels")


@dataclass(frozen=True)
class Device:
    name: str
    kind: str
    region: str
    opt_in: bool
    memory_gib: int
    disk_gib: int
    ready_s: int
    stop_s: int
    work_s: int
    rate_mib_s: int
    watts: int
    energy_j: int
    battery_pct: int | None = None
    temperature_c: int | None = None
    metered: bool | None = None

    def __post_init__(self):
        _label(self.name)
        _label(self.region)
        if self.kind not in ("cpu", "gpu", "phone", "high-memory", "data-center"):
            raise ValueError("Unknown execution device")
        if type(self.opt_in) is not bool:
            raise ValueError("Explicit owner consent required")
        for field in ("memory_gib", "disk_gib", "work_s", "rate_mib_s", "watts"):
            _number(getattr(self, field), field, 1)
        for field in ("ready_s", "stop_s", "energy_j"):
            _number(getattr(self, field), field)
        if self.kind == "phone":
            _number(self.battery_pct, "battery_pct", 0, 100)
            _number(self.temperature_c, "temperature_c", -50, 120)
            if type(self.metered) is not bool:
                raise ValueError("Phone network state required")
        elif any(x is not None for x in (self.battery_pct, self.temperature_c, self.metered)):
            raise ValueError("Only a phone can declare mobile state")


@dataclass(frozen=True)
class Request:
    schema: str
    local: str
    parts: int
    partitionable: bool
    engine: str
    memory_gib: int
    disk_gib: int
    regions: list[str]
    transfer_mib: int
    deadline_s: int
    nodes: list[Device]

    @classmethod
    def parse(cls, raw: dict):
        if not isinstance(raw, dict) or not isinstance(raw.get("nodes"), list):
            raise ValueError("Expected a request with nodes")
        if not 1 <= len(raw["nodes"]) <= 50:
            raise ValueError("Provide 1 to 50 nodes")
        try:
            nodes = [Device(**row) for row in raw["nodes"]]
            job = cls(**{**raw, "nodes": nodes})
        except TypeError as exc:
            raise ValueError("Missing or unexpected request field") from exc
        names = {node.name for node in nodes}
        _label(job.local)
        if len(names) != len(nodes) or job.local not in names:
            raise ValueError("Use distinct names and a listed local node")
        if job.schema != "school/v1" or job.engine not in ("portable", "gpu"):
            raise ValueError("Unsupported schema or engine")
        if type(job.partitionable) is not bool:
            raise ValueError("Specify whether tiles can run independently")
        _number(job.parts, "parts", 1, 10000)
        for field in ("memory_gib", "disk_gib", "deadline_s"):
            _number(getattr(job, field), field, 1)
        _number(job.transfer_mib, "transfer_mib")
        if not isinstance(job.regions, list) or not 1 <= len(job.regions) <= 50:
            raise ValueError("Explicit residency regions required")
        for region in job.regions:
            _label(region)
        return job


def inspect(job: Request) -> dict:
    graph = {}
    for device in job.nodes:
        mib = 0 if device.name == job.local else job.transfer_mib
        seconds = (mib + device.rate_mib_s - 1) // device.rate_mib_s
        duration = seconds + device.work_s
        energy = duration * device.watts
        phone = device.kind == "phone"
        failures = {
            "owner": not device.opt_in,
            "residency": device.region not in job.regions,
            "engine": job.engine == "gpu" and device.kind != "gpu",
            "memory": device.memory_gib < job.memory_gib,
            "disk": device.disk_gib < job.disk_gib,
            "battery": phone and device.battery_pct < 40,
            "temperature": phone and device.temperature_c >= 40,
            "metered": phone and device.metered,
            "owner_window": device.ready_s + duration > device.stop_s,
            "energy": energy > device.energy_j,
        }
        graph[device.name] = dict(
            kind=device.kind,
            region=device.region,
            ready_s=device.ready_s,
            memory_kind="device_vram" if device.kind == "gpu" else "local_ram",
            memory_gib=device.memory_gib,
            transfer_mib=mib,
            transfer_s=seconds,
            duration_s=duration,
            estimated_j=energy,
            refusals=[code for code, failed in failures.items() if failed],
        )
    return graph


def schedule(job: Request, graph: dict, devices: list[Device]) -> dict:
    """Choose earliest free finishes on independent slots, breaking ties by name."""
    parts = []
    ready = {d.name: d.ready_s for d in devices}
    budget = {d.name: d.energy_j for d in devices}
    for index in range(job.parts):
        offers = []
        for device in devices:
            name = device.name
            row = graph[name]
            end = ready[name] + row["duration_s"]
            if not row["refusals"] and end <= device.stop_s and row["estimated_j"] <= budget[name]:
                offers.append((end, name))
        if not offers:
            break
        end, name = min(offers)
        row = graph[name]
        parts.append(dict(part=index, node=name, start_s=ready[name], end_s=end))
        budget[name] -= row["estimated_j"]
        ready[name] = end

    finish = parts[-1]["end_s"] if len(parts) == job.parts else None
    return dict(
        parts=parts,
        finish_s=finish,
        meets_deadline=finish is not None and finish <= job.deadline_s,
        transfer_mib=sum(graph[p["node"]]["transfer_mib"] for p in parts),
        transfer_s=sum(graph[p["node"]]["transfer_s"] for p in parts),
        estimated_j=sum(graph[p["node"]]["estimated_j"] for p in parts),
    )


def compare(job: Request, graph: dict) -> dict[str, Any]:
    singles = {}
    for device in job.nodes:
        run = schedule(job, graph, [device])
        singles[device.name] = {k: v for k, v in run.items() if k != "parts"} | {
            "node": device.name
        }
    best = min(
        singles.values(),
        key=lambda r: (r["finish_s"] is None, r["finish_s"], r["transfer_mib"], r["node"]),
    )
    nodes = job.nodes if job.partitionable else [d for d in job.nodes if d.name == best["node"]]
    return dict(
        local=singles[job.local],
        fastest_single=best,
        singles=singles,
        pool=schedule(job, graph, nodes),
    )
