"""Exercise the embedded decoder on deterministic synthetic baseband vectors.

Fixed interface vectors for software tests only. No gain control, propagation,
ADC calibration, hardware clocks or representative interference are assumed.
"""

import os
from pathlib import Path
import subprocess

import numpy as np
import pytest
from scipy.ndimage import gaussian_filter1d

HERE = Path(__file__).resolve().parent


def test_link(tmp_path):
    """Exercise the wire protocol and admission logic separately from radio framing."""
    exe = tmp_path / "link.exe"
    subprocess.run(
        [
            os.environ.get("CC", "gcc"),
            "-Wall",
            "-Wextra",
            "-Werror",
            "-std=c11",
            "-O2",
            "link.c",
            "test_link.c",
            "-o",
            exe,
        ],
        cwd=HERE,
        check=True,
    )
    subprocess.run([exe], check=True)


@pytest.fixture(scope="module", params=[(), ("-DN1_LEAN",)], ids=["adaptive", "lean"])
def replay(tmp_path_factory, request):
    """Build the production C core with a stdin adapter for a little-endian host."""
    exe = tmp_path_factory.mktemp("n1") / "receive.exe"
    subprocess.run(
        [
            os.environ.get("CC", "gcc"),
            "-Wall",
            "-Wextra",
            "-Werror",
            "-std=c11",
            "-O2",
            *request.param,
            "receiver.c",
            "replay.c",
            "-o",
            exe,
        ],
        cwd=HERE,
        check=True,
    )

    def run(samples, block=512, reset=0, cut=2, truncate=False):
        raw = (
            np.column_stack([samples.real, samples.imag])
            .round()
            .astype(">i2" if cut == 1 else "<i2")
        )
        data = raw.tobytes()
        result = subprocess.check_output(
            [exe, str(block), str(reset), str(cut)],
            input=data[:-1] if truncate else data,
        )
        return [
            (int(c), int(i), bytes.fromhex(data))
            for c, i, data in (line.split() for line in result.decode().splitlines())
        ]

    return run


def burst(kind, channel, corrupt=False, length=None):
    """Return one radio test waveform and expected octets, including stuffing stress."""
    length = length or (39 if kind == 19 else 21)
    payload = bytes([kind << 2]) + bytes([255, 0, 15, 137, 3] * 8)[: length - 1]
    crc = 65535
    for value in payload:
        crc ^= value
        for _ in range(8):
            crc = (crc >> 1) ^ (0x8408 if crc & 1 else 0)
    fcs = (crc ^ 65535 ^ int(corrupt)).to_bytes(2, "little")
    body = "".join(f"{x:08b}"[::-1] for x in payload + fcs).replace("11111", "111110")
    bits = "01" * 12 + "01111110" + body + "01111110"
    levels = 1.0 - 2 * (np.cumsum(np.array(list(bits)) == "0") % 2)
    shaped = gaussian_filter1d(
        np.repeat(levels, 32),
        32 * np.sqrt(np.log(2)) / (2 * np.pi * 0.4),
        mode="nearest",
    )
    phase = np.cumsum(shaped) * np.pi / 64
    t = np.arange(6500) / 125000
    u = (t - (0.0023 if channel else 0.001)) * 9600
    signal = np.exp(
        1j
        * (
            np.interp(u * 32, np.arange(len(phase)), phase)
            + 2 * np.pi * (-12500, 37500)[channel] * t
        )
    )
    return signal * np.clip(np.minimum(u, len(bits) + 1 - u), 0, 1) * 8500, payload


def test_continuous_overlap(replay):
    """All required types survive interleaving with unequal burst lengths."""
    samples = []
    expected = [[], []]
    for kind in (1, 2, 3, 18, 19):
        a, x = burst(kind, 0)
        b, y = burst(19 if kind != 19 else 18, 1)
        samples.append(a + b)
        expected[0].append(x)
        expected[1].append(y)
    stream = np.concatenate(samples)
    actual = replay(stream)
    for c in (0, 1):
        assert [p for ch, _, p in actual if ch == c] == expected[c]
    assert replay(stream, 1) == replay(stream, 127) == actual
    assert replay(stream, cut=1) == actual


def test_loss_and_reset(replay):
    """Missing, corrupt and interrupted frames cannot leak into the next report."""
    good, payload = burst(1, 0)
    bad, _ = burst(2, 1, corrupt=True)
    assert [(c, p) for c, _, p in replay(good + bad)] == [(0, payload)]
    assert not replay(np.zeros(16384))
    assert not replay(burst(19, 0, length=21)[0])
    assert not replay(burst(4, 1)[0])
    assert not replay(good[:1024])
    for options in (dict(cut=0), dict(truncate=True)):
        with pytest.raises(subprocess.CalledProcessError) as error:
            replay(good, **options)
        assert error.value.returncode == 3
    assert [p for _, _, p in replay(np.concatenate([good, good]), reset=1024)] == [
        payload
    ]


@pytest.mark.parametrize("hz", [-2000, 2000])
def test_acquire_and_reverse(replay, hz):
    """Independent offsets must reacquire after a reversal and a sample gap."""
    a, x = burst(1, 0)
    b, y = burst(19, 1)
    z = np.exp(2j * np.pi * hz * np.arange(len(a)) / 125000)
    first = a * z + b * z.conj()
    second = a * z.conj() + b * z
    both = np.concatenate([first, second])
    for block in (1, 127, 512):
        assert [(ch, p) for ch, _, p in replay(both, block)] == [(0, x), (1, y)] * 2
    assert [(ch, p) for ch, _, p in replay(both, reset=1024)] == [(0, x), (1, y)]


def test_full_scale(replay):
    """Alternating rails and sustained DC must not fabricate frames."""
    rails = np.array([32767 + 32767j, -32768 - 32768j, -32768 + 32767j, 32767 - 32768j])
    assert not replay(np.concatenate([np.tile(rails, 4096), np.repeat(rails, 4096)]))
