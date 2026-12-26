"""W1D Economic single-side population derived from the native W1C study.

Only geometry, the non-electronic allowances and unchanged circuits are inherited.
The buffer and its damping resistors are experimental board-level substitutions.
"""

from dataclasses import replace
from pathlib import Path
import sys
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from reciprocal import wind_circuit as baseline

DEST = Path("projects/vessel/sensors/wind/cad/basis/W1D")
WORK = Path("build/analysis/ultrasonic-wind-d")
PROJECT = "W1D_Wind"
SECOND = baseline.SECOND
alternate = baseline.alternate
Part = baseline.Part
ARRAYS = {}


def uid(key):
    """Use one stable project namespace for both CAD domains."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, PROJECT + "/" + key))


def design():
    """Expand isolated arrays and substitute a TTL-input 5 V differential driver."""
    parts, timing, study = baseline.design()
    assert timing["driveResistanceOhm"] == 470
    for package, (members, *_) in baseline.ARRAYS.items():
        q = parts.pop(package)
        for j, r in enumerate(members):
            if package == "RN12":
                x, y, angle = [(13, 27, 0), (20, 27, 0), (36, 38, 0), (44, 38, 0)][j]
            else:
                i = int(r[1:])
                port = i % 10 // 2
                side = (-1, 1)[i % 2]
                offset, radius = {3: (1.1, 23), 4: (4.5, 25), 5: (8, 19)}[i // 10]
                x, y, angle = -side * offset, -radius, -90
                for _ in range(port):
                    x, y, angle = -y, x, angle - 90
                x, y = x + 30, y + 30
            parts[r] = replace(
                parts["R5"],
                ref=r,
                value=q.value,
                nets=[q.nets[j], q.nets[7 - j]],
                x=x,
                y=y,
                angle=angle,
                role="Individual port resistor"
                if package != "RN12"
                else "Selector bias",
            )
    del parts["C31"]
    parts["U6"] = Part(
        "U6",
        "SN74AHCT126PWR",
        "Package_SO:TSSOP-14_4.4x5mm_P0.65mm",
        "RUN DRIVE_A OUTP RUN DRIVE_B OUTM GND - GND GND - GND GND VM".split(),
        "1OE 1A 1Y 2OE 2A 2Y GND 3Y 3A 3OE 4Y 4A 4OE VCC".split(),
        "input input tri_state input input tri_state power_in tri_state input input tri_state input input power_in".split(),
        19,
        13,
        180,
        "5 V differential buffer, RUN high",
    )
    for i, suffix in enumerate("PM"):
        parts[f"R{26 + i}"] = replace(
            parts["R5"],
            ref=f"R{26 + i}",
            value="330R",
            nets=["OUT" + suffix, "TX" + suffix],
            x=24.5,
            y=14 - 2 * i,
            angle=0,
            role="Bus series damping",
        )
    for r, x, y in [
        ("U7", 30, 15),
        ("C30", 14, 15),
        ("C3", 13, 17),
        ("R2", 12, 19),
        ("TP47", 25, 16),
        ("TP48", 25, 10),
        ("TP3", 11, 15),
    ]:
        parts[r].x, parts[r].y = x, y
    parts["TP3"].role = "R2 load, buffer supply"
    parts["R2"].role = "Buffer VM"
    return parts, timing, study
