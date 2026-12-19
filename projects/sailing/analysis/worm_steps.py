"""Separate the W105 plant and inner drive integration resolutions on two voyages."""

import argparse
from pathlib import Path
from time import monotonic

from sysml_python import execution_session

from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis import sailing_navigation as nav
from tools.boat_analysis import wing_feedback as wing
from tools.boat_analysis.evidence.records import digest
from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import analysis_values, load_model
from tools.boat_analysis.optimization import worm

from . import worm_study as study


@execution_session()
def run(output, selected, fast):
    """Cross three public hull steps with the model's inner step and half step.

    The seed, forcing and packet schedule are the same at all resolutions.
    A feedback change may alter the trajectory, commands and terminal state.
    Include the old W105 plant at each hull step for the same paired checks as
    the duty study. Preserve measurements and hashes in a fresh output folder.
    """
    start = monotonic()
    sources = study._sources() | {
        Path(__file__).resolve().relative_to(loop.ROOT).as_posix(): digest(__file__)
    }
    grid = analysis_values(nav.WORM_SEARCH)
    seed = grid["reservedFirst"]
    profiles = {"reference": None}
    chosen = {}
    for name, path in (("selected", selected), ("fast", fast)):
        chosen[name] = study.sha(path)
        p = nav._worm_selection(str(path))
        profiles[name] = p
        profiles[name + "Half"] = worm.stress(p, grid)["halfStep"]
    parser = argparse.ArgumentParser()
    nav.arguments(parser)
    c, water = loop.configuration(), loop.spectrum()
    jobs = []
    for case in ("beat", "rough"):
        args = parser.parse_args(
            [
                case,
                "--swell",
                "--seed",
                str(seed),
                "--policy",
                "economy",
                "--drive-rate",
                str(grid["rate"]),
                "--dynamic-power",
            ]
        )
        (base,) = nav.jobs(args, c, water)
        for h in (20, 10, 5):
            jobs.append(
                (
                    dict(case=case, stepMs=h, stress=False),
                    base | dict(trace=False, step_ms=h),
                )
            )
    batch, index = study.schedule(jobs, profiles, {}, 2, c)
    nav.validate_navigation(batch["jobs"])
    rows, build = wing._fresh(output, batch, index)
    study.validate_run(batch, index, rows)
    summary = []
    for item in index:
        for key, i in item["arms"].items():
            m = rows[i]["metrics"]
            d = m["dynamic_power"]
            w = m.get("worm", {})
            r = dict(
                case=item["case"],
                stepMs=item["stepMs"],
                arm=key,
                innerMs=(profiles[key] or {}).get("innerMs"),
                terminal=m["terminal"],
                tMs=m["time_ms"],
                cells=m["cells"],
                eligible=m["eligible"],
                tripped=w.get("tripped"),
                peakW=w.get("peakW"),
                wakes=w.get("wakes"),
                wingWh=d["wh"]["wing"],
                busWh=d["wh"]["bus"],
                wingW=d["wh"]["wing"] * 3600 / d["elapsed_s"],
            )
            summary.append(r)
            print(
                r["case"],
                key,
                r["stepMs"],
                r["terminal"],
                r["tMs"],
                r["cells"],
                r["eligible"],
                round(r["wingW"], 5),
            )
    if chosen != {"selected": study.sha(selected), "fast": study.sha(fast)}:
        raise ValueError("Worm profile changed during step comparison")
    loop.write(output / "summary.json", summary)
    study._write_record(
        output,
        dict(
            stage="steps",
            sources=sources,
            modelHash=load_model().hash,
            runtime=REVISION,
            profiles=chosen,
            seed=seed,
            native=[
                loop.CONFIG,
                loop.MASS,
                loop.SPECTRUM,
                loop.POWER,
                nav.MEMS,
                nav.FILTER,
                nav.HEAVE,
                nav.DRIVE_ENERGY,
                nav.STATE_POWER,
                nav.WORM_INPUTS,
                nav.WORM_MOTORS,
                nav.WORM_SEARCH,
            ],
        ),
        build,
        start,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("selected", "fast", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    run(**vars(parser.parse_args()))
