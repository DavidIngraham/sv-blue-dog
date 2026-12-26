"""Build the constant-chord reach trade and score matched wind cases."""

import json
from pathlib import Path
import sys
import numpy as np
from sysml_python import execution_session
from . import compact as old
from .compact import h, chassis, e

OUT = old.OUT = Path("build/analysis/reach")
old.FLEET = Path("build/analysis/codesign/publication/fleet")


def rig(p, sea, span, x):
    """Return mass, first and diagonal second moments at the construction origin.

    Treat the scalable material as a uniform vertical blade. Retain the fixed
    head and move the drive with the mast. Differences preserve the parent ledger.
    """
    head = sea["tipKg"]
    blade = (p["rigKg"] - head) * span / sea["installedSpanM"]
    chord = p["sail"] / sea["installedSpanM"]
    z = p["deck"]
    xyz = np.array(
        [[x, 0, p["driveZ"]], [x, 0, z + span / 2], [x, 0, z + span + 0.062]]
    )
    m = np.array([p["mastDriveKg"], blade, head])
    distributed = blade / 12 * np.array([span**2 + chord**2, span**2, chord**2])
    return m.sum(), m @ xyz, m @ ((xyz**2).sum(axis=1)[:, None] - xyz**2) + distributed


def prepare(model, cfg):
    """Re-solve trim and hydrostatic stiffness for every distinct moving rig."""
    old.prepare(model, cfg)
    data = json.loads((OUT / "grid.json").read_bytes())
    keys = "minSpanM mastStepM reachDeg leadS lightMps midMps lightHsM midHsM deadlineS legM"
    q = data["reach"] = {
        k: model.eval("BlueDogGorgeWaves::reachStudy." + k) for k in keys.split()
    }
    cart = json.loads((old.FLEET / "sim/cartridge.json").read_bytes())
    sea = next(iter(cart["jobs"].values()))["sea"]
    p, _ = h.baseline()
    c = chassis.inputs()
    parent = rig(p, sea, cfg.wing.spanM, p["mast"])
    rows = []
    for i, a in enumerate(data["candidates"][::2]):
        if i not in (2, 5, 6):
            continue
        assert a["deck"]["fits"]
        base = p | {k: a["config"][k] for k in ["length", "beam", "arm"]}
        r = h.evaluate(base)
        for span in np.linspace(q["minSpanM"], cfg.wing.spanM, 3).round(6):
            for shift in [-1, 0, 1]:
                x = round(base["mast"] + shift * q["mastStepM"], 6)
                delta = [
                    b - v for b, v in zip(rig(p, sea, span, x), parent, strict=True)
                ]
                fit, g, gz = old.equilibrium(base, r, c, a["installed"], delta)
                fit["spanM"] = span
                _, err = old.displacement(base, r, fit)
                key = f"S{round(span * 1000)}X{round(x * 1000)}"
                scale = span / cfg.wing.spanM
                for b in data["candidates"][2 * i : 2 * i + 2]:
                    patch = b["config"] | dict(mast=x)
                    fingerprint = old.digest(
                        [patch, fit, b["installed"]["ledgerSha256"]]
                    )
                    rows.append(
                        b
                        | dict(
                            name=b["name"] + key,
                            panelKey=b["name"].split("R")[0] + key,
                            config=patch,
                            installed=fit | dict(ledgerSha256=fingerprint),
                            scale=scale,
                            area=cfg.wing.sailM2 * scale,
                            aspect=cfg.wing.aspect * scale,
                            gmM=g,
                            gz20M=gz,
                            massErrorKg=err,
                            stiffness=a["stiffness"]
                            * g
                            * fit["massKg"]
                            / (a["gmM"] * a["installed"]["massKg"]),
                        )
                    )
    data["candidates"] = rows
    data["sources"]["studies/steering/reach.py"] = e.source(Path(__file__))
    old.save("rigs.json", data)
    print(len(rows), flush=True)


def main():
    """Run geometry, solar or analysis with the stock configuration."""
    OUT.mkdir(parents=True, exist_ok=True)
    with execution_session():
        model = e.science_model()
        cfg = e.inputs(model)
        if sys.argv[1] == "prepare":
            prepare(model, cfg)
            return
        grid = json.loads((OUT / "rigs.json").read_bytes())
        if sys.argv[1] == "solar":
            old.solar(cfg, grid, 1)
        else:
            raise ValueError(sys.argv[1])


if __name__ == "__main__":
    main()
