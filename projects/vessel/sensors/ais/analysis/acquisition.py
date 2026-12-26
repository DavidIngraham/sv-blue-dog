"""Paired fixed/adaptive N1 replay. Run as a module after ais_rf.prepare."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
import numpy as np
import scipy
from scipy import signal
from projects.vessel.sensors.ais.firmware.test_receiver import burst
from .node_replay import SRC, WORK, N, SAMPLES, vectors
from .prepare import ROOT, OUT, REVISION, digest
from .single import CFG, RATE, FS, OFF

SEED = 934017


def scenarios():
    """Yield one-factor screens and combined stresses, dB relative to weak."""
    yield "control", {}
    for hz in (1000, 1500, 2000, 3000, 4000, 5000):
        for sign in (-1, 1):
            yield f"{sign * hz}Hz", dict(hz=sign * hz)
    for eb in (12, 16, 24):
        yield f"noise{eb}", dict(eb=eb)
    for weak in (0, 1):
        for gap in (40, 50, 55, 60, 65):
            yield f"weak{weak}-{gap}", dict(gap=gap, weak=weak)
        yield f"combined{weak}", dict(gap=40, weak=weak, hz=2000, ppm=50, mirror=0.01)
        # ADC full scale relative to the stronger voltage. Independent
        # sensitivity axis only. The firmware never sees this setting.
        for gap in (55, 60, 65):
            for scale in (1.25, 1.5, 2):
                yield (
                    f"weak{weak}-{gap}-scale{scale}",
                    dict(gap=gap, weak=weak, scale=scale),
                )
    for bits in (10, 16):
        yield f"bits{bits}", dict(gap=60, bits=bits)
    yield "tone", dict(tone=10, scale=14)
    yield "tone_clipped", dict(tone=10)
    yield "mirror", dict(gap=40, mirror=0.01)
    yield "interference_only", dict(empty=True, tone=10, scale=14)
    yield "clip", dict(scale=1)
    yield "clock", dict(ppm=-100)
    yield "noise_only", dict(empty=True)


def render(
    carriers,
    noise,
    taps,
    *,
    hz=0,
    eb=18,
    gap=0,
    weak=0,
    bits=12,
    ppm=0,
    mirror=0,
    tone=0,
    scale=3,
    empty=False,
):
    """Return interleaved int16 bytes and count of saturated component samples."""
    t = np.arange(SAMPLES) / FS
    gain = 10 ** (gap / 20)
    iq = (carriers[weak] + gain * carriers[1 - weak]) * np.exp(2j * np.pi * hz * t)
    if empty:
        iq.fill(0)
    iq += (
        mirror * iq.conj()
        + tone * np.exp(2j * np.pi * 12500 * t)
        + noise * 10 ** (-eb / 20)
    )
    filtered = signal.fftconvolve(iq, taps[None, :], mode="same", axes=1)
    if ppm:
        for row in filtered:
            row[:] = np.interp(t * (1 + ppm * 1e-6), t, row, right=0)
    limit = 2 ** (bits - 1)
    raw = np.rint(
        np.stack([filtered.real, filtered.imag], axis=-1) * limit / (scale * gain)
    )
    clips = int(np.count_nonzero((raw < -limit) | (raw >= limit)))
    return (raw.clip(-limit, limit - 1) * (32768 // limit)).astype(
        "<i2"
    ).tobytes(), clips


def score(output, expected):
    """Check payload, channel, trial and multiplicity, including empty input."""
    accepted = set()
    duplicates = errors = 0
    for line in output.decode().splitlines():
        ch, index, data = line.split()
        key = int(ch), (int(index) - 1) // SAMPLES
        if expected.get(key) != bytes.fromhex(data):
            errors += 1
        elif key in accepted:
            duplicates += 1
        else:
            accepted.add(key)
    return dict(
        channels=[sum(c == k for c, _ in accepted) for k in range(2)],
        pairs=sum((0, i) in accepted and (1, i) in accepted for i in range(N)),
        duplicates=duplicates,
        unexpected=errors,
    )


def main():
    """Compile paired binaries and retain stimulus hashes and host wall times."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument(
        "--baseline", type=Path, help="Optional trusted prior native replay executable"
    )
    args = parser.parse_args()
    work = WORK if args.seed == SEED else WORK / f"seed-{args.seed}"
    if list(OFF + 12500) != [-12500, 37500] or FS != 125000 or RATE != 9600:
        raise ValueError("N1 mixer or rate mismatch")
    work.mkdir(parents=True, exist_ok=True)
    cc = os.environ.get("CC", "gcc")
    sources = [SRC / n for n in ("receiver.c", "replay.c")]
    files = [
        *sources,
        SRC / "receiver.h",
        SRC / "test_receiver.py",
        OUT / "configuration.json",
        Path(__file__).with_name("lean_filter.py"),
        Path(__file__),
        *(
            Path(__file__).with_name(n + ".py")
            for n in ("prepare", "node_replay", "single", "simulate")
        ),
    ]
    results = {}
    report = dict(
        runtime=REVISION,
        configuration="BlueDogRfScreen::revisionA",
        channels_MHz=CFG[:2],
        rate=RATE,
        fs=FS,
        trials=N,
        seed=args.seed,
        numpy=np.__version__,
        scipy=scipy.__version__,
        compiler=subprocess.check_output([cc, "--version"], text=True).splitlines()[0],
        sources={str(p.relative_to(ROOT)): digest(p) for p in files},
        results=results,
    )
    builds = {}
    if args.baseline:
        builds["before"] = args.baseline.resolve()
        report["prior_executable_sha256"] = digest(builds["before"])
    for name, flags in [
        ("fixed", ["-DN1_FIXED_ONLY"]),
        ("adaptive", []),
        ("lean", ["-DN1_LEAN", "-fno-inline"]),
        ("prior", ["-DN1_LEAN", "-fno-inline", "-DN1_LEGACY"]),
    ]:
        exe = work / (name + ".exe")
        subprocess.run(
            [
                cc,
                "-std=c11",
                "-Os" if name in ("lean", "prior") else "-O3",
                "-Wall",
                "-Wextra",
                "-Werror",
                *flags,
                *sources,
                "-o",
                exe,
            ],
            check=True,
        )
        builds[name] = exe
    report["executables"] = {name: digest(exe) for name, exe in builds.items()}
    # The two long type-19 reports close within one buffer. Preserve trailing
    # zeros so every emulation call consumes exactly 512 sample pairs.
    a, payload = burst(19, 0)
    b, other = burst(19, 1)
    both = np.pad(a + np.roll(b, -162), (0, (-len(a)) % 512))
    vector = np.stack((both.real, both.imag), axis=1).round().astype("<i2").tobytes()
    (work / "long.iq").write_bytes(vector)
    for name, exe in builds.items():
        out = subprocess.check_output([exe, "512"], input=vector)
        if [
            (int(x.split()[0]), bytes.fromhex(x.split()[2]))
            for x in out.decode().splitlines()
        ] != [(0, payload), (1, other)]:
            raise ValueError(f"{name} failed long vector")
        (work / ("long-" + name + ".txt")).write_bytes(out)
    rng = np.random.default_rng(args.seed)
    expected, carriers = vectors(rng)
    noise = (
        rng.normal(size=(N, SAMPLES)) + 1j * rng.normal(size=(N, SAMPLES))
    ) * np.sqrt(FS / (2 * RATE))
    taps = signal.firwin(97, 50000, fs=FS, window=("kaiser", 8))

    probes = {
        "control",
        "2000Hz",
        "noise_only",
        "noise24",
        "weak0-55",
        "weak1-55",
        "weak0-60",
        "weak1-60",
        "combined0",
        "combined1",
        "clip",
        "noise16",
        "weak0-60-scale1.5",
        "weak1-60-scale1.5",
    }
    for label, settings in scenarios():
        data, clips = render(carriers, noise, taps, **settings)
        if label in probes:
            (work / (label + ".iq")).write_bytes(data[: 4 * SAMPLES])
        row = results[label] = dict(
            settings=settings, clips=clips, sha256=hashlib.sha256(data).hexdigest()
        )
        for name, exe in builds.items():
            start = time.perf_counter()
            out = subprocess.check_output([exe, "512"], input=data)
            seconds = time.perf_counter() - start
            if label in probes:
                lines = [
                    line for line in out.splitlines() if int(line.split()[1]) <= SAMPLES
                ]
                (work / (label + "-" + name + ".txt")).write_bytes(b"\n".join(lines))
            row[name] = dict(
                **score(out, {} if settings.get("empty") else expected),
                host_seconds=seconds,
            )
        print(
            label,
            row["fixed"]["channels"],
            row["adaptive"]["channels"],
            row["lean"]["channels"],
            flush=True,
        )
    (work / "acquisition.json").write_text(json.dumps(report, indent=2) + "\n")
    if any(
        r[b]["duplicates"] or r[b]["unexpected"]
        for r in results.values()
        for b in builds
    ):
        raise RuntimeError("Inspect unexpected frames")


if __name__ == "__main__":
    main()
