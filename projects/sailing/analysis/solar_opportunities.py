"""Compare deck strip geometry using the retained trial 105 Rust runner.

Electrical replay only. Physical motion, the controller and installed mass
are held fixed. Each variant sees the same ordered jobs and sun directions.
"""

import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull
from sysml_python import execution_session

from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis.evidence.records import validate
from tools.boat_analysis.geometry.hull import deck_area, tapered_hull_geometry
from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import load_model

HERE = Path(__file__).resolve().parent
PLANT = Path("../../../build/analysis/sailing-loop/target/release/river")


def digest(path):
    """Return the raw byte fingerprint used by the original run."""
    return sha256(path.read_bytes()).hexdigest()


@execution_session()
def deck(c):
    """Obtain the native taper, support allocations and solar screen settings."""
    model = load_model()

    def value(key):
        return float(model.eval(key))

    shape = value("BlueDogConfigurationNR01::design.hull_fullness_exponent")
    hull = tapered_hull_geometry(
        c["length"], c["beam"], c["depth"], c["deck"], shape, 48
    )
    xyz = hull.reshape(-1, 3)
    outline = ConvexHull(xyz[xyz[:, 2] == xyz[:, 2].max(), :2]).equations
    return dict(
        fullness=shape,
        area=deck_area(hull),
        coverage=value("BlueDogConfigurations::assumptions.panelCoverage"),
        electronicsKg=value("BlueDogConfigurationIC03::solarSupport.massKg"),
        ic03Area=value("BlueDogConfigurationIC03::design.panel_m2"),
        sunHours=value("BlueDogConfigurationOperatingEnvironment::Inputs.solar_hours"),
        peakBeam=value(
            "BlueDogConfigurationOperatingEnvironment::Inputs.peak_irradiance_W_m2"
        ),
    ), outline


def aggregate(rows, base):
    """Calculate elapsed-time weighted bus W and pack withdrawal savings."""
    for row, ref in zip(rows, base, strict=True):
        a, b = row["metrics"], ref["metrics"]
        for k in (
            "terminal",
            "cells",
            "eligible",
            "position",
            "time_ms",
            "near",
            "collision",
            "fault",
        ):
            if a[k] != b[k]:
                raise ValueError("Changed trajectory or authority at " + k)
        if abs(a["power"]["wh"]["battery"] - a["used_wh"]) > 1e-7:
            raise ValueError("Battery account does not reconcile")
    hours = sum(r["metrics"]["time_ms"] for r in rows) / 3_600_000

    def watts(group, key):
        return sum(r["metrics"]["power"]["wh"][key] for r in group) / hours

    result = {
        k: watts(rows, k) for k in ("unshaded", "solar", "support", "bus", "battery")
    }
    result["savedBatteryW"] = watts(base, "battery") - result["battery"]
    result["hours"] = hours
    return result


def replay(source, out, workers):
    """Run fixed matched cells on the prior executable without rebuilding it."""
    reference = HERE / "upwind-study.json"
    d = json.loads(reference.read_text())
    # Controller sources can move during exploration. The archived binary
    # is the sole controller used here, verified by its raw digest below.
    validate({k: v for k, v in d["sources"].items() if k.startswith("models/")})
    binary = loop.CRATE / PLANT
    if REVISION != d["runtime"] or digest(binary) != d["executable"]:
        raise ValueError(
            "Restore the trial 105 runner and matching native model revision"
        )

    def saved(name):
        key = "upwind-1.45/" + name + ".json"
        path = source / key
        if digest(path) != d["artifacts"][key]:
            raise ValueError("Changed study inputs")
        return json.loads(path.read_text())

    batch = saved("batch")
    ref = saved("results")
    c = batch["config"]
    hull, outline = deck(c)
    choose = [
        i
        for i, j in enumerate(batch["jobs"])
        if j["seed"] < d["seeds"]["validation"]["first"] + 2
        and j["scenario"]["fault"] == "None"
    ]
    jobs = [batch["jobs"][i] for i in choose]
    base = [ref[i] for i in choose]
    if (
        len(base) != 48
        or [r["job"] for r in base] != jobs
        or any(j["power"] != d["power"] for j in jobs)
    ):
        raise ValueError("Mismatched reference")
    out.mkdir(exist_ok=False, parents=True)
    p = d["power"]
    layouts = {
        "reference": (p["panelArea"], p["stripLength"], p["inboard"], 1),
        "outboard": (0.05, 0.5, 0.105, 1),
        "sameLane": (0.075, 0.5, 0.08, 1),
        "medium": (0.10, 0.60, 0.05, 1),
        "large": (0.13, 0.60, 0.03, 1),
        "higherEfficiency": (0.10, 0.60, 0.05, 1.2),
    }
    az, el = p["sunAzimuth"], p["sunElevation"]
    sun = {"south": (az, el), "east": (90, el), "west": (270, el), "low": (az, 12)}
    report = dict(
        script=digest(Path(__file__)),
        study=digest(reference),
        runtime=REVISION,
        runner=digest(binary),
        hull=hull,
        indices=choose,
        workers=workers,
        sun=sun,
        base=aggregate(base, base),
        layouts={},
    )
    for name, (area, length, offset, gain) in layouts.items():
        width = area / (2 * length)
        points = np.array(
            [[s * length / 2, t * (offset + width)] for s in (-1, 1) for t in (-1, 1)]
        )
        margin = -float(np.max(points @ outline[:, :2].T + outline[:, 2]))
        if margin < 0 or area > hull["area"] * hull["coverage"]:
            raise ValueError("Outside deck")
        variants = [
            j
            | dict(
                power=p
                | dict(
                    solar=True,
                    panelArea=area,
                    stripLength=length,
                    inboard=offset,
                    efficiency=p["efficiency"] * gain,
                    sunAzimuth=a,
                    sunElevation=e,
                )
            )
            for a, e in sun.values()
            for j in jobs
        ]
        trial = batch | dict(jobs=variants, workers=workers)
        rows = loop.execute(PLANT.as_posix(), trial)
        if [r["job"] for r in rows] != variants:
            raise ValueError("Changed job order")
        results = {
            k: aggregate(rows[i * len(base) : (i + 1) * len(base)], base)
            for i, k in enumerate(sun)
        }
        record = dict(
            area=area,
            length=length,
            width=width,
            offset=offset,
            edgeM=margin,
            efficiency=p["efficiency"] * gain,
            results=results,
        )
        for suffix, body in (("batch", trial), ("results", rows)):
            path = out / (name + "-" + suffix + ".json")
            loop.write(path, body)
            record[suffix + "Digest"] = digest(path)
        report["layouts"][name] = record
        print(
            name, margin, [round(v["solar"], 3) for v in results.values()], flush=True
        )
    loop.write(out / "summary.json", report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=loop.WORK / "loaded")
    parser.add_argument(
        "--output", type=Path, default=loop.WORK / "solar-opportunities"
    )
    parser.add_argument("--workers", type=int, default=6, choices=range(1, 7))
    opts = parser.parse_args()
    replay(opts.source, opts.output, opts.workers)
