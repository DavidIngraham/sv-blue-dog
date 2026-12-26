"""Bind the inhibited VC1 lab replay to the prepared SC-01 model.

Run without arguments to verify the checked input. --write emits a new
review input only after evaluating the existing native model and checking
the fitted and sealed configurations. No CAD regeneration or power output.
"""

import argparse
from hashlib import sha256
import json
from math import isclose
from pathlib import Path

from tools.boat_analysis.model.runtime import REVISION, ROOT, scalar_calculation
from tools.boat_analysis.science import science_model

HERE = Path(__file__).resolve().parent
TARGET = HERE / "duty-inputs.json"
PARTS = {
    "BlueDogScienceBudget::inputs": "payloadW windowsPerDay secondsPerWindow reserveFractionOfUsable",
    "BlueDogScienceBudget::sail": "usableWh deployableWh continuousW dailyWh",
    "BlueDogScienceHull::integratedTrial": "sampleDepthM warmupS responseS",
    "BlueDogScienceHull::surveyTrial": "settleS",
    "BlueDogScienceEndurance::sealedTrial": "identity payloadW probeAreaM2 scienceEligible",
    "BlueDogScienceEndurance::serviceScreen": "dutyGapHours",
    "BlueDogScienceEndurance::serviceTargets": "targetDays",
}


def prepared():
    """Return native part values and independent no-credit and energy controls."""
    model = science_model()
    values = {
        prefix.split("::")[-1]: {
            field: model.eval(f"{prefix}.{field}") for field in names.split()
        }
        for prefix, names in PARTS.items()
    }
    lab = model.eval("BlueDogScienceBudget::labAllowanceWhPerDay")
    # A perfectly timed unreferenced synthetic observation is still ineligible.
    credit = scalar_calculation(
        model, "BlueDogScience::AcceptWindow", arguments=[True] * 6 + [False, True]
    )
    if credit is not False:
        raise ValueError("Unmatched observation received credit")
    blank = values["sealedTrial"]
    if (
        blank["scienceEligible"] is not False
        or blank["payloadW"] != 0
        or blank["probeAreaM2"] != 0
        or blank["identity"] != "SC-01-PV2-960-BLANK"
    ):
        raise ValueError("Invalid blank identity or laboratory allocation")
    trial, survey, budget, load = (
        values[k] for k in ("integratedTrial", "surveyTrial", "inputs", "sail")
    )
    gap = values["serviceScreen"]["dutyGapHours"] * 3600
    for seconds in (
        gap,
        trial["warmupS"],
        trial["responseS"],
        survey["settleS"],
        budget["secondsPerWindow"],
    ):
        if not 0 < seconds == int(seconds):
            raise ValueError("Replay requires positive whole seconds")
    if (
        gap * budget["windowsPerDay"] != 86400
        or budget["secondsPerWindow"] >= gap
        or not isclose(load["dailyWh"] - 24 * load["continuousW"], lab)
    ):
        raise ValueError("Schedule is inconsistent with protected energy ledger")
    sources = [
        Path(__file__),
        ROOT / "projects/vessel/avionics/controller/firmware/tests/duty.rs",
        ROOT / "projects/simulation/src/river/integrated.rs",
        *(
            ROOT / "models/science" / f"{name}.sysml"
            for name in ("budget", "hull", "endurance", "mission", "requirements")
        ),
    ]
    return dict(
        runtime=REVISION,
        sources_lf={
            p.relative_to(ROOT).as_posix(): sha256(
                p.read_bytes().replace(b"\r\n", b"\n")
            ).hexdigest()
            for p in sources
        },
        parts=values,
        lab_wh_day=lab,
        unmatched_credit=credit,
    )


def main():
    """Verify the retained fixture or explicitly refresh its model bindings."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    data = prepared()
    if args.write:
        TARGET.write_text(json.dumps(data, indent=2) + "\n", newline="\n")
    elif data != json.loads(TARGET.read_text()):
        raise ValueError("Re-evaluate pinned VC1 timing inputs")
    print(f"VC1 replay control {data['lab_wh_day']:.6f} payload Wh/day")


if __name__ == "__main__":
    main()
