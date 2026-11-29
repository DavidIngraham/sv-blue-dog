"""Inventory test source and reviewed migration families without collecting pytest.

Only Python syntax is inspected. Counts are source indicators, not estimates of
duplication, test execution counts, coverage, or engineering acceptance. A new
test module must be assigned a review family before regenerating the inventory.
"""

import ast
from collections import Counter
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FAMILIES = {
    "Native semantic audits": """analysis_credibility architecture_quality
        configuration_budgets decision_management namespace_structure oosem_audit
        requirement_quality safety_reliability verification_evidence""".split(),
    "CLI and value decoding": """appendage_credibility challenge_baseline energy
        passage_exposure recovery_trade reliability sail_trade sailing_performance
        srr_basis weather""".split(),
    "Publication and semantic inventories": """aerodynamic_figures course_map
        design_explorer development_risks documentation inline_views
        relationship_semantics requirements risk_cube wind_sensing""".split(),
    "Behavior and requirement scenarios": """behavior_contracts class_specific_detection
        course course_recovery encounter_continuation encounter_envelope
        executable_requirements interface_contracts location_traffic maneuver_dynamics
        mission_execution mission_logic navigation_integration perception routing
        structural_acceptance trajectories""".split(),
    "Numerical methods and independent checks": """concept_mission continuation
        coupled_operation coupled_sizing design_frontier finite_sections geometry_export
        hull_resistance hydrostatics integrated_candidate marine_libraries
        surface_environment wave_performance wing_heel""".split(),
    "Evidence and configuration": """acoustic_equipment candidate_energy_budget
        coupled_evidence current_sizing named_configuration navigation_campaign
        recorded_evidence srr_current wing_analysis""".split(),
    "Runtime and integration contracts": """avoidance_failures declarative_studies
        design_boundary failure_companion model_contracts native_kernel
        projection_sections protocol_values search_discovery shared_analysis_namespace
        study_cli testing typed_operating upstream_client""".split(),
}
NOTES = {
    "Native semantic audits": "Keep mutation controls; replace duplicated rules selectively; remove count-based completeness.",
    "CLI and value decoding": "Use typed calls and isolated native edits; keep boundary cases and justified independent arithmetic.",
    "Publication and semantic inventories": "Query native identities for semantics; keep separate rendered-output checks.",
    "Behavior and requirement scenarios": "Keep explicit expected outcomes, missing inputs, event order and persistence; consolidate data only.",
    "Numerical methods and independent checks": "Keep independent oracles, convergence and parity; distinguish fixtures from current design inputs.",
    "Evidence and configuration": "Preserve frozen evidence; replace current policy recomputation and incidental counts selectively.",
    "Runtime and integration contracts": "Keep adapter, provenance, cache, serialization and failure-path tests; reuse the existing native loader.",
    "Reusable packages and example": "Keep portable ABI, discovery, dataclass and installed-example checks.",
    "Navigation rule experiment": "Keep native rule cases and transport/composition checks; do not derive expected decisions from the tested rules.",
}
FINDINGS = {
    "requirements": "F1,F2",
    "relationship_semantics": "F2",
    "wind_sensing": "F2",
    "current_sizing": "F5",
    "configuration_budgets": "F4",
    "executable_requirements": "F6",
    "energy": "F3,F7",
    "sailing_performance": "F3,F7",
    "reliability": "F3",
    "recovery_trade": "F3",
    "srr_basis": "F3,F7",
    "weather": "F3,F8",
    "named_configuration": "F8",
    "mission_logic": "F8",
    "upstream_client": "F9",
}


def main():
    """Write a complete module census and per-file navigation table."""
    paths = sorted(
        {
            *ROOT.glob("tests/test_*.py"),
            *ROOT.glob("packages/*/tests/test_*.py"),
            *ROOT.glob("experiments/*/test_*.py"),
            *ROOT.glob("examples/*/tests/test_*.py"),
        }
    )
    classification = {
        name: family for family, names in FAMILIES.items() for name in names
    }
    rows = []
    for path in paths:
        name = path.stem.removeprefix("test_")
        relative = path.relative_to(ROOT).as_posix()
        if relative.startswith(("packages/", "examples/")):
            family = "Reusable packages and example"
        elif relative.startswith("experiments/"):
            family = "Navigation rule experiment"
        else:
            family = classification[name]
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        functions = [
            n
            for n in ast.walk(tree)
            if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")
        ]
        calls = Counter(
            ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n, ast.Call)
        )
        rows.append(
            dict(
                path=relative,
                family=family,
                lines=len(source.splitlines()),
                testFunctions=len(functions),
                findings=FINDINGS.get(name, ""),
                sha256=hashlib.sha256(source.encode()).hexdigest(),
                functions=[dict(name=n.name, line=n.lineno) for n in functions],
                calls=dict(sorted(calls.items())),
            )
        )
    data = dict(
        date="2026-11-27",
        modules=len(rows),
        testFunctions=sum(r["testFunctions"] for r in rows),
        sourceLines=sum(r["lines"] for r in rows),
        families=dict(Counter(r["family"] for r in rows)),
        files=rows,
    )
    output = Path(__file__).parent
    (output / "inventory.json").write_text(json.dumps(data, indent=2) + "\n")
    lines = [
        "# Test module inventory",
        "",
        f"{data['modules']} modules, {data['testFunctions']} test functions, "
        f"{data['sourceLines']} lines. Parameterized pytest items are not counted.",
        "",
        "This is a full source census with file-level triage. Finding IDs refer to "
        "[the audit](README.md); absence of an ID is not a claim that every assertion is ideal.",
        "",
    ]
    for family in NOTES:
        lines += [
            "## " + family,
            "",
            NOTES[family],
            "",
            "| Module | Tests | Lines | Detailed findings |",
            "| --- | ---: | ---: | --- |",
        ]
        for row in rows:
            if row["family"] == family:
                lines.append(
                    f"| [{row['path']}](../../{row['path']}) | "
                    f"{row['testFunctions']} | {row['lines']} | {row['findings']} |"
                )
        lines.append("")
    (output / "inventory.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({k: v for k, v in data.items() if k != "files"}, indent=2))


if __name__ == "__main__":
    main()
