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


def plan(paths, *, complete=False):
    """Fail closed on unknown paths. A delete or rename counts at both locations."""
    paths = tuple(paths)
    broad = complete or not paths
    public = False
    for name in paths:
        if name.startswith(HARDWARE_PATHS):
            continue
        if name.startswith(("docs/archive/", "projects/sailing/analysis/")):
            broad = True
        elif name.startswith(
            ("docs/", "projects/sailing/replay/", "tools/publishing/assets/")
        ):
            public = True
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
    return {
        "suite": "acceptance" if complete else "regression" if broad else "fast",
        "site": broad or public,
        "hardware": broad or any(p.startswith(HARDWARE_PATHS) for p in paths),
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
    parser.add_argument("--complete", action="store_true")
    args = parser.parse_args()
    for key, value in plan(changed_paths(args.base), complete=args.complete).items():
        print(f"{key}={str(value).lower()}")


if __name__ == "__main__":
    main()
