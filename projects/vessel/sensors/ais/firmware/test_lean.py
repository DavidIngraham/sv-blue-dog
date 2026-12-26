"""Lean-only radio regression for weak bursts and fractional symbol timing."""

import os
from pathlib import Path
import subprocess

import numpy as np
import pytest

from projects.vessel.sensors.ais.firmware.test_receiver import burst
from projects.vessel.sensors.ais.analysis.lean_filter import coefficients

HERE = Path(__file__).resolve().parent


@pytest.fixture(scope="module")
def lean(tmp_path_factory):
    """Use the lean size-optimized build and retain all decoded octets."""
    exe = tmp_path_factory.mktemp("lean") / "replay.exe"
    subprocess.run(
        [
            os.environ.get("CC", "gcc"),
            "-std=c11",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-Os",
            "-DN1_LEAN",
            "receiver.c",
            "replay.c",
            "-o",
            exe,
        ],
        cwd=HERE,
        check=True,
    )

    def decode(iq, block, cut):
        pairs = np.stack([iq.real, iq.imag], axis=1)
        raw = np.rint(pairs).astype(">i2" if cut == 1 else "<i2")
        return subprocess.check_output(
            [exe, str(block), "0", str(cut)], input=raw.tobytes()
        )

    return decode


@pytest.mark.parametrize("weak", [0, 1])
def test_weak_reacquisition(lean, weak):
    """A strong burst must not set the other channel's numerical scale."""
    a, x = burst(1, 0)
    b, y = burst(19, 1)
    rot = np.exp(2j * np.pi * np.arange(len(a)) * 1500 / 125000)
    # Fixed regression fixtures, no analog gain control or RF noise.
    small = 10 ** (-55 / 20)
    stream = a * rot * (small if weak == 0 else 1) + b * rot.conj() * (
        small if weak == 1 else 1
    )
    rows = lean(stream, 512, 2)
    assert [
        (int(c), bytes.fromhex(payload))
        for c, _, payload in (line.split() for line in rows.decode().splitlines())
    ] == [(0, x), (1, y)]
    assert rows == lean(stream, 1, 1) == lean(stream, 5, 2) == lean(stream, 37, 1)


def test_filter_fit():
    """Check symmetry, headroom, and attenuation across the opposite channel."""
    taps = coefficients()
    assert np.array_equal(taps, taps[::-1])
    assert np.count_nonzero(taps) == 21
    # Compare the production half table, independent of C whitespace.
    table = ",".join(map(str, taps[:17]))
    assert "taps[]={" + table + "};" in "".join(
        (HERE / "receiver.c").read_text().split()
    )
    f = np.arange(45000, 55001, 100)
    response = np.exp(-2j * np.pi * np.outer(f, np.arange(33)) / 125000) @ taps / 32768
    assert np.abs(response).max() < 0.00003


def test_clipped_image_and_recovery(lean):
    """Clipping A can generate a valid copy on B. Recover a real B next."""
    a, strong = burst(1, 0)
    b, fresh = burst(19, 1)
    components = np.stack([a.real, a.imag], axis=1)
    rails = np.rint(components * 1.33 * 2048 / 8500).clip(-2048, 2047) * 16
    clipped = rails[:, 0] + 1j * rails[:, 1]
    stream = np.concatenate([clipped, b])
    output = lean(stream, 512, 2)
    assert output == lean(stream, 37, 1) == lean(stream, 1, 2)
    assert [
        (int(c), bytes.fromhex(data))
        for c, _, data in (line.split() for line in output.decode().splitlines())
    ] == [(0, strong), (1, fresh)]


def test_gain_latency_and_silence():
    """Gain changes only after observation and ramps without a step."""
    from projects.vessel.sensors.ais.analysis.near_far import digitize

    raw = np.full((1, 128), 1000 + 0j)
    fixed, _, _ = digitize(raw, False)
    ramp, clips, changes = digitize(raw, True)
    assert np.array_equal(fixed[:, :64], ramp[:, :64])
    assert clips == 0 and changes == 1
    assert np.all(np.diff(ramp[0, 64:96, 0]) >= 0)
    assert ramp[0, 95, 0] > fixed[0, 95, 0]
    silence, clips, changes = digitize(raw * 0, True)
    assert not silence.any() and clips == changes == 0
    overload, clips, changes = digitize(raw * 4, True)
    assert clips >= 32 and changes >= 1
    assert overload[0, -1, 0] < overload[0, 0, 0]


def test_wait_for_other_phases(lean):
    """Defer callback for four decimated pairs and keep the detection index."""
    stream, payload = burst(19, 0)
    result = lean(stream, 512, 2)
    channel, index, data = result.decode().split()
    assert channel == "0" and bytes.fromhex(data) == payload
    end = int(index)
    assert not lean(stream[: end + 19], 512, 2)
    assert lean(stream[: end + 20], end // 11, 1) == result
