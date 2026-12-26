"""Replay repeatable simultaneous synthetic AIS bursts through the N1 C core.

Use the current RF export from projects.vessel.sensors.ais.analysis.prepare. Counts describe only
the fixed point software under controlled simulated input, never installed RF.
"""

import json
import os
import subprocess
from pathlib import Path

import numpy as np
import scipy
from scipy import ndimage, signal

from .prepare import OUT, ROOT, REVISION, digest
from .single import CFG, FS, OFF, RATE, frame, nrzi

SRC = ROOT / "projects/vessel/sensors/ais/firmware"
WORK = ROOT / "build/analysis/n1"
SEED = 91407
N = 256
SAMPLES = 4608


def vectors(rng):
    """Return channel-by-trial payloads and complex GMSK with random offset and phase."""
    time = np.arange(SAMPLES) / FS
    expected = {}
    carriers = np.zeros((2, N, SAMPLES), complex)
    for c in range(2):
        for i in range(N):
            # Framing payloads exercise the type filter, not field validity.
            payload = bytes([(1, 2, 3, 18)[i % 4] << 2]) + rng.bytes(20)
            expected[c, i] = payload
            levels = nrzi(frame(payload))
            oversample = 32
            shaped = ndimage.gaussian_filter1d(
                np.repeat(levels, oversample),
                oversample * np.sqrt(np.log(2)) / (2 * np.pi * 0.4),
                mode="nearest",
            )
            phase = np.r_[0, np.cumsum(shaped)] * np.pi / (2 * oversample)
            u = (time - rng.uniform(0.001, 0.006)) * RATE
            mod = np.interp(u * oversample, np.arange(len(phase)), phase)
            ramp = np.clip(np.minimum(u, len(levels) + 1 - u), 0, 1)
            offset = OFF[c] + 12500 + rng.uniform(-500, 500)
            carriers[c, i] = ramp * np.exp(
                1j * (mod + 2 * np.pi * offset * time + rng.uniform(0, 2 * np.pi))
            )
    return expected, carriers


def main():
    """Write counts, settings and input fingerprints to the local analysis folder."""
    WORK.mkdir(parents=True, exist_ok=True)
    compiler = os.environ.get("CC", "gcc")
    exe = WORK / "replay.exe"
    sources = [SRC / n for n in ("receiver.c", "receiver.h", "replay.c")]
    subprocess.run(
        [
            compiler,
            "-std=c11",
            "-O2",
            "-Wall",
            "-Wextra",
            "-Werror",
            sources[0],
            sources[2],
            "-o",
            exe,
        ],
        check=True,
    )
    rng = np.random.default_rng(SEED)
    expected, carriers = vectors(rng)
    if list(OFF + 12500) != [-12500, 37500] or FS != 125000:
        raise ValueError("N1 mixer no longer matches the study frequencies")
    noise = (
        rng.normal(size=(N, SAMPLES)) + 1j * rng.normal(size=(N, SAMPLES))
    ) * np.sqrt(FS / (2 * RATE))
    taps = signal.firwin(97, 50000, fs=FS, window=("kaiser", 8))
    results = []
    for gap, weak in [
        (0, 0),
        *((gap, c) for gap in (10, 20, 40, 65) for c in range(2)),
    ]:
        gain = 10 ** (gap / 20)
        iq = carriers[weak] + gain * carriers[1 - weak] + noise * 10 ** (-18 / 20)
        filtered = signal.fftconvolve(iq, taps[None, :], mode="same", axes=1)
        samples = np.stack((filtered.real, filtered.imag), axis=-1)
        data = (np.rint(samples * 2048 / (3 * gain)).clip(-2048, 2047) * 16).astype(
            "<i2"
        )
        output = subprocess.check_output([exe, "512"], input=data.tobytes())
        accepted = set()
        errors = 0
        for line in output.decode().splitlines():
            ch, index, hexdata = line.split()
            key = int(ch), (int(index) - 1) // SAMPLES
            if key in accepted or expected.get(key) != bytes.fromhex(hexdata):
                errors += 1
            else:
                accepted.add(key)
        results.append(
            dict(
                gap_dB=gap,
                weak_channel=weak,
                weak=sum(c == weak for c, _ in accepted),
                strong=sum(c != weak for c, _ in accepted),
                both=sum((0, i) in accepted and (1, i) in accepted for i in range(N)),
                unexpected_or_duplicate=errors,
            )
        )
    files = [
        *sources,
        Path(__file__),
        Path(__file__).with_name("single.py"),
        OUT / "configuration.json",
    ]
    report = dict(
        subject="N1 streaming decoder synthetic framing",
        runtime=REVISION,
        source_sha256={str(p.relative_to(ROOT)): digest(p) for p in files},
        compiler=subprocess.check_output(
            [compiler, "--version"], text=True
        ).splitlines()[0],
        numpy=np.__version__,
        scipy=scipy.__version__,
        seed=SEED,
        trials_per_row=N,
        channel_MHz=CFG[:2],
        bit_rate=RATE,
        sample_rate=FS,
        weak_Eb_N0_dB=18,
        quantizer_bits=12,
        max_frequency_error_Hz=500,
        results=results,
    )
    (WORK / "replay.json").write_text(json.dumps(report, indent=2) + "\n")
    for row in results:
        print(row)


if __name__ == "__main__":
    main()
