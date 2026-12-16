"""Check a frozen pair of controllers on unseen sea phases, faults and encounters."""

import argparse
import os
from pathlib import Path

from tools.boat_analysis import sailing_loop as loop

from . import avoidance_challenge as challenge

FIRST = 2**37 + 350417
COUNT = 8
CASES = (
    "intercept",
    "crossing",
    "drifting_debris",
    "head_on",
    "overtaken",
    "no_actor",
    "scan_loss",
    "interacting_loss",
)


def evaluate(folder, candidate, workers):
    """Replay identical jobs after replacing the development seeds, without refitting."""
    original = challenge.read(challenge.HERE / "avoidance_challenge.json")["summary"]
    trial = challenge.read(challenge.HERE / "passing-trial.json")
    if original["batch"] != trial["batch"] or original["source"] != challenge.sha(
        Path(challenge.__file__)
    ):
        raise ValueError("Challenge revision changed")
    source = challenge.OUT / "baseline"
    data = challenge.read(source / "batch.json", original["batch"])
    index = challenge.read(source / "index.json", original["index"])
    ref = min(j["seed"] for j in data["jobs"])
    if FIRST <= max(j["seed"] for j in data["jobs"]):
        raise ValueError("Expected new seeds")
    folder.mkdir(parents=True, exist_ok=False)
    cases = {}
    jobs = []
    for name in CASES + ("nearer_intercept", "offset_debris"):
        family = {
            "nearer_intercept": "intercept",
            "offset_debris": "drifting_debris",
        }.get(name, name)
        t = [
            j
            for j, k in zip(data["jobs"], index, strict=True)
            if k["case"] == family and j["seed"] == ref
        ]
        if len(t) != 4:
            raise ValueError("Expected two sides by two coefficient sets")
        start = len(jobs)
        for seed in range(FIRST, FIRST + COUNT):
            for job in t:
                s = job["scenario"]
                if name != family:
                    actor = s["actor"]
                    x, y, z = actor["start"]
                    # Move the approaching boat 3 m closer laterally. Shift the
                    # debris 2 m farther along the course, keeping its drift.
                    pos = (
                        [x, 0.875 * y, z]
                        if name == "nearer_intercept"
                        else [x + 2.0, y, z]
                    )
                    s = s | dict(actor=actor | dict(start=pos))
                jobs.append(job | dict(seed=seed, scenario=s))
        cases[name] = list(range(start, len(jobs)))
    batch = data | dict(jobs=jobs, workers=workers)
    loop.write(folder / "batch.json", batch)
    result = dict(
        first=FIRST,
        count=COUNT,
        driver=challenge.sha(Path(__file__)),
        source=challenge.sha(challenge.HERE / "passing-trial.json"),
        batch=challenge.sha(folder / "batch.json"),
        indices=cases,
    )
    baseline = None
    for label, exe, manifest in (
        ("reference", challenge.DEFAULT, original),
        ("trial", candidate, trial),
    ):
        if challenge.sha(exe) != manifest["binary"]:
            raise ValueError("Use the frozen benchmark executables")
        runner = os.path.relpath(exe.resolve(), loop.CRATE).replace("\\", "/")
        rows = loop.execute(runner, batch)
        if [r["job"] for r in rows] != jobs or challenge.sha(exe) != manifest["binary"]:
            raise ValueError("Runner or job order changed")
        if baseline is None:
            baseline = rows
        path = folder / (label + ".json")
        loop.write(path, rows)
        scores = {n: challenge.score(ids, rows, baseline) for n, ids in cases.items()}
        result[label] = dict(
            binary=manifest["binary"], results=challenge.sha(path), cases=scores
        )
        print(
            label,
            {k: v["terminal"].get("finish", 0) for k, v in scores.items()},
            flush=True,
        )
    loop.write(folder / "summary.json", result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=challenge.OUT / "holdout")
    parser.add_argument(
        "--binary", type=Path, default=loop.WORK / "reach-trial/target/release/river"
    )
    parser.add_argument("--workers", type=int, choices=range(1, 13), default=10)
    args = parser.parse_args()
    evaluate(args.out, args.binary, args.workers)
