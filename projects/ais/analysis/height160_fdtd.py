"""OpenEMS study of PCB and whip envelopes above E1. Coordinates in mm."""

import json
from pathlib import Path
import os, sys
import numpy as np
import CSXCAD
import openEMS

cad = Path("projects/ais/cad/ethernet")
e = json.loads((cad / "rf-config.json").read_text())
c = json.loads((cad / "height160.json").read_text())
root = Path("build/analysis/ais/ethernet/height160").resolve()


def solve(name, step, stack):
    """Excite the root of one monopole. Report accepted gain and port impedance."""
    folder = root / (f"{name}-{step}" + (f"-s{stack}" if stack != 26 else ""))
    folder.mkdir(parents=True, exist_ok=True)
    freq = np.array(e["frequencies_MHz"]) * 1e6
    sim = openEMS.openEMS(NrTS=36000, EndCriteria=1e-6)
    sim.SetGaussExcite(freq.mean(), 100e6)
    sim.SetBoundaryCond(["MUR"] * 6)
    geom = CSXCAD.ContinuousStructure()
    sim.SetCSX(geom)
    grid = geom.GetGrid()
    grid.SetDeltaUnit(0.001)
    shell = geom.AddMetal("shell")
    arm = geom.AddMetal("radiator")
    w, t, h = e["shell_mm"]
    x, y = e["feed_x_mm"], e["feed_y_mm"]
    z = stack
    b = z + c["root_gap_mm"]
    tip = c["above_mm"] - c["tip_clearance_mm"] - c["pcb_edge_mm"]
    half = e["pcb_width_mm"] / 2 if name != "wide" else 20
    shell.AddBox([-x, -y, -h], [w - x, t - y, 0], priority=10)
    shell.AddCurve(np.array([[0.0, 0.0], [0.0, 0.0], [0, z]]), priority=10)
    xs = [-x, w - x, 0]
    ys = [-y, t - y, 0, -4, 4]
    zs = [-h, 0, z, b, tip]

    def foil(a, u, v, d):
        arm.AddBox([a, 0, u], [v, 0, d], priority=10)
        xs.extend([a, v])
        zs.extend([u, d])

    if name not in ("wire", "tee"):
        # Smear 1.6 mm FR4 over one 4 mm cell. Approximate dielectric loss.
        pcb = geom.AddMaterial("FR4", epsilon=2.28, kappa=0.0003)
        pcb.AddBox([-half, -4, z], [half, 0, tip], priority=3)
        xs.extend([-half, half])
    if name == "wire" or name == "tee":
        arm.AddCurve(np.array([[0.0, 0.0], [0.0, 0.0], [b, tip]]), priority=10)
        if name == "tee":
            arm.AddCurve(
                np.array([[-11.0, 0.0, 11.0], [0.0, 0.0, 0.0], [tip, tip, tip]]),
                priority=10,
            )
            xs.extend([-11, 11])
    if name == "strip":
        foil(-4, b, 4, tip)
    if name == "blade":
        foil(-10, b, 10, tip)
    if name in ["paddle", "wide"]:
        foil(-4, b, 4, 114)
        foil(2 - half, 114, half - 2, tip)
    if name == "comb":
        foil(-10, b, -6, tip)
        foil(-10, tip - 4, 10, tip)
        foil(6, 54, 10, tip)
        foil(-10, b, 0, b + 4)
    if name == "snake":
        # Eight horizontal reversals followed by end loading.
        foil(-8, b, 0, b + 4)
        for k in range(8):
            a = -8 if k % 2 == 0 else 4
            foil(a, b + 12 * k, a + 4, b + 12 * (k + 1))
            foil(-8, b + 12 * (k + 1), 8, b + 12 * (k + 1) + 4)
        foil(-8, 128, -4, tip)
        foil(-8, 138, 8, tip)
    # Avoid near-coincident fringing cells. The physical board width is retained.
    for axis, lines in zip("xyz", (xs, ys, zs)):
        grid.AddLine(axis, sorted(set(lines)))
        grid.SmoothMeshLines(axis, step, ratio=1.45)
        grid.AddLine(axis, [-1450.0, 1450.0])
        grid.SmoothMeshLines(axis, 72, ratio=1.45)
    port = sim.AddLumpedPort(1, 50, [0, 0, z], [0, 0, b], "z", 1.0, priority=15)
    nf = sim.CreateNF2FFBox(frequency=freq)
    geom.Write2XML(str(folder / "geometry.xml"))
    sim.Run(str(folder), numThreads=4)
    scan = np.r_[freq, np.arange(157, 167.01, 0.1) * 1e6]
    port.CalcPort(str(folder), scan)
    field = nf.CalcNF2FF(
        str(folder), freq, np.arange(0, 181, 5), np.arange(0, 360, 5), read_cached=False
    )
    eff = field.Prad / port.P_acc[:2]
    zport = port.uf_tot / port.if_tot
    gains = [
        20 * np.log10(abs(field.E_theta[i][18, :]) / np.max(field.E_norm[i]))
        + 10 * np.log10(field.Dmax[i] * eff[i])
        for i in range(2)
    ]
    result = dict(
        name=name,
        step=step,
        version=openEMS.__version__,
        freq=(scan / 1e6).tolist(),
        eff=eff.tolist(),
        ohm=[[v.real, v.imag] for v in zport],
        gain=np.array(gains).tolist(),
    )
    print("RESULT", name, step, zport[0], eff, flush=True)
    (folder / "field.json").write_text(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    cwd = os.getcwd()
    if "--short" in sys.argv:
        for stack in (15, 10):
            for case in (
                c["direct_variants"]
                if stack == 15
                else ["blade", "paddle", "wide", "wire"]
            ):
                print("CASE", case, 7, stack, flush=True)
                solve(case, 7, stack)
                os.chdir(cwd)
        sys.exit(0)
    for pitch in c["steps_mm"]:
        for case in c["variants"]:
            print("CASE", case, pitch, flush=True)
            solve(case, pitch, 26)
            os.chdir(cwd)
