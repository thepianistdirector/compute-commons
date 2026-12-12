"""Compare local advisor objectives and simulate a slow GPU."""

import json
from pathlib import Path

from compute_commons.pool import operate

case = json.loads(Path(__file__).with_name("school.json").read_text())
devices = [node["name"] for node in case["nodes"]]
history = [
    dict(node="campus", transfer_mib=m, work_s=t)
    for m, t in [(19, 22), (20, 21), (21, 23), (80, 1), (70, 1)]
]
for goal, samples in [("finish", []), ("energy", []), ("finish", history)]:
    advice = operate(
        "assistant.suggest", dict(request=case, include=devices, goal=goal, history=samples)
    )
    review = operate(
        "advice.preview", dict(request=case, include=devices, proposal=advice["proposal"])
    )
    print(json.dumps(dict(advice=advice, review=review), indent=2))
