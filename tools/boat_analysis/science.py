"""Run SC-01 alone and report native mission, budget and verification scope."""

import hashlib
import json
from pathlib import Path

from .model.runtime import (
    ROOT,
    REVISION,
    load_model,
    model_snapshot,
    scalar_calculation,
)

MANIFEST = ROOT / "models/science/sources.json"


def science_model():
    """Load only approved science sources and stock dependencies using pinned OpenSysML."""
    paths = tuple(
        ROOT / "models" / name
        for name in json.loads(MANIFEST.read_text(encoding="utf-8"))
    )
    return load_model(paths)


def missed_windows(model, credits):
    """Count the longest run of uncredited scheduled windows including both ends.

    Pass one native AcceptWindow result per planned slot, in schedule order.
    An unserved slot must be supplied as False. Never concatenate products.
    """
    run = worst = 0
    for credited in credits:
        if not isinstance(credited, bool):
            raise ValueError("Missing or invalid window disposition")
        run = scalar_calculation(
            model, "BlueDogScienceBudget::MissingRun", arguments=[run, credited]
        )
        worst = max(run, worst)
    return worst


def report():
    """Return traceable planning cases. Missing allocations or objectives fail the run."""
    model = science_model()
    coverage = {}
    for row in model.run_document_query("BlueDogScienceRequirements::Coverage"):
        identity, checks, owners = row.cells
        if not checks or not owners:
            raise ValueError(f"Missing verification or allocation for {identity}")
        coverage[identity[0]] = {
            "procedures": [c.id for c in checks],
            "allocations": [p.id for p in owners],
        }
    if not coverage:
        raise ValueError("Empty SC-01 register")
    cases = {}
    for case in ("sail", "hybrid"):
        cases[case] = {
            field: model.eval("BlueDogScienceBudget::" + case + "." + field)
            for field in (
                "windows",
                "packWh",
                "usableWh",
                "deployableWh",
                "subtotalKg",
                "dailyWh",
                "campaignWh",
                "marginWh",
                "daysToReserve",
                "sustainable",
            )
        }
    return {
        "configuration": model.eval("BlueDogScience::mission.identifier"),
        "mission": model.eval("BlueDogScience::mission.outcome"),
        "status": "Planning assumptions only. No field acceptance or departure authority.",
        "runtime": REVISION,
        "sources": {
            Path(name).relative_to(ROOT).as_posix(): hashlib.sha256(
                source.encode("utf-8")
            ).hexdigest()
            for name, source in model_snapshot(model)
        },
        "cases": cases,
        "verification_plan": coverage,
    }


def main():
    """Write the SC-01 report to build/analysis and print a short summary."""
    data = report()
    output = ROOT / "build/analysis/SC-01/mission.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(data["configuration"], data["mission"])
    print(data["status"])
    for label, case in data["cases"].items():
        print(
            f"{label}  {case['subtotalKg']:.3f} kg partial mass  {case['dailyWh']:.2f} Wh/day  {case['daysToReserve']:.2f} days to reserve"
        )
    print(len(data["verification_plan"]), "planned objectives")
    print(output.relative_to(ROOT))
