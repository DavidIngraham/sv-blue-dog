"""Execute model-authored benchmarks of external analysis implementations.

These are tooling checks, not evidence that the current vessel meets requirements.
The native case supplies the fixture and objective; Python only invokes OpenSysML.
"""

import pytest
from tests.native_regressions import discover_cases, execute_case
from tests.native_provenance import native_run_provenance  # noqa: F401
from tools.boat_analysis.model.runtime import load_model

pytestmark = pytest.mark.integration


def pytest_generate_tests(metafunc):
    """Discover only external implementation benchmarks for this suite."""
    if "case" not in metafunc.fixturenames:
        return
    if "not integration" in metafunc.config.option.markexpr:
        metafunc.parametrize("case", [None], ids=["native-execution-excluded"])
        return
    cases = discover_cases(load_model(), suite="tooling")
    metafunc.parametrize("case", cases, ids=[row.element.id for row in cases])


def test_native_tool_benchmark(case):
    """Retain native verdicts and reject incomplete execution."""
    execute_case(load_model(), case)
