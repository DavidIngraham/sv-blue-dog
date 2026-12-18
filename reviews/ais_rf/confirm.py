"""Check the selected detector around the measured crossings.

Run after acquisition. The first two seeds include the conflicting-frame regression. Print totals for the last two fresh seeds.
This checks the direction of each change without fitting another threshold.
"""

from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy import signal

from .acquisition import FS, N, RATE, SAMPLES, WORK, render, score, vectors
from .prepare import REVISION, ROOT, digest


def main():
    """Record paired correct-frame counts, input identity and false outputs."""
    report = json.loads((WORK / "acquisition.json").read_text())
    if report["runtime"] != REVISION or any(
        digest(ROOT / k) != v for k, v in report["sources"].items()
    ):
        raise ValueError("stale acquisition")
    builds = {mode: WORK / (mode + ".exe") for mode in ("prior", "lean")}
    if any(digest(exe) != report["executables"][mode] for mode, exe in builds.items()):
        raise ValueError("stale executable")
    settings = {
        f"energy-{eb}": dict(eb=eb) for eb in (15, 15.25, 15.5, 16, 16.5, 18, 24)
    }
    for weak in (0, 1):
        for gap in (57, 58, 59, 60):
            settings[f"weak{weak}-{gap}"] = dict(weak=weak, gap=gap)
    taps = signal.firwin(97, 50000, fs=FS, window=("kaiser", 8))
    results = {}
    for seed in (481023, 246289, 387419, 962543):
        rng = np.random.default_rng(seed)
        expected, carriers = vectors(rng)
        noise = (
            rng.normal(size=(N, SAMPLES)) + 1j * rng.normal(size=(N, SAMPLES))
        ) * np.sqrt(FS / (2 * RATE))
        for key, options in settings.items():
            data, clips = render(carriers, noise, taps, **options)
            row = results[f"{seed}/{key}"] = dict(
                sha256=sha256(data).hexdigest(), clips=clips
            )
            for mode, exe in builds.items():
                output = subprocess.check_output([exe, "512"], input=data)
                outcome = score(output, expected)
                errors = []
                for line in output.decode().splitlines():
                    ch, index, payload = line.split()
                    trial = (int(index) - 1) // SAMPLES
                    truth = expected[int(ch), trial].hex()
                    if payload != truth:
                        errors.append(dict(frame=line, trial=trial, truth=truth))
                if errors or outcome["duplicates"]:
                    row[mode + "_errors"] = dict(
                        unexpected=errors, duplicates=outcome["duplicates"]
                    )
                    print(seed, key, mode, row[mode + "_errors"])
                row[mode] = (
                    outcome["channels"][options["weak"]]
                    if "weak" in options
                    else outcome["pairs"]
                )
    if any(k.endswith("_errors") for row in results.values() for k in row):
        raise ValueError("Unexpected output or duplicate on confirmation streams")
    for key in settings:
        print(
            key,
            *(
                sum(
                    row[mode]
                    for label, row in results.items()
                    if label.endswith("/" + key)
                    and label.startswith(("387419/", "962543/"))
                )
                for mode in builds
            ),
        )
    (WORK / "confirm.json").write_text(
        json.dumps(
            dict(
                runtime=REVISION,
                driver=digest(Path(__file__)),
                acquisition=digest(WORK / "acquisition.json"),
                trials_per_seed=N,
                results=results,
            ),
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
