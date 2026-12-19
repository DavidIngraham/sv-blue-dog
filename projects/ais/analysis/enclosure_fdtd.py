"""OpenEMS cross-check for a closed bonded E1 with a folded PEC envelope.

Run with the isolated openEMS interpreter. Coordinates in mm, +z upward.
Resolve neither the coil turns nor the coating thickness in this check.
"""

from pathlib import Path
import json, sys
import numpy as np
import openEMS, CSXCAD

root = Path("build/analysis/ais/ethernet").resolve()
cfg = json.loads(Path("projects/ais/cad/ethernet/rf-config.json").read_text())


def solve(length, step, variant="base"):
    """Export CSX geometry, feed impedance and vertical horizon gain for one mesh."""
    folder = root / f"fdtd-{length}-{step}-{variant}"
    folder.mkdir(exist_ok=True)
    freq = np.array(cfg["frequencies_MHz"]) * 1e6
    sim = openEMS.openEMS(NrTS=30000, EndCriteria=1e-5)
    sim.SetGaussExcite(freq.mean(), 100e6)
    sim.SetBoundaryCond(["MUR"] * 6)
    geom = CSXCAD.ContinuousStructure()
    sim.SetCSX(geom)
    grid = geom.GetGrid()
    grid.SetDeltaUnit(0.001)
    metal = geom.AddMetal("bonded_return")
    arm = geom.AddMetal("folded_envelope")
    half = cfg["pcb_width_mm"] / 2
    ref = variant == "ref"
    if ref:
        half = 40.3
    ground = 127.8 if ref else length - cfg["clear_mm"]
    offset = cfg["projection_mm"]
    dz = cfg["gap_mm"]
    bridge = dz + cfg["bridge_mm"]
    side = cfg["spring_separation_mm"] / 2
    w, t, h = cfg["shell_mm"]
    x, y = cfg["feed_x_mm"], cfg["feed_y_mm"]
    if variant == "center":
        x = 50
    if variant == "rotate":
        w, t, x, y = t, w, y, w - x
    if variant == "standoff":
        offset += 35
    if variant == "flip":
        x = w - x
    top = -ground - offset
    xgrid = [-half, -side, 0, side, half]
    ygrid = [-4, 0, 4]
    zgrid = [-ground, 0, dz, bridge, 34.5]
    if not ref:
        xgrid.extend([-x, w - x])
        ygrid.extend([-y, t - y])
        zgrid.extend([top - h, top])
        if variant in ("film", "poor", "hatch"):
            coating = geom.AddConductingSheet(
                "coating",
                conductivity=1e6 if variant != "poor" else 1e5,
                thickness=1e-6,
            )
            lo = [-x, -y, top - h]
            hi = [w - x, t - y, top]
            for axis in range(3):
                for v in (lo[axis], hi[axis]):
                    if variant == "hatch" and axis == 1 and v == hi[axis]:
                        # Disconnected lid across a 4 mm insulating seam.
                        for xa, xb, za, zb in [
                            (lo[0], lo[0] + 13, lo[2], top),
                            (hi[0] - 13, hi[0], lo[2], top),
                            (lo[0] + 13, hi[0] - 13, lo[2], lo[2] + 4),
                            (lo[0] + 13, hi[0] - 13, top - 4, top),
                            (lo[0] + 17, hi[0] - 17, lo[2] + 8, top - 8),
                        ]:
                            coating.AddBox([xa, v, za], [xb, v, zb], priority=10)
                            xgrid.extend([xa, xb])
                            zgrid.extend([za, zb])
                    else:
                        a, c = lo.copy(), hi.copy()
                        a[axis] = v
                        c[axis] = v
                        coating.AddBox(a, c, priority=10)
        else:
            metal.AddBox([-x, -y, top - h], [w - x, t - y, top], priority=10)
        if variant.startswith("lead"):
            path = variant[4:]
            drop = 300 if path == "side" else int(path)
            start = top - h
            end = start - 35
            tail = [-drop, 0, end] if path == "side" else [0, 0, start - drop]
            metal.AddCurve(
                np.array([[0, 0, start], [0, 0, end], tail], dtype=float).T, priority=10
            )
            zgrid.extend([end, tail[2]])
            xgrid.append(tail[0])
        if variant == "gap":
            zgrid.append(top + 5)
            top += 5
        metal.AddCurve(np.array([[0.0, 0.0], [0.0, 0.0], [top, -ground]]), priority=10)
    if variant == "wet":
        wet = geom.AddMaterial("wet_proxy", epsilon=3.9, kappa=0.15)
        wet.AddBox([-half, 4, -ground], [half, 8, 34.5], priority=4)
        ygrid.append(8)
    metal.AddBox([-half, 0, -ground], [half, 0, 0], priority=10)
    arm.AddCurve(
        np.array(
            [[side, side, -side, -side], [0.0, 0.0, 0.0, 0.0], [dz, bridge, bridge, dz]]
        ),
        priority=10,
    )
    pcb = geom.AddMaterial("substrate", epsilon=2.28, kappa=0.00012)
    pcb.AddBox([-half, -4, -ground], [half, 0, 34.5], priority=3)
    for a, lines in zip("xyz", (xgrid, ygrid, zgrid)):
        grid.AddLine(a, sorted(set(lines)))
        grid.SmoothMeshLines(a, step, ratio=1.45)
        grid.AddLine(a, [-1450.0, 1450.0])
        grid.SmoothMeshLines(a, 72, ratio=1.45)
    port = sim.AddLumpedPort(1, 50, [side, 0, 0], [side, 0, dz], "z", 1.0, priority=15)
    nf = sim.CreateNF2FFBox(frequency=freq)
    geom.Write2XML(str(folder / "geometry.xml"))
    sim.Run(str(folder), numThreads=4)
    scan = np.r_[freq, np.arange(155, 169.01, 0.1) * 1e6]
    port.CalcPort(str(folder), scan)
    field = nf.CalcNF2FF(
        str(folder), freq, np.arange(0, 181, 5), np.arange(0, 360, 5), read_cached=False
    )
    eff = field.Prad / port.P_acc[:2]
    z = port.uf_tot / port.if_tot
    gains = [
        20 * np.log10(abs(field.E_theta[i][18, :]) / np.max(field.E_norm[i]))
        + 10 * np.log10(field.Dmax[i] * eff[i])
        for i in range(2)
    ]
    result = dict(
        variant=variant,
        scan=(scan / 1e6).tolist(),
        length=length,
        step=step,
        version=openEMS.__version__,
        eff=eff.tolist(),
        ohm=[[v.real, v.imag] for v in z],
        gain=np.array(gains).tolist(),
    )
    print(result["ohm"][:2], eff, flush=True)
    (folder / "field.json").write_text(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    solve(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3])
