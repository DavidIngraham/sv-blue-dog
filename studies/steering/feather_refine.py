"""Subdivide the wave-height step at fixed wind without changing the controller."""

import json
import argparse
from concurrent.futures import ThreadPoolExecutor
import shutil
import subprocess
from pathlib import Path

from .continuous import OUT
from .reach import old

# Fractions of the original step below regional Swell. Include a lower
# comparison to see whether a single passing cell is isolated.
SUBDIVISIONS = {"gentler": 1.5, "between": 0.75, "near": 0.5}


def interpolate(grid, key):
    """Return a derived forcing grid preserving the installed ledger and power profile."""
    spec = grid["feather"]
    return grid | dict(
        feather=spec
        | dict(waveStepFraction=spec["waveStepFraction"] * SUBDIVISIONS[key])
    )


def main():
    """Replay the first 24 edge jobs (the smaller-wave case) for each subdivision."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    grid = json.loads((OUT / "fixed.json").read_bytes())
    for key in SUBDIVISIONS:
        folder = OUT / key
        folder.mkdir(exist_ok=True)
        (folder / "fixed.json").write_text(
            json.dumps(interpolate(grid, key), allow_nan=False), encoding="utf8"
        )
        shutil.copyfile(OUT / "candidate.wasm", folder / "candidate.wasm")

        def launch(index):
            subprocess.run(
                [
                    "node",
                    str(Path(__file__).with_name("continuous.mjs")),
                    str(old.FLEET),
                    str(folder),
                    "edge",
                    str(index),
                    "120",
                ],
                check=True,
            )

        # The engine and scenario inputs are read-only, and each process
        # owns a separate output file and simulation state.
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            list(pool.map(launch, range(24)))


if __name__ == "__main__":
    main()
