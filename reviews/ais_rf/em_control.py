"""Free-space openEMS dipole control for the IC-01 AIS frequency pair.

Run as a module with the isolated Windows openEMS Python environment.
Lengths are millimetres, solver frequencies Hz and port impedance ohms.
"""

import argparse
import json
import os
from pathlib import Path
import numpy as np
import CSXCAD
import openEMS
from .mast import read_inputs, MAST
from .prepare import digest, REVISION

EM = MAST.parent / "em"


def solve(step):
    """Excite a thin half-wave PEC dipole at its center and measure the far field."""
    v, _, _, _ = read_inputs()
    freq = np.array(v[:2]) * 1e6
    f0 = freq.mean()
    half = 299792458e3 / (4 * f0)
    directory = EM / f"dipole-{step:g}"
    directory.mkdir(exist_ok=True)
    sim = openEMS.openEMS(EndCriteria=1e-6, NrTS=60000)
    sim.SetGaussExcite(f0, 0.55 * f0)
    sim.SetBoundaryCond(["PML_8"] * 6)
    geom = CSXCAD.ContinuousStructure()
    sim.SetCSX(geom)
    grid = geom.GetGrid()
    grid.SetDeltaUnit(0.001)
    metal = geom.AddMetal("arms")
    for s in (-1, 1):
        metal.AddCurve(np.array([[0.0, 0.0], [0.0, 0.0], [s * 3.0, s * half]]))
    port = sim.AddLumpedPort(1, 50, [0, 0, -3], [0, 0, 3], "z", 1.0, priority=5)
    for axis in "xyz":
        x = [-1700.0, 1700.0]
        x += [-half, -3.0, 3.0, half] if axis == "z" else [-step, 0.0, step]
        grid.AddLine(axis, sorted(x))
        grid.SmoothMeshLines(axis, step * 5, ratio=1.35)
    nf = sim.CreateNF2FFBox(frequency=freq)
    geom.Write2XML(str(directory / "geometry.xml"))
    sim.Run(str(directory), numThreads=1)
    port.CalcPort(str(directory), freq)
    z = port.uf_tot / port.if_tot
    phi = np.arange(0, 360, 15)
    theta = np.arange(0, 181, 5)
    field = nf.CalcNF2FF(str(directory), freq, theta, phi, read_cached=False)
    eff = field.Prad / port.P_acc
    result = dict(
        revision=REVISION,
        openEMS=openEMS.__version__,
        MHz=v[:2],
        source=digest(Path(__file__)),
        inputs=digest(MAST / "inputs.json"),
        geometry=digest(directory / "geometry.xml"),
        solver=digest(Path(os.environ["CSXCAD_INSTALL_PATH"]) / "openEMS.exe"),
        step_mm=step,
        half_mm=half,
        ohm=[[i.real, i.imag] for i in z],
        directivity_dBi=(10 * np.log10(field.Dmax)).tolist(),
        efficiency=eff.tolist(),
        horizon_ripple_dB=[
            float(20 * np.log10(np.ptp(e[18, :]) / np.min(e[18, :]) + 1))
            for e in field.E_norm
        ],
    )
    print(result)
    (directory / "control.json").write_text(
        json.dumps(result, indent=2, allow_nan=False)
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", type=float)
    solve(parser.parse_args().step)
