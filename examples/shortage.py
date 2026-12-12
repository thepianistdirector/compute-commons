"""Generate a synthetic month of repeated loans and weekly northern shortages."""

import json
from pathlib import Path

request = json.loads(Path(__file__).with_name("school.json").read_text())
trial = dict(
    request=request, loan="monthly", node="campus", disconnect_s=4, revoke_s=7, reconnect_s=22
)
print(
    json.dumps(
        dict(
            trial=trial,
            days=28,
            shortage_days=[7, 14, 21, 28],
            region="north",
            protected_j=1800,
            competing_j=30000,
        )
    )
)
