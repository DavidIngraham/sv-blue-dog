"""Generate H1 crossflow and Reynolds sweeps with the isolated VSPAERO environment."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess


def settings():
    """Bind trial settings in radians, SI and solver degrees through OpenSysML."""
    from tools.boat_analysis.science import science_model

    model = science_model()
    return {
        k: float(model.eval("BlueDogScienceHull::surveyTrial." + k))
        for k in (
            "heelTargetRad",
            "settleS",
            "minProgressMps",
            "headingOffsetRad",
            "unloadRad",
            "lowSpeedMps",
            "spanFlowDeg",
            "alphaStartDeg",
            "alphaEndDeg",
            "alphaStepDeg",
        )
    }


def schedule():
    """Use the H1 panel geometry and coarse mesh for differential corrections."""
    from .polars import plan

    p = plan()
    trial = settings()
    return dict(
        grid=p,
        settings={
            k: trial[k]
            for k in (
                "lowSpeedMps",
                "spanFlowDeg",
                "alphaStartDeg",
                "alphaEndDeg",
                "alphaStepDeg",
            )
        },
    )


def worker(out):
    """Solve both edges at each speed and sideslip. Keep raw files in the run tree."""
    import numpy as np
    from tools.boat_analysis.aerodynamics.vsp.polar_grid import run_case
    from tools.boat_analysis.aerodynamics.vsp.vsp_runtime import VSP_ROOT

    spec = json.loads((out / "plan.json").read_text())
    (panel,) = spec["grid"]["panels"]
    mesh, wake = spec["grid"]["settings"][0]
    t = spec["settings"]
    start, end = t["alphaStartDeg"], t["alphaEndDeg"]
    count = 1 + round((end - start) / t["alphaStepDeg"])
    rows = []
    for speed in (panel["speed"], t["lowSpeedMps"]):
        for beta in (0.0, t["spanFlowDeg"]):
            for reverse in (False, True):
                dest = out / f"case-{len(rows)}"
                r = run_case(
                    panel["aspect"],
                    panel["scale"],
                    mesh,
                    reverse,
                    wake_iterations=wake,
                    alpha_start=start,
                    alpha_end=end,
                    alpha_count=count,
                    beta=beta,
                    panel=panel | dict(speed=speed),
                    directory=dest,
                )
                raw = np.genfromtxt(dest / "wing.polar", skip_header=2, names=True)
                if not (
                    np.allclose(raw["Beta"], beta)
                    and np.allclose(raw["AoA"], np.linspace(start, end, count))
                ):
                    raise ValueError("Unexpected angular sweep")
                r["values"]["CDo"] = raw["CDo"].tolist()
                r["speed"] = speed
                rows.append(r)
                (dest / "row.json").write_text(json.dumps(r, allow_nan=False))
    result = dict(
        plan=spec,
        rows=rows,
        solver=hashlib.sha256((VSP_ROOT / "vspaero.exe").read_bytes()).hexdigest(),
    )
    (out / "flow.json").write_text(
        json.dumps(result, allow_nan=False, separators=(",", ":")) + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--worker", action="store_true")
    args = parser.parse_args()
    folder = args.folder.resolve()
    if args.worker:
        worker(folder)
    else:
        from sysml_python import execution_session
        from tools.boat_analysis.optimization.wing_grid import VSP
        from tools.boat_analysis import sailing_loop as loop

        folder.mkdir(parents=True, exist_ok=False)
        with execution_session():
            loop.write(folder / "plan.json", schedule())
        subprocess.run(
            [
                str(VSP / ".venv/Scripts/python.exe"),
                "-m",
                "projects.vessel.assembly.analysis.flow_grid",
                str(folder),
                "--worker",
            ],
            cwd=folder,
            env=dict(os.environ, PYTHONPATH=str(loop.ROOT)),
            check=True,
        )
