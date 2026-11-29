"""Independent packages retain native ownership, references and execution."""

from tools.boat_analysis.model.runtime import ROOT, load_model, parse_model
from tools.boat_analysis.studies.config import load_study
from tools.boat_analysis.studies.runner import resolve_selector
from tests.native_regressions import discover_cases, execute_case


def test_real_studies_bind_native_elements_in_separate_packages():
    """Resolve declared study selections across independently authored packages."""
    model = load_model()
    for name in ("recovery.yaml", "sail-trade.yaml", "recovery-scenarios.yaml"):
        config = load_study(ROOT / "examples/studies" / name)
        for group in config.groups:
            for identifier in resolve_selector(model, group.select):
                assert identifier.startswith("BlueDogAnalysis")
                assert model.get(identifier).id == identifier
            if group.subject:
                (subject,) = resolve_selector(model, group.subject)
                assert subject.startswith("BlueDogConfiguration")


def test_new_file_is_discovered_without_a_package_list(model_sources):
    """A new source imports existing policy and joins native case discovery."""
    source = """package IndependentExecutionProbe {
        private import BlueDogRegression::*;
        analysis sample {
            metadata regression : Case { purpose = "Cross-file execution probe"; }
            metadata intendedUse : IntendedUse;
            objective expected { require constraint { true } }
        }
    }"""
    model = parse_model(
        (*model_sources, ("independent-execution.sysml", source)), strict=True
    )
    (case,) = [
        c
        for c in discover_cases(model)
        if c.element.id == "IndependentExecutionProbe::sample"
    ]
    execute_case(model, case)
