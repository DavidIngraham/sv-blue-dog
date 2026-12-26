"""Measure uncoupled drift in the uncharted upwind comparison.

Reproduce any synthetic shore contact from the archived released batch and
native pilot, and count continuous inhibited time. No authority is extended.
A zero output without a latched retrieval is a distinct, hazardous result.
"""

import argparse
from pathlib import Path
import json
from math import hypot
from . import voyages as v, upwind


def screen(binary, label, result):
    """Replay the already released input and compare against the untraced terminal."""
    batch_file = upwind.WORK / label / "out-batch.json"
    if v.digest(batch_file) != result["logs"][batch_file.name] or result[
        "solver"
    ] != v.digest(binary):
        raise ValueError("Original solver or batch required")
    batch = json.loads(batch_file.read_bytes())
    batch["jobs"] = [
        j | dict(trace=True)
        for j in batch["jobs"]
        if result["out"][str(j["seed"])]["terminal"] == "shore"
    ]
    if not batch["jobs"]:
        return []
    output = []
    for r in v.solve(binary, batch, batch["jobs"]):
        m = r["metrics"]
        row = result["out"][str(r["job"]["seed"])]
        if (
            m["terminal"] != "shore"
            or m["position"] != row["position"]
            or m["time_ms"] != row["timeMs"]
        ):
            raise ValueError("Trace mode changed physics")
        frames = r["trace"]["frames"]
        enabled = [i for i, f in enumerate(frames) if f["supervisor"]["enabled"]]
        last = enabled[-1] if enabled else -1
        if last + 1 >= len(frames):
            raise ValueError("Contact with an energized drive, not passive")
        drift = frames[last + 1 :]
        q = drift[0]
        t = q["ns"] / 1e6
        motion = hypot(*[a - b for a, b in zip(m["position"][:2], q["p"][:2])])
        output.append(
            dict(
                solver=result["solver"],
                arm=label,
                seed=r["job"]["seed"],
                positionAtInhibit=q["p"],
                firstFullyInhibitedMs=t,
                lastPoweredMs=frames[last]["ns"] / 1e6 if last >= 0 else None,
                contactMs=m["time_ms"],
                afterInhibitS=(m["time_ms"] - t) / 1000,
                displacementM=motion,
                requestMs=m["request_ms"],
                positionAtContact=m["position"],
                fault=m["fault"],
                modes=sorted({f["command"]["mode"] for f in drift}),
                lastWind=q["wind_solution"],
                wind=m["sea"]["wind"],
            )
        )
    return output


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--primary", type=Path, required=True)
    args = p.parse_args()
    compare = json.loads(
        (v.WORK / "wind-comparison/passages-initial.json").read_bytes()
    )["results"]
    outcomes = screen(args.primary, "platform", compare["300"]["platform"])
    outcomes += screen(
        v.WORK / "request-500", "platform-initial-500", compare["500"]["platform"]
    )
    print(outcomes)
    v._store(v.WORK / "drift.json", outcomes)
