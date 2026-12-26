"""Offline N1 I/Q and W1F ADC replay for the SC-01 native trial.

The N1 fixture uses a local tangent plane at a synthetic origin. The W1F
replay measures a repeating estimator residual versus known head-frame
velocities. Neither supplies a measured detection probability or calibration.
"""

from pathlib import Path
import math
import os
import subprocess
import numpy as np
from projects.vessel.sensors.ais.analysis.baseband import modulate
from projects.vessel.sensors.wind.analysis.down import waveform, firmware_inputs
from tools.boat_analysis.model.runtime import ROOT, load_model
from tools.boat_analysis.sailing_loop import write

AIS = ROOT / "projects/vessel/sensors/ais/firmware"
WIND = ROOT / "projects/vessel/sensors/wind/firmware"
# Coordinate quanta in metres for 1/10000 minute at the synthetic equator.
UNIT = 1852 / 10000
KNOT = 1852 / 3600


def payload(a, i, ms):
    """Encode a class A or B synthetic report in a 168-bit host vector."""
    vx, vy, _ = a["velocity"]
    x, y, _ = a["start"]
    s = 50 if i == 0 else 46
    bits = 0
    for start, length, value in [
        (0, 6, 1 if i == 0 else 18),
        (8, 30, 100000001 + i),
        (s, 10, round(math.hypot(vx, vy) * 10 / KNOT)),
        (s + 11, 28, round((x + vx * ms / 1000) / UNIT)),
        (s + 39, 27, round((y + vy * ms / 1000) / UNIT)),
        (s + 66, 12, round(math.degrees(math.atan2(vx, vy)) * 10) % 3600),
        (s + 78, 9, 511),
        (s + 87, 6, (ms // 1000) % 60),
    ]:
        bits |= (value & ((1 << length) - 1)) << (168 - start - length)
    return bits.to_bytes(21, "big")


def reports(job, receiver, wire):
    """Generate paired bursts, require channel and identity, and retain holes."""
    p = job["integrated"]
    actors = (job["scenario"]["actor"], job.get("traffic", {}).get("second"))
    times = range(0, job["scenario"]["seconds"] * 1000 + 1, p["reportMs"])
    rows = [[None, None] for _ in times]
    if not any(actors):
        return rows
    samples = []
    for k, ms in enumerate(times):
        iq = np.zeros(6500, complex)
        for i, a in enumerate(actors):
            if a and p["transmitting"][i]:
                gain = 0.001 if i and job["scenario"]["name"] == "near-far" else 1
                iq += gain * modulate(payload(a, i, ms), (k + i) % 2)[0]
        samples.append(
            np.column_stack((iq.real, iq.imag)).round().astype("<i2").tobytes()
        )
    raw = subprocess.check_output([receiver], input=b"".join(samples))
    parsed = subprocess.check_output([wire], input=raw)
    for row in parsed.decode().splitlines():
        ch, at, identity, x, y, sog, cog, second = map(int, row.split())
        k = (at - 1) // 6500
        i = identity - 100000001
        if (
            i not in (0, 1)
            or k not in range(len(times))
            or ch != (i + k) % 2
            or second != times[k] // 1000 % 60
            or rows[k][i] is not None
        ):
            raise ValueError("Unexpected channel, identity, timestamp or duplicate")
        course = math.radians(cog / 10)
        rows[k][i] = dict(
            id=identity,
            source_ms=times[k],
            channel=ch,
            position=[x * UNIT, y * UNIT, 0],
            velocity=[
                sog * KNOT * math.sin(course) / 10,
                sog * KNOT * math.cos(course) / 10,
                0,
            ],
        )
    return rows


def wind_errors(exe, model, seed):
    """Drive the real W1F estimator after zero and gap calibration."""
    profile = {
        k: model.eval("BlueDogConfigurationUltrasonicWindW1C::candidate." + k)
        for k in firmware_inputs.FIELDS
    }
    profile.update(
        {
            k: model.eval("BlueDogConfigurationUltrasonicWindW1E::compact." + k)
            for k in ("mountingCircleM", "gapM")
        }
    )
    if profile["samplesPerShot"] != 1024:
        raise ValueError("W1F ADC layout changed")
    make = waveform.waveform(profile, np.random.default_rng(seed))
    known = [(0, 0), (3, -4), (-2, 1), (5, 1), (-1, -3), (1, 2)] * 4
    frames = [
        (0, 0, make(amp=0)),
        (1, 0, make()),
        (3, 0, make(gap=profile["gapM"] + profile["gapStepM"])),
    ]
    frames.extend((2, 0, make(xy=v)) for v in known)
    result, key = waveform.replay(exe, frames)
    if np.any(result["status"][3:] != 0):
        raise ValueError("Invalid W1F replay frame")
    return (result["xy"][3:] - np.array(known)).tolist(), key


def prepare(index, out):
    """Compile unmodified firmware and add the recorded observations to each job."""
    firmware_inputs.check_board()
    receiver, wire, wind = (out / (k + ".exe") for k in ("receiver", "wire", "wind"))
    for exe, files in [
        (receiver, [AIS / "receiver.c", AIS / "replay.c"]),
        (wire, [AIS / "link.c", Path(__file__).with_suffix(".c")]),
        (wind, [WIND / "wind.c", WIND / "replay.c"]),
    ]:
        subprocess.run(
            [
                os.environ.get("CC", "gcc"),
                "-std=c11",
                "-O2",
                "-I",
                AIS,
                *files,
                "-lm",
                "-o",
                exe,
            ],
            check=True,
        )
    hashes = {}
    model = load_model()
    for _, job in index:
        residual, sha = wind_errors(wind, model, job["seed"])
        hashes[str(job["seed"])] = sha
        job["integrated"]["replay"] = dict(
            decoded=reports(job, receiver, wire), residual=residual
        )
    write(
        out / ("home-adc.json" if "arrival" in index[0][1] else "out-adc.json"), hashes
    )
