"""Render model-owned perception findings without copied design values."""


def test_reports_publish_model_ranges_and_provisional_stack_energy(
    native_model, tmp_path
):
    """Render the actual article and compare displayed values with native outputs."""
    from tools.boat_analysis.model.runtime import ROOT
    from tools.publishing.build import materialize, scoped_blocks
    from tools.publishing.views import render_blocks

    source = (ROOT / "docs/archive/encounter-feasibility.md").read_text(
        encoding="utf-8"
    )
    text = materialize(source, render_blocks(scoped_blocks(source), tmp_path))
    assert "Closing distance and maneuver allowance" in text
    for name in ("baselineM", "slowerM"):
        value = native_model.eval(
            "BlueDogAnalysisEncounterFeasibility::target3." + name
        )
        assert f"{float(value):g}" in text
    label = native_model.eval("BlueDogAnalysisEncounterFeasibility::stack4.label")
    assert label in text
    assert "sysml-report" not in text and "STUDY_RESULTS" not in text
