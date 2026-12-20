"""Capture W1F UART packets, preserving raw evidence and rejecting stale observations.

Use an isolated serial adapter. Command lines operate on one fixture at a time.
The wind sensor retains volatile calibration between commands until reset.
"""

import argparse
import json
import math
from pathlib import Path
import struct
from time import monotonic
import zlib

COMMANDS = ("blank", "still", "wind", "step", "raw", "silent", "stream", "edges")


def command(name, swap=False, sound=None):
    """Three wire bytes. Any received byte stops periodic telemetry."""
    op = COMMANDS.index(name) + 16 * int(swap)
    if sound is not None:
        if name != "still" or not 315 <= sound <= 378:
            raise ValueError("sound speed is only for still calibration, 315..378 m/s")
        op = 128 + 2 * (sound - 315) + int(swap)
    return bytes((165, op, 255 - op))


def decode(packet, expected, previous=None):
    """Validate one response, including optional payload. Return summary and body."""
    if len(packet) < 32:
        raise ValueError("short header")
    magic, seq, time, flags, x, y, cycles, crc = struct.unpack_from(
        "<4sIIIffII", packet
    )
    cmd = flags >> 8
    status = flags & 255
    if magic != b"W1F1" or zlib.crc32(packet[:28]) != crc or cmd != expected:
        raise ValueError("header or echoed command")
    if previous is not None:
        gap = (time - previous["us"]) & 0xFFFFFFFF
        if seq != (previous["seq"] + 1) & 0xFFFFFFFF or not 990000 <= gap <= 1010000:
            raise ValueError("missing, stale or late frame")
    op = 1 if cmd >= 128 else cmd & 15
    length = {3: 32, 4: 16384, 5: 16384}.get(op, 0) if status == 128 else 0
    if op == 7 and status == 0:
        length = 24
    if len(packet) != 32 + length + 4 * bool(length):
        raise ValueError("unexpected length")
    body = packet[32 : 32 + length]
    if length and zlib.crc32(body) != struct.unpack_from("<I", packet, 32 + length)[0]:
        raise ValueError("payload checksum")
    row = dict(seq=seq, us=time, cmd=cmd, status=status, cycles=cycles)
    if status == 0:
        if (
            op not in (2, 7)
            or not math.isfinite(x + y)
            or x * x + y * y > 484
            or cycles > 480000
        ):
            raise ValueError("invalid wind observation")
        row.update(x_mps=x, y_mps=y)
        if op == 7:
            a, b, c, d, spread, peak = struct.unpack("<6f", body)
            if (
                not all(math.isfinite(v) and abs(v) <= 32 for v in (a, b, c, d))
                or not 0 <= spread <= 0.28
                or not 0 <= peak <= 11
                or max(abs(a - b), abs(c - d)) > 0.4 + 1e-7
                or not math.isclose(x, (a + b) / 2, rel_tol=1e-7, abs_tol=1e-7)
                or not math.isclose(y, (c + d) / 2, rel_tol=1e-7, abs_tol=1e-7)
            ):
                raise ValueError("inconsistent wind paths")
            row.update(path_mps=(a, b, c, d), spread_us=spread, peak_us=peak)
    elif op == 3 and status == 128:
        delays = struct.unpack("<8f", body)
        if not all(map(math.isfinite, delays)):
            raise ValueError("invalid delay")
        row["delay_us"] = delays
    return row, body


def main():
    """Write raw packets to disk and JSON lines to stdout. Never replace a prior log."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port")
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("output", type=Path)
    parser.add_argument("--swap", action="store_true")
    parser.add_argument("--frames", type=int, default=1)
    parser.add_argument(
        "--sound", type=int, help="independently estimated m/s at still calibration"
    )
    args = parser.parse_args()
    streaming = args.command == "stream"
    if args.frames < 1 or (not streaming and args.frames != 1):
        parser.error("multiple frames require stream")
    import serial

    wire = command(args.command, args.swap, args.sound)
    expected = wire[1] - (4 if streaming else 0)
    op = 1 if expected >= 128 else expected & 15
    previous = None
    with (
        args.output.open("xb") as log,
        serial.Serial(args.port, 115200, timeout=2, write_timeout=1) as port,
    ):
        port.reset_input_buffer()
        port.write(wire)
        try:
            for _ in range(args.frames):
                packet = port.read(32)
                if len(packet) == 32 and packet[12] == 128:
                    packet += port.read({3: 36, 4: 16388, 5: 16388}.get(op, 0))
                if len(packet) == 32 and packet[12] == 0 and op == 7:
                    packet += port.read(28)
                log.write(packet)
                row, _ = decode(packet, expected, previous)
                row["host_monotonic"] = monotonic()
                print(json.dumps(row), flush=True)
                previous = row
                if row["status"] != (0 if op in (2, 7) else 128):
                    raise RuntimeError("frame rejected, inspect flags")
        finally:
            if streaming:
                port.write(b"\x00")


if __name__ == "__main__":
    main()
