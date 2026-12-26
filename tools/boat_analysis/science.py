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


def science_files(manifest=MANIFEST):
    """Resolve the explicit SC-01 source set. Fail closed on archived or missing inputs."""
    root = (ROOT / "models").resolve()
    names = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(names, list) or not names:
        raise ValueError("Empty SC-01 source list")
    paths = []
    for name in names:
        path = (root / name).resolve()
        if (
            not path.is_relative_to(root)
            or path.is_relative_to(root / "archive")
            or path.suffix != ".sysml"
            or not path.is_file()
            or path in paths
        ):
            raise ValueError(f"Invalid SC-01 source: {name}")
        paths.append(path)
    if set((root / "science").rglob("*.sysml")) - set(paths):
        raise ValueError("Unregistered science source")
    return tuple(paths)


def science_model():
    """Load only approved science sources and stock dependencies using pinned OpenSysML."""
    return load_model(science_files())


def passage_cases(model):
    """Read native passage cases. Preserve blocked legs as unavailable, never as zero cost."""
    rows = {}
    for row in model.run_document_query("BlueDogSciencePassage::Trials"):
        name = row.element.id.rsplit("::", 1)[-1]
        if name in rows or not all(row.cells):
            raise ValueError("Incomplete or repeated passage case")
        label, out, home, travel, slack, fits, slot = (cell[0] for cell in row.cells)
        rows[name] = dict(
            label=label,
            outHours=out if out >= 0 else None,
            returnHours=home if home >= 0 else None,
            travelWh=travel if travel >= 0 else None,
            slackWh=slack if travel >= 0 else None,
            fits=fits,
            firstSlotReachable=slot,
        )
    if not rows:
        raise ValueError("No self-deployment cases")
    return rows


def self_deployment():
    """Write the source-stamped campaign report and print its native passage table."""
    main()
    print(science_model().render_document("BlueDogSciencePassage::Comparison"))
    print(
        "-1 on a blocked leg indicates unavailable time or energy. No departure authority."
    )


def missed_windows(model, credits):
    """Count the longest run of uncredited scheduled windows including both ends.

    Pass one final disposition per planned slot in schedule order. Use the
    native CreditLabWindow decision for fitted laboratories.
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


def implementation_map():
    """Load repository bindings keyed by the owning native check or trial role."""
    return json.loads(Path(__file__).with_name("implementations.json").read_bytes())


def verification_plan(model, bindings=None):
    """Attach native command checks to their SC-01 objectives, without adding new IDs.

    Each scoped obligation must subset one registered requirement, retain its
    definition, and have an owner and a test typed by that same parent's procedure.
    These are planned checks. The paths locate implementations and exercises,
    without implying successful execution or acceptance.
    """
    bindings = dict(implementation_map()["commands"] if bindings is None else bindings)
    coverage = {}
    for row in model.run_document_query("BlueDogScienceRequirements::Coverage"):
        identity, checks, owners = row.cells
        if not identity or identity[0] in coverage or not checks or not owners:
            raise ValueError(f"Duplicate or incomplete requirement row for {identity}")
        coverage[identity[0]] = {
            "procedures": [c.id for c in checks],
            "allocations": [p.id for p in owners],
        }
    if not coverage:
        raise ValueError("Empty SC-01 register")
    checks = {
        row.element.id: row.cells
        for row in model.run_document_query("BlueDogCommandBoundary::Procedures")
    }
    if not checks:
        raise ValueError("Empty command verification plan")
    for row in model.run_document_query("BlueDogCommandBoundary::Coverage"):
        scope = row.element.id
        parent, check, procedure, owner = row.cells
        if any(len(cell) != 1 for cell in row.cells):
            raise ValueError(f"Incomplete or ambiguous command scope {scope}")
        authority = parent[0].id
        plan = coverage.get(authority)
        if (
            not plan
            or procedure[0].id not in plan["procedures"]
            or model.get(scope).type_facts.resolved_id
            != model.get(authority).type_facts.resolved_id
        ):
            raise ValueError(f"Misbound command scope {scope} under {authority}")
        exercise = checks.pop(check[0].id, ())
        if not exercise or not all(exercise):
            raise ValueError(f"Missing command procedure for {scope}")
        paths = bindings.pop(check[0].id, {})
        for key in ("implementation", "exercise"):
            path = (ROOT / paths.get(key, "")).resolve()
            if not path.is_relative_to(ROOT) or not path.is_file():
                raise ValueError(f"Missing {key} for {scope}")
        plan.setdefault("scopes", {})[scope] = {
            "allocation": owner[0].id,
            "check": check[0].id,
            "procedure": procedure[0].id,
            "implementation": paths["implementation"],
            "exercise": paths["exercise"],
        }
    if bindings:
        raise ValueError(f"Unknown command bindings: {sorted(bindings)}")
    if checks:
        raise ValueError(f"Unbound command procedures: {sorted(checks)}")
    return coverage


def report():
    """Return traceable planning cases. Missing allocations or objectives fail the run."""
    model = science_model()
    coverage = verification_plan(model)
    labs = {}
    for row in model.run_document_query("BlueDogWetLabs::Options"):
        identity, product, method, reference = row.cells
        if not all(row.cells) or identity[0] in labs:
            raise ValueError("Incomplete or duplicate wet-lab profile")
        labs[identity[0]] = {
            "product": product[0],
            "method": method[0],
            "reference": reference[0],
        }
    if not labs:
        raise ValueError("Empty wet-lab catalogue")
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
                "chassisKg",
                "beforeSkinKg",
                "pumpReserveKg",
                "futureBeforeSkinKg",
                "dailyWh",
                "campaignWh",
                "marginWh",
                "daysToReserve",
                "sustainable",
            )
        }
    return {
        "configuration": model.eval("BlueDogScience::mission.identifier"),
        "maximumOverallLengthM": float(
            model.eval("BlueDogScienceRequirements::maximumOverallLengthM")
        ),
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
        "self_deployment": passage_cases(model),
        "candidate_labs": labs,
        "trial_allowance": {
            "installedKg": model.eval("BlueDogScienceBudget::inputs.instrumentKg"),
            "packWhPerDay": model.eval("BlueDogScienceBudget::labAllowanceWhPerDay"),
        },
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
            f"{label}  {case['subtotalKg']:.3f} kg equipment  {case['beforeSkinKg']:.3f} kg before skin  {case['dailyWh']:.2f} Wh/day  {case['daysToReserve']:.2f} days to reserve"
        )
    print("Candidate wet labs", ", ".join(data["candidate_labs"]))
    print(len(data["verification_plan"]), "planned objectives")
    print(output.relative_to(ROOT))
