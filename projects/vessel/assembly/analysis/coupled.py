"""Run matched H1 control, polar, two-drive and wave-response experiments."""

import argparse
import json
import math
from pathlib import Path

from sysml_python import execution_session
from tools.boat_analysis import (
    hull_study,
    sailing_loop as loop,
    sailing_navigation as nav,
    science,
    wing_feedback,
)
from tools.boat_analysis.model.runtime import analysis_values
from tools.boat_analysis.optimization import wing_grid, wing, rig, section
from tools.boat_analysis.evidence.records import source_hashes, validate
from . import steering, polars


def installation(c, grid):
    """Bind an H1-specific transverse section without transferring archived mass or CG."""
    wing_grid.validate(grid, polars.plan())
    (panel,) = grid["plan"]["panels"]
    if (panel["aspect"], panel["area"]) != (c["aspect"], c["sail"]):
        raise ValueError("Planform mismatch")
    policy = analysis_values(section.TRIAL)
    candidate = analysis_values(wing_feedback.CANDIDATE)
    layout = analysis_values(rig.TRIAL)
    profile = wing.curves(
        panel, [r for r in grid["rows"] if r["level"] == 1], policy, False
    )
    offset, gap = wing.install(c, profile, candidate["pivot"])
    if gap <= 0 or not math.isclose(offset, candidate["shaftY"], abs_tol=1e-10):
        raise ValueError("Unexpected crescent shaft location")
    profile["installation"] = {
        k: candidate[k]
        for k in (
            "neutralRad",
            "rating",
            "pivot",
            "shift",
            "glass",
            "edgeRadius",
            "friction",
            "rate",
        )
    } | dict(shaftY=offset, mass=c["mass"], cg=c["cg"])
    mount = {k: c[k] for k in ("mast", "keelX", "arm")} | dict(
        cgX=c["cg"][0],
        pivot=candidate["pivot"],
        highRudderRad=layout["highRudderRad"],
        torqueNm=candidate["rating"],
    )
    return dict(section=profile, rig=mount), wing.mesh_delta(grid["rows"], policy)


def configurations(batch, grid):
    """Cross native pilot triplets with isolated loading changes and independent swell."""
    c = batch["config"]
    polar, delta = installation(c, grid)
    model = science.science_model()

    def setting(k):
        return float(model.eval("BlueDogScienceHull::coupledTrial." + k))

    motor = analysis_values("BlueDogScienceSimulation::Drive") | dict(
        v2=analysis_values("BlueDogScienceSimulation::Electronics")
    )
    motors = dict(
        worm=motor | dict(wingInertiaKgM2=setting("wingInertiaKgM2")),
        helm_drive=motor
        | dict(
            wingInertiaKgM2=setting("rudderInertiaKgM2"),
            ratingNm=setting("rudderRatingNm"),
            loadedRateRadS=c["rudderRate"],
        ),
    )
    n = int(setting("spanStrips"))
    water = loop.sea_state(loop.spectrum(), swell=True)
    nominal = batch["jobs"][0]["h1_steering"]
    polar["rig"]["pressureScale"] = nominal["pressureScale"]
    groups = {}
    for j in batch["jobs"]:
        name = j["scenario"]["name"]
        ordinary = (
            name in steering.ROUTES
            and j["step_ms"] == 10
            and j["h1_steering"] == nominal
        )
        bias = j["h1_steering"]["driverW"] - nominal["driverW"]
        drives = {k: p | dict(activeW=p["activeW"] + bias) for k, p in motors.items()}
        detailed = j | polar | drives
        swell = dict(scenario=j["scenario"] | dict(jonswap=water))
        cases = dict(
            reference=j,
            servo=detailed,
            coupled=detailed | dict(span_strips=n),
            swell=detailed | dict(span_strips=n) | swell,
        )
        if ordinary:
            cases.update(
                polar=j | polar, reference_swell=j | swell, servo_swell=detailed | swell
            )
            if j["seed"] in (6521, 6522):
                cases["refined"] = detailed | dict(span_strips=2 * n) | swell
        for tag, case in cases.items():
            groups.setdefault(tag, []).append(case)
    return groups, delta


def assess(rows, c, nominal):
    """Integrate all attempts by course and arm, keeping faults and sensitivities separate."""
    groups = {}
    for row in rows:
        j, m = row["job"], row["metrics"]
        p = j["h1_steering"]
        steering.check(m, c, p)
        name = j["scenario"]["name"]
        block = (
            "fine"
            if j["step_ms"] == 5
            else "bias"
            if p["driverW"] != nominal
            else "challenge"
            if name in steering.CHALLENGES
            else "ordinary"
        )
        for key in (block, block + "/" + name):
            groups.setdefault(key, {}).setdefault(
                j.get("low_power_control", "economy"), []
            ).append(m)
    report = {}
    for key, arms in groups.items():
        report[key] = {}
        for pilot, ms in arms.items():
            a = steering.summarize(ms)
            a["maxTiltDeg"] = math.degrees(max(m["peak_tilt_rad"] for m in ms))
            if "section" in ms[0]:
                a["section"] = {
                    k: sum(m["section"][k] for m in ms) for k in ms[0]["section"]
                }
            if "helm_drive" in ms[0]:
                for axis in ("worm", "helm_drive"):
                    profiles = [m[axis] for m in ms]
                    a[axis] = {
                        k: sum(x[k] for x in profiles)
                        for k in (
                            "currentLimitedS",
                            "voltageLimitedS",
                            "torqueLimitedS",
                            "rateLimitedS",
                            "sleepS",
                            "wakes",
                            "tripped",
                            "activeS",
                            "wakeWh",
                            "busWh",
                        )
                    }
                    a[axis]["peakW"] = max(x["peakW"] for x in profiles)
            report[key][pilot] = a
    return report


@execution_session()
def run(folder, table):
    """Write complete inputs and outcomes in separate, freshly created experiment folders."""
    folder.mkdir(parents=True, exist_ok=False)
    sources = source_hashes(
        [
            Path(__file__).resolve(),
            *[
                Path(x.__file__)
                for x in (
                    steering,
                    polars,
                    loop,
                    nav,
                    science,
                    wing_feedback,
                    hull_study,
                    hull_study.hull,
                    hull_study.chassis,
                    wing,
                    rig,
                    section,
                    wing_grid,
                )
            ],
            loop.ROOT / "models/science/sources.json",
            loop.ROOT / "models/verification-system/river.sysml",
            *loop.solver_sources(),
            *(
                loop.CRATE / f
                for f in ("Cargo.toml", "Cargo.lock", ".cargo/config.toml")
            ),
        ]
    )
    _, data = hull_study.candidate([0, 0, 0])
    batch = steering.schedule(data)
    grid = json.loads(table.read_text())
    groups, delta = configurations(batch, grid)
    binary = loop.build()
    loop.write(folder / "candidate.json", data)
    loop.write(folder / "polars.json", grid)
    identity = dict(
        runtime=data["native"]["runtime"],
        sources=sources,
        meshDelta=delta,
        solver=grid["solver"],
        compiler=loop.invoke("rustc", "-Vv").decode(),
        runner=hull_study.digest(loop.CRATE / binary),
    )
    for tag in (
        "coupled",
        "swell",
        "reference",
        "polar",
        "servo",
        "reference_swell",
        "servo_swell",
        "refined",
    ):
        jobs = groups[tag]
        path = folder / tag
        path.mkdir()
        trial = batch | dict(jobs=jobs, workers=8)
        loop.write(path / "batch.json", trial)
        rows = loop.execute(binary, trial)
        loop.write(path / "results.json", rows)
        if len(rows) != len(jobs):
            raise ValueError("Missing results")
        result = assess(
            rows, batch["config"], batch["jobs"][0]["h1_steering"]["driverW"]
        )
        loop.write(path / "summary.json", result)
        print(
            tag,
            len(rows),
            [
                (p, round(a["drivesW"], 4), a["terminal"], a["full"])
                for p, a in result["ordinary"].items()
            ],
            flush=True,
        )
    validate(sources)
    identity["artifacts"] = {
        p.relative_to(folder).as_posix(): hull_study.digest(p)
        for p in folder.rglob("*.json")
    }
    loop.write(folder / "provenance.json", identity)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("table", type=Path)
    args = parser.parse_args()
    run(args.folder, args.table)
