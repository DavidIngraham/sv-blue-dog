"""Run the non-deployment release checks serially and retain their receipts.

These commands mirror model-pages.yml. They use the active pinned environment;
this helper does not install dependencies, prepare models, run the project
acceptance suite or deploy anything. Generated projection hashes are recorded
before and after so a dirty working tree does not hide a reproduction change.
Failures stop the phase and preserve its partial receipt and command log.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from tools.boat_analysis.model.runtime import ROOT
from tools.boat_analysis.model.install import binary_path


PROJECTIONS = (
    "models/evidence/wind-observations.sysml",
    "models/evidence/srrfrontier.sysml",
    "models/evidence/srrcurrent.sysml",
    "docs/figures/passage-reliability.svg",
    "docs/figures/gorge-wind-seasons.svg",
    "docs/figures/weather-performance-sensitivity.svg",
    "docs/figures/srr-frontier.svg",
    "docs/figures/finite-passage-sizing.svg",
    "docs/figures/gorge-course-map.svg",
    "docs/figures/course-bingen-satellite.svg",
    "docs/figures/course-stevenson-satellite.svg",
)

PHASES = {
    "generate": (
        ("tools.boat_analysis.environment.climatology",),
        ("tools.boat_analysis.environment.sensitivity",),
        ("tools.publishing.passage_exposure",),
        ("tools.publishing.frontier", "--run", "2026-10-13-srr-frontier"),
        ("tools.publishing.srr", "--run", "2026-10-13-srr-readiness"),
        ("tools.publishing.sizing_progress",),
        ("tools.publishing.course_map",),
        ("tools.publishing.course_satellite",),
        ("tools.publishing.wave_motion", "evidence/runs/2026-10-13-wave-motion"),
        (
            "tools.publishing.wave_performance",
            "evidence/runs/2026-10-13-wave-performance",
        ),
    ),
    "packages": (
        ("tools.boat_analysis.cli", "evidence-check"),
        (
            "pytest",
            "packages/sysml-python/tests",
            "packages/opensysml-python-extensions/tests",
            "-q",
            "--durations=30",
            "--junitxml=build/analysis/native-execution-closure/packages.xml",
        ),
    ),
    "campaign": (("tools.boat_analysis.mission.campaign", "--count", "4"),),
}
PHASES["text-figures"] = tuple(PHASES["generate"][index] for index in (0, 1, 2, 3, 5))


def hashes():
    """Fingerprint the release workflow's checked generated projections."""
    return {
        name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        for name in PROJECTIONS
    }


def main():
    """Run one explicit phase with bounded commands and machine-readable timings."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=PHASES)
    phase = parser.parse_args().phase
    output = ROOT / "build/analysis/native-execution-closure"
    output.mkdir(parents=True, exist_ok=True)
    report = dict(phase=phase, python=sys.executable, before=hashes(), steps=[])
    receipt = output / ("release-" + phase + ".json")
    for index, arguments in enumerate(PHASES[phase]):
        command = [sys.executable, "-m", *arguments]
        log = output / f"release-{phase}-{index}.log"
        started = time.perf_counter()
        print(json.dumps(dict(start=arguments, log=str(log))), flush=True)
        with log.open("w", encoding="utf-8") as stream:
            try:
                result = subprocess.run(
                    command,
                    cwd=ROOT,
                    stdout=stream,
                    stderr=subprocess.STDOUT,
                    env={**os.environ, "OPENSYSML_BINARY": str(binary_path())},
                    timeout=900,
                    check=False,
                )
                code = result.returncode
            except subprocess.TimeoutExpired:
                code = 124
        step = dict(
            command=command, exitCode=code, seconds=time.perf_counter() - started
        )
        report["steps"].append(step)
        report["after"] = hashes()
        receipt.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(step), flush=True)
        if code:
            raise SystemExit(code)


if __name__ == "__main__":
    main()
