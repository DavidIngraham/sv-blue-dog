"""Execute the model-owned validation cases for the science study set."""

from tests.native_regressions import discover_cases, execute_case


def test_study_contracts(native_model):
    """Require each annotated native objective to evaluate as declared."""
    for row in discover_cases(native_model, suite="model"):
        execute_case(native_model, row)
