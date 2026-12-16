"""Package the solar and passing studies for offline inspection in a browser."""

import json
import os
from pathlib import Path

from tools.boat_analysis import sailing_loop as loop

from . import avoidance_challenge as challenge

HERE = Path(__file__).resolve().parent


def comparison():
    """Extract a small set of paired 100 ms truth tracks from verified native jobs."""
    solar = challenge.read(HERE / "solar_opportunities.json")
    original = challenge.read(HERE / "avoidance_challenge.json")["summary"]
    trial = challenge.read(HERE / "passing-trial.json")
    batch = challenge.read(challenge.OUT / "baseline/batch.json", original["batch"])
    index = challenge.read(challenge.OUT / "baseline/index.json", original["index"])
    old = challenge.read(challenge.OUT / "baseline/results.json", original["results"])
    worst = min(
        (i for i, m in enumerate(index) if m["case"] == "overtaken"),
        key=lambda i: old[i]["metrics"]["min_clearance_m"],
    )
    ids = [0, 762, worst]
    jobs = [batch["jobs"][i] | dict(trace=True) for i in ids]
    data = dict(
        solar=solar,
        config=batch["config"],
        mast=jobs[0]["rig"]["mast"],
        cases=[
            dict(
                id=i,
                name=index[i]["case"],
                radius=jobs[k]["scenario"]["actor"]["radius"],
            )
            for k, i in enumerate(ids)
        ],
    )
    for name, exe, source in [
        ("baseline", challenge.DEFAULT, original),
        ("passing", loop.WORK / "reach-trial/target/release/river", trial),
    ]:
        if (
            challenge.sha(exe) != source["binary"]
            or source["batch"] != original["batch"]
        ):
            raise ValueError("Controller or job mismatch")
        runner = os.path.relpath(exe, loop.CRATE).replace("\\", "/")
        results = challenge.read(
            challenge.OUT / name / "results.json", source["results"]
        )
        rows = loop.execute(runner, batch | dict(jobs=jobs, workers=3))
        for label, i, r in zip(data["cases"], ids, rows, strict=True):
            if results[i]["metrics"] != r["metrics"]:
                raise ValueError("Trace changed outcome")
            frames = r["trace"]["frames"]
            label[name] = dict(
                metrics=r["metrics"],
                summary=source["cases"][label["name"]],
                points=[
                    [
                        f["ns"] / 1e9,
                        *f["p"][:2],
                        f["yaw"],
                        *f["actor"][:2],
                        f["command"]["mode"],
                    ]
                    for f in frames
                    if f["ns"] <= 35_000_000_000
                ],
            )
    return data


if __name__ == "__main__":
    template = (HERE / "compare_trials.html").read_text(encoding="utf-8")
    output = challenge.OUT / "compare.html"
    data = json.dumps(comparison(), separators=(",", ":"), allow_nan=False).replace(
        "<", "\\u003c"
    )
    output.write_text(template.replace("/*STUDY_DATA*/null", data), encoding="utf-8")
    print(output)
