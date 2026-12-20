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


PERIPHERALS = (
    "projects/hull/firmware/",
    "libraries/boot/",
    "projects/ais/firmware/",
    "projects/servo/firmware/",
    "projects/wind/firmware/",
    "tools/peripherals/",
)
WORKSPACE = ("Cargo.toml", "Cargo.lock")
REACH = "projects/hull/tests/test_hood_lyle.py"
REGION = "projects/hull/tests/test_region_package.py"
ENDURANCE = (
    "projects/hull/tests/test_endurance.py",
    "tests/tooling/runtime/test_endurance.py",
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
COMMAND_BOUNDARY = "tests/tooling/runtime/test_command_boundary.py"
RUDDER = "projects/hull/tests/test_rudder.py"
SHAFTS = "projects/servo/tests/test_cartridges.py"
TWIN = "projects/hull/tests/test_sailing_twin.py"
WIND = "projects/hull/tests/test_wind_tip.py"
SOLAR = "projects/hull/tests/test_pv1.py"
DECK = "projects/hull/tests/test_deck_cells.py"
BEAT = "projects/hull/tests/test_beat.py"
RIG = "projects/hull/tests/test_rig.py"

# Keep the same checks on the recorded comparator and its active inputs.
# Matching a file never copies a path from the diff into a workflow command.
TRIAL_INPUTS = {
    DECK: (
        "models/science/solar.sysml",
        "models/science/mission.sysml",
        "projects/hull/analysis/deck_cells.py",
        "projects/hull/analysis/solar.py",
        "projects/hull/cad/PV1/comparison.json",
        "projects/hull/cad/PV2/comparison.json",
    ),
    BEAT: (
        "models/science/hull.sysml",
        "models/science/budget.sysml",
        "projects/hull/analysis/beat.py",
        "projects/hull/analysis/integrated.py",
        "projects/hull/analysis/transmission.py",
        "projects/hull/analysis/feather.py",
        "projects/sailing/src/river/integrated.rs",
        "projects/sailing/src/river/feather.rs",
        "projects/sailing/src/river/worm.rs",
        "projects/sailing/src/river/head_schedule.rs",
        "projects/sailing/src/river/sensors.rs",
    ),
    RIG: (
        "models/science/budget.sysml",
        "models/science/hull.sysml",
        "models/science/keels.sysml",
        "models/science/requirements.sysml",
        "models/configurations/ais.sysml",
        "projects/hull/analysis/rig.py",
        "projects/hull/analysis/rig_fea.py",
        "projects/hull/analysis/rig_lattice.py",
        "projects/hull/analysis/rig_radio.py",
        "projects/hull/analysis/rig_rf.py",
        "projects/hull/analysis/rig_sections.py",
        "projects/hull/analysis/integrated.py",
        "projects/hull/cad/SC01/Rig720.sc",
        "projects/hull/cad/SC01/Rig720.step",
        "projects/hull/cad/SC01/Rig960.sc",
        "projects/hull/cad/SC01/Rig960.step",
        "projects/hull/cad/SC01/RigBOM.csv",
        "projects/hull/cad/SC01/rig-rf.json",
        "projects/hull/cad/SC01/rig.json",
        "projects/hull/cad/SC01/structural.json",
        "projects/hull/cad/SC01/Radio.sc",
        "projects/ais/analysis/mast.py",
        "projects/ais/cad/node/Node_AIS.kicad_pcb",
        "projects/ais/cad/mast/light/design.json",
        "projects/servo/cad/S1-Wing.sc",
        "projects/wind/cad/W1G/DFM/Stock.sc",
        "tools/boat_analysis/geometry/keel.py",
        "reviews/sailing_loop/storm.json",
    ),
}


def plan(paths, *, complete=False, nightly=False):
    """Union affected checks. Only explicit overnight or manual runs use combined exports.

    Unknown paths and missing history select every bounded release check.
    Only fixed test selectors can enter the workflow outputs.
    """
    paths = tuple(paths)
    full = complete or nightly
    broad = full or not paths
    public = hardware = native = peripherals = shore = False
    focused = set()
    for name in paths:
        if name in (COMMAND_BOUNDARY, "tools/boat_analysis/science.py"):
            # Challenge the same endpoints in both deployments as in the model.
            shore = public = True
            if name == COMMAND_BOUNDARY:
                continue
        for check, dependencies in TRIAL_INPUTS.items():
            if name == check or name in dependencies:
                focused.add(check)
        if name == "models/science/budget.sysml":
            hardware = True  # PD1 and S1 electrical limits share this model.
        if name in ENDURANCE or name.startswith(
            (
                "models/science/",
                "models/analyses/installed-head-trial.sysml",
                "projects/hull/analysis/sea_trials.py",
                "projects/hull/analysis/service_",
                "projects/hull/analysis/endurance.py",
                "projects/hull/analysis/head_schedule.py",
                "reviews/sea_trials/service",
                "reviews/sea_trials/blank-fit.json",
            )
        ):
            public = True
            focused.update(ENDURANCE)
        if name.startswith("brand/"):
            public = shore = True
            continue
        if name.startswith(("projects/shore/", "tools/shore/")):
            shore = True
            # Server-only work still receives the station checks but never
            # causes a site rebuild. The shared Rust and web inputs now ship
            # in the anonymous, browser-local Pages demo.
            if name.startswith(
                (
                    "projects/shore/edge/",
                    "projects/shore/station/",
                    "projects/shore/web/",
                    "tools/shore/",
                )
            ):
                public = True
            continue
        if name.startswith("projects/sailing/src/") or name in (
            "projects/sailing/Cargo.toml",
            "projects/sailing/build.rs",
            "projects/sailing/Cargo.lock",
        ):
            peripherals = True
        if name.startswith("evidence/course/hood-lyle/") or name.endswith(
            (
                "/region.rs",
                "/columbia.rs",
                "/geography.rs",
                "/environment/region.py",
                "models/science/mission.sysml",
                "models/science/updates.sysml",
                "models/science/requirements.sysml",
                "models/science/command-boundary.sysml",
                "models/science/sources.json",
                "models/vehicle/architecture/interfaces.sysml",
                "projects/sailing/Cargo.toml",
                "projects/sailing/src/river/browser.rs",
                "projects/sailing/src/river/loiter.rs",
                "projects/sailing/src/river/reach.rs",
                "projects/sailing/replay/engine.mjs",
                "projects/sailing/src/lib.rs",
            )
        ):
            shore = True
        if name in WORKSPACE or name.startswith(PERIPHERALS):
            hardware = peripherals = True
            # The existing waveform replay still consumes the reference C
            # sources. Rust firmware changes alone do not alter the web lab.
            if not name.endswith((".c", ".h", ".py")) or not name.startswith(
                HARDWARE_PATHS
            ):
                continue
        if name == SHAFTS or name.startswith(
            (
                "projects/servo/cad/S1-Wing.",
                "projects/servo/cad/S1-Rudder.",
                "projects/servo/cad/Inertia.json",
                "projects/servo/cad/Mechanical-Checks.json",
                "projects/servo/cad/Drive-Checks.json",
                "projects/servo/cad/Installed-Checks.json",
                "projects/servo/cad/Steering-Checks.json",
                "projects/servo/cad/BOM.csv",
                "projects/servo/analysis/cartridges.py",
                "projects/servo/analysis/rotating.py",
                "projects/servo/analysis/drive_margin.py",
                "projects/servo/analysis/installed.py",
                "projects/servo/analysis/steering.py",
                "projects/hull/analysis/drives.py",
                "projects/hull/analysis/production_load.py",
            )
        ):
            hardware = public = True
            # The hardware job already exercises all projects/servo/tests.
            focused.add(TWIN)
            continue
        if name.startswith(HARDWARE_PATHS):
            hardware = True
            if name.startswith(INSTALLED):
                public = True
                focused.add(TWIN)
                if name.startswith("projects/wind/"):
                    focused.add(WIND)
            continue
        if name.startswith("evidence/course/hood-lyle/") or name.endswith(
            (
                "/hood_lyle.py",
                "/test_hood_lyle.py",
                "/environment/region.py",
                "/test_region_package.py",
            )
        ):
            public = True
            focused.update((REACH, REGION))
        elif name.startswith(
            ("docs/", "projects/sailing/replay/", "tools/publishing/")
        ):
            public = True
        elif name.startswith(("projects/sailing/", "tools/boat_analysis/sailing_")):
            public = native = True
            focused.add(TWIN)
            if name.endswith(
                (
                    "/region.rs",
                    "/columbia.rs",
                    "/geography.rs",
                    "/region_bench.rs",
                    "/river/reach.rs",
                )
            ):
                focused.update((REACH, REGION))
            if name.endswith("/integrated.rs"):
                focused.update((WIND, SOLAR))
        elif name.startswith(
            ("models/", "projects/hull/", "tools/boat_analysis/geometry/")
        ):
            public = True
            focused.update((SCIENCE, TWIN))
            if (
                name.startswith(
                    ("projects/hull/analysis/rudder", "projects/hull/cad/SC01/Rudder/")
                )
                or name == RUDDER
            ):
                focused.add(RUDDER)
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
    if shore or broad:
        focused.add(COMMAND_BOUNDARY)
    if broad:
        focused.update((SCIENCE, TWIN, WIND, SOLAR, REACH, REGION, RUDDER))
        focused.update(ENDURANCE)
        focused.update(TRIAL_INPUTS)
    return {
        "suite": "acceptance" if full else "fast",
        "site": broad or public,
        "hardware": broad or hardware,
        "peripherals": broad or peripherals,
        "shore": broad or shore,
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
