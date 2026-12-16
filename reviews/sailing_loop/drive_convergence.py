"""Quick closed-loop energy sensitivity to the public integration steps."""

import argparse
from pathlib import Path

from sysml_python import execution_session

from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis import sailing_navigation as nav
from tools.boat_analysis import wing_feedback as wing
from tools.boat_analysis.evidence.records import digest, validate
from tools.boat_analysis.model.install import REVISION

from . import avoidance_challenge as traffic


@execution_session()
def run(output):
    """Resolve each voyage once, then change only the maximum plant step.

    Meters integrate at the physics rate. Within a group the command
    and sensor schedules, random streams and physical coefficients are
    identical. Feedback can change both trajectory and sensor readings.
    """
    parser = argparse.ArgumentParser()
    nav.arguments(parser)
    c, water = loop.configuration(), loop.spectrum()
    jobs = []
    index = []
    sources = wing._sources() | {
        Path(p).resolve().relative_to(loop.ROOT).as_posix(): digest(p)
        for p in (__file__, nav.__file__)
    }
    for case in ("rough", "beat"):
        for control in ("economy", "adaptive"):
            switches = [] if control == "economy" else ["--low-power-control", control]
            args = parser.parse_args(
                [
                    case,
                    "--swell",
                    "--dynamic-power",
                    "--policy",
                    "economy",
                    "--drive-rate",
                    "1.45",
                    "--seed",
                    "6521",
                    "--step-ms",
                    "10",
                    *switches,
                ]
            )
            (base,) = nav.jobs(args, c, water)
            for step in (20, 10, 5):
                index.append(dict(case=case, control=control, stepMs=step))
                jobs.append(base | dict(step_ms=step, trace=False))
    batch = dict(schema=1, config=c, jobs=jobs, workers=2)
    rows, build = wing._fresh(output, batch, index)
    wing._check_rows(rows, batch)
    summary = []
    for i, row in zip(index, rows, strict=True):
        m = row["metrics"]
        d = m["dynamic_power"]
        watts = {
            k: d["wh"][k] * 3600 / d["elapsed_s"]
            for k in ("wing", "rudder", "drives", "scoped", "bus")
        }
        r = i | dict(
            terminal=m["terminal"],
            tMs=m["time_ms"],
            cells=m["cells"],
            eligible=m["eligible"],
            peakDriveW=d["peak"]["drives"],
            wingHoldS=d["wing"]["hold_s"],
            helmHoldS=d["rudder"]["hold_s"],
            wingRad=m["power"]["wing_rad"],
            rudderRad=m["power"]["rudder_rad"],
            meanW=watts,
        )
        summary.append(r)
        print(
            i["case"],
            i["control"],
            i["stepMs"],
            r["terminal"],
            r["tMs"],
            r["cells"],
            r["eligible"],
            *(round(watts[k], 5) for k in ("wing", "rudder", "drives")),
        )
    validate(sources)
    loop.write(output / "summary.json", summary)
    loop.write(
        output / "provenance.json",
        dict(
            runtime=REVISION,
            build=build,
            sources=sources,
            configuration=[
                wing.CANDIDATE,
                loop.POWER,
                nav.MEMS,
                nav.FILTER,
                nav.HEAVE,
                nav.DRIVE_ENERGY,
                nav.STATE_POWER,
                nav.LOW_POWER_CONTROL,
            ],
            artifacts={p.name: traffic.sha(p) for p in output.iterdir() if p.is_file()},
        ),
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, required=True)
    run(cli.parse_args().output)
