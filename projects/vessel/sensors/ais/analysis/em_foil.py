"""Check the routed F3 board with CP1 open or an offset foil return fitted.

The reduced wing model supplies the domain and field monitors. Retain the
same mesh within each foil-on/off pair. The 4 mm tab and 12 mm tail are
ideal PEC strips, omitting the bend to the rear face and joint resistance.
"""

import argparse
import json
from pathlib import Path
import numpy as np
from .em_wing import build, EM
from .prepare import digest, ROOT


def geometry(wet, pitch, tail, shield=True):
    """Move the converter cover to 80 mm from the feed and form the CP1 neck."""
    sim, g, port, nf, freq, meta = build("foil-150", wet, shield, pitch)
    boxes = [
        a
        for a in g.GetAllPrimitives()
        if a.GetTypeName() == "Box" and a.GetProperty().GetName() == "return"
    ]
    if len(boxes) != (4 if shield else 2):
        raise ValueError("Unexpected counterpoise geometry")
    # Replace local z lines inside the existing far-field surface.
    z = g.GetGrid().GetLines("z")
    base = -meta["ground"]
    grid = np.r_[
        z[(z < -180) | (z >= -60)],
        -180,
        -161,
        -144,
        base - 6,
        base,
        base + 12,
        -94,
        -85,
        -75,
        -67,
    ]
    g.GetGrid().SetLines("z", np.unique(grid))
    if shield:
        boxes[3].SetStart([-8, -4, -85])
        boxes[3].SetStop([8, 0, -75])
    foil = boxes[1]
    if tail:
        foil.SetStart([-12, 0, -180])
        foil.SetStop([0, 0, base - 6])
        x = -8 if pitch == 4 else -9
        foil.GetProperty().AddBox([x, 0, base - 6], [x + pitch, 0, base], priority=10)
    else:
        # Place the unused primitive completely inside the existing PEC plane.
        foil.SetStart([-4, 0, -48])
        foil.SetStop([4, 0, -32])
    meta.update(
        case="foil-150" if tail else "board-150",
        variant=digest(Path(__file__)),
        pcb=digest(ROOT / "projects/vessel/sensors/ais/cad/foil/Foil_AIS.kicad_pcb"),
        sizes=[len(g.GetGrid().GetLines(axis)) for axis in "xyz"],
    )
    return sim, g, port, nf, freq, meta


def main():
    """Run the installed F3 variant and export compatible field samples."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wet", action="store_true")
    parser.add_argument("--open", action="store_true")
    parser.add_argument("--bare", action="store_true")
    parser.add_argument("--pitch", type=int, choices=[3, 4], default=4)
    args = parser.parse_args()
    sim, g, port, nf, freq, meta = geometry(
        args.wet, args.pitch, not args.open, not args.bare
    )
    path = (
        EM / f"{meta['case']}-wet{int(args.wet)}-can{int(not args.bare)}-p{args.pitch}"
    )
    path.mkdir(exist_ok=True)
    g.Write2XML(str(path / "geometry.xml"))
    meta["geometry"] = digest(path / "geometry.xml")
    print(meta, flush=True)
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
