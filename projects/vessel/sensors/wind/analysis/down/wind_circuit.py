"""Rev F adds a paste-free, optional compass to the frozen Rev E wind design."""

import os
import sys
import uuid
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from layout import wind_circuit as base

PROJECT = "W1F_Wind"
DEST = Path("projects/vessel/sensors/wind/cad/down")
WORK = Path("build/analysis/ultrasonic-wind-f")
DNP = {"U9", "R90", "R91", "C93", "C94"}
ARRAYS, SECOND, alternate = base.ARRAYS, base.SECOND, base.alternate
SNAPSHOT = "9A891D6764B31A794A0795539C7C0352196805F1E81597C8D295AFE81F4F9D97"


def uid(key):
    """Keep board and schematic identities in the Rev F namespace."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, PROJECT + "/" + key))


def design():
    """Preserve all wind assignments. PB10/11 use software open-drain I2C."""
    os.environ["W1E_SNAPSHOT_SHA256"] = SNAPSHOT
    parts, t, s = base.design()
    for pin, net in [(22, "MAG_SCL"), (25, "MAG_SDA"), (26, "MAG_INT")]:
        assert parts["U1"].nets[pin - 1] == "-"
        parts["U1"].nets[pin - 1] = net
    parts["U9"] = base.Part(
        "U9",
        "QMC5883P",
        "QMC5883P_LGA16",
        "MAG_SCL V33 - - - - - - GND MAG_CAP GND - - - - MAG_SDA".split(),
        "SCK VDD NC NC NC NC NC NC GND C1 GND NC NC NC NC SDA".split(),
        ["input", "power_in"]
        + ["passive"] * 6
        + ["power_in", "passive", "power_in"]
        + ["passive"] * 4
        + ["bidirectional"],
        35,
        14,
        0,
        "DNP compass, polled",
    )
    for ref, template, value, nets, x, y in [
        ("R90", "R5", "4k7", "V33 MAG_SCL", 33, 10),
        ("R91", "R5", "4k7", "V33 MAG_SDA", 33, 11),
        ("C93", "C6", "100n", "V33 GND", 32.5, 13),
        ("C94", "C1", "4u7", "MAG_CAP GND", 37.5, 13),
        ("TP49", "TP1", "MAG_INT", "MAG_INT", 34, 16),
    ]:
        parts[ref] = replace(
            parts[template],
            ref=ref,
            value=value,
            nets=nets.split(),
            x=x,
            y=y,
            angle=90 if ref.startswith("C") else 0,
            role="Reserved interrupt" if ref == "TP49" else "DNP compass",
        )
    import csv

    with (base.DEST / "Placement.csv").open() as stream:
        for row in list(csv.reader(stream))[1:]:
            q = parts[row[0]]
            q.x, q.y, q.angle = map(float, row[2:5])
    for ref in DNP - {"U9"}:
        parts[ref].land = parts[ref].footprint + "_NoPaste"
    return parts, t, s


Part = base.Part
