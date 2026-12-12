"""Versioned, selective exchange with a human or a planning agent."""

import hashlib
from copy import deepcopy

from .loan import canonical
from .plan import Request, compare, inspect


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def _selection(names, options, local):
    if (
        not isinstance(names, list)
        or not all(isinstance(n, str) for n in names)
        or len(names) != len(set(names))
        or local not in names
        or not set(names) <= set(options)
    ):
        raise ValueError("Choose distinct listed devices, including the local reference")


def _subset(raw, names):
    return deepcopy({**raw, "nodes": [node for node in raw["nodes"] if node["name"] in names]})


def export(data):
    if not isinstance(data, dict) or set(data) != {"request", "include"}:
        raise ValueError("Provide request and include")
    raw = data["request"]
    job = Request.parse(raw)
    include = data["include"]
    _selection(include, [n.name for n in job.nodes], job.local)
    subset = _subset(raw, include)
    revision = digest(dict(request=raw, scope=sorted(include)))
    return {
        "scenario.json": subset,
        "proposal.json": {"schema": "subset/v1", "base": revision, "use": include.copy()},
        "brief.md": (
            "# Plan a school batch\n\n"
            "Compare the listed slots against the deadline. Simulation only.\n"
            "Return proposal.json with a revised use list. Keep the local reference. "
            "Keep schema and base unchanged. Local review rejects stale or unsafe choices. "
            "No permission to dispatch, contact providers or change owner limits.\n"
        ),
    }


def preview(data):
    if not isinstance(data, dict) or set(data) != {"request", "include", "proposal"}:
        raise ValueError("Provide request, include and proposal")
    proposal = data["proposal"]
    if (
        not isinstance(proposal, dict)
        or set(proposal) != {"schema", "base", "use"}
        or proposal["schema"] != "subset/v1"
    ):
        raise ValueError("Unsupported proposal")
    raw = data["request"]
    included = data["include"]
    original = export(dict(request=raw, include=included))["proposal.json"]
    if proposal["base"] != original["base"]:
        raise ValueError("Proposal is stale. Export again from the current file.")
    use = proposal["use"]
    _selection(use, included, raw["local"])
    job = Request.parse(_subset(raw, use))
    graph = inspect(job)
    refusals = {name: row["refusals"] for name, row in graph.items() if row["refusals"]}
    pool = compare(job, graph)["pool"]
    return dict(
        mode="simulation",
        acceptable=not refusals and pool["meets_deadline"],
        remove=sorted(n["name"] for n in raw["nodes"] if n["name"] not in use),
        keep=sorted(use),
        refusals=refusals,
        deadline_s=job.deadline_s,
        finish_s=pool["finish_s"],
        transfer_mib=pool["transfer_mib"],
        estimated_j=pool["estimated_j"],
        digest=digest(proposal),
    )
