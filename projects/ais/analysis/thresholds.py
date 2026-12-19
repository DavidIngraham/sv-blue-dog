"""Bracket the equal-power pair and weak-frame transitions on held-out streams.

Run after acquisition and lean_summary. These are descriptive synthetic
crossings for comparing detectors, not acceptance thresholds or RF sensitivity.
"""

import argparse
from hashlib import sha256
import numpy as np
from scipy import signal
import json
from pathlib import Path
import subprocess
from .acquisition import FS, N, RATE, SAMPLES, render, score, vectors
from .lean_summary import WORK, VALIDATION, summarize
from .prepare import digest, REVISION


def settings():
    """Return increasing difficulty for each curve. Include earlier sweep anchors."""
    for quarter in range(80, 51, -1):
        yield "pairs", quarter / 4, dict(eb=quarter / 4)
    for weak in range(2):
        for gap in range(50, 61):
            yield f"weak{weak}", gap, dict(weak=weak, gap=gap)


def main():
    """Measure paired crossings without interpolating over a missing point."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--baseline",
        type=Path,
        help="Same trusted prior executable used in acquisition",
    )
    args = parser.parse_args()
    pooled = summarize()
    modes = ["adaptive", "lean", "prior"]
    if args.baseline:
        modes.append("before")
    total = {curve: {} for curve in ("pairs", "weak0", "weak1")}
    hashes = {}
    for seed in VALIDATION:
        folder = WORK / f"seed-{seed}"
        report = json.loads((folder / "acquisition.json").read_text())
        builds = {
            mode: (
                args.baseline.resolve()
                if mode == "before"
                else folder / (mode + ".exe")
            )
            for mode in modes
        }
        if any(
            digest(path) != report["executables"][mode] for mode, path in builds.items()
        ):
            raise ValueError("binary changed since acquisition")
        rng = np.random.default_rng(seed)
        expected, carriers = vectors(rng)
        noise = (
            rng.normal(size=(N, SAMPLES)) + 1j * rng.normal(size=(N, SAMPLES))
        ) * np.sqrt(FS / (2 * RATE))
        taps = signal.firwin(97, 50000, fs=FS, window=("kaiser", 8))

        hashes[seed] = {}
        for curve, x, options in settings():
            data, _ = render(carriers, noise, taps, **options)
            fingerprint = sha256(data).hexdigest()
            hashes[seed][f"{curve}/{x}"] = fingerprint
            anchor = "control" if curve == "pairs" else f"{curve}-55"
            if (
                x == (18 if curve == "pairs" else 55)
                and fingerprint != report["results"][anchor]["sha256"]
            ):
                raise ValueError("input mismatch")
            row = total[curve].setdefault(x, dict.fromkeys(modes, 0))
            for mode, exe in builds.items():
                outcome = score(
                    subprocess.check_output([exe, "512"], input=data), expected
                )
                if outcome["duplicates"] or outcome["unexpected"]:
                    raise ValueError((curve, x, mode, "unexpected output"))
                row[mode] += (
                    outcome["pairs"]
                    if curve == "pairs"
                    else outcome["channels"][options["weak"]]
                )
    bounds = {}
    for curve, rows in total.items():
        fraction = 0.9 if curve == "pairs" else 0.5
        bounds[curve] = {}
        for mode in modes:
            passes = [
                x for x, row in rows.items() if row[mode] >= fraction * pooled["trials"]
            ]
            fails = [
                x for x, row in rows.items() if row[mode] < fraction * pooled["trials"]
            ]
            if not passes or not fails or list(rows) != passes + fails:
                raise ValueError((curve, mode, "ambiguous crossing", rows))
            bounds[curve][mode] = [passes[-1], fails[0]]
        print(curve, bounds[curve], flush=True)
    result = dict(
        runtime=REVISION,
        driver=digest(Path(__file__)),
        inputs=pooled["reports"],
        validation_seeds=VALIDATION,
        trials=pooled["trials"],
        counts=total,
        last_pass_first_fail_dB=bounds,
        stimulus_sha256=hashes,
    )
    (WORK / "thresholds.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
