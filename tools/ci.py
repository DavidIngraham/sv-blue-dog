"""Select the smallest safe CI run from the complete set of changed paths."""

import argparse
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HARDWARE_PATHS = (
    "projects/vessel/sensors/ais/",
    "projects/test_equipment/flow_stand/",
    "projects/vessel/power/distribution/",
    "projects/vessel/power/supervisor/",
    "projects/vessel/actuation/servo/",
    "projects/test_equipment/swd_jig/",
    "projects/vessel/sensors/wind/",
    "projects/ethernet_ais/",
    "projects/vessel/rig/",
    "libraries/boot/",
    "libraries/kicad/",
)


PERIPHERALS = (
    "projects/vessel/avionics/controller/firmware/",
    "libraries/boot/",
    "projects/vessel/sensors/ais/firmware/",
    "projects/vessel/actuation/servo/firmware/",
    "projects/vessel/sensors/wind/firmware/",
    "tools/peripherals/",
)
WORKSPACE = ("Cargo.toml", "Cargo.lock")
REACH = "projects/vessel/assembly/tests/test_hood_lyle.py"
REGION = "projects/vessel/assembly/tests/test_region_package.py"
ENDURANCE = (
    "projects/vessel/assembly/tests/test_endurance.py",
    "tests/tooling/runtime/test_endurance.py",
)

# These prototype files also feed the installed simulator or its provenance.
INSTALLED = (
    "projects/vessel/sensors/wind/cad/up/",
    "projects/vessel/sensors/wind/analysis/up/",
    "projects/vessel/sensors/wind/cad/down/W1F-Tip.",
    "projects/vessel/sensors/wind/cad/down/Envelope.json",
    "projects/vessel/sensors/wind/analysis/down/",
    "projects/vessel/sensors/wind/firmware/",
    "projects/vessel/sensors/ais/firmware/",
    "projects/vessel/sensors/ais/analysis/baseband.py",
    "projects/vessel/actuation/servo/firmware/profile.h",
    "projects/vessel/power/distribution/cad/README.md",
)
SCIENCE = "tests/tooling/runtime/test_science.py"
COMMAND_BOUNDARY = "tests/tooling/runtime/test_command_boundary.py"
RUDDER = "projects/vessel/assembly/tests/test_rudder.py"
SHAFTS = "projects/vessel/actuation/servo/tests/test_cartridges.py"
TWIN = "projects/vessel/assembly/tests/test_sailing_twin.py"
WIND = "projects/vessel/assembly/tests/test_wind_tip.py"
SOLAR = "projects/vessel/assembly/tests/test_pv1.py"
DECK = "projects/vessel/assembly/tests/test_deck_cells.py"
BEAT = "projects/vessel/assembly/tests/test_beat.py"
RIG = "projects/vessel/assembly/tests/test_rig.py"

# Keep the same checks on the recorded comparator and its active inputs.
# Matching a file never copies a path from the diff into a workflow command.
TRIAL_INPUTS = {
    DECK: (
        "models/science/solar.sysml",
        "models/science/mission.sysml",
        "projects/vessel/assembly/analysis/deck_cells.py",
        "projects/vessel/assembly/analysis/solar.py",
        "projects/vessel/assembly/cad/PV1/comparison.json",
        "projects/vessel/assembly/cad/PV2/comparison.json",
    ),
    BEAT: (
        "models/science/hull.sysml",
        "models/science/budget.sysml",
        "projects/vessel/assembly/analysis/beat.py",
        "projects/vessel/assembly/analysis/integrated.py",
        "projects/vessel/assembly/analysis/transmission.py",
        "projects/vessel/assembly/analysis/feather.py",
        "projects/simulation/src/river/integrated.rs",
        "projects/simulation/src/river/feather.rs",
        "projects/simulation/src/river/worm.rs",
        "projects/simulation/src/river/head_schedule.rs",
        "projects/simulation/src/river/sensors.rs",
    ),
    RIG: (
        "models/science/budget.sysml",
        "models/science/hull.sysml",
        "models/science/keels.sysml",
        "models/science/requirements.sysml",
        "models/configurations/ais.sysml",
        "projects/vessel/assembly/analysis/rig.py",
        "projects/vessel/assembly/analysis/rig_fea.py",
        "projects/vessel/assembly/analysis/rig_lattice.py",
        "projects/vessel/assembly/analysis/rig_radio.py",
        "projects/vessel/assembly/analysis/rig_rf.py",
        "projects/vessel/assembly/analysis/rig_sections.py",
        "projects/vessel/assembly/analysis/integrated.py",
        "projects/vessel/assembly/candidates/reference/cad/Rig720.sc",
        "projects/vessel/assembly/candidates/reference/cad/Rig720.step",
        "projects/vessel/assembly/candidates/reference/cad/Rig960.sc",
        "projects/vessel/assembly/candidates/reference/cad/Rig960.step",
        "projects/vessel/assembly/candidates/reference/cad/RigBOM.csv",
        "projects/vessel/assembly/candidates/reference/cad/rig-rf.json",
        "projects/vessel/assembly/candidates/reference/cad/rig.json",
        "projects/vessel/assembly/candidates/reference/cad/structural.json",
        "projects/vessel/assembly/candidates/reference/cad/Radio.sc",
        "projects/vessel/sensors/ais/analysis/mast.py",
        "projects/vessel/sensors/ais/cad/n1/Node_AIS.kicad_pcb",
        "projects/vessel/rig/mast/cad/light/design.json",
        "projects/vessel/actuation/servo/cad/S1-Wing.sc",
        "projects/vessel/sensors/wind/cad/up/DFM/Stock.sc",
        "tools/boat_analysis/geometry/keel.py",
        "studies/sailing/storm.json",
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
                "projects/vessel/assembly/analysis/sea_trials.py",
                "projects/vessel/assembly/analysis/service_",
                "projects/vessel/assembly/analysis/endurance.py",
                "projects/vessel/assembly/analysis/head_schedule.py",
                "studies/steering/service",
                "studies/steering/blank-fit.json",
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
                    "projects/shore/gateway/",
                    "projects/shore/station/",
                    "projects/shore/web/",
                    "tools/shore/",
                )
            ):
                public = True
            continue
        if name.startswith(
            ("projects/simulation/src/", "libraries/autonomy/src/")
        ) or name in (
            "projects/simulation/Cargo.toml",
            "projects/simulation/build.rs",
            "projects/simulation/Cargo.lock",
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
                "projects/simulation/Cargo.toml",
                "projects/simulation/src/river/browser.rs",
                "projects/simulation/src/river/loiter.rs",
                "projects/simulation/src/river/reach.rs",
                "projects/simulation/replay/engine.mjs",
                "libraries/autonomy/src/lib.rs",
            )
        ):
            shore = True
        if name == "projects/simulation/src/river/wind_head.rs":
            shore = True
            focused.add(WIND)
        if name in WORKSPACE or name.startswith(PERIPHERALS):
            hardware = peripherals = True
            # The sailing host and browser link the W1G library directly.
            # The board driver and native replay binary remain target-specific.
            if name in (
                "projects/vessel/sensors/wind/firmware/Cargo.toml",
                "projects/vessel/sensors/wind/firmware/src/lib.rs",
                "projects/vessel/sensors/wind/firmware/src/wire.rs",
                "projects/vessel/sensors/wind/firmware/src/dsp.rs",
            ):
                public = native = shore = True
                focused.update((TWIN, WIND))
                continue
            if not name.endswith((".c", ".h", ".py")) or not name.startswith(
                HARDWARE_PATHS
            ):
                continue
        if name == SHAFTS or name.startswith(
            (
                "projects/vessel/actuation/servo/cad/S1-Wing.",
                "projects/vessel/actuation/servo/cad/S1-Rudder.",
                "projects/vessel/actuation/servo/cad/Inertia.json",
                "projects/vessel/actuation/servo/cad/Mechanical-Checks.json",
                "projects/vessel/actuation/servo/cad/Drive-Checks.json",
                "projects/vessel/actuation/servo/cad/Installed-Checks.json",
                "projects/vessel/actuation/servo/cad/Steering-Checks.json",
                "projects/vessel/actuation/servo/cad/BOM.csv",
                "projects/vessel/actuation/servo/analysis/cartridges.py",
                "projects/vessel/actuation/servo/analysis/rotating.py",
                "projects/vessel/actuation/servo/analysis/drive_margin.py",
                "projects/vessel/actuation/servo/analysis/installed.py",
                "projects/vessel/actuation/servo/analysis/steering.py",
                "projects/vessel/assembly/analysis/drives.py",
                "projects/vessel/assembly/analysis/production_load.py",
            )
        ):
            hardware = public = True
            # The hardware job already exercises all projects/vessel/actuation/servo/tests.
            focused.add(TWIN)
            continue
        if name.startswith(HARDWARE_PATHS):
            hardware = True
            if name.startswith(INSTALLED):
                public = True
                focused.add(TWIN)
                if name.startswith("projects/vessel/sensors/wind/"):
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
            ("docs/", "projects/simulation/replay/", "tools/publishing/")
        ):
            public = True
        elif name.startswith(
            (
                "projects/simulation/",
                "libraries/autonomy/",
                "tools/boat_analysis/sailing_",
            )
        ):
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
            ("models/", "projects/vessel/assembly/", "tools/boat_analysis/geometry/")
        ):
            public = True
            focused.update((SCIENCE, TWIN))
            if (
                name.startswith(
                    (
                        "projects/vessel/assembly/analysis/rudder",
                        "projects/vessel/assembly/candidates/reference/cad/Rudder/",
                    )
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
