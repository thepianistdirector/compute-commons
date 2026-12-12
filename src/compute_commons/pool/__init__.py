"""Local decision support for a school batch. No worker or network access."""

from .advisor import suggest
from .exchange import export, preview
from .loan import replay, verify
from .plan import Request, compare, inspect
from .regional import drill

OPERATIONS = (
    "regional.drill",
    "capacity.inspect",
    "job.simulate",
    "allocation.propose",
    "loan.replay",
    "loan.verify",
    "assistant.suggest",
    "brief.export",
    "advice.preview",
)


def operate(operation: str, request: dict) -> dict:
    if operation not in OPERATIONS:
        raise ValueError("Unknown operation")
    if operation == "regional.drill":
        return drill(request)
    if operation == "assistant.suggest":
        return suggest(request)
    if operation == "loan.replay":
        return replay(request)
    if operation == "loan.verify":
        return verify(request)
    if operation == "brief.export":
        return export(request)
    if operation == "advice.preview":
        return preview(request)
    job = Request.parse(request)
    graph = inspect(job)
    data = dict(mode="simulation", nodes=graph, deadline_s=job.deadline_s)
    if operation != "capacity.inspect":
        data.update(compare(job, graph))
    if operation == "allocation.propose":
        for key in ("local", "fastest_single", "pool"):
            if data[key]["meets_deadline"]:
                data["choice"] = key
                break
        else:
            data["choice"] = "defer"
    return data
