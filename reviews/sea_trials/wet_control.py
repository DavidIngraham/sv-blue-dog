"""Preserve the loaded W1G packet timeline before and after dispatch.

The release solver emits samples at 100 ms. Recover the identical pre-goal
window separately and require exact frame agreement around the dispatch.
Only the commanded trial supplies frames after t=8 s. Timing and acoustic
fields are simulator observations, without measured signal waveforms.
"""

import argparse
import gzip
import json
from pathlib import Path

from . import voyages as v


def timeline(binary):
    """Check the matched body frames and preserve all received-solution changes."""
    original = json.loads(gzip.decompress((v.WORK / "sensors.json.gz").read_bytes()))
    plan = v.protocol()
    if original["manifest"] != v.frozen(binary):
        raise ValueError("Frozen solver required")
    source = json.loads(gzip.decompress(v.INPUTS.read_bytes()))
    batch = source["batch"] | dict(workers=2)
    log = dict(
        solver=v.digest(binary),
        source=v.digest(Path(__file__)),
        frozen=v.digest(v.MANIFEST),
        cases=[],
    )
    for seed, weather, platform in [
        (s, w, k)
        for s, w in (
            (4201, "nominal"),
            (4203, "nominal"),
            (4204, "nominal"),
            (4201, "calm"),
        )
        for k in (False, True)
    ]:
        case, j = v._case(
            source,
            plan,
            plan["development"]["site"],
            seed,
            platform,
            weather,
            [40, 0],
            0,
        )
        item = next(row for row in original["results"] if row["case"] == case)
        ref = item["result"]
        j["trace"] = True
        j["scenario"]["end"] = item["departure"]
        j["reach"]["region"]["target"] = [item["departure"], 0]
        first = {k: value for k, value in j.items() if k != "sortie"}
        # Keep the original chart budget. Stop the uncommitted diagnostic
        # frame stream at the dispatch epoch and require exact point agreement.
        first["scenario"] = first["scenario"] | dict(seconds=plan["dispatchMs"] // 1000)
        a, b = v.solve(binary, batch, [first, j])
        if b["points"] != ref["points"] or b["screen"] != ref["screen"]:
            raise ValueError("Dispatch trace changed")
        frames = [
            f for f in a["trace"]["frames"] if f["ns"] <= 1e6 * plan["dispatchMs"]
        ] + b["trace"]
        target = {p["ms"]: p for p in ref["points"]}
        start = frames[0]
        if start["ns"] != 0:
            raise ValueError("Missing first request")
        target[0] = dict(
            mode=start["command"]["mode"],
            position=start["p"][:2],
            wind_fresh=False,
            gate=start["geography"]["reason"],
        )
        results = []
        for f in frames:
            ms = f["ns"] // 1000000
            if (
                ms not in target
                or target[ms]["position"] != f["p"][:2]
                or target[ms]["mode"] != f["command"]["mode"]
            ):
                raise ValueError("Point mismatch", ms)
            i = f["integrated"]
            prior = results[-1]["attempts"] if results else 0
            query = i["attempted"] > prior
            row = dict(
                ms=ms,
                attempts=i["attempted"],
                query=query,
                acousticJ=i["acquisition_j"],
                hardware=i["rejected_wind"],
                wetRejected=i["wet_reject"],
                wet=f["exposure"]["wet"],
                acceptedMs=(f["wind_solution"] or {}).get("ms"),
                fresh=target[ms]["wind_fresh"],
                mode=target[ms]["mode"],
                gate=target[ms]["gate"],
            )
            if query:
                if i["attempted"] != prior + 1:
                    raise ValueError("Missing attempt")
                if (
                    ms % 200 != 0
                    or sum(prev["query"] for prev in results if prev["ms"] > ms - 1000)
                    >= 3
                ):
                    raise ValueError("Acoustic command cadence or burst cap")
                row["packet"] = {
                    key: i[key]
                    for key in [
                        "wind_valid",
                        "delay_us",
                        "peak_us",
                        "spread_us",
                        "path_mps",
                        "wind_local_mps",
                        "outside_flow",
                    ]
                }
            results.append(row)
            if ms >= min(12000, (ref["metrics"]["request_ms"] or 12000) + 1000):
                break
        log["cases"].append(
            dict(
                case=case,
                dispatchMs=plan["dispatchMs"],
                firstLoss=ref["screen"]["first_loss"],
                timeline=results,
            )
        )
    v._store(v.DIR / "wet-control.json", log)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    timeline(parser.parse_args().binary)
