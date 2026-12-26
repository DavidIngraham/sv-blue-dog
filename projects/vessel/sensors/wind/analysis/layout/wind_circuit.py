"""Rev E compact placement constraints in mm. Keep D's pin-level contract."""

import hashlib
import json
import os
import sys
from tempfile import TemporaryDirectory
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from concurrent_paths import wind_circuit as prior

DEST = Path("projects/vessel/sensors/wind/cad/basis/W1E")
WORK = Path("build/analysis/ultrasonic-wind-e")
PROJECT = "W1E_Wind"
SECOND = prior.SECOND
alternate = prior.alternate
Part = prior.Part
ARRAYS = prior.ARRAYS


def uid(key):
    """Return a stable electrical and PCB identity."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, PROJECT + "/" + key))


def design():
    """Use the inherited receiver netlist and native E inputs in one snapshot."""
    old = prior.baseline.WORK
    archive = os.getenv("W1E_SNAPSHOT_SHA256")
    with TemporaryDirectory(dir=WORK) as scratch:
        try:
            if archive:
                # Replay the exact pre-migration study without consulting the live workspace.
                data = (WORK / "study.json").read_bytes()
                if hashlib.sha256(data).hexdigest() != archive.lower():
                    raise ValueError("Unexpected frozen projection")
                study = json.loads(data)
                prior.baseline.WORK = Path(scratch)
                (Path(scratch) / "study.json").write_text(
                    json.dumps(dict(outputs=study["outputs"], sourceHashes={}))
                )
                parts, _, _ = prior.design()
            else:
                prior.baseline.WORK = WORK
                parts, _, study = prior.design()
        finally:
            prior.baseline.WORK = old
    t = study["outputs"]["BlueDogAnalysisUltrasonicWindW1E::Screen"]
    assert t["pcbDiameterM"] == 0.04 and parts["U6"].value == t["buffer"]
    assert parts["R26"].value == str(int(t["busResistorOhm"])) + "R"
    for r, q in parts.items():
        q.x, q.y = q.x * 2 / 3, q.y * 2 / 3
        if r.startswith("R") and (
            q.value in ("100R", "1k", "47k", "470R", "330R")
            or (q.value == "100k" and not q.role.startswith("0.1"))
            or r == "R7"
        ):
            q.land = "Resistor_SMD:R_0402_1005Metric"
        if r.startswith("C") and q.value in ("100n", "1u", "10n"):
            q.land = "Capacitor_SMD:C_0402_1005Metric"
        if r in ("R1", "R2", "R3"):
            q.land = "Resistor_SMD:R_0603_1608Metric"
        if r == "C3":
            q.land = "Capacitor_SMD:C_0603_1608Metric"
    positions = {
        "J1": (28, 34),
        "J2": (20, 3),
        "J3": (37, 20),
        "J4": (20, 37),
        "J5": (3, 20),
        "U1": (25.7, 13.4),
        "U6": (11.5, 8.1),
        "U7": (13, 15.2),
        "U2": (8, 22),
        "U8": (31.5, 23.1),
        "U3": (19, 25),
        "U4": (26, 30),
        "U5": (23, 31),
        "C30": (8.5, 11.9),
        "C3": (7, 13),
        "C90": (22, 6.9),
        "C6": (28, 20),
        "C7": (32.2, 10.5),
        "C9": (19, 13),
        "C14": (12, 21),
        "C74": (36, 24),
        "C16": (22, 21.8),
        "C32": (17.5, 13),
        "R26": (16.4, 9),
        "R27": (16.4, 7),
        "R2": (6, 14),
        "TP3": (5, 15),
        "D1": (16, 4),
        "D2": (24, 4),
        "R30": (19, 5.4),
        "R31": (21, 5.4),
        "R40": (17.5, 4),
        "R41": (22.5, 4),
    }
    for r, (x, y) in positions.items():
        parts[r].x, parts[r].y = x, y
    return parts, t, study
