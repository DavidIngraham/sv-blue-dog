"""Export the W1F bench profile from current model inputs and check Rev F CAD.

Leave the earlier CAD projection untouched. The
Rev F bench board inherits timing from C and mechanics from E. This does
not change the installed wind equipment or the production CAD projection.
"""

import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from tools.boat_analysis.model.runtime import (
    ROOT,
    REVISION,
    model_files,
    source_files,
    native,
    native_value,
)
from tools.boat_analysis.model.install import binary_path

OUT = ROOT / "build/analysis/w1f"
CAD = ROOT / "projects/vessel/sensors/wind/cad/down"
SRC = ROOT / "projects/vessel/sensors/wind/firmware"
FIELDS = "sampleRateHz samplesPerShot carrierHz burstCycles adcClockHz sampleCycles gainSetting shotSlotS frameStartupS processingS uartBaud uartBytes gapStepM soundSpeedMps".split()


def digest(p):
    """Hash exact local bytes."""
    return sha256(p.read_bytes()).hexdigest()


def check_board():
    """Compare the electrical release and both concurrent selector schedules."""
    fab = CAD / "Fabrication.json"
    for name, h in json.loads(fab.read_text())["sha256"].items():
        if digest(CAD / name) != h:
            raise ValueError(name)
    frame = CAD / "W1-Frame.csv"
    with frame.open(newline="") as f:
        rows = list(csv.reader(f))[1:]
    ports = "ACBD"
    for swap in (0, 1):
        for tx in range(4):
            a, b = tx ^ 1, tx ^ 3
            if swap:
                a, b = b, a
            if rows[4 * swap + tx] != [
                ("normal", "swapped")[swap],
                ports[tx],
                ports[a],
                ports[b],
                f"{tx:02b}",
                f"{a:02b}",
                f"{b:02b}",
            ]:
                raise ValueError("Selector map changed")
    return {p.name: digest(p) for p in (fab, frame)}


def main():
    """Verify target constants, save configuration and source identities."""
    if REVISION not in subprocess.check_output(
        [binary_path(), "--version"], text=True, stderr=subprocess.STDOUT
    ):
        raise ValueError("runtime mismatch")
    keys = ["BlueDogConfigurationUltrasonicWindW1C::candidate." + key for key in FIELDS]
    keys += [
        "BlueDogConfigurationUltrasonicWindW1E::compact." + key
        for key in ("gapM", "mountingCircleM")
    ]
    files = tuple(model_files())
    raw = native("-e", "(" + ",".join(keys) + ")", models=files)
    values = native_value(raw.rsplit("  = ", 1)[1])
    expected = [
        1000000,
        1024,
        40000,
        8,
        40000000,
        12.5,
        8,
        0.003,
        0.002,
        0.006,
        115200,
        32,
        0.004,
        343,
        0.029,
        0.03,
    ]
    if values != expected:
        raise ValueError(("Review firmware for profile change", values))
    profile = dict(zip(FIELDS + ["gapM", "mountingCircleM"], values, strict=True))
    power_keys = [
        "BlueDogAnalysisUltrasonicWindW1C::Power." + key
        for key in ("incrementalFrameEnergyJ", "idleInputW", "frameWallS", "uartS")
    ] + [
        "BlueDogConfigurationUltrasonicWindW1C::candidate." + key
        for key in (
            "inputV",
            "processingIncrementA",
            "headInputAllocationW",
            "acquisitionIncrementA",
        )
    ]
    power_raw = native("-e", "(" + ",".join(power_keys) + ")", models=files)
    power_values = native_value(power_raw.rsplit("  = ", 1)[1])
    power = dict(zip(power_keys, power_values, strict=True))
    print(power)
    report = dict(
        power=power,
        runtime=REVISION,
        driver=digest(Path(__file__)),
        board=check_board(),
        keys=keys,
        profile=profile,
        sources={str(p.relative_to(ROOT)): digest(p) for p in source_files(files)},
    )
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "profile.json").write_text(json.dumps(report, indent=2) + "\n")
    print(profile)


def load():
    """Refuse stale driver, runtime, CAD or model sources before replay."""
    r = json.loads((OUT / "profile.json").read_text())
    if (
        r["driver"] != digest(Path(__file__))
        or r["runtime"] != REVISION
        or r["board"] != check_board()
        or any(digest(ROOT / k) != v for k, v in r["sources"].items())
    ):
        raise ValueError("refresh firmware_inputs")
    return r["profile"]


if __name__ == "__main__":
    main()
