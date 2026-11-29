"""Named configuration authority, native numerical controls and inspectable execution."""

import json
import pytest

from tools.boat_analysis.evidence.records import validate
from tools.boat_analysis.model.runtime import (
    model_files,
    load_model,
    numerical_value,
    scalar_outputs,
)


@pytest.mark.parametrize(
    "analysis,subject",
    [
        ("Inputs", "BlueDogConfigurationIC01::design"),
        ("SolarInputs", "BlueDogConfigurationIC03::design"),
        ("SolarNoHarvestInputs", "BlueDogConfigurationIC03::design"),
    ],
)
def test_named_design_can_load_without_reading_archived_results(
    monkeypatch, analysis, subject
):
    """Read each model-owned candidate without consulting archived design outputs."""
    from tools.boat_analysis.mission import integrated_sizing

    def forbidden(*args, **kwargs):
        raise AssertionError(
            "Archived output must not supply current design properties"
        )

    monkeypatch.setattr(integrated_sizing, "run_record", forbidden)
    design = integrated_sizing.named_configuration(
        "BlueDogAnalysisIntegratedCandidate::" + analysis
    )[1]
    assert design
    model = load_model()
    assert design == {name: model.eval(subject + "::" + name) for name in design}


def test_changed_shape_cannot_reuse_geometry_projection():
    """The native applicability guard rejects external metrics for another shape."""
    from tests.native_edits import set_values
    from tools.boat_analysis.model.runtime import parse_model

    sources = tuple((str(p), p.read_text(encoding="utf-8")) for p in model_files())
    target = "BlueDogConfigurationIC01::design::length_m"
    changed = set_values(
        sources, {target: str(float(load_model().eval(target)) + 0.01)}
    )
    model = parse_model(changed, strict=True)
    result = model.run_analysis("BlueDogAnalysisConfigurationMass::IC01")
    assert result.verdicts and not result.satisfied


def test_configuration_mutation_changes_native_inputs_and_recovery_result():
    """Preserve a source change through input export and native recovery execution."""
    from tests.native_edits import set_values
    from tools.boat_analysis.model.runtime import parse_model

    before = load_model()
    original = scalar_outputs(
        before,
        "BlueDogAnalysisIntegratedCandidate::IC01RecoveryIllustration",
        before.run_analysis(
            "BlueDogAnalysisIntegratedCandidate::IC01RecoveryIllustration"
        ).outputs,
    )
    sources = tuple((str(p), p.read_text(encoding="utf-8")) for p in model_files())
    changed = set_values(
        sources,
        {
            "BlueDogConfigurationIC01::integration::recoveryBatteryWh": "10",
            "BlueDogConfigurationIC01::design::battery_Wh": "900",
        },
    )
    model = parse_model(changed, strict=True)
    inputs = numerical_value(
        scalar_outputs(
            model,
            "BlueDogAnalysisIntegratedCandidate::Inputs",
            model.run_analysis("BlueDogAnalysisIntegratedCandidate::Inputs").outputs,
        )
    )
    design = dict(zip(inputs["designNames"], inputs["designValues"], strict=True))
    result = model.run_analysis(
        "BlueDogAnalysisIntegratedCandidate::IC01RecoveryIllustration"
    )
    assert design["battery_Wh"] == 900
    outputs = scalar_outputs(
        model,
        "BlueDogAnalysisIntegratedCandidate::IC01RecoveryIllustration",
        result.outputs,
    )
    assert outputs["mainNameplateWh"] == 900
    # This mutation check verifies source-to-runtime propagation. Numerical
    # recovery criteria and reference expectations execute in native cases.
    assert outputs["remainingWh"] != original["remainingWh"]


def test_named_demonstration_links_native_arithmetic_to_recovery_policy(tmp_path):
    """Keep demonstration serialization and native outcomes reproducible."""
    from tools.boat_analysis.mission.demonstration import run, CASES

    output = tmp_path / "demo.json"
    report = run(output)
    assert json.loads(output.read_text()) == report
    validate(report["sourceHashes"])
    assert report["configuration"] == "BlueDogConfigurationIC01::design"
    from tools.boat_analysis.model.install import REVISION

    assert report["runtimeRevision"] == REVISION
    assert set(report["nativeAnalyses"]) == set(CASES)
    repeated = run()
    assert repeated["nativeOutputs"] == report["nativeOutputs"]
    assert repeated["behaviorTraces"] == report["behaviorTraces"]
