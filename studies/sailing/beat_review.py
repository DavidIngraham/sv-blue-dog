"""Replay commanded motions and external loads independently of the sailing trajectory."""

import json
from pathlib import Path
from statistics import mean
import argparse

from projects.vessel.assembly.analysis import beat
from tools.boat_analysis import sailing_loop as loop, hull_study
from tools.boat_analysis.evidence.records import validate


def replay(root):
    """Return same-duty actuator cost only where both drives followed the full replay.

    Consumes outputs of beat.py. Profiles share a regulated 16 V supply,
    the command ceiling and phase ceiling, with no moving-current reduction.
    Inspect tracking error and achieved travel before interpreting Wh. The closing loop still has
    to be tested in sailing runs, as changes in trim alter the applied load.
    """

    def read(name):
        return json.loads((root / (name + ".json")).read_text())

    info = read("provenance")
    validate(info["sources"])
    binary = loop.build()
    if hull_study.digest(loop.CRATE / binary) != info["binary"]:
        raise ValueError("Changed solver")
    ref = read("upwind-combined")
    arms = ["combined", "original", "compact", "fast", "wide", "high"]
    profiles = []
    for arm in arms:
        data = read("upwind-" + arm)
        j = data["template"]
        if beat.sim.fingerprint(j) != data["templateHash"]:
            raise ValueError(arm)
        w = j["worm"]
        ripple = w["railV"] / (4 * w["inductanceH"] * w["v2"]["switchHz"])
        w["currentLimitA"] = min(
            w["currentLimitA"], j["integrated"]["commandA"] + ripple / 2
        )
        profiles.append(w)
    scores = {key: [] for key in arms}
    jobs = [
        ref["template"] | dict(seed=r["seed"], worm_duty=True)
        for r in ref["rows"]
        if r["terminal"] == "finish"
    ]
    for i in range(0, len(jobs), 8):
        result = loop.execute(
            binary,
            dict(schema=1, config=ref["config"], jobs=jobs[i : i + 8], workers=8),
        )
        duties = []
        for row in result:
            seed = row["job"]["seed"]
            if beat.score(row) != next(x for x in ref["rows"] if x["seed"] == seed):
                raise ValueError("Changed trajectory")
            duties.append(row["metrics"]["worm_duty"])
        sweep = dict(
            schema=1, workers=6, profiles=profiles, duties=duties, compact=True
        )
        runs = json.loads(loop.invoke(binary, "worm", data=json.dumps(sweep).encode()))
        for key, arm in zip(arms, runs, strict=True):
            scores[key].extend(arm["runs"])
    # The high-torque winding finished every development seed. Check that
    # result independently with the same untouched holdout weather block.
    hold = root.with_name(root.name + "-holdout")
    h = json.loads((hold / "upwind-combined.json").read_text())
    if (
        h["config"] != ref["config"]
        or h["template"] | dict(seed=ref["template"]["seed"]) != ref["template"]
    ):
        raise ValueError("Different holdout configuration")
    extra = {}
    for key in ("high", "fast"):
        trial = read("upwind-" + key)
        jobs = [trial["template"] | dict(seed=x["seed"]) for x in h["rows"]]
        rows = [
            beat.score(x)
            for x in loop.execute(
                binary,
                dict(
                    schema=1, workers=info["workers"], config=trial["config"], jobs=jobs
                ),
            )
        ]
        extra[key] = dict(
            summary=beat.summarize("upwind", key, rows, h["rows"]), rows=rows
        )
    comparison = {}
    for key, series in scores.items():
        pairs = [
            (a, b)
            for a, b in zip(scores["combined"], series, strict=True)
            if not a["tripped"] and not b["tripped"]
        ]
        comparison[key] = dict(
            total=len(series),
            untripped=len(pairs),
            **{
                k: mean(x[k] for _, x in pairs) if pairs else None
                for k in (
                    "rmsErrorRad",
                    "busWh",
                    "copperWh",
                    "gearLossWh",
                    "motorDragWh",
                    "peakA",
                    "travelRad",
                )
            },
            refWh=mean(r["busWh"] for r, _ in pairs) if pairs else None,
            refError=mean(r["rmsErrorRad"] for r, _ in pairs) if pairs else None,
        )
        print(key, len(pairs), comparison[key]["busWh"])
    loop.write(
        root / "same-duty.json",
        dict(
            driver=hull_study.digest(Path(__file__)),
            summary=comparison,
            profiles=profiles,
            seeds=[r["seed"] for r in ref["rows"] if r["terminal"] == "finish"],
            scores=scores,
            holdout=extra,
        ),
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    replay(cli.parse_args().root)
