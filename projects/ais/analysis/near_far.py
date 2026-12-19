"""Screen shared gain and digital subtraction on new simultaneous N1 bursts.

Run after acquisition. Input voltage units are relative to a unit weak
carrier. The gain loop is causal, with one window of command latency.
The symmetric subtraction filters are offline references, not MCU code.
"""

import json
from hashlib import sha256
from pathlib import Path
import subprocess

import numpy as np
from scipy import signal

from .prepare import REVISION, ROOT, digest


def digitize(iq, automatic, full_scale=3000.0):
    """Return signed left-aligned 12-bit pairs, clip count and gain changes.

    Each row starts with identical absolute gain. Apply the previous command
    over the next 32 pairs (256 us). Attack by 6 dB near overload. Require
    two low windows for a 3 dB increase (1.5 dB near target). Inhibit
    increases in silence.
    Gain range, settling delay and thresholds are test assumptions.
    """
    rows, size = iq.shape
    out = np.empty((rows, size, 2), dtype="<i2")
    scale = np.full(rows, float(full_scale))
    pending = scale.copy()
    low = np.zeros(rows, bool)
    clips = changes = 0
    for start in range(0, size, 32):
        window = iq[:, start : start + 32]
        # A smooth transition avoids creating a broadband edge mid-burst.
        t = (np.arange(window.shape[1]) + 1) / 32
        ramp = (1 - np.cos(np.pi * t)) / 2
        gain = (1 - ramp) / scale[:, None] + ramp / pending[:, None]
        values = np.rint(
            np.stack([window.real, window.imag], axis=-1) * 2048 * gain[:, :, None]
        )
        clips += int(((values < -2048) | (values >= 2048)).sum())
        measured = values.clip(-2048, 2047)
        out[:, start : start + 32] = measured * 16
        if automatic:
            peak = np.abs(measured).max(axis=(1, 2))
            ready = pending == scale
            small = ready & (peak > 64) & (peak < 1320)
            step = np.where(peak > 1100, 2**0.25, np.sqrt(2))
            command = np.where(
                ready & (peak >= 1980),
                scale * 2,
                np.where(low & small, scale / step, pending),
            )
            low = small
            changes += int((pending != scale).sum())
            scale, pending = pending, command.clip(375, 12000)
    return out, clips, changes


def subtract(raw, channel):
    """Remove the opposite band from recorded samples for one output.

    Reconstruct from the digitized composite only. Centered convolution
    costs 32 pairs of lookahead. Run both directions without a power oracle.
    """
    from .acquisition import FS
    from .single import OFF

    z = raw[..., 0].astype(float) + 1j * raw[..., 1]
    taps = signal.firwin(65, 19000, fs=FS, window=("kaiser", 9))
    taps = taps * np.exp(
        2j * np.pi * (OFF[1 - channel] + 12500) * np.arange(-32, 33) / FS
    )
    residual = z - signal.fftconvolve(z, taps[None, :], mode="same", axes=1)
    return (
        np.rint(np.stack([residual.real, residual.imag], axis=-1))
        .clip(-32768, 32767)
        .astype("<i2")
    )


def main():
    """Replay the same noise and payloads for all front ends and both builds."""
    from .acquisition import FS, N, RATE, SAMPLES, WORK, score, vectors

    report = json.loads((WORK / "acquisition.json").read_text())
    if report["runtime"] != REVISION or any(
        digest(ROOT / k) != v for k, v in report["sources"].items()
    ):
        raise ValueError("stale acquisition")
    builds = {name: WORK / (name + ".exe") for name in ("prior", "lean")}
    if any(digest(exe) != report["executables"][name] for name, exe in builds.items()):
        raise ValueError("stale executable")
    results = {}
    taps = signal.firwin(97, 50000, fs=FS, window=("kaiser", 8))
    for seed in (185267, 946733):
        rng = np.random.default_rng(seed)
        expected, carriers = vectors(rng)
        noise = (
            rng.normal(size=(N, SAMPLES)) + 1j * rng.normal(size=(N, SAMPLES))
        ) * np.sqrt(FS / (2 * RATE))
        for weak in range(2):
            for gap in (55, 60, 65, 72):
                voltage = (
                    carriers[weak]
                    + 10 ** (gap / 20) * carriers[1 - weak]
                    + noise * 10 ** (-18 / 20)
                )
                iq = signal.fftconvolve(voltage, taps[None, :], mode="same", axes=1)
                for automatic in (False, True):
                    raw, clips, changes = digitize(iq, automatic)
                    key = f"{seed}/{weak}/{gap}/{int(automatic)}"
                    row = results[key] = dict(
                        clips=clips, changes=changes, sha256=sha256(raw).hexdigest()
                    )
                    for cancel in (False, True):
                        streams = (
                            [subtract(raw, c) for c in range(2)] if cancel else [raw]
                        )
                        for name, exe in builds.items():
                            if name == "prior" and cancel:
                                continue
                            outputs = []
                            for c, stream in enumerate(streams):
                                decoded = subprocess.check_output(
                                    [exe, "512"], input=stream.tobytes()
                                )
                                outputs.extend(
                                    line
                                    for line in decoded.splitlines()
                                    if not cancel or int(line.split()[0]) == c
                                )
                            outcome = score(b"\n".join(outputs), expected)
                            images = sum(
                                expected.get((1 - int(ch), (int(index) - 1) // SAMPLES))
                                == bytes.fromhex(payload.decode())
                                for ch, index, payload in (
                                    line.split() for line in outputs
                                )
                            )
                            if outcome["unexpected"] != images or outcome["duplicates"]:
                                raise ValueError((key, name, outcome))
                            if name == "lean" and not cancel:
                                if images:
                                    raise ValueError(
                                        (key, "wrong-channel image", images)
                                    )
                                if seed == 185267 and weak == 1 and gap in (60, 72):
                                    probe = f"gain-{gap}-{int(automatic)}"
                                    (WORK / (probe + ".iq")).write_bytes(
                                        raw[0].tobytes()
                                    )
                                    (WORK / (probe + "-lean.txt")).write_bytes(
                                        b"\n".join(
                                            line
                                            for line in outputs
                                            if int(line.split()[1]) <= SAMPLES
                                        )
                                    )
                            label = "cancel" if cancel else name
                            row[label] = outcome["channels"]
                            row[label + "_images"] = images
                    print(key, row["lean"], row["cancel"], flush=True)
    (WORK / "near_far.json").write_text(
        json.dumps(
            dict(
                runtime=REVISION,
                driver=digest(Path(__file__)),
                acquisition=digest(WORK / "acquisition.json"),
                trials_per_seed=N,
                results=results,
            ),
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
