"""Drive the firmware using complex resonant pulse envelopes plus ADC errors.

This is an identifiability experiment. Amplitudes in ADC counts, ring-down
times, jitter and scatter are independent test axes without hardware fits.
"""

import argparse
from pathlib import Path
import subprocess
import os
import json
from hashlib import sha256

import numpy as np

from .firmware_inputs import OUT, SRC, REVISION, digest, load

ROW = np.dtype(
    [
        ("xy", "<f4", 2),
        ("delay", "<f4", 8),
        ("match", "<f4"),
        ("disagree", "<f4"),
        ("status", "<u4"),
    ]
)
# Unit vectors of AC, AD, CA, CB, BD, BC, DB, DA in the head frame.
AXES = np.array([[1, 0], [0, 1], [-1, 0], [0, 1], [-1, 0], [0, -1], [1, 0], [0, -1]])


def compile_host(control=False):
    """Build the exact C estimator with a stdin bench adapter."""
    cc = os.environ.get("CC", "gcc")
    exe = OUT / ("single.exe" if control else "replay.exe")
    subprocess.run(
        [
            cc,
            *(["-DW1F_SINGLE_ECHO"] if control else []),
            "-O3",
            "-std=c11",
            "-Wall",
            "-Wextra",
            "-Werror",
            SRC / "wind.c",
            SRC / "replay.c",
            "-lm",
            "-o",
            exe,
        ],
        check=True,
    )
    return exe, subprocess.check_output([cc, "--version"], text=True).splitlines()[0]


def waveform(p, rng):
    """Create a repeatable fixture with eight independently mismatched paths."""
    fs = p["sampleRateHz"]
    t = np.arange(p["samplesPerShot"]) * 1e6 / fs
    omega = 2 * np.pi * p["carrierHz"] / 1e6
    duration = 1e6 * p["burstCycles"] / p["carrierHz"]
    span = p["mountingCircleM"] / np.sqrt(2)
    tau = rng.uniform(35, 65, (8, 1))
    pole = 1 / tau + 2j * np.pi * rng.uniform(-600, 600, (8, 1)) / 1e6
    phase = rng.uniform(-0.5, 0.5, (8, 1))
    strength = rng.uniform(0.8, 1.2, (8, 1))
    carrier = np.exp(1j * omega * t)
    leak = (t < duration) * np.sin(omega * t + 0.6)
    ring = 120 * np.sin(omega * t + phase) * np.exp(-np.maximum(0, t - duration) / 70)

    def pulse(age):
        # Two identical first-order complex poles at each path's resonance.
        z = pole * np.maximum(age, 0)
        return 1 - (1 + z) * np.exp(-z)

    def capture(
        xy=(0, 0),
        *,
        gap=None,
        swap=0,
        amp=400,
        leakage=700,
        drift=0,
        noise=4,
        jitter=0,
        shot_jitter=0,
        blockage=1,
        scatter=0,
        n_echo=8,
        offsets=None,
        c=None,
        bias=0,
        drop=False,
        ring_scale=1,
    ):
        """Generate one packed 4 x 1024 shot matrix, ADC1 low half first."""
        if gap is None:
            gap = p["gapM"]
        c = c or p["soundSpeedMps"]
        # Solve |r - v*t| = c*t in unfolded 3D with both horizontal
        # wind components. Crosswind enters the common quadratic term.
        along = (AXES @ xy)[:, None] * span
        q = c * c - np.dot(xy, xy)
        path2 = span**2 + 4 * gap**2
        flight = 1e6 * (np.sqrt(along**2 + q * path2) - along) / q
        flight += rng.normal(size=(8, 1)) * jitter
        if shot_jitter:
            flight += np.repeat(rng.normal(size=(4, 1)) * shot_jitter, 2, axis=0)
        flight[0] += bias

        def echo(delay):
            age = t - delay
            return (
                carrier
                * np.exp(1j * (phase - omega * delay))
                * (pulse(age) - pulse(age - duration))
            ).real

        ac = echo(flight)
        if scatter:
            if offsets is None:
                offsets = np.arange(8) * 3 + 31
            ac[:n_echo] += (
                scatter * echo(flight + np.asarray(offsets)[:, None])[:n_echo]
            )
        ac[::2] *= blockage
        if drop:
            ac[0] = 0
        acoustic = amp * strength * ac
        if swap:
            acoustic = acoustic[np.arange(8) ^ 1]
        signal = 2048 + acoustic + leakage * (1 + drift) * leak + ring_scale * ring
        raw = np.rint(signal + rng.normal(0, noise, signal.shape)).clip(0, 4095)
        return raw.reshape(4, 2, -1).transpose(0, 2, 1).astype("<u2").tobytes()

    return capture


def replay(exe, frames):
    """Require one full observation per input frame, even when rejected."""
    data = b"".join(bytes([op, swap]) + raw for op, swap, raw in frames)
    rows = np.frombuffer(subprocess.check_output([exe], input=data), ROW)
    if len(rows) != len(frames):
        raise ValueError("missing output")
    return rows, sha256(data).hexdigest()


def score(rows, truth):
    """Compare head-frame velocity with the E-147/148 numerical screens."""
    speed = np.linalg.norm(truth, axis=1)
    valid = rows["status"] == 0
    estimate = rows["xy"]
    error = np.abs(np.linalg.norm(estimate, axis=1) - speed)
    angle = np.degrees(
        np.arctan2(estimate[:, 1], estimate[:, 0])
        - np.arctan2(truth[:, 1], truth[:, 0])
    )
    angle = np.abs((angle + 180) % 360 - 180)
    passed = valid & (angle <= 5) & (error <= np.maximum(0.5, 0.05 * speed))

    def high(x):
        return float(np.max(x[valid])) if valid.any() else None

    return dict(
        n=len(rows),
        valid=int(valid.sum()),
        passes=int(passed.sum()),
        bad_valid=int((valid & ~passed).sum()),
        max_speed_error=high(error),
        max_angle_error=high(angle),
        flags={
            int(k): int(v)
            for k, v in zip(*np.unique(rows["status"], return_counts=True))
        },
    )


def main():
    """Run matched calibration and fresh disturbance sweeps on the compiled code."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=431029)
    args = parser.parse_args()
    p = load()
    exe, cc = compile_host()
    control, _ = compile_host(True)
    rng = np.random.default_rng(args.seed)
    capture = waveform(p, rng)
    angles = np.deg2rad(np.arange(0, 360, 30))
    truth = np.array(
        [(s * np.cos(a), s * np.sin(a)) for s in [2, 5, 10, 15, 20] for a in angles]
    )
    report = dict(
        runtime=REVISION,
        profile=digest(OUT / "profile.json"),
        seed=args.seed,
        sources={
            f.name: digest(f)
            for f in [Path(__file__), SRC / "wind.h", SRC / "wind.c", SRC / "replay.c"]
        },
        compiler=cc,
        exe=digest(exe),
        control=digest(control),
        numpy=np.__version__,
        runs={},
    )
    for swap in (0, 1):
        setup = [(0, swap, capture(swap=swap, amp=0)), (1, swap, capture(swap=swap))]
        step = capture(swap=swap, gap=p["gapM"] + p["gapStepM"])
        still = capture(swap=swap)
        frames = setup + [(3, swap, step), (3, swap, still)]
        rows, h = replay(exe, frames)
        if not np.all(rows["status"] == 128):
            raise ValueError(rows["status"])
        shifts = rows["delay"][2] - rows["delay"][3]
        report[f"step{swap}"] = dict(sha256=h, shift_us=shifts.tolist())
        print("step", swap, shifts.round(3), flush=True)
        if not np.all(np.abs(shifts - 22) < 1):
            raise ValueError("reflector shift outside diagnostic window")
        extra = waveform(p, np.random.default_rng(args.seed))
        extra(amp=0)
        extra()
        if not swap:
            bench = frames + [
                (2, swap, capture((3, -4))),
                (2, swap, capture(drop=True)),
                (2, swap, capture(leakage=2300)),
                (2, swap, extra((3, -4), scatter=0.05)),
            ]
            raw = b"".join(bytes([op, lane]) + buf for op, lane, buf in bench)
            (OUT / f"bench-{args.seed}.bin").write_bytes(raw)
            report["bench_sha256"] = sha256(raw).hexdigest()
        # Separate generator keeps the original paired trials byte identical.
        extra_rng = np.random.default_rng(args.seed + 100 + swap)
        for name, params in dict(
            clean={},
            reduced=dict(amp=160),
            weak=dict(amp=80),
            absent=dict(amp=0),
            lost=dict(drop=True),
            drift=dict(drift=0.05),
            no_mirror_drift=dict(amp=0, drift=0.15, ring_scale=1.4),
            scatter05=dict(scatter=0.05),
            small_drift=dict(leakage=700, drift=0.01),
            secondary=dict(scatter=0.4, amp=120),
            ring=dict(ring_scale=1.5),
            clip=dict(leakage=2300),
            multipath=dict(scatter=0.2),
            skew=dict(bias=0.2),
            cold=dict(c=331),
            jitter10ns=dict(jitter=0.01),
            jitter25ns=dict(jitter=0.025),
            jitter=dict(jitter=0.05),
            shot50ns=dict(shot_jitter=0.05),
            obstructed=dict(blockage=0.35),
            wet=dict(amp=150, scatter=0.3, noise=12, drift=0.05),
        ).items():
            frames = setup + [(2, swap, capture(v, swap=swap, **params)) for v in truth]
            rows, h = replay(exe, frames)
            baseline, h0 = replay(control, frames)
            assert h0 == h
            row = score(rows[2:], truth)
            if name == "clean" and row["passes"] != len(truth):
                raise ValueError("clean regression")
            if name in ("absent", "clip", "lost", "no_mirror_drift") and row["valid"]:
                raise ValueError("false wind")
            print(
                swap,
                name,
                row["valid"],
                row["passes"],
                row["max_speed_error"],
                row["max_angle_error"],
                flush=True,
            )
            report["runs"][f"{swap}/{name}"] = dict(
                params=params, sha256=h, control=score(baseline[2:], truth), **row
            )
        for name, params in dict(
            delayed10=dict(scatter=0.10),
            variable=dict(scatter=0.05, offsets=extra_rng.uniform(29, 52, 8).tolist()),
            distant=dict(scatter=0.05, offsets=extra_rng.uniform(58, 95, 8).tolist()),
            mixed=dict(scatter=0.05, shot_jitter=0.01, noise=6),
            timer=dict(shot_jitter=0.00625),
            partial=dict(
                scatter=0.05, n_echo=4, offsets=[33, 39, 35, 40, 52, 38, 47, 50]
            ),
        ).items():
            frames = setup + [(2, swap, extra(v, swap=swap, **params)) for v in truth]
            rows, h = replay(exe, frames)
            baseline, h0 = replay(control, frames)
            assert h0 == h
            report["runs"][f"{swap}/{name}"] = dict(
                params=params,
                sha256=h,
                control=score(baseline[2:], truth),
                **score(rows[2:], truth),
            )
        # Run after the original draws to keep the uncorrected controls fixed.
        # For cold still air the reference flight time itself also changes.
        # Report separately the error of keeping the nominal firmware scale.
        for label, settings in (
            ("fixed05", dict(scatter=0.05)),
            ("fixed20", dict(scatter=0.2)),
            ("cold_zero", dict(c=331)),
            ("ring_zero", dict(ring_scale=1.5)),
        ):
            blank = capture(swap=swap, amp=0, **settings)
            zero = capture(swap=swap, **settings)
            frames = [(0, swap, blank), (1, swap, zero)] + [
                (2, swap, capture(xy, swap=swap, **settings)) for xy in truth
            ]
            rows, h = replay(exe, frames)
            if not np.all(rows["status"][:2] == 128):
                raise ValueError("matched calibration failed")
            report["runs"][f"{swap}/{label}"] = dict(
                params=settings, matched=True, sha256=h, **score(rows[2:], truth)
            )
            if label == "cold_zero":
                for sound in (331, 333):
                    frames[1] = (128 + 2 * (sound - 315) + swap, swap, zero)
                    rows, h = replay(exe, frames)
                    report["runs"][f"{swap}/cold_zero_{sound}"] = dict(
                        params=settings,
                        matched=True,
                        sound=sound,
                        sha256=h,
                        **score(rows[2:], truth),
                    )
    (OUT / f"sweep-{args.seed}.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
