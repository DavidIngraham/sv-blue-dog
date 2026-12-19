"""Select the smallest safe CI run from the complete set of changed paths."""

import argparse
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HARDWARE = (
    "ais",
    "flow_stand",
    "power_distribution",
    "power_supervisor",
    "servo",
    "swd",
    "wind",
)
HARDWARE_PATHS = tuple(f"projects/{name}/" for name in HARDWARE) + (
    "libraries/boot/",
    "libraries/kicad/",
    "projects/boat_assembly/cad/",
)


# These prototype files also feed the installed simulator or its provenance.
INSTALLED = (
    "projects/wind/cad/W1G/",
    "projects/wind/analysis/rev_g/",
    "projects/wind/cad/W1F/W1F-Tip.",
    "projects/wind/cad/W1F/Envelope.json",
    "projects/wind/analysis/rev_f/",
    "projects/wind/firmware/",
    "projects/ais/firmware/",
    "projects/ais/analysis/baseband.py",
    "projects/servo/firmware/profile.h",
    "projects/power_distribution/cad/README.md",
)
SCIENCE = "tests/tooling/runtime/test_science.py"
TWIN = "projects/hull/tests/test_sailing_twin.py"
WIND = "projects/hull/tests/test_wind_tip.py"
SOLAR = "projects/hull/tests/test_pv1.py"


def plan(paths, *, complete=False, nightly=False):
    """Union affected checks. Only explicit overnight or manual runs use combined exports.

    Unknown paths and missing history select every bounded release check.
    Only fixed test selectors can enter the workflow outputs.
    """
    paths = tuple(paths)
    full = complete or nightly
    broad = full or not paths
    public = hardware = native = False
    focused = set()
    for name in paths:
        if name.startswith(HARDWARE_PATHS):
            hardware = True
            if name.startswith(INSTALLED):
                public = True
                focused.add(TWIN)
                if name.startswith("projects/wind/"):
                    focused.add(WIND)
            continue
        if name.startswith(("docs/", "projects/sailing/replay/", "tools/publishing/")):
            public = True
        elif name.startswith(("projects/sailing/", "tools/boat_analysis/sailing_")):
            public = native = True
            focused.add(TWIN)
            if name.endswith("/integrated.rs"):
                focused.update((WIND, SOLAR))
        elif name.startswith(
            ("models/", "projects/hull/", "tools/boat_analysis/geometry/")
        ):
            public = True
            focused.update((SCIENCE, TWIN))
            if name.startswith("models/") or name.endswith("/integrated.py"):
                focused.update((WIND, SOLAR))
            elif "solar" in name or "pv1" in name.lower() or "deck_cells" in name:
                focused.add(SOLAR)
            elif "wind" in name:
                focused.add(WIND)
        elif name in (
            "README.md",
            "TESTING.md",
            "AGENTS.md",
            "EDITORIAL_BRIEF.md",
            "projects/README.md",
            "libraries/README.md",
        ):
            continue
        else:
            broad = True
    if broad:
        focused.update((SCIENCE, TWIN, WIND, SOLAR))
    return {
        "suite": "acceptance" if full else "fast",
        "site": broad or public,
        "hardware": broad or hardware,
        "native": broad or native,
        "focused": "" if full else " ".join(sorted(focused)),
    }


def changed_paths(base):
    """Compare to a trusted commit, including removed paths, or request broad checks."""
    if not re.fullmatch(r"[0-9a-f]{40}", base):
        return []
    result = subprocess.run(
        ["git", "diff", "--no-renames", "--name-only", "-z", base, "HEAD", "--"],
        cwd=ROOT,
        capture_output=True,
    )
    if result.returncode:
        return []
    return [p.decode(errors="surrogateescape") for p in result.stdout.split(b"\0") if p]


def main():
    """Emit only fixed suite names and boolean flags, suitable for GitHub step outputs."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--complete", action="store_true")
    mode.add_argument("--nightly", action="store_true")
    args = parser.parse_args()
    selected = plan(
        changed_paths(args.base), complete=args.complete, nightly=args.nightly
    )
    for key, value in selected.items():
        print(f"{key}={str(value).lower() if isinstance(value, bool) else value}")


if __name__ == "__main__":
    main()
