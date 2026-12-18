"""Matched survey pilots on H1. All attempts cost energy. No physical window credit."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from sysml_python import execution_session
from tools.boat_analysis import hull_study, sailing_loop as loop
from tools.boat_analysis.model.runtime import analysis_values
from tools.boat_analysis.evidence.records import source_hashes, validate
from . import coupled, flow_grid, steering, passage, headway

HERE = Path(__file__).resolve().parent
POLAR = HERE / "h1-polars.json"
FLOW = HERE / "h1-flow.json"


def response(grid, reference):
    """Transfer coarse-mesh changes to the fine polar, preserving edge signs.

    Nominal lift, induced drag and pitching moment use the fine mesh wherever
    available. Apply only the change in solver profile drag, since the base
    curve already carries an allowance. Do not expand the support policy.
    """
    if grid["plan"] != flow_grid.schedule() or grid["solver"] != reference["solver"]:
        raise ValueError("Wrong flow plan or solver")
    (panel,) = grid["plan"]["grid"]["panels"]
    t = grid["plan"]["settings"]
    speeds = [panel["speed"], t["lowSpeedMps"]]
    pairs = [(s, b) for s in speeds for b in (0.0, t["spanFlowDeg"])]
    alpha = np.arange(t["alphaStartDeg"], t["alphaEndDeg"] + 0.01, t["alphaStepDeg"])
    policy = analysis_values(coupled.section.TRIAL)

    def table(rows):
        result = coupled.wing.curves(panel, rows, policy, False)
        a, b = (np.asarray(result[k]) for k in ("forward", "reverse"))
        return np.column_stack((a, b[:, 1:]))

    fine = table([r for r in reference["rows"] if r["level"] == 1])
    tables = []
    if len(grid["rows"]) != 8:
        raise ValueError("Expected four edge pairs")
    for speed, beta in pairs:
        rows = sorted(
            (r for r in grid["rows"] if r["speed"] == speed and r["beta_deg"] == beta),
            key=lambda r: r["reverseChord"],
        )
        if len(rows) != 2 or any(
            r["values"]["Alpha"] != alpha.tolist()
            or r["aspect"] != panel["aspect"]
            or [r["mesh"], r["wakeIterations"]] != grid["plan"]["grid"]["settings"][0]
            for r in rows
        ):
            raise ValueError("Incomplete H1 sweep")
        drag = np.array([r["values"]["CDo"] for r in rows]).T
        v = table(rows)
        if not tables:
            ref_drag = drag
            correction = np.zeros_like(v)
            ids = np.searchsorted(alpha, fine[:, 0])
            correction[ids, 1:] = fine[:, 1:] - v[ids, 1:]
        v += correction
        v[:, [2, 5]] += drag - ref_drag
        if np.any(v[:, [2, 5]] < 0.0) or not np.isfinite(v).all():
            raise ValueError("Invalid aerodynamic response")
        tables.append(v.tolist())
    return dict(tables=tables, speeds=speeds, beta_deg=t["spanFlowDeg"])


def jobs(data, quick):
    """Generate matching controller arms. The old adaptive pilot anchors the model change."""
    old = json.loads(POLAR.read_text())
    flow = response(json.loads(FLOW.read_text()), old)
    batch = steering.schedule(data)
    groups, _ = coupled.configurations(batch, old)
    t = flow_grid.settings()
    c = batch["config"]
    p = {
        k: t[k]
        for k in ("heelTargetRad", "minProgressMps", "headingOffsetRad", "unloadRad")
    }
    p.update(
        cellM=c["cellM"],
        tiltRad=c["tilt"],
        settleMs=round(1000 * t["settleS"]),
        periodMs=round(1000 * c["samplePeriodS"]),
    )
    runs = defaultdict(list)
    for sea in ("coupled", "swell"):
        for job in groups[sea]:
            if (
                job.get("low_power_control") != "adaptive"
                or job["h1_steering"] != batch["jobs"][0]["h1_steering"]
            ):
                continue
            route = job["scenario"]["name"]
            block = (
                "fault"
                if route in steering.CHALLENGES
                else "fine"
                if job["step_ms"] == 5
                else "pass"
            )
            if quick and (block != "pass" or job["seed"] > 6522 or sea != "coupled"):
                continue
            if block != "pass" and sea != "swell":
                continue
            ref = job | dict(settle_ms=p["settleMs"])
            new = ref | dict(section=ref["section"] | dict(flow=flow))
            for label in (
                "original",
                "economy",
                "damped",
                "adaptive",
                "heel",
                "survey",
                "selective",
            ):
                trial = new.copy()
                if label == "original":
                    trial = ref
                elif label == "economy":
                    del trial["low_power_control"]
                elif label == "damped":
                    trial["low_power_control"] = label
                elif label in ("heel", "survey", "selective"):
                    trial["survey"] = p | dict(
                        mission=label != "heel", keepRunTrim=label == "selective"
                    )
                runs[sea + "-" + block].append((label, trial))
                if (
                    sea == "swell"
                    and block == "pass"
                    and label in ("adaptive", "heel", "survey", "selective")
                    and trial["seed"] <= 6524
                ):
                    runs["swell-holdout"].append(
                        (label, trial | dict(seed=trial["seed"] + 1000))
                    )
    return batch, runs


def measure(ms):
    """Calculate pack cost per sustained opportunity and distinct section."""
    a = steering.summarize(ms)
    samples = sum(m["survey"]["settled"] for m in ms)
    cells = sum(len(m["survey"]["cells"]) for m in ms)
    ticks = sum(m["section"]["ticks"] for m in ms)
    return a | dict(
        settled=samples,
        settledCells=cells,
        settledFull=sum(
            m["terminal"] == "finish" and len(m["survey"]["cells"]) == m["total_cells"]
            for m in ms
        ),
        perSettledMWh=1000 * a["wh"] / samples if samples else None,
        perCellMWh=1000 * a["wh"] / cells if cells else None,
        supported=sum(m["section"]["supported"] for m in ms) / ticks,
        meanWeight=sum(m["survey"]["mean_weight"] * m["section"]["ticks"] for m in ms)
        / ticks,
        **{
            k: sum(m["survey"][k] for m in ms)
            for k in ("low_re", "high_heel", "off_angle")
        },
    )


def fingerprints(*extra):
    """Fingerprint shared H1 survey inputs and any additional review drivers."""
    return source_hashes(
        [
            *extra,
            Path(__file__).resolve(),
            POLAR,
            FLOW,
            *[
                Path(m.__file__)
                for m in (
                    flow_grid,
                    passage,
                    headway,
                    coupled,
                    steering,
                    loop,
                    hull_study,
                    hull_study.hull,
                    hull_study.chassis,
                    coupled.nav,
                    coupled.science,
                    coupled.wing,
                    coupled.section,
                    coupled.wing_grid,
                    coupled.assembly_current,
                    coupled.polars,
                    coupled.wing_feedback,
                    coupled.rig,
                )
            ],
            loop.ROOT / "models/science/sources.json",
            *sorted((loop.CRATE / "src").rglob("*.rs")),
            *(
                loop.CRATE / name
                for name in ("Cargo.toml", "Cargo.lock", ".cargo/config.toml")
            ),
        ]
    )


@execution_session()
def run(out, quick, protected=True, approach=False):
    """Write matched jobs, outcomes, source fingerprints and per-course summaries."""
    out.mkdir(parents=True, exist_ok=False)
    sources = fingerprints()
    _, data = hull_study.candidate([0, 0, 0])
    batch, blocks = jobs(data, quick)
    loop.write(out / "candidate.json", data)
    binary = loop.build()
    if protected:
        settings = passage.settings()
        loop.write(out / "planning.json", settings)
        if not quick:
            blocks["swell-home"] = []
            if approach:
                blocks["holdout-home"] = []
    for name, index in blocks.items():
        if protected:
            home = name.endswith("-home")
            if not home:
                index = list(passage.pilots(index, settings, approach))
                if approach:
                    index = [
                        (p, j)
                        for p, j in index
                        if p in ("selective", "passage", "approach")
                    ]
            if approach and name == "swell-pass":
                challenge = [
                    (
                        p,
                        j
                        | dict(
                            scenario=j["scenario"]
                            | dict(current=[settings["challengeCurrentMps"], 0.0, 0.0])
                        ),
                    )
                    for p, j in index
                    if p == "approach" and j["scenario"]["name"] == "jibe"
                ]
                adverse = headway.predict(
                    binary, batch, challenge, settings, out, "adverse", False
                )
                _, log = passage.release(
                    challenge, batch["config"], settings, forecasts=adverse
                )
                loop.write(out / "adverse-admission.json", log)
            forecasts = (
                headway.predict(binary, batch, index, settings, out, name, home)
                if approach
                else None
            )
            index, decisions = passage.release(
                index,
                batch["config"],
                settings,
                returning=home,
                forecasts=forecasts,
            )
            loop.write(out / (name + "-admission.json"), decisions)
            if not index:
                raise ValueError("No released legs in block " + name)
        trial = batch | dict(workers=8, jobs=[j for label, j in index])
        loop.write(out / (name + ".json"), trial)
        result = loop.execute(binary, trial)
        groups = defaultdict(lambda: defaultdict(list))
        for (label, j), row in zip(index, result, strict=True):
            m = row["metrics"]
            if (
                j["seed"] != row["job"]["seed"]
                or j["scenario"]["name"] != row["job"]["scenario"]["name"]
                or any(
                    j.get("survey", {}).get(key)
                    != row["job"].get("survey", {}).get(key)
                    for key in ("mission", "keepRunTrim")
                )
            ):
                raise ValueError("Unpaired trial")
            steering.check(m, batch["config"], j["h1_steering"])
            if protected:
                plan = j["leg"]
                if (
                    abs(
                        plan["start_wh"]
                        - m["used_wh"]
                        - batch["config"]["reserve"]
                        - m["reserve_margin_wh"]
                    )
                    > 1e-7
                    or m["used_wh"] > plan["segment_wh"]
                    or m["reserve_margin_wh"] < plan["return_wh"]
                    or bool(row["job"].get("survey", {}).get("beatEaseRad"))
                    != (label in ("passage", "approach"))
                    or bool(row["job"].get("survey", {}).get("approach"))
                    != (label == "approach")
                ):
                    raise ValueError("Unreconciled leg budget or pilot")
            if m["survey"]["settled"] > m["eligible"] or not set(
                m["survey"]["cells"]
            ) <= set(m["eligible_cells"]):
                raise ValueError("Invalid dwell credit")
            for key in ("all", j["scenario"]["name"]):
                groups[key][label].append(m)
        loop.write(out / (name + "-results.json"), result)
        if protected and name == "swell-pass":
            blocks["swell-home"] = list(passage.reciprocal(index, result, settings))
        if approach and name == "swell-holdout":
            blocks["holdout-home"] = list(passage.reciprocal(index, result, settings))
        report = {
            k: {label: measure(ms) for label, ms in arms.items()}
            for k, arms in groups.items()
        }
        loop.write(out / (name + "-summary.json"), report)
        print(
            name,
            len(result),
            [
                (label, a["eligible"], a["settled"], a["settledCells"], a["terminal"])
                for label, a in report["all"].items()
            ],
            flush=True,
        )
    validate(sources)
    loop.write(
        out / "provenance.json",
        dict(
            runtime=data["native"]["runtime"],
            sources=sources,
            solver=json.loads(FLOW.read_text())["solver"],
            compiler=loop.invoke("rustc", "-Vv").decode(),
            runner=hull_study.digest(loop.CRATE / binary),
            artifacts={p.name: hull_study.digest(p) for p in out.iterdir()},
        ),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument(
        "--approach",
        action="store_true",
        help="Compare selective, passage and headway-screened endpoint pilots",
    )
    parser.add_argument(
        "--legacy",
        action="store_true",
        help="Replay the earlier standalone pilot comparison without leg admission",
    )
    args = parser.parse_args()
    if args.approach and args.legacy:
        parser.error("Approach requires protected legs")
    run(args.folder, args.quick, not args.legacy, args.approach)
