"""Run a modeled W1G head or its Rust firmware against the same fixture.

The waveform path supplies little-endian paired ADC captures. Both backends
emit W1F1 UART packets. This is a host replay, with no measured DSP cycles.
"""

import argparse
import json
import os
from pathlib import Path
import struct
import subprocess
import zlib

import numpy as np

from projects.vessel.sensors.wind.analysis.down.firmware_inputs import load
from projects.vessel.sensors.wind.analysis.down.waveform import waveform


def reports(data):
    """Decode calibration headers and edge reports, checking packet integrity."""
    previous = 0
    while data:
        if len(data) < 32:
            raise ValueError("Truncated W1G header")
        magic, sequence, start_us, command_status, x, y, cycles, crc = struct.unpack(
            "<4sIIIffII", data[:32]
        )
        if magic != b"W1F1" or crc != zlib.crc32(data[:28]) or cycles:
            raise ValueError("Invalid simulated UART header")
        if sequence != previous + 1 or start_us != sequence * 1_000_000:
            raise ValueError("Unexpected replay sequence or acquisition time")
        previous = sequence
        command, status = command_status >> 8, command_status & 255
        data = data[32:]
        if command in (0, 1):
            if status != 128:
                raise ValueError(f"W1G calibration failed with status {status}")
            continue
        if command != 7:
            raise ValueError("Unexpected W1G command echo")
        edges = None
        if status == 0:
            if len(data) < 28:
                raise ValueError("Truncated W1G payload")
            *edges, payload_crc = struct.unpack("<6fI", data[:28])
            if payload_crc != zlib.crc32(data[:24]):
                raise ValueError("Invalid simulated UART payload")
            data = data[28:]
        elif (x, y) != (0, 0):
            raise ValueError("Rejected observation contains a wind vector")
        yield dict(
            sequence=sequence, start_us=start_us, status=status, xy=[x, y], edges=edges
        )


def run(runner, mode, seed):
    """Return three UART observations in m/s, including a missing echo."""
    cases = [((3, -4), True), ((-3, 4), True), ((0, 0), False)]
    if mode == "firmware":
        capture = waveform(load(), np.random.default_rng(seed))
        payload = b"\x00\x00" + capture(amp=0) + b"\x01\x00" + capture()
        for xy, present in cases:
            payload += b"\x07\x00" + capture(xy, drop=not present)
    else:
        payload = b"".join(struct.pack("<Bff", present, *xy) for xy, present in cases)
    executable = [str(runner.resolve())]
    if os.name == "nt" and runner.suffix != ".exe":
        executable = ["wsl.exe", "-d", "Ubuntu-24.04", "--exec", "./" + runner.name]
    data = subprocess.run(
        [*executable, f"--{mode}-wire"],
        cwd=runner.resolve().parent,
        input=payload,
        capture_output=True,
        check=True,
    ).stdout
    rows = list(reports(data))
    if len(rows) != len(cases) or rows[-1]["edges"] is not None:
        raise ValueError("Missing or falsely valid dropout packet")
    for row, (xy, _) in zip(rows[:-1], cases[:-1], strict=True):
        if row["edges"] is None or not np.allclose(row["xy"], xy, rtol=0, atol=0.4):
            raise ValueError(f"Nominal replay mismatch for {xy}: {row}")
    return rows


def main():
    """Choose a W1G backend and print the resulting receive-side records."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runner", type=Path, help="path to the native w1-replay binary")
    parser.add_argument(
        "--mode", choices=("firmware", "behavioral", "both"), default="both"
    )
    parser.add_argument("--seed", type=int, default=431029)
    args = parser.parse_args()
    modes = ("behavioral", "firmware") if args.mode == "both" else (args.mode,)
    print(
        json.dumps(
            {mode: run(args.runner, mode, args.seed) for mode in modes}, indent=2
        )
    )


if __name__ == "__main__":
    main()
