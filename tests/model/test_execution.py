"""Execute individually discovered, model-owned engineering regression cases.

SysML owns engineering objectives and production assessment bindings.
This runner only checks native execution completeness and objective verdicts.
It does not interpret engineering outputs or supply design/acceptance defaults.
"""

import pytest
from tests.native_regressions import discover_cases, execute_case
from tests.native_provenance import native_run_provenance  # noqa: F401

from tools.boat_analysis.model.runtime import load_model

pytestmark = pytest.mark.integration


def pytest_generate_tests(metafunc):
    """Discover native cases once per collection and preserve their identities."""
    if "case" not in metafunc.fixturenames:
        return
    if "not integration" in metafunc.config.option.markexpr:
        metafunc.parametrize("case", [None], ids=["native-execution-excluded"])
        return
    cases = discover_cases(load_model(), suite="model")
    metafunc.parametrize("case", cases, ids=[row.element.id for row in cases])


def test_model_regression(case):
    """Report one result for each model-owned regression case."""
    execute_case(load_model(), case)
