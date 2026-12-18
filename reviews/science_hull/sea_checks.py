"""Check paired H1 evidence, discretization and sensitivity to swell direction."""

import argparse
import json
from pathlib import Path
from math import pi
from collections import defaultdict

from tools.boat_analysis import hull_study, sailing_loop as loop
from tools.boat_analysis.evidence.records import validate
from . import coupled, steering, steering_audit


def checked(folder):
    """Reject stale source or artifact digests before replaying any coupled jobs."""
    manifest = json.loads((folder / "provenance.json").read_text())
    validate(manifest["sources"])
    for name, expected in manifest["artifacts"].items():
        if hull_study.digest(folder / name) != expected:
            raise ValueError("Modified trial " + name)
    return manifest


def paired(folder):
    """Map each outcome to an exact route, disturbance seed and control policy."""
    rows = json.loads((folder / "results.json").read_text())
    batch = json.loads((folder / "batch.json").read_text())
    groups = defaultdict(dict)
    for j, row in zip(batch["jobs"], rows, strict=True):
        name = j["scenario"]["name"]
        pilot = j.get("low_power_control", "economy")
        key = name, j["seed"], pilot
        if name not in steering.ROUTES:
            continue
        block = (
            "fine"
            if j["step_ms"] == 5
            else "bias"
            if j["h1_steering"] != batch["jobs"][0]["h1_steering"]
            else "ordinary"
        )
        if key in groups[block] or key != (
            row["job"]["scenario"]["name"],
            row["job"]["seed"],
            row["job"].get("low_power_control", "economy"),
        ):
            raise ValueError("Wrong run order or duplicate")
        groups[block][key] = row["metrics"]
    return groups


def deltas(base, variant):
    """Report matched totals and numerical sensitivity using only common exposure."""
    report = {}
    for pilot in steering.PILOTS:
        pairs = [(base[k], m) for k, m in variant.items() if k[-1] == pilot]
        a, b = (steering.summarize(list(col)) for col in zip(*pairs, strict=True))
        report[pilot] = steering_audit.compare(pairs) | {
            k: [a[k], b[k]] for k in ("eligible", "drivesW", "full", "wh")
        }
    return report


def run(folder, out):
    """Replay the first two weather seeds in following, beam and head seas."""
    manifest = checked(folder)
    out.mkdir(parents=True, exist_ok=False)
    checks = {}
    for tag in ("coupled", "swell", "servo", "reference"):
        data = paired(folder / tag)
        for variant in ("fine", "bias"):
            checks[tag + "_" + variant] = deltas(data["ordinary"], data[variant])
    swell = paired(folder / "swell")["ordinary"]
    checks["strips"] = deltas(swell, paired(folder / "refined")["ordinary"])
    checks["waveLoads"] = deltas(paired(folder / "servo_swell")["ordinary"], swell)
    batch = json.loads((folder / "swell/batch.json").read_text())
    binary = loop.build()
    if hull_study.digest(loop.CRATE / binary) != manifest["runner"]:
        raise ValueError("Changed executable")
    jobs = []
    for j in batch["jobs"]:
        if (
            j["seed"] not in (6521, 6522)
            or j["scenario"]["name"] not in steering.ROUTES
            or j["step_ms"] != 10
            or j["h1_steering"] != batch["jobs"][0]["h1_steering"]
        ):
            continue
        jobs.append(j)
    trial = []
    for angle in (0.0, pi / 2, pi):
        for job in jobs:
            s = job["scenario"]
            sea = s["jonswap"]
            trial.append(
                job
                | dict(
                    scenario=s
                    | dict(
                        jonswap=sea | dict(swell=sea["swell"] | dict(direction=angle))
                    )
                )
            )
    batch["jobs"] = trial
    loop.write(out / "batch.json", batch)
    rows = loop.execute(binary, batch)
    loop.write(out / "results.json", rows)
    for start, tag in enumerate(("following", "beam", "head")):
        subset = rows[start * len(jobs) : (start + 1) * len(jobs)]
        if len(subset) != len(jobs):
            raise ValueError("Missing direction response")
        checks[tag] = coupled.assess(
            subset, batch["config"], jobs[0]["h1_steering"]["driverW"]
        )
    loop.write(out / "checks.json", checks)
    loop.write(
        out / "provenance.json",
        dict(
            parent=hull_study.digest(folder / "provenance.json"),
            runtime=manifest["runtime"],
            runner=manifest["runner"],
            drivers={
                Path(p).name: hull_study.digest(Path(p))
                for p in (__file__, steering_audit.__file__)
            },
            artifacts={p.name: hull_study.digest(p) for p in out.iterdir()},
        ),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    run(args.folder, args.out)
