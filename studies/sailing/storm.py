"""Reproduce the protected SC-01 storm trials without replacing the normal rig.

Run via uv run python -m studies.sailing.storm <new directory under
build/analysis>. The checked CAD is an input. No native build, STEP exchange
or study output is shared with publication or mission authorization.
"""

import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean
from projects.vessel.assembly.analysis import storm as s, storm_checks
from tools.boat_analysis.evidence.records import digest


def groups(data):
    """Keep the 960 mm unmodified model, bare controls and selected trial paired."""
    n = dict(reef=True, radius="radiusNarrowM", flat=True)
    control = {
        "reference": dict(old=True),
        "960": {},
        "720": dict(reef=True),
        "storm": n,
    }
    for k in s.CASES:
        yield "screen", k, s.screen_options(), s.TRAINING
    for k in s.CASES:
        yield (
            "matched",
            k,
            control | {"feather": n | dict(start="Feather")},
            s.CONFIRMATION,
        )
    duration = int(data["values"]["exposureS"])
    extended = int(data["values"]["extendedS"])
    for k in ["Hatchery classic", "Hatchery extreme"]:
        options = {
            "nominal": {},
            "fine": dict(fine=True),
            "half-step": dict(step=5),
            "fine-half": dict(step=5, fine=True),
            "no-incident": dict(incident=0.0),
            "lower-drag": dict(drag=0.75),
            "heavier": dict(foam=1.5),
            "one-lost": dict(loss=True),
            "vented": dict(sealed=0.0),
            "long": dict(duration=extended),
            "blackout": dict(passive=True),
            "swamped": dict(passive=True, flood=1.0),
        }
        yield (
            "sensitivity",
            k,
            {key: n | v for key, v in options.items()},
            s.CONFIRMATION[:4],
        )
    for k in ["clear", "weeds", "restart", "Gorge breeze", "upwind"]:
        yield (
            "service",
            k,
            {key: v | dict(duration=extended) for key, v in control.items()},
            s.CONFIRMATION[:4],
        )
    options = {
        "bare": dict(reef=True),
        "wide": dict(reef=True, radius="radiusLargeM"),
        "flat": dict(reef=True, radius="radiusLargeM", flat=True),
        "storm": n,
        "vented": n | dict(sealed=0.0),
        "one-lost": n | dict(loss=True),
        "half": n | dict(flood=0.5),
        "swamped": n | dict(flood=1.0),
    }
    yield (
        "inverted",
        "clear",
        {
            key + str(side): v
            | dict(passive=True, side=side, start="Inverted", duration=duration)
            for key, v in options.items()
            for side in [1, -1]
        },
        s.CONFIRMATION[:4],
    )


def evaluate(path, data):
    """Run native groups in a fixed order with checkpointed per-attempt outcomes."""
    for mode, course, options, seeds in groups(data):
        rows = s.evaluate(data, course, options, seeds)
        s.sim.loop.write(path / (mode + "-" + course + ".json"), rows)


def summarize(rows):
    """Summarize every trial, keeping original trip and finite exposure time."""

    def peak(k):
        values = [r[k] for r in rows if k in r]
        return max(values) if values else None

    return dict(
        attempts=len(rows),
        faults=dict(Counter(x["fault"] for x in rows)),
        terminals=dict(Counter(x["terminal"] for x in rows)),
        knock=sum(x["knock"] is not None for x in rows),
        inverted=sum(x["invert"] is not None for x in rows),
        firstRecovery=sum(x["recovery"] is not None for x in rows),
        finalTwoSecondsUpright=sum(x.get("upright_ms", 0) >= 2000 for x in rows)
        if "upright_ms" in rows[0]
        else None,
        stopped=sum(x["stop"] is not None for x in rows),
        hazard=sum(x["hazard"] for x in rows),
        stall=sum(x["stall"] for x in rows),
        minElapsedS=min(x["seconds"] for x in rows),
        maxElapsedS=peak("seconds"),
        minEndClearanceM=min(x["final_freeboard_m"] for x in rows)
        if "final_freeboard_m" in rows[0]
        else None,
        netWh=sum(x["wh"] for x in rows),
        valid=sum(x["valid"] for x in rows),
        maxMastNm=peak("mast_root_nm"),
        peakTiltDeg=peak("tilt"),
        meanPeakDeg=mean(x["tilt"] for x in rows),
        maxMountN=max(
            (max(x["mount_n"]) for x in rows if "mount_n" in x), default=None
        ),
        maxWaterKg=peak("waterKg"),
        maxPumpWh=peak("pumpWh"),
    )


def compile_review(path):
    """Produce a compact decision record for review, never a physical pass."""

    def read(name):
        return json.loads((path / (name + ".json")).read_bytes())

    native = read("native")
    config = read("setup")
    binary = (s.sim.loop.CRATE / s.BINARY).resolve()
    if sha256(binary.read_bytes()).hexdigest() != native["binary"]:
        raise ValueError("Native binary changed")
    results = {}
    rows = []
    for mode, course, options, seeds in groups(config):
        tag = mode + "-" + course
        outcome = read(tag)
        if list(outcome) != list(options):
            raise ValueError(f"Configuration mismatch {tag}")
        for name, arm in outcome.items():
            if [x["seed"] for x in arm] != seeds:
                raise ValueError(f"Seed mismatch {tag} {name}")
            if options[name].get("passive") and any(
                x["motionTicks"] or x["pumpWh"] or x["wh"] or x["valid"] for x in arm
            ):
                raise ValueError(f"Power in passive launch {tag} {name}")
            rows.extend(dict(mode=mode, course=course, arm=name, **x) for x in arm)
        results[tag] = dict(
            options=options,
            seeds=seeds,
            groups={k: summarize(v) for k, v in outcome.items()},
        )

    def save(name, rows):
        f = path / (name + ".csv")
        with f.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(
                stream,
                fieldnames=list(dict.fromkeys(k for r in rows for k in r)),
                lineterminator="\n",
            )
            writer.writeheader()
            writer.writerows(rows)
        return digest(f)

    right = {k: read(k + "-righting") for k in ("storm", "reef", "reference")} | read(
        "alternatives-righting"
    )
    physical = [
        dict(variant=k, retained=f, massKg=r["mass"], **t)
        for k, r in right.items()
        for f, curve in r["angles"].items()
        for t in curve
    ]
    result = dict(
        configuration="SC-01-PV2-Storm",
        purpose="Uncalibrated diagnostic exposures. No release or self-righting credit.",
        driver=digest(Path(__file__)),
        runtime=s.sim.science.REVISION,
        sources=read("sources"),
        native=native,
        setup=digest(path / "setup.json"),
        geometry=config["values"],
        attempts=len(rows),
        settings=config["spec"],
        resultHashes={
            "storm.csv": save("storm", rows),
            "righting.csv": save("righting", physical),
        },
        studies=results,
    )
    (path / "storm.json").write_text(
        json.dumps(result, allow_nan=False, indent=2) + "\n", encoding="utf-8"
    )
    return len(rows)


def run(path):
    """Snapshot compiled inputs and aerodynamic, weather and SysML bindings."""
    path.mkdir(exist_ok=False, parents=True)
    s.build_native(path)
    sources = s.sea_trial.sources() | s.sim.fingerprints(
        *s.browser_sources(), Path(storm_checks.__file__)
    )
    s.sim.loop.write(
        path / "sources.json",
        {k: v for k, v in sources.items() if not k.startswith("projects/simulation/")},
    )
    data = s.setup()
    s.sim.loop.write(path / "setup.json", data)
    evaluate(path, data)
    storm_checks.run(data, path)
    print(compile_review(path), "diagnostic exposures")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    run(parser.parse_args().output)
