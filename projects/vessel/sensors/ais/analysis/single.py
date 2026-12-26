"""Offline WL33 candidate screen. Run from the repo root with -m projects.vessel.sensors.ais.analysis.single.

Generate two independent AIS-like HDLC bursts, sum complex voltages before
quantization and acquire each without decoder access to transmit metadata.
Dimensions are trials by time. This is a reference algorithm, not firmware.
"""

import json
import platform
from pathlib import Path
import numpy as np
import scipy
from scipy import signal, ndimage
from .simulate import model_inputs
from .prepare import ROOT, HERE, OUT, REVISION, digest

# The synthetic receiver needs the model's channel pair and bit rate only.
CFG = model_inputs()
RATE = CFG[16]
FS = 125000
CENTER = sum(CFG[:2]) / 2
OFF = np.round((np.array(CFG[:2]) - CENTER) * 1e6)
assert list(OFF) == [-25000, 25000] and RATE == 9600
DEC = 4
SPS = FS / DEC / RATE
FLAG = "01111110"
HEADER = "01" * 12 + FLAG
SEED = 17629
DEST = HERE / "single"
N = int(0.034 * FS)
T = np.arange(N) / FS


def crc(payload):
    """CRC-16/X-25 on octets in transmission order, low bit first."""
    reg = 65535
    for octet in payload:
        reg ^= octet
        for _ in range(8):
            reg = (reg >> 1) ^ (0x8408 if reg & 1 else 0)
    return reg ^ 65535


def frame(payload):
    """Return logical bit string including both flags and stuffed FCS."""
    raw = payload + crc(payload).to_bytes(2, "little")
    return (
        HEADER
        + "".join(f"{x:08b}"[::-1] for x in raw).replace("11111", "111110")
        + FLAG
    )


def parse(bits):
    """Drop bad framing, length, stuffing and CRC. Accept only 168-bit payloads."""
    body, sep, _ = bits.partition(FLAG)
    if not sep or "111111" in body:
        return None
    body = body.replace("111110", "11111")
    if len(body) != 184:
        return None
    octets = bytes(int(body[i : i + 8][::-1], 2) for i in range(0, 184, 8))
    if crc(octets[:-2]) == int.from_bytes(octets[-2:], "little"):
        return octets[:-2]
    return None


def nrzi(bits):
    """Encode a zero as a transition."""
    return 1.0 - 2 * (np.cumsum(np.frombuffer(bits.encode(), dtype=np.uint8) == 48) % 2)


def generate(n, seed, os=32):
    """Complex unit-amplitude GMSK with random timing, phase, polarity and data."""
    rng = np.random.default_rng(seed)
    sigma = np.sqrt(np.log(2)) / (2 * np.pi * 0.4)
    data = [rng.bytes(21) for _ in range(n)]
    base = np.zeros((n, N), complex)
    start = rng.uniform(0.001, 0.007, n)
    for i, payload in enumerate(data):
        b = nrzi(frame(payload)) * rng.choice([-1, 1])
        shaped = ndimage.gaussian_filter1d(np.repeat(b, os), os * sigma, mode="nearest")
        phase = np.r_[0, np.cumsum(shaped)] * np.pi / (2 * os)
        u = (T - start[i]) * RATE
        ramp = np.clip(np.minimum(u, len(b) + 1 - u) / 1.0, 0, 1)
        base[i] = ramp * np.exp(
            1j
            * (
                np.interp(u * os, np.arange(len(phase)), phase)
                + rng.uniform(0, 2 * np.pi)
            )
        )
    return base, data, rng.uniform(-1, 1, (n, 1)), start


def taps(nt):
    """Real channel-select FIR, coefficients rounded to Q15 with wide accumulation."""
    return (
        np.round(signal.firwin(nt, 6200, window=("kaiser", 8), fs=FS) * 32768) / 32768
    )


def decode(iq, f, nt):
    """Mix and decimate. Search the record for one training sequence plus start flag.

    Estimate frequency offset from the balanced training sequence, then slice at
    a fixed fractional period. Ignore payload truth and unknown flag length.
    """
    y = signal.upfirdn(taps(nt), iq * np.exp(-2j * np.pi * f * T), down=DEC, axis=1)
    delta = np.angle(y[:, 1:] * y[:, :-1].conj())
    d = ndimage.uniform_filter1d(delta, 3, axis=1)
    h = nrzi(HEADER)
    ref = np.interp(
        (np.arange(round(len(h) * SPS)) + 0.5) / SPS - 0.5, np.arange(len(h)), h
    )
    ref -= ref.mean()
    k = len(ref)
    sx = np.cumsum(np.pad(d, ((0, 0), (1, 0))), axis=1)
    ss = np.cumsum(np.pad(d * d, ((0, 0), (1, 0))), axis=1)
    norm = np.sqrt(
        np.maximum((ss[:, k:] - ss[:, :-k]) - (sx[:, k:] - sx[:, :-k]) ** 2 / k, 1e-7)
    )
    corr = (
        signal.oaconvolve(d, ref[None, ::-1], mode="valid", axes=1)
        / norm
        / np.linalg.norm(ref)
    )
    peak = np.argmax(abs(corr), axis=1)
    row = np.arange(len(d))
    quality = abs(corr[row, peak])
    left, mid, right = [
        abs(corr[row, np.clip(peak + i, 0, corr.shape[1] - 1)]) for i in (-1, 0, 1)
    ]
    lag = peak + np.clip(
        0.5 * (left - right) / np.minimum(left + right - 2 * mid, -1e-8), -0.5, 0.5
    )
    times = lag[:, None] + (np.arange(265) + 0.5) * SPS - 0.5
    idx = np.clip(times.astype(int), 0, d.shape[1] - 2)
    values = d[row[:, None], idx] * (1 - (times % 1)) + d[row[:, None], idx + 1] * (
        times % 1
    )
    bits = values > values[:, 2:22].mean(axis=1, keepdims=True)
    nrz = bits[:, 1:] == bits[:, :-1]
    return [
        parse("".join(np.where(b[31:], "1", "0")))
        if q > 0.60 and "".join(np.where(b[23:31], "1", "0")) == FLAG
        else None
        for b, q in zip(nrz, quality, strict=True)
    ]


def simulate(n, seed, os=32):
    """Reuse identical trials between impairment settings for paired comparison."""
    a, b = [generate(n, seed + i, os) for i in range(2)]
    rng = np.random.default_rng(seed + 2)
    noise = (rng.standard_normal((n, N)) + 1j * rng.standard_normal((n, N))) * np.sqrt(
        FS / (2 * RATE)
    )
    front = signal.firwin(97, 50000, fs=FS, window=("kaiser", 8))

    def band(x):
        return signal.fftconvolve(x, front[None, :], mode="same", axes=1)

    noise = band(noise)

    def case(
        eb=16,
        gap=0,
        bits=12,
        cfo=500,
        image=200,
        nt=33,
        side=0,
        alone=False,
        silent=False,
        dc=0,
    ):
        """Hold weaker Eb/N0 fixed. Apply a common quantizer with 9.54 dB tone headroom."""
        gain = 10 ** (gap / 20)
        mix = noise * 10 ** (-eb / 20)
        for j, x in enumerate([a, b]):
            if silent or (alone and j != side):
                continue
            mix = mix + (1 if j == side else gain) * band(
                x[0] * np.exp(2j * np.pi * (OFF[j] + x[2] * cfo + dc) * T)
            )
        mix += 10 ** (-image / 20) * mix.conj()
        full = 3 * gain
        scale = 2 ** (bits - 1) / full

        def quant(x):
            return (
                np.clip(np.rint(x * scale), -(2 ** (bits - 1)), 2 ** (bits - 1) - 1)
                / scale
            )

        iq = quant(mix.real) + 1j * quant(mix.imag)
        decoded = [decode(iq, f + dc, nt) for f in OFF]
        ok = np.array(
            [
                [p == r for p, r in zip(x[1], y, strict=True)]
                for x, y in zip([a, b], decoded, strict=True)
            ]
        )
        return dict(
            eb=eb,
            gap=gap,
            bits=bits,
            cfo=cfo,
            image=image,
            nt=nt,
            side=side,
            alone=alone,
            silent=silent,
            dc=dc,
            n=n,
            weak=int(ok[side].sum()),
            strong=int(ok[1 - side].sum()),
            both=int(ok.all(axis=0).sum()),
            accepted=sum(p is not None for ch in decoded for p in ch),
            clip_fraction=float(
                np.mean(np.maximum(abs(mix.real), abs(mix.imag)) >= full)
            ),
        )

    return case


def sweep():
    """Generate independent blocks with common random numbers across settings."""
    conditions = []

    def add(name, **kw):
        conditions.append((name, kw))

    for eb in [10, 12, 13, 14, 15, 16, 17, 18, 20]:
        for alone in [True, False]:
            add("noise", eb=eb, alone=alone)
    for bits in [8, 10, 12, 16]:
        for gap in [20, 30, 40, 45, 50, 55, 60, 65, 70]:
            add("range", gap=gap, bits=bits, eb=18)
    for gap in [20, 30, 40, 45, 50, 55, 60, 65]:
        for image in [40, 60]:
            add("mirror", gap=gap, image=image, eb=18)
    for side in (0, 1):
        for gap in (30, 40, 45, 50, 55, 60, 65):
            add("shift", dc=12500, gap=gap, eb=18, image=40, side=side)
    for cfo in [0, 500, 1000, 1500, 2000, 3000]:
        add("offset", cfo=cfo, eb=18)
    for nt in [17, 25, 33, 49, 65]:
        add("filter", nt=nt, gap=60, eb=18)
    for gap in [0, 45, 65]:
        add("reverse", side=1, gap=gap, eb=18)
    add("clean", eb=70, cfo=0)
    add("silent", silent=True)
    assert crc(b"123456789") == 0x906E
    payload = b"\xff" * 21
    assert parse(frame(payload)[32:]) == payload
    assert parse("0" + frame(payload)[33:]) is None
    rows = []
    for block in range(4):
        case = simulate(64, SEED + 100 * block, 64)
        batch = [dict(group=g, **case(**kw)) for g, kw in conditions]
        if block == 0:
            rows = batch
        else:
            for row, r in zip(rows, batch, strict=True):
                for key in ["n", "weak", "strong", "both", "accepted", "clip_fraction"]:
                    row[key] += r[key]
        print("Completed", block + 1, flush=True)
    for r in rows:
        r["clip_fraction"] /= 4
    assert rows[-1]["accepted"] == 0 and rows[-2]["both"] == 256
    for os in [32, 64, 128]:
        case = simulate(64, SEED + 900, os)
        for gap in [0, 55, 65]:
            rows.append(dict(group="resolution", os=os, **case(gap=gap, eb=18)))
    return rows


def main():
    """Write trial counts and configuration identities for this virtual screen."""
    DEST.mkdir(exist_ok=True)
    rows = sweep()
    report = dict(
        configuration="IC-01 frequencies and rate, hypothetical single WL33",
        channels_MHz=CFG[:2],
        rate=RATE,
        fs=FS,
        seed=SEED,
        revision=REVISION,
        python=platform.python_version(),
        numpy=np.__version__,
        scipy=scipy.__version__,
        hashes={
            str(p.relative_to(ROOT)): digest(p)
            for p in (
                Path(__file__).resolve(),
                HERE / "simulate.py",
                HERE / "prepare.py",
                OUT / "configuration.json",
                HERE / "screen.sysml",
            )
        },
        rows=rows,
    )
    (DEST / "trials.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    for r in rows:
        if r["group"] in ("clean", "reverse", "resolution"):
            print(r["group"], r["gap"], r["weak"], r["strong"])


if __name__ == "__main__":
    main()
