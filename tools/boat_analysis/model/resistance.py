"""Native Delft bare-hull regression adapter with explicit applicability screening."""

from tools.boat_analysis.evidence.records import output_path

import json
from tools.boat_analysis.model.runtime import ROOT
from tools.boat_analysis.evidence.records import digest


def prepare():
    """Compare generated hull-resistance results with native calculations and save the receipt."""
    from tools.boat_analysis.model.runtime import (
        load_model,
        numerical_value,
        analysis_values,
    )

    model = ROOT / "models/libraries/marine/resistance.sysml"
    fixture_name = "BlueDogRegressionResistanceReferences::Inputs"
    fixture = analysis_values(fixture_name)
    h, speeds = fixture["hull"], fixture["speeds"]
    native_model = load_model()
    rows = [
        numerical_value(
            native_model.calc(
                "MarineResistanceCalculations::Evaluate",
                arguments=[h, v, fixture["density"], fixture["gravity"]],
            ).value
        )
        for v in speeds
    ]
    hashes = {
        "models/libraries/marine/resistance.sysml": digest(model),
        "tools/boat_analysis/model/resistance.py": digest(
            ROOT / "tools/boat_analysis/model/resistance.py"
        ),
    }
    fixture_path = (
        ROOT / "models/vehicle/verification/regression/resistance-reference-cases.sysml"
    )
    hashes[fixture_path.relative_to(ROOT).as_posix()] = digest(fixture_path)
    from tools.boat_analysis.generated import HullResistanceResult

    names = tuple(HullResistanceResult.__dataclass_fields__)
    record = {
        "sourceHashes": hashes,
        "scope": "Synthetic arithmetic fixtures, not measured resistance validation. Fn 0.65 deliberately exceeds the implementation coverage limit. The same native calculation is used by the coupled operating model.",
        "hull": h,
        "fixture": fixture_name,
        "density": fixture["density"],
        "gravity": fixture["gravity"],
        "cases": [
            {"speed_m_s": v, "outputs": dict(zip(names, r))}
            for v, r in zip(speeds, rows)
        ],
        "qualified": False,
    }
    output_path("hull-resistance-audit.json").write_text(
        json.dumps(record, indent=2) + "\n", encoding="utf-8"
    )


def evaluate(hull, speed, density=1000.0, gravity=9.80665, *, require_domain=True):
    """Evaluate the model and optionally enforce its empirical applicability envelope."""
    from tools.boat_analysis.generated import hull_resistance

    result = hull_resistance(hull=hull, speed=speed, density=density, gravity=gravity)
    if require_domain:
        failures = [
            name
            for name, value in result.items()
            if name.endswith(("_lower", "_upper")) and value < -1e-12
        ]
        if failures:
            raise ValueError("Outside Delft screening envelope: " + ", ".join(failures))
        if result.resistance_N < 0:
            raise ValueError("Negative residuary regression result; no silent clamp")
    return result


if __name__ == "__main__":
    prepare()
