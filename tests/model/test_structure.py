"""Native consistency, configuration and source-organization checks.

These checks execute authoritative model contracts; they do not prescribe a
second catalog of design values, relationships or expected engineering results.
"""

import json
import pytest
from opensysml.errors import ModelError
from tests.native_cases import native
from tests.native_diagnostics import assert_model_diagnostics
from tools.boat_analysis.model.runtime import (
    ROOT,
    load_model,
    model_files,
    parse_model,
    validate,
)


def test_libraries_validate_without_blue_dog():
    files = tuple((ROOT / "models/libraries").rglob("*.sysml"))
    assert validate(files)["status"] == "holds"


def test_source_packages_are_unique_and_reasonably_sized():
    """Enforce the repository's package layout and documented source-size limit."""
    model = load_model()
    roots = dict(zip(model.documents, model.roots, strict=True))
    names = []
    for path in model_files():
        packages = [p for p in roots[str(path)].children() if p.kind == "package"]
        assert len(packages) == 1, path
        names.append(packages[0].id)
        assert len(path.read_text().splitlines()) <= 1000, path
        if path.is_relative_to(ROOT / "models/libraries"):
            assert not packages[0].id.startswith("BlueDog")
    assert len(names) == len(set(names)), "Separate files must not reopen packages"
    assert not (ROOT / "models/blue-dog.sysml").exists()
    for folder in (
        "missions",
        "vehicle/requirements",
        "vehicle/architecture",
        "vehicle/behavior",
        "vehicle/verification",
        "analyses",
        "configurations",
    ):
        assert list((ROOT / "models" / folder).rglob("*.sysml")), folder


def test_native_validation():
    """Require the CLI to report a diagnostically valid complete model."""
    assert_model_diagnostics(json.loads(native("-validate", "-json"))["diagnostics"])


def test_challenge_is_standalone():
    """Load the independent challenge without depending on the vessel model."""
    from tools.boat_analysis.model.runtime import ROOT

    path = ROOT / "models/archive/gorge/gorge-challenge.sysml"
    challenge = parse_model(((str(path), path.read_text()),), strict=True)
    assert challenge.get("GorgeChallenge::transGorgeChallenge") is not None
    assert challenge.get("BlueDog") is None


def test_standalone_challenge_rejects_a_boat_dependency():
    """Introduce an unavailable vessel reference and require native rejection."""
    from tools.boat_analysis.model.runtime import ROOT

    path = ROOT / "models/archive/gorge/gorge-challenge.sysml"
    source = path.read_text()
    probe = "package BoatCouplingProbe { dependency invalid from GorgeChallenge::transGorgeChallenge to BlueDogRequirements::roundTrip; }"
    # This check must fail if a boat reference is introduced without its model.
    with pytest.raises(ModelError) as error:
        parse_model(((str(path), source), ("coupling-probe.sysml", probe)), strict=True)
    assert "BlueDog" in str(error.value)


def test_calculation_libraries_execute_without_blue_dog():
    paths = sorted((ROOT / "models/libraries").rglob("*.sysml"))
    model = parse_model(tuple((str(p), p.read_text()) for p in paths), strict=True)
    integrated = load_model()
    arguments = [
        integrated.eval("BlueDogAnalysisPassageExposure::Contours::" + field + "#(1)")
        for field in ("rate80", "hours")
    ]
    calculation = "ReliabilityCalculations::ConstantHazardSurvival"
    assert (
        model.calc(calculation, arguments=arguments).value
        == integrated.calc(calculation, arguments=arguments).value
    )
    roots = [
        p.id
        for r in model.roots
        for p in r.children()
        if p.kind == "package" and p.id.endswith("Calculations")
    ]
    query = dict(
        scope=roots,
        select=[],
        where={
            "@type": "PrimitiveConstraint",
            "operator": "=",
            "property": "@type",
            "value": ["CalculationDefinition"],
        },
    )
    isolated_ids = {row.id for row in model.query(**query)}
    assert isolated_ids
    assert isolated_ids == {row.id for row in integrated.query(**query)}


def test_configured_verification_executions_preserve_declared_native_verdicts(
    native_model,
):
    """Execute declared plans natively and preserve their typed verdict outputs.

    Discovery uses the model's plan query. No wrapper cases or Python catalog
    prescribe which plans exist or require their verdict to stay inconclusive.
    """
    from tools.boat_analysis.model.runtime import scalar_outputs

    cases = native_model.run_document_query(
        "BlueDogVerificationQueries::PlannedVerdicts"
    )
    assert cases.rows
    for row in cases:
        definition = row.element.id
        (expected,) = row.cells[1]
        result = native_model.run_analysis(definition)
        assert [verdict.kind for verdict in result.verifications] == [
            expected.id.rsplit("::", 1)[-1]
        ]
        outputs = scalar_outputs(native_model, definition, result.outputs)
        assert outputs["verdict"].literal_id == expected.id
