"""Exercise the U575ZI dry image from its reset vector in a Thumb emulator.

Read the linked program, paint uninitialized RAM, allow only the processor feature
register at reset and compare both grants with the native trace. No GPIO,
drivers, calibrated time, connected equipment or wall-time certification.
"""

import argparse
import json
from pathlib import Path
import struct

from .u575_image import Image


def run(folder):
    """Return the observed reset-to-terminal replay or fail on any discrepancy."""
    image = Image(folder, "vc1-dry")
    terminal = image.symbols["vc1_done"]
    if image.run(image.reset, terminal) != terminal:
        raise ValueError("dry run timed out")
    output = image.cpu.mem_read(image.symbols["VC1_EVIDENCE"], 64)
    w = struct.unpack("<16I", output)
    if output[:4] != b"DRY1":
        raise ValueError("terminal reached with no valid result")
    nominal, fault = [
        json.loads(line) for line in (folder / "vc1.jsonl").read_text().splitlines()
    ]
    expected = (
        nominal["vessel"],
        nominal["boot"],
        nominal["seq"],
        nominal["packets"],
        nominal["faults"],
        1,
        *struct.unpack(
            "<3I", struct.pack("<3f", *nominal["proposal_rad"], nominal["wind_mps"])
        ),
        *nominal["requests"],
        fault["seq"],
        fault["faults"],
        int(fault["requests"] is not None),
        fault["loss_ms"],
    )
    if (
        w[1:] != expected
        or nominal["controller"] != "Sail"
        or fault["controller"] != "Retrieve"
    ):
        raise ValueError(f"host/target mismatch {w} vs {expected}")
    if (
        nominal["outputs"]
        or fault["outputs"]
        or fault["requests"] is not None
        or not fault["faults"]
    ):
        raise ValueError("unexpected output or missing stop")
    return {
        **image.report(),
        "nominal": nominal,
        "fault": fault,
    }


def main():
    """Write the observed watermark, register touches and both matching grants."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--kernels", type=Path, default=Path("build/analysis/peripheral")
    )
    folder = parser.parse_args().kernels
    result = run(folder)
    report = json.dumps(result, indent=2) + "\n"
    (folder / "vc1-results.json").write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
