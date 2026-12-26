"""Replay Rust Thumb N1 against the same synthetic IQ and C payload oracle.

Use the acquisition fixtures described in the N1 README, then build the Rust
kernel. Additional near-far labels may be supplied explicitly. The emulator
counts instructions and excludes callback work.
"""

import argparse
import json
from pathlib import Path

from projects.vessel.sensors.ais.analysis.arm_probe import WORK, measure

ACQUISITION = [
    "control",
    "2000Hz",
    "noise_only",
    "long",
    "clip",
    "noise16",
    "noise24",
    "weak0-55",
    "weak1-55",
    "weak0-60",
    "weak1-60",
    "combined0",
    "combined1",
    "weak0-60-scale1.5",
    "weak1-60-scale1.5",
]


def main():
    """Report per-buffer peak and reject the existing exclusive 150k gate."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kernels", type=Path, default=WORK.parent / "peripheral")
    parser.add_argument("labels", nargs="*", default=ACQUISITION)
    args = parser.parse_args()
    folder = args.kernels
    rows = {}
    for label in args.labels:
        for cut, unaligned in (
            [(2, False), (1, False), (1, True), (2, True)]
            if label == "long"
            else [(2, False)]
        ):
            result = measure(
                "lean", label, cut=cut, unaligned=unaligned, kernel=folder / "n1-kernel"
            )
            key = f"{label}-{cut}-{int(unaligned)}"
            rows[key] = result
            print(
                key,
                "peak",
                max(result["instructions"]),
                "frames",
                len(result["frames"]),
                flush=True,
            )
    (folder / "n1-counts.json").write_text(
        json.dumps(rows, indent=2) + "\n", encoding="utf8"
    )
    if max(max(row["instructions"]) for row in rows.values()) >= 150000:
        raise SystemExit("N1 instruction gate failed")


if __name__ == "__main__":
    main()
