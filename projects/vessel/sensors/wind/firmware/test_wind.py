"""Regression checks for W1F packet integrity, ADC ordering and reciprocal flow."""

import os
import struct
import subprocess
import zlib

import numpy as np
import pytest

from projects.vessel.sensors.wind.analysis.down.firmware_inputs import SRC, check_board
from projects.vessel.sensors.wind.analysis.down.waveform import replay, waveform
from projects.vessel.sensors.wind.analysis.down.wind_bench import command, decode

# Fixed software interface fixture. Current engineering studies use the pinned export.
PROFILE = dict(
    sampleRateHz=1000000,
    samplesPerShot=1024,
    carrierHz=40000,
    burstCycles=8,
    mountingCircleM=0.03,
    gapM=0.029,
    soundSpeedMps=343,
)


def compile_c(dst, source):
    """Build the simulator adapter or C unit test, treating warnings as errors."""
    subprocess.run(
        [
            os.environ.get("CC", "gcc"),
            "-std=c11",
            "-O2",
            "-Wall",
            "-Wextra",
            "-Werror",
            SRC / "wind.c",
            SRC / source,
            "-lm",
            "-o",
            dst,
        ],
        check=True,
    )
    return dst


def test_transaction(tmp_path):
    """Reject missing, duplicated, late and faulted DMA data before estimation."""
    subprocess.run([compile_c(tmp_path / "test.exe", "test_state.c")], check=True)


@pytest.fixture(scope="module")
def exe(tmp_path_factory):
    """Share only an immutable host binary across replay cases."""
    return compile_c(tmp_path_factory.mktemp("wind") / "replay.exe", "replay.c")


@pytest.mark.parametrize("swap", [0, 1])
def test_fixture(exe, swap):
    """Motion must appear on all paths. Lost channels never reuse a good result."""
    make = waveform(PROFILE, np.random.default_rng(48))

    def shot(op, **settings):
        return op, swap, make(swap=swap, **settings)

    frames = [
        shot(0, amp=0),
        shot(1),
        shot(3, gap=0.033),
        shot(2, xy=(3, -4)),
        shot(2, drop=True),
        shot(2, leakage=2300),
        shot(2, gap=0.033),
        (2, 1 - swap, make()),
        shot(2),
        shot(1, amp=0),
        shot(2),
    ]
    r, _ = replay(exe, frames)
    assert list(r["status"][:4]) == [128, 128, 128, 0]
    assert np.max(abs(r["delay"][2] - 22)) < 0.5
    np.testing.assert_allclose(r["xy"][3], [3, -4], atol=0.12)
    assert np.all(r["status"][4:8] != 0)
    assert not r["xy"][4:8].any()
    assert r["status"][8] == 0 and np.linalg.norm(r["xy"][8]) < 0.1
    assert r["status"][9] and r["status"][10] == 1
    assert subprocess.run([exe], input=bytes(16385)).returncode == 2


def test_map():
    """Keep the two four-shot plans consistent with the manufactured assignment."""
    check_board()


def packet(seq, stamp, cmd=2, status=0, payload=b""):
    """Assemble an independent bench packet fixture."""
    h = struct.pack("<4sIIIffI", b"W1F1", seq, stamp, status | cmd << 8, 1, -3, 150000)
    return (
        h
        + struct.pack("<I", zlib.crc32(h))
        + payload
        + (struct.pack("<I", zlib.crc32(payload)) if payload else b"")
    )


@pytest.mark.parametrize("swap", [False, True])
def test_edges(swap):
    """Check opt-in W1G edge ordering, stale frames and failed acquisitions."""
    cmd = 7 + 16 * swap
    assert command("edges", swap) == bytes([165, cmd, 255 - cmd])
    values = (0.875, 1.125, -3.125, -2.875, 0.25, 10.0)
    p = packet(8, 2000, cmd, payload=struct.pack("<6f", *values))
    record, _ = decode(p, cmd)
    assert record["path_mps"] == values[:4]
    for bad in (
        p[:-1],
        p[:-1] + bytes([p[-1] ^ 1]),
        packet(8, 2000, cmd, payload=struct.pack("<6f", 2.0, 0.0, *values[2:])),
        packet(8, 2000, cmd, 32, payload=struct.pack("<6f", *values)),
    ):
        with pytest.raises(ValueError):
            decode(bad, cmd)
    with pytest.raises(ValueError):
        decode(p, cmd, record)
    assert "path_mps" not in decode(packet(8, 2000, cmd, 32), cmd)[0]


def test_uart():
    """Handle wrap, stale time, checksum faults and short diagnostic responses."""
    assert command("step", True) == bytes([165, 19, 236])
    assert command("still", True, 331) == bytes([165, 161, 94])
    with pytest.raises(ValueError):
        command("wind", False, 331)
    first, _ = decode(packet(0xFFFFFFFF, 2**32 - 1000), 2)
    assert decode(packet(0, 999000), 2, first)[0]["y_mps"] == -3
    for p in (
        packet(1, 999000),
        packet(0, 2**32 - 1000),
        packet(0, 999000)[:-1],
        bytes(32),
    ):
        with pytest.raises(ValueError):
            decode(p, 2, first)
    p = packet(3, 42, 3, 128, struct.pack("<8f", *[22] * 8))
    assert decode(p, 3)[0]["delay_us"] == (22,) * 8
    for broken in (p[:-1], p[:-1] + bytes([p[-1] ^ 1])):
        with pytest.raises(ValueError):
            decode(broken, 3)
    assert "x_mps" not in decode(packet(7, 9, 2, 4), 2)[0]


@pytest.mark.parametrize("swap", [0, 1])
def test_moving_echo(exe, swap):
    """Recover a nearby delayed copy without changing the next clean frame."""
    make = waveform(PROFILE, np.random.default_rng(48))
    frames = [(0, swap, make(swap=swap, amp=0)), (1, swap, make(swap=swap))]
    for kw in [
        dict(scatter=0.10),
        dict(scatter=0.05, drop=True),
        dict(scatter=0.05, leakage=2300),
        {},
        dict(scatter=0.10),
        dict(scatter=0.05),
    ]:
        frames.append((2, swap, make((3, -4), swap=swap, **kw)))
    rows, _ = replay(exe, frames)
    # This fixture has an edge disagreement on opposite
    # assignments at the two echo levels. Do not forward that vector.
    accepted, rejected = (2, 7) if swap else (7, 2)
    assert rows["status"][accepted] == rows["status"][5] == 0
    assert rows["status"][rejected] == 32 and not rows["xy"][rejected].any()
    assert rows["status"][3] & 4 and rows["status"][4] & 2
    np.testing.assert_allclose(rows["xy"][accepted], [3, -4], atol=0.22)
    assert not rows["xy"][3:5].any()
    np.testing.assert_allclose(rows["xy"][5], [3, -4], atol=0.12)


def test_energy_boundary():
    """At the calculated head idle ceiling each scenario consumes its allocation."""
    from projects.vessel.sensors.wind.analysis.down.benchmark import energy

    p = dict(
        inputV=5,
        incrementalFrameEnergyJ=0.001,
        uartS=0.003,
        processingIncrementA=0.01,
        acquisitionIncrementA=0.01,
        frameWallS=0.02,
        idleInputW=0.0002,
        headInputAllocationW=0.005,
    )
    report = energy(p, extra_s=0.001)
    assert report["active_mJ"] == pytest.approx(1.2)
    assert report["ceiling_uA"] == pytest.approx([760, 520])
    assert report["scenarios"][0]["once_mW"] == pytest.approx(1.7)
