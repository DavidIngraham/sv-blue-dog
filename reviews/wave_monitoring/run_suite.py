"""Execute the five wave campaigns serially and retain native verification receipts.

Existing output directories are refused by the campaign runner. Each child owns
its pinned service; failure stops the suite without deleting partial evidence.
This orchestration does not calculate physics or replace native assessments.
"""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import time


def main():
    """Run named campaigns, verify their native records and compare refinements."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prefix", type=Path, required=True)
    args = parser.parse_args()
    modes = ("map", "refinement", "sensitivity", "cycles", "cycle_refinement")
    directories = {mode: Path(f"{args.prefix}-{mode}") for mode in modes}
    receipts = []
    for mode, directory in directories.items():
        started = time.monotonic()
        with Path(f"{directory}.log").open("w") as stream:
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "reviews.wave_monitoring.run_campaign",
                    "--mode",
                    mode,
                    "--output",
                    str(directory),
                ],
                stdout=stream,
                stderr=subprocess.STDOUT,
                check=True,
            )
        receipts.append(dict(mode=mode, seconds=time.monotonic() - started))
        print(json.dumps(receipts[-1]), flush=True)
        with Path(f"{directory}-checks.json").open("w") as stream:
            subprocess.run(
                [
                    sys.executable,
                    "-c",
                    "from reviews.dock_monitoring.run_campaign import main; "
                    "main('reviews.wave_monitoring.check_evidence')",
                    str(directory),
                ],
                stdout=stream,
                check=True,
            )
    arguments = []
    for mode, directory in directories.items():
        arguments.extend(("--" + mode.replace("_", "-"), str(directory)))
    subprocess.run(
        [
            sys.executable,
            "-m",
            "reviews.wave_monitoring.summarize",
            *arguments,
            "--output",
            f"{args.prefix}-comparison.json",
        ],
        check=True,
    )
    Path(f"{args.prefix}-timings.json").write_text(
        json.dumps(receipts, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
