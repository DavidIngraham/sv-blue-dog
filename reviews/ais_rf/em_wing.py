"""Installed openEMS field screen with a reduced folded radiator, in mm.

x is through the wing, y is along its chord, z is height. The local origin
is the top of the PCB ground plane. The PEC bridge approximates the spring
envelope only. This is a differential environmental check, never a source
of absolute coil impedance or a production matching BOM.
"""

import argparse
import json
import os
from pathlib import Path

import CSXCAD
import numpy as np
import openEMS
from tools.boat_analysis.geometry import vessel
from .prepare import ROOT, REVISION, digest
from .mast import MAST, read_inputs
from .em_control import EM


def build(case, wet, shield, pitch):
    """Construct CSX geometry and return the solver, port, field monitor and manifest."""
    v, _, _, p = read_inputs()
    source = MAST.parent / "wing/section.json"
    wing = json.loads(source.read_text())
    assert wing["revision"] == REVISION
    for path, sha in wing["sources"].items():
        if digest(ROOT / path) != sha:
            raise ValueError(path)
    ais, other = wing["trials"].values()
    chord = wing["chord"]
    height = wing["span"]
    width = p[0]
    freq = np.array(v[:2]) * 1e6
    sim = openEMS.openEMS(NrTS=35000, EndCriteria=1e-5)
    sim.SetGaussExcite(freq.mean(), 100e6)
    sim.SetBoundaryCond(["MUR"] * 6)
    geom = CSXCAD.ContinuousStructure()
    sim.SetCSX(geom)
    grid = geom.GetGrid()
    grid.SetDeltaUnit(0.001)
    metal = geom.AddMetal("return")
    length = float(case.split("-")[1])
    style = case.split("-")[0]
    ref = style == "ref"
    separate = style == "separate"
    ground = length - (32.3 if ref else 0.5 if separate else 34.5)
    half = 40 if ref else width / 2

    # Snap millimetre dimensions to the pitch so the two control geometries
    # have no near-coincident mesh planes or accidentally disconnected tabs.
    def snap(x):
        return float(round(x / pitch) * pitch)

    ground = snap(ground)
    half = snap(half)
    tip = snap(32)
    gap = snap(8)
    leg = snap(9)
    xlines = list(np.arange(-half, half + pitch, pitch))
    ylines = [0, -4, 4]
    zlines = [-ground, *np.arange(0, tip + pitch, pitch)]

    def wire(points, prop=metal):
        prop.AddCurve(np.array(points, dtype=float).T, priority=10)

    metal.AddBox([-half, 0, -ground], [half, 0, 0], priority=10)
    arm = geom.AddMetal("arm")
    if separate:
        wire([(0, 0, gap), (0, 0, 400)], arm)
        zlines.append(400)
    else:
        wire([(0, 0, gap), (0, 0, tip), (-leg, 0, tip), (-leg, 0, gap)], arm)
    if style in ("foil", "wire"):
        bottom = -snap(179.5)
        zlines.append(bottom)
        if style == "foil":
            w = snap(6)
            metal.AddBox([-w, 0, bottom], [w, 0, -ground], priority=10)
            xlines.extend([-w, w])
        else:
            wire([(0, 0, -ground), (0, 0, bottom)])
    # Volume-average the thin substrate over a 4 mm mesh cell. The
    # capacitance along the sheet is approximated, perpendicular fields are not.
    pcb = geom.AddMaterial("substrate", epsilon=1 + (4.2 - 1) * p[1] / 4, kappa=0.00012)
    pcb.AddBox([-half, 0, -ground], [half, 4, tip if not separate else 0], priority=3)
    if not ref:
        if shield or ground >= 90:
            # Projected grounded volumes. Keep both stations within available
            # ground only when the surrogate can contain them without overlap.
            receiver_start = snap(28)
            receiver_end = receiver_start + snap(34)
            power_end = ground - snap(
                36 if length == 171 else 79 if length == 214 else 12
            )
            power_start = power_end - snap(10.2)
            if power_start <= receiver_end:
                raise ValueError("No space for two modeled cans on this board")
            for a, b, w in [
                (receiver_start, receiver_end, snap(11)),
                (power_start, power_end, snap(8)),
            ]:
                if shield:
                    metal.AddBox([-w, -4, -b], [w, 0, -a], priority=10)
                zlines.extend([-a, -b])
                xlines.extend([-w, w])
        # The cable is a common-mode path. Spar and communications carrier are
        # passive stress conductors with no assumed LTE or ELRS transmit level.
        spar = wing["axis"] - ais["center"]
        comm = other["center"] - ais["center"]
        cx = other["mid"] - ais["mid"]
        ylines.extend([-24, spar, comm])
        xlines.extend([-20, -16, 16, 20])
        zlines.extend([-ground - 224, -height / 2, height / 2])
        wire([(0, 0, -ground), (0, -24, -ground), (0, -24, -ground - 224)])
        wire([(0, spar, -height / 2), (0, spar, height / 2)])
        wire([(cx, comm, -120), (cx, comm, 45)])
        # Shell stress model. Preserve a total sheet conductance of 0.6 mS
        # in the wet case. This is an assumed uniform film, not field data.
        skin = geom.AddMaterial(
            "skin",
            epsilon=1 + (2.8 - 1) * 1.2 / 4 + (77 * 0.15 / 4 if wet else 0),
            kappa=0.15 if wet else 0.0001,
        )
        upper, lower = np.array(vessel.wing_section(*wing["inputs"][3:5])) * chord
        for face, sign in ((upper, 1), (lower, -1)):
            a = face[:, 1] - ais["mid"]
            b = face[:, 0] - ais["center"]
            points = [np.r_[a, a[::-1] + sign * 4], np.r_[b, b[::-1]]]
            skin.AddLinPoly(
                points=points,
                norm_dir="z",
                elevation=-height / 2,
                length=height,
                priority=2,
            )
    for axis, lines in zip("xyz", (xlines, ylines, zlines), strict=True):
        lines = sorted(set(lines))
        grid.AddLine(axis, lines)
        grid.SmoothMeshLines(axis, 20, ratio=1.45)
        grid.AddLine(axis, [-1500.0, 1500.0])
        grid.SmoothMeshLines(axis, 72, ratio=1.45)
    port = sim.AddLumpedPort(1, 50, [0, 0, 0], [0, 0, gap], "z", 1.0, priority=15)
    nf = sim.CreateNF2FFBox(frequency=freq)
    sizes = [len(grid.GetLines(axis)) for axis in "xyz"]
    meta = dict(
        case=case,
        wet=wet,
        shield=shield,
        pitch=pitch,
        ground=ground,
        leg=leg,
        sizes=sizes,
        revision=REVISION,
        openEMS=openEMS.__version__,
        source=digest(Path(__file__)),
        wing=digest(source),
        inputs=digest(MAST / "inputs.json"),
        solver=digest(Path(os.environ["CSXCAD_INSTALL_PATH"]) / "openEMS.exe"),
    )
    return sim, geom, port, nf, freq, meta


def main():
    """Write the mesh manifest and optionally run port and radiation diagnostics."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "case",
        choices=[
            "ref-160.1",
            "board-171",
            "board-214",
            "foil-130",
            "foil-100",
            "separate-100",
            "wire-130",
        ],
    )
    parser.add_argument("--wet", action="store_true")
    parser.add_argument("--bare", action="store_true")
    parser.add_argument("--pitch", choices=[3, 4], type=int, default=4)
    parser.add_argument("--mesh-only", action="store_true")
    args = parser.parse_args()
    shield = not args.bare and not args.case.startswith("ref")
    sim, geom, port, nf, freq, meta = build(args.case, args.wet, shield, args.pitch)
    path = EM / f"{args.case}-wet{int(args.wet)}-can{int(shield)}-p{args.pitch}"
    path.mkdir(exist_ok=True)
    geom.Write2XML(str(path / "geometry.xml"))
    meta["geometry"] = digest(path / "geometry.xml")
    print(meta, flush=True)
    if args.mesh_only:
        return
    sim.Run(str(path), numThreads=1)
    scan = np.linspace(150e6, 180e6, 121)
    port.CalcPort(str(path), np.r_[freq, scan])
    z = port.uf_tot / port.if_tot
    field = nf.CalcNF2FF(
        str(path), freq, np.arange(0, 181, 5), np.arange(0, 360, 15), read_cached=False
    )
    efficiency = field.Prad / port.P_acc[:2]
    if not np.all((efficiency > 0) & (efficiency < 1.06)):
        raise ValueError(f"Check energy balance {efficiency}")
    meta.update(
        MHz=(np.r_[freq, scan] / 1e6).tolist(),
        ohm=[[a.real, a.imag] for a in z],
        efficiency=efficiency.tolist(),
        vertical_dBi=[
            (
                20 * np.log10(abs(field.E_theta[i][18, :]) / np.max(field.E_norm[i]))
                + 10 * np.log10(field.Dmax[i] * efficiency[i])
            ).tolist()
            for i in range(len(freq))
        ],
    )
    print(meta["ohm"][:2], meta["efficiency"], flush=True)
    (path / "field.json").write_text(json.dumps(meta, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
