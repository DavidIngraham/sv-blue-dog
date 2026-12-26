"""Free-space comparison of SC-01 N1 dipoles using the prior AIS NEC2C solver.

Run from the repo root. The arm formulas come from the native drawing.
Units are millimetres before conversion to metres for NEC. The source is a
single balanced segment between the two J1 solder points. Dielectric loading,
feed network, coax coupling, common mode and the water surface are absent.
"""

import json
import math
import os
from pathlib import Path
import subprocess

import numpy as np
from sysml_python import execution_session
from projects.vessel.sensors.ais.analysis import mast as antenna
from . import rig, rig_lattice as lattice, rig_radio as radio

SOLVER = antenna.MAST / "solver/usr/bin/nec2c"
SOLVER_SHA = "16d9dc32d8c2428f44122a69c34db9112eb9e5a84a3aac658515916220caa907"
WORK = rig.WORK / "antenna"


def wires(r, span, step):
    """Approximate the J1 tangents and both actual tip arcs with straight chords."""
    radius = r["armDiameterM"] * 0.5
    R = r["armRadiusM"]
    feeds = list(radio.feeds(r))
    runs = list(lattice.tip_runs(r, span))
    cards = []

    def wire(a, b, count=1):
        if np.linalg.norm(np.subtract(b, a)) / count < 4 * radius:
            raise ValueError("Segment too short for thin wire model")
        cards.append(
            f"GW {len(cards) + 1} {count} "
            + " ".join(f"{n * 0.001:.9f}" for n in (*a, *b, radius))
        )

    wire(*[(x, start, 0.0) for _, x, _, _, start, _, _ in feeds])
    for (_, x, y, sign, start, tail, _), (*_, length, reverse) in zip(
        feeds, runs, strict=True
    ):
        tangent = (x, start - sign * tail, 0.0)
        wire((x, start, 0.0), tangent)
        for angle in np.linspace(0, math.pi / 2, 1 + (2 if step > 5 else 3))[1:]:
            point = (
                x,
                y + sign * R * (1 - math.sin(angle)),
                sign * R * (1 - math.cos(angle)),
            )
            wire(tangent, point)
            tangent = point
        height = radio.ARM_END + length
        previous = (x, y, sign * height)
        wire(tangent, previous, round((height - R) / step))
        if reverse:
            b = lattice.FOLD_R
            for angle in np.linspace(0, math.pi, 1 + round(math.pi * b / step))[1:]:
                end = (
                    x + b * (1 - math.cos(angle)),
                    y,
                    sign * (height + b * math.sin(angle)),
                )
                wire(previous, end)
                previous = end
            wire(
                previous,
                (x + 2 * b, y, sign * (height - reverse)),
                round(reverse / step),
            )
    return cards


def compare(layout, span, channels, step):
    """Calculate impedance and 50-ohm mismatch loss before matching or a receiver."""
    stem = f"SC01-{round(span)}-{step}"
    path = WORK / (stem + ".nec")
    frequency = f"2 0 0 {channels[0]} {channels[1] - channels[0]:.8f}"
    deck = antenna.deck(wires(layout, span, step), [0, 0, 0, 0, 0.15 * 58e6], frequency)
    path.write_bytes(deck.encode("ascii"))
    cmd = [
        "../../ais/mast/solver/usr/bin/nec2c",
        "-i" + path.name,
        "-o" + stem + ".out",
    ]
    if os.name == "nt":
        cmd = ["wsl.exe", "-d", "Ubuntu-24.04", "--exec", *cmd]
    subprocess.run(cmd, cwd=WORK, check=True, capture_output=True, timeout=45)
    result = []
    for channel, (z, gain, eff) in zip(
        channels, antenna.parse(path.with_suffix(".out")), strict=True
    ):
        mismatch = -10 * math.log10(4 * z.real * 50 / abs(z + 50) ** 2)
        result.append(
            dict(
                channelMHz=channel,
                realOhm=z.real,
                imagOhm=z.imag,
                minVerticalDbi=gain,
                efficiencyPct=eff,
                lossTo50dB=mismatch,
            )
        )
    return dict(segmentMm=step, deckSha256=rig.fingerprint(path), rows=result)


@execution_session()
def evaluate():
    """Evaluate the current installed wire shapes on the two selected AIS channels."""
    WORK.mkdir(parents=True, exist_ok=True)
    if rig.fingerprint(SOLVER) != SOLVER_SHA:
        raise ValueError("Supply the NEC2C binary checked in the parent AIS study")
    model = rig.sim.science.science_model()
    channels = model.eval("BlueDogAisConfiguration::n1.channelMHz")
    inputs = rig.parameters(model)
    location = rig.ROOT / inputs["source"]
    ledger = location / "rig.json"
    spec = json.loads(ledger.read_bytes())
    if spec["configuration"]["radioLayout"] != inputs["radioLayout"]:
        raise ValueError("Recheck the native radio")
    rows = {
        name: [
            compare(inputs["radioLayout"], float(name[3:]), channels, s)
            for s in (8, 6, 4)
        ]
        for name in spec["geometry"]
    }
    sources = [
        Path(p)
        for p in (
            __file__,
            antenna.__file__,
            radio.__file__,
            lattice.__file__,
            ledger,
            rig.ROOT / "models/configurations/ais.sysml",
        )
    ]
    data = dict(
        runtime=rig.sim.science.REVISION,
        solverSha256=SOLVER_SHA,
        sources={
            p.resolve().relative_to(rig.ROOT).as_posix(): rig.fingerprint(p)
            for p in sources
        },
        hardwareAccepted=False,
        conductivitySm=0.15 * 58e6,
        medium="free space",
        source="balanced J1, no PCB, reference 50 ohm",
        kits=rows,
    )
    (location / "rig-rf.json").write_text(
        json.dumps(data, indent=2, allow_nan=False) + "\n",
        encoding="utf8",
        newline="\n",
    )
    return data


if __name__ == "__main__":
    evaluate()
