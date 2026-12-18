"""Matched H1 steering development trials. Run from the repository root."""

import argparse
from pathlib import Path
from math import isclose
from collections import Counter

from sysml_python import execution_session

from tools.boat_analysis import (
    hull_study,
    science,
    sailing_loop as loop,
    sailing_navigation as nav,
)
from tools.boat_analysis.evidence.records import source_hashes, validate
from tools.boat_analysis.model.runtime import analysis_values

PILOTS = ("economy", "damped", "adaptive")
ROUTES = ("straight", "rough", "beat", "jibe")
CHALLENGES = ("crossing", "dropout", "traffic_loss", "stuck", "combined", "reserve")


def schedule(data):
    """Use the same physical H1, disturbance draw and sensor model for each triplet."""
    c = hull_study.tick_config(data["inputs"], data["geometry"], data["fingerprint"])
    model = science.science_model()

    def setting(key):
        return model.eval("BlueDogScienceHull::steeringTrial." + key)

    drive = analysis_values(nav.DRIVE_ENERGY)
    power = analysis_values(loop.POWER)
    profile = {
        key: float(setting(key))
        for key in ("driverW", "allocationW", "pressureScale", "pivot")
    }
    profile.update({key: power[key] for key in ("movingRadS", "hinge", "friction")})
    profile["drive"] = drive | dict(wingLocked=setting("wingLocked"))
    water = loop.spectrum()
    sensors = nav.navigation_inputs()
    jobs = []
    for block, names, count in (
        ("ordinary", ROUTES, 8),
        ("challenge", CHALLENGES, 4),
        ("fine", ROUTES, 2),
        ("bias", ROUTES, 2),
    ):
        for name in names:
            scenario = loop.scenario(name, c)
            scenario["jonswap"] = loop.sea_state(water)
            for seed in range(6521, 6521 + count):
                job = dict(
                    scenario=scenario,
                    seed=seed,
                    policy="economy",
                    step_ms=5 if block == "fine" else 10,
                    bins=water["frequencies"],
                    lift=1.0,
                    drag=1.0,
                    trace=False,
                    **sensors,
                    h1_steering=profile
                    if block != "bias"
                    else profile | dict(driverW=float(setting("highBiasW"))),
                )
                jobs.extend(
                    [
                        job,
                        job | dict(low_power_control="damped"),
                        job | dict(low_power_control="adaptive"),
                    ]
                )
    return dict(schema=1, workers=4, config=c, jobs=jobs)


def check(m, c, profile):
    """Reconcile pack Wh against time, motor losses and independent state partitions."""
    d = m["dynamic_power"]
    wh = d["wh"]
    if sum(m["first_rejection"].values()) + m["eligible"] != m["attempts"]:
        raise ValueError("Unaccounted sampling attempt")

    def same(a, b):
        if not isclose(a, b, abs_tol=1e-8, rel_tol=1e-8):
            raise ValueError(f"Unbalanced H1 account {a} vs {b}")

    same(m["time_ms"] / 1000, d["elapsed_s"])
    same(wh["battery"], m["used_wh"])
    same(wh["retained"], (c["load"] - profile["allocationW"]) * d["elapsed_s"] / 3600)
    same(wh["battery"], wh["retained"] + wh["wing"] + wh["rudder"])
    for axis in ("wing", "rudder"):
        a = d[axis]
        same(
            wh[axis], sum(a[k + "_wh"] for k in ("moving", "hold", "stall", "disabled"))
        )
        same(
            wh[axis],
            sum(
                a[k + "_wh"]
                for k in ("driver", "mechanical", "gear_loss", "conversion", "copper")
            ),
        )
        if "helm_drive" in m:
            detail = m["worm" if axis == "wing" else "helm_drive"]
            same(detail["busWh"], wh[axis])
            same(detail["elapsedS"], d["elapsed_s"])
            same(detail["mechanicalWh"], a["mechanical_wh"])
        else:
            same(
                a["mechanical_wh"],
                sum(a[k + "_wh"] for k in ("free", "friction", "opposed")),
            )


def summarize(rows):
    """Pool all attempts, including incomplete runs. Cells are synthetic opportunities."""
    t = sum(m["time_ms"] for m in rows) / 1000
    d = [m["dynamic_power"] for m in rows]
    wh = sum(m["used_wh"] for m in rows)
    count = sum(m["eligible"] for m in rows)
    full = sum(
        m["terminal"] == "finish" and m["cells"] == m["total_cells"] for m in rows
    )
    result = dict(
        n=len(rows),
        seconds=t,
        wh=wh,
        terminal=Counter(m["terminal"] for m in rows),
        rejected={
            k: sum(m["first_rejection"][k] for m in rows)
            for k in rows[0]["first_rejection"]
        },
        full=full,
        eligible=count,
        attempts=sum(m["attempts"] for m in rows),
        perFullWh=wh / full if full else None,
        perReadingMWh=1000 * wh / count if count else None,
        meanRmsM=sum(m["rms_cross_m"] for m in rows) / len(rows),
        peakDriveW=max(x["peak"]["drives"] for x in d),
        minReserveWh=min(m["reserve_margin_wh"] for m in rows),
        requests=sum(m["retrieval_requests"] for m in rows),
        tacks=sum(m["tacks"] for m in rows),
        incursions=sum(m["entered_exclusion"] for m in rows),
        near=sum(m["near"] for m in rows),
        activity={
            k: sum(x["activity"][k] for x in d)
            for k in ("grants", "planning", "damped", "control")
        },
    )
    for k in ("drives", "wing", "rudder", "retained", "battery"):
        result[k + "W"] = 3600 * sum(x["wh"][k] for x in d) / t
    for axis in ("wing", "rudder"):
        result[axis] = {
            k.replace("_wh", "_W"): sum(x[axis][k] for x in d)
            * (3600 / t if k.endswith("_wh") else 1)
            for k in d[0][axis]
            if k.endswith(("_wh", "_s"))
        }
        result[axis]["peakLoadNm"] = max(x[axis]["peak_load_nm"] for x in d)
    return result


@execution_session()
def run(out):
    """Generate fresh inputs and retain ordered native outcomes and driver hashes."""
    out.mkdir(parents=True, exist_ok=False)
    sources = source_hashes(
        [
            Path(__file__).resolve(),
            Path(__file__).resolve().with_name("steering_audit.py"),
            *[
                Path(x.__file__)
                for x in (
                    loop,
                    nav,
                    hull_study,
                    hull_study.hull,
                    hull_study.chassis,
                    science,
                )
            ],
            loop.ROOT / "models/science/sources.json",
            *sorted((loop.CRATE / "src").rglob("*.rs")),
            *(
                loop.CRATE / f
                for f in ("Cargo.toml", "Cargo.lock", ".cargo/config.toml")
            ),
        ]
    )
    _, data = hull_study.candidate([0, 0, 0])
    batch = schedule(data)
    loop.write(out / "candidate.json", data)
    loop.write(out / "batch.json", batch)
    binary = loop.build()
    rows = loop.execute(binary, batch)
    groups = {}
    for job, row in zip(batch["jobs"], rows, strict=True):
        m = row["metrics"]
        p = job["h1_steering"]
        check(m, batch["config"], p)
        name = job["scenario"]["name"]
        pilot = job.get("low_power_control", "economy")
        block = (
            "fine"
            if job["step_ms"] == 5
            else "bias"
            if p["driverW"] != batch["jobs"][0]["h1_steering"]["driverW"]
            else "challenge"
            if name in CHALLENGES
            else "ordinary"
        )
        for key in (block, block + "/" + name):
            groups.setdefault(key, {}).setdefault(pilot, []).append(m)
    report = {
        k: {pilot: summarize(ms) for pilot, ms in arms.items()}
        for k, arms in groups.items()
    }
    loop.write(out / "results.json", rows)
    loop.write(out / "summary.json", report)
    validate(sources)
    loop.write(
        out / "provenance.json",
        dict(
            sources=sources,
            runtime=data["native"]["runtime"],
            compiler=loop.invoke("rustc", "-Vv").decode(),
            runner=hull_study.digest(loop.CRATE / binary),
            artifacts={p.name: hull_study.digest(p) for p in out.iterdir()},
        ),
    )
    for k, arms in report.items():
        print(
            k,
            [
                (p, round(a["drivesW"], 3), round(a["wh"], 4), a["full"], a["terminal"])
                for p, a in arms.items()
            ],
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    run(parser.parse_args().output)
