"""Print a complete, inspectable trial and the two ledgers for loan.verify."""

import json
from pathlib import Path

from compute_commons.pool import operate

request = json.loads(Path(__file__).with_name("school.json").read_text())
trial = dict(
    request=request, loan="overnight", node="campus", disconnect_s=4, revoke_s=7, reconnect_s=22
)
run = operate("loan.replay", trial)
print(json.dumps(dict(trial=trial, owner=run["owner"], school=run["school"]), indent=2))
