"""Retire replaced Python scenarios only after native replacement validation.

Read JUnit receipts and preserve original definition fingerprints and native
replacement identities. Python AST ranges locate only Python definitions; SysML
identities come from actual pytest collection in the native-case receipts.
"""

import ast
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from inventory import ROOT, scan


def main():
    """Require successful replacements, then remove six superseded functions."""
    latest = ET.parse(ROOT / "build/analysis/test-ownership-focused66.xml")
    assert not latest.findall(".//failure") and not latest.findall(".//error")
    passed = set()
    for name in ("65", "66"):
        receipt = ET.parse(ROOT / f"build/analysis/test-ownership-focused{name}.xml")
        for case in receipt.findall(".//testcase"):
            label = case.attrib["name"]
            if label.startswith("test_model_regression[") and not list(case):
                passed.add(label[len("test_model_regression[") : -1])

    def cases(root, prefixes):
        found = sorted(
            identity
            for identity in passed
            if identity.startswith(root + "::")
            and identity.split("::")[-1].startswith(prefixes)
        )
        assert found
        return found

    relationships = "BlueDogRegressionRelationships"
    plans = "BlueDogRegressionVerificationPlans"
    removed = {
        "tests/test_relationship_semantics.py::test_formal_refinements_are_distinct_from_design_dependencies": cases(
            relationships, ("refinement", "dependency", "studyNotRefinement")
        ),
        "tests/test_oosem_audit.py::test_challenge_dependencies_stay_independent_and_blue_dog_adopts_them": cases(
            relationships, ("challenge",)
        ),
        "tests/test_verification_evidence.py::test_method_choices_distinguish_inspection_analysis_and_user_demonstration": cases(
            plans, ("method",)
        ),
        "tests/test_verification_evidence.py::test_numerical_eligibility_never_changes_planned_verdicts": cases(
            plans, ("eligibility", "plannedVerdicts")
        ),
        "tests/test_requirements.py::test_planned_verification_cannot_report_a_pass": cases(
            plans, ("execute",)
        ),
        "tests/test_requirements.py::test_mission_drivers_do_not_entail_owner_constraints": cases(
            relationships,
            (
                "ownerConstraint",
                "dependencytransportability",
                "dependencydesktopManufacture",
                "dependencyserviceability",
                "dependencyendurance",
                "enduranceNotOcean",
                "noDerivationsailingMission",
                "noDerivationoceanEnergy",
            ),
        ),
    }
    current = scan()
    receipt = {
        key: {**current[key], "nativeCases": values} for key, values in removed.items()
    }
    for relative in sorted({key.split("::")[0] for key in removed}):
        path = ROOT / relative
        source = path.read_text(encoding="utf-8")
        lines = source.splitlines(keepends=True)
        spans = []
        for node in ast.parse(source).body:
            if (
                isinstance(node, ast.FunctionDef)
                and relative + "::" + node.name in removed
            ):
                start = (
                    min(node.lineno, *(d.lineno for d in node.decorator_list))
                    if node.decorator_list
                    else node.lineno
                )
                spans.append((start - 1, node.end_lineno))
        for start, end in sorted(spans, reverse=True):
            del lines[start:end]
        path.write_text("".join(lines), encoding="utf-8")
    destination = ROOT / "build/analysis/structure-test-retirement.json"
    destination.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(
        "Retired",
        len(receipt),
        "Python definitions;",
        sum(row["lines"] for row in receipt.values()),
        "definition lines",
    )


if __name__ == "__main__":
    main()
