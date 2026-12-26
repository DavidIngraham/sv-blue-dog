"""H1 prebuild trials. Simulated disturbances are hidden from the return forecast."""

import argparse
import csv
import json
from pathlib import Path

from sysml_python import execution_session
from tools.boat_analysis import hull_study, sailing_loop as loop
from tools.boat_analysis.evidence.records import validate
from tools.boat_analysis.science import science_model
from . import survey, passage, headway, steering


def perturb(job, scale, error, suppress):
    """Change actual air loads or current after release without editing the plan."""
    s = job["scenario"]
    x, y, z = s["current"]
    return job | dict(
        lift=job["lift"] * scale,
        scenario=s | dict(current=[x - error, y, z]),
        survey=job["survey"] | dict(suppressAssist=suppress),
    )


def evaluate(m, j, leg, case, floor):
    """Score each started leg including failures. Only outward legs earn coverage."""
    budget = j["leg"]
    if (
        m["used_wh"] > budget["segment_wh"]
        or m["reserve_margin_wh"] < budget["return_wh"]
    ):
        raise ValueError("Leg exceeded the protected budget")
    finish = m["terminal"] == "finish"
    home = leg == "home"
    speed = 1000 * m["position"][0] / m["time_ms"]
    cells = len(m["survey"]["cells"])
    if home and (m["eligible"] or cells):
        raise ValueError("Home leg earned coverage")
    return dict(
        leg=leg,
        case=case,
        seed=j["seed"],
        terminal=m["terminal"],
        fault=m["fault"],
        finished=finish,
        seconds=m["time_ms"] / 1000,
        wh=m["used_wh"],
        tacks=m["tacks"],
        assists=m["tack_assists"],
        cells=cells,
        full=finish and cells == m["total_cells"],
        progress_mps=speed,
        forecast_floor_mps=floor if home else None,
        missed_floor=home and (not finish or speed < floor),
        peak_shaft_nm=m["helm"]["peak_mast_nm"],
        remaining_margin_wh=m["reserve_margin_wh"],
        in_range=m["section"]["supported"] / m["section"]["ticks"],
    )


def summarize(rows):
    """Use total Wh including abandoned attempts. Missing ratios stay undefined."""
    completed = sum(r["finished"] for r in rows)
    total = sum(r["wh"] for r in rows)
    return dict(
        leg=rows[0]["leg"],
        case=rows[0]["case"],
        attempts=len(rows),
        finished=completed,
        turn_failures=sum(r["fault"] == "Turn" for r in rows),
        timeouts=sum(r["terminal"] == "timeout" for r in rows),
        assisted_turns=sum(r["assists"] for r in rows),
        missed_floor=sum(r["missed_floor"] for r in rows)
        if rows[0]["leg"] == "home"
        else None,
        wh=total,
        wh_per_finish=total / completed if completed else None,
        cells=sum(r["cells"] for r in rows) if rows[0]["leg"] == "survey" else None,
        full=sum(r["full"] for r in rows) if rows[0]["leg"] == "survey" else None,
        peak_shaft_nm=max(r["peak_shaft_nm"] for r in rows),
    )


def write_csv(path, rows):
    """Write records with a common header to a new local file."""
    with path.open("x", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


@execution_session()
def run(out):
    """Generate fresh H1 inputs, paired trials, control-rate traces and fingerprints."""
    out.mkdir(parents=True, exist_ok=False)
    sources = survey.fingerprints(Path(__file__).resolve())
    model = science_model()
    t = passage.settings()
    p = {
        k: model.eval("BlueDogScienceHull::prebuildTrial." + k)
        for k in ("draws", "wingFraction", "currentErrorMps", "largerErrorMps")
    }
    _, data = hull_study.candidate([0, 0, 0])
    batch, blocks = survey.jobs(data, False)
    templates = {
        j["scenario"]["name"]: j
        for label, j in passage.pilots(blocks["swell-pass"], t, True)
        if label == "approach"
    }
    loop.write(out / "candidate.json", data)
    loop.write(out / "settings.json", dict(plan=t, stress=p))
    binary = loop.build()
    c = batch["config"]

    def dispatch(name, index, home=False):
        forecasts = headway.predict(binary, batch, index, t, out, name, home)
        released, log = passage.release(
            index, c, t, returning=home, forecasts=forecasts
        )
        loop.write(out / (name + "-release.json"), log)
        if len(released) != len(index):
            raise ValueError("Nominal release refused, inspect " + name)
        return released, forecasts

    def simulate(name, jobs):
        trial = batch | dict(jobs=jobs, workers=8)
        loop.write(out / (name + "-jobs.json"), trial)
        result = loop.execute(binary, trial)
        for j, r in zip(jobs, result, strict=True):
            m = r["metrics"]
            if (
                r["job"]["seed"] != j["seed"]
                or r["job"]["scenario"]["current"] != j["scenario"]["current"]
            ):
                raise ValueError("Draw mismatch")
            steering.check(m, c, j["h1_steering"])
            if (
                abs(
                    j["leg"]["start_wh"]
                    - m["used_wh"]
                    - m["reserve_margin_wh"]
                    - c["reserve"]
                )
                > 1e-7
            ):
                raise ValueError("Battery handoff mismatch")
            if "bench" in m:
                trace = m.pop("bench")
                loop.write(out / (name + "-" + str(j["seed"]) + "-bench.json"), trace)
        loop.write(out / (name + "-results.json"), result)
        return result

    def draws(course):
        return [
            ("approach", templates[course] | dict(seed=24601 + i))
            for i in range(int(p["draws"]))
        ]

    outbound, _ = dispatch("survey", draws("beat"))
    feeder, _ = dispatch("feeder", draws("jibe"))
    initial = simulate("feeder", [j for _, j in feeder])
    returns = list(passage.reciprocal(feeder, initial, t))
    if len(returns) != len(feeder):
        raise ValueError("Incomplete downwind feeder, inspect terminal states")
    home, forecasts = dispatch("home", returns, True)
    summary = []
    records = []
    for leg, index in (("home", home), ("survey", outbound)):
        cases = {
            "nominal": (1.0, 0.0, False),
            "no_assist": (1.0, 0.0, True),
            "weak_wing": (1 - p["wingFraction"], 0.0, False),
            "strong_wing": (1 + p["wingFraction"], 0.0, False),
        }
        if leg == "home":
            cases.update(
                current=(1.0, p["currentErrorMps"], False),
                larger_current=(1.0, p["largerErrorMps"], False),
                combined=(1 - p["wingFraction"], p["largerErrorMps"], False),
            )
        for case, args in cases.items():
            jobs = [
                perturb(j, *args) | dict(bench_trace=case == "nominal")
                for _, j in index
            ]
            result = simulate(leg + "-" + case, jobs)
            scores = []
            for j, r in zip(jobs, result, strict=True):
                floor = None
                if leg == "home":
                    floor = (
                        min(forecasts["jibe", j["seed"]]["speeds"])
                        * t["progressFactor"]
                    )
                scores.append(evaluate(r["metrics"], j, leg, case, floor))
            records.extend(scores)
            summary.append(summarize(scores))
            print(
                leg,
                case,
                summary[-1]["finished"],
                summary[-1]["missed_floor"],
                summary[-1]["full"],
                flush=True,
            )
    write_csv(out / "legs.csv", records)
    write_csv(out / "summary.csv", summary)
    validate(sources)
    loop.write(
        out / "provenance.json",
        dict(
            runtime=data["native"]["runtime"],
            sources=sources,
            solver=json.loads(survey.FLOW.read_text())["solver"],
            compiler=loop.invoke("rustc", "-Vv").decode(),
            runner=hull_study.digest(loop.CRATE / binary),
            artifacts={p.name: hull_study.digest(p) for p in out.iterdir()},
        ),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    run(parser.parse_args().folder)
