"""Retire the historical Python oracle after native replacements pass.

Keep original fingerprints and explicit native mappings. The two mixed report
tests retain only API/serialization checks; existing mutation checks remain
Python source-edit boundaries, with unchanged engineering policy in the model.
"""

import ast
import json
import xml.etree.ElementTree as ET

from inventory import ROOT, LEDGER, scan

PREFIX = "BlueDogRegressionManagement::"
CONFIG_FILE = "tests/test_configuration_budgets.py"
SAFETY_FILE = "tests/test_safety_reliability.py"
HISTORY = (
    CONFIG_FILE + "::test_historical_bingen_and_440wh_replay_are_different_subjects"
)
MAPPINGS = {
    CONFIG_FILE
    + "::test_all_top_level_design_parameter_parts_have_context_and_no_acceptance": (
        "contextChecks",
        "subjectChecks",
        "requiredContexts",
        "installationChecks",
        "scopeChecks",
        "configurationScope",
        "installationEvidenceOpen",
        "accountingReadiness",
    ),
    HISTORY: ("subjectChecks", "historicalSubjects", "historicalEnergy"),
    SAFETY_FILE
    + "::test_initial_hazards_have_controls_plans_and_critical_contributors": (
        "hazardChecks",
        "supportChecks",
        "criticalCoverageChecks",
        "hazardEvidenceOpen",
        "hazardReadiness",
        "failureReadiness",
    ),
}


def main():
    """Require successful replacement and mutation checks before closing gaps."""
    receipt = ET.parse(ROOT / "build/analysis/test-ownership-focused69.xml")
    assert not receipt.findall(".//failure") and not receipt.findall(".//error")
    passed = {
        node.attrib["name"][len("test_model_regression[") : -1]
        for node in receipt.findall(".//testcase")
        if node.attrib["name"].startswith("test_model_regression[") and not list(node)
    }
    assert all(PREFIX + name in passed for names in MAPPINGS.values() for name in names)
    before = scan()
    original = json.loads((ROOT / "build/analysis/management-before.json").read_text())
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    path = ROOT / CONFIG_FILE
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)
    node = next(
        n
        for n in ast.parse(text).body
        if isinstance(n, ast.FunctionDef) and n.name == HISTORY.split("::")[1]
    )
    assert not node.decorator_list
    del lines[node.lineno - 1 : node.end_lineno]
    path.write_text("".join(lines), encoding="utf-8")
    current = scan()
    changes = {}
    for identity, record in current.items():
        if not identity.startswith((CONFIG_FILE + "::", SAFETY_FILE + "::")):
            continue
        previous = ledger[identity].copy()
        if previous["sha256"] == record["sha256"]:
            continue
        if identity in MAPPINGS:
            ledger[identity] = dict(
                sha256=record["sha256"],
                disposition="retain",
                reason="Native cases own engineering scope, identities, readiness and missing-evidence expectations. Python compares native query/analysis results with the serialized report and checks report inventory consistency; no independent engineering verdict remains.",
                nativeCases=[PREFIX + name for name in MAPPINGS[identity]],
                previousSha256=original[identity]["sha256"],
            )
        else:
            assert previous["disposition"] in ("retain", "native-orchestration"), (
                identity
            )
            ledger[identity]["sha256"] = record["sha256"]
            ledger[identity]["documentationReview"] = (
                "Added interface docstring; retained source-mutation, fixture or publication boundary behavior."
            )
        changes[identity] = dict(previous=previous, current=ledger[identity])
    ledger[HISTORY] = dict(
        sha256=original[HISTORY]["sha256"],
        disposition="migrated",
        reason="Historical represented subjects and independent 440 Wh/Bingen expectations execute natively; the duplicate Python oracle is removed.",
        nativeCases=[PREFIX + name for name in MAPPINGS[HISTORY]],
        retiredSha256=before[HISTORY]["sha256"],
    )
    LEDGER.write_text(json.dumps(ledger, indent=2) + "\n", encoding="utf-8")
    result = dict(
        retired={HISTORY: before[HISTORY]},
        simplified=list(k for k in MAPPINGS if k != HISTORY),
        nativeCases=sorted(passed),
        reviewedChanges=changes,
    )
    (ROOT / "build/analysis/management-disposition-review.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    print(
        "Retired one engineering oracle, simplified two report checks; reviewed",
        len(changes),
        "changed definitions.",
    )


if __name__ == "__main__":
    main()
