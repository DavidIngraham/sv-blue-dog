"""Apply the reviewed test-ownership layout without importing or executing tests.

This one-shot editing operation uses Python's AST only to locate authored Python
definitions. It records every original file, deletion and destination before
writing. It performs no pytest collection, native execution or preparation.
"""

import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RECEIPT = ROOT / "reviews/test-separation/python-dispositions.json"

DELETE = {
    "test_location_traffic": None,
    "test_interface_contracts": None,
    "test_analysis_credibility": [
        "test_use_limitations_are_published_as_native_content"
    ],
    "test_architecture_quality": [
        "test_rendered_architecture_tables_identify_both_sides"
    ],
    "test_behavior_contracts": [
        "test_removing_durability_barrier_changes_the_native_outcome",
        "test_native_gate_parameters_are_required",
        "test_native_recovery_graph_acknowledges_storage_before_actuation",
    ],
    "test_candidate_energy_budget": [
        "test_candidate_budget_is_the_primary_published_budget"
    ],
    "test_coupled_operation": [
        "test_finite_search_keeps_peak_but_removes_daily_energy_constraints"
    ],
    "test_coupled_sizing": ["test_mass_reference_provenance"],
    "test_decision_management": [
        "test_retained_basis_state_is_checked_without_reclassifying_its_content"
    ],
    "test_mission_logic": [
        "test_model_policy_change_changes_simulator_behavior",
        "test_event_qualification_persists_in_native_adapter_outside_engine",
    ],
    "test_maneuver_transport": ["test_native_guard_mutation_reaches_adapter"],
    "test_command_transport": ["test_native_objective_detects_removed_heading_guard"],
    "test_shared_analysis_namespace": [
        "test_calculations_and_domain_schemas_have_distinct_owners"
    ],
    "test_verification_evidence": [
        "test_removing_uncertainty_precondition_changes_native_eligibility"
    ],
    "test_weather": ["test_profiles_keep_safety_constraints_and_report_east"],
    "test_wind_sensing": ["test_wind_thread_reaches_current_mission_root"],
}

PUBLISHING = set(
    "aerodynamic_figures candidate_energy_budget course_map design_explorer development_risks documentation failure_companion geometry_export inline_views perception relationship_semantics reliability requirements risk_cube wind_sensing".split()
)
EVIDENCE = set(
    "archive_observation_transport current_sizing navigation_campaign navigation_integration projection_sections recorded_evidence wing_analysis".split()
)
ANALYSIS = set(
    "concept_mission continuation coupled_evidence coupled_operation coupled_sizing course design_frontier finite_sections hull_resistance hydrostatics routing surface_environment trajectories wave_performance weather wing_heel".split()
)

SPLIT = {
    "test_requirements": [
        "test_native_validation",
        "test_challenge_is_standalone",
        "test_standalone_challenge_rejects_a_boat_dependency",
    ],
    "test_namespace_structure": [
        "test_source_packages_are_unique_and_reasonably_sized"
    ],
    "test_verification_evidence": [
        "test_configured_verification_executions_preserve_declared_native_verdicts"
    ],
    "test_marine_libraries": ["test_libraries_validate_without_blue_dog"],
    "test_shared_analysis_namespace": [
        "test_calculation_libraries_execute_without_blue_dog"
    ],
}


def span(node):
    """Include decorators with the definition being moved or removed."""
    return min(
        [node.lineno, *(d.lineno for d in getattr(node, "decorator_list", []))]
    ) - 1, node.end_lineno


def edit():
    """Write an explicit ownership manifest and apply only its named source edits."""
    if RECEIPT.exists():
        raise SystemExit(
            "The one-shot pass was already applied; edit its result directly."
        )
    files = sorted((ROOT / "tests").glob("test_*.py"))
    original = {
        p.relative_to(ROOT).as_posix(): p.read_text(encoding="utf-8") for p in files
    }
    records = {}
    changes = {}
    model_chunks = []
    for p in files:
        key = p.relative_to(ROOT).as_posix()
        text = original[key]
        lines = text.splitlines(keepends=True)
        tree = ast.parse(text)
        definitions = [
            n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))
        ]
        deleted = (
            {n.name for n in definitions}
            if p.stem in DELETE and DELETE[p.stem] is None
            else set(DELETE.get(p.stem, []))
        )
        extracted = set(SPLIT.get(p.stem, []))
        removals = []
        for n in definitions:
            if n.name in deleted | extracted:
                first, last = span(n)
                removals.append((first, last))
                if n.name in extracted:
                    model_chunks.append("".join(lines[first:last]))
        if not deleted | extracted <= {n.name for n in definitions}:
            raise ValueError("Named editing target is absent: " + key)
        for first, last in sorted(removals, reverse=True):
            del lines[first:last]
        short = p.stem.removeprefix("test_")
        category = (
            "publishing"
            if short in PUBLISHING
            else "evidence"
            if short in EVIDENCE
            else "analysis"
            if short in ANALYSIS
            else "runtime"
        )
        dest = (
            "tests/model/test_execution.py"
            if short == "model_regressions"
            else f"tests/tooling/{category}/{p.name}"
        )
        if p.stem in DELETE and DELETE[p.stem] is None:
            dest = None
        if dest:
            changes[dest] = "".join(lines)
        records[key] = {
            "destination": dest,
            "category": "model" if short == "model_regressions" else category,
            "deletedDefinitions": sorted(deleted),
            "movedModelDefinitions": sorted(extracted),
            "retainedDefinitions": [
                n.name for n in definitions if n.name not in deleted | extracted
            ],
            "reason": "Model execution delegates objectives and verdicts to OpenSysML."
            if short == "model_regressions"
            else "Tooling contract: transport, external numerical implementation, publication, provenance or orchestration. Engineering acceptance stays in the model.",
            "deletionReason": "Duplicates model identities, topology, policy, fixed engineering outcomes or incidental publication text; no independent tooling contract."
            if deleted
            else None,
        }
    structure_header = '''"""Native consistency, configuration and source-organization checks.

These checks execute authoritative model contracts; they do not prescribe a
second catalog of design values, relationships or expected engineering results.
"""

import json
import pytest
from opensysml.errors import ModelError
from tests.native_cases import native
from tests.native_diagnostics import assert_model_diagnostics
from tools.boat_analysis.model.runtime import ROOT, load_model, model_files, parse_model, validate

'''
    changes["tests/model/test_structure.py"] = structure_header + "\n\n".join(
        model_chunks
    )
    RECEIPT.parent.mkdir(parents=True, exist_ok=True)
    (ROOT / "build/analysis/test-separation-originals.json").write_text(
        json.dumps(original, indent=2) + "\n", encoding="utf-8"
    )
    RECEIPT.write_text(
        json.dumps(
            {"status": "editing only; no tests or collection run", "files": records},
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    for name, text in changes.items():
        target = ROOT / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    for p in files:
        p.unlink()
    for directory in [
        "tests/model",
        "tests/tooling",
        "tests/tooling/runtime",
        "tests/tooling/analysis",
        "tests/tooling/publishing",
        "tests/tooling/evidence",
    ]:
        (ROOT / directory / "__init__.py").write_text(
            '"""Tests grouped by ownership."""\n', encoding="utf-8"
        )
    print(
        f"Edited {len(files)} modules; moved model checks and recorded explicit deletions. No tests executed."
    )


if __name__ == "__main__":
    edit()
