"""Confirm native HAB evidence-gap checks reject broken scientific trace links."""

import pytest

from tests.native_edits import delete_symbols, replace_unique
from tools.boat_analysis.model.runtime import parse_model


@pytest.mark.parametrize("mutation", ["missing-paper", "wrong-product-kind"])
def test_hab_trace_checks_detect_missing_or_mistyped_basis(model_sources, mutation):
    """A citation or chemical product cannot be replaced by an unrelated element."""
    if mutation == "missing-paper":
        sources = delete_symbols(model_sources, "BlueDogHABGaps::g06paper")
        column = "Evidence source"
    else:
        sources = replace_unique(
            model_sources,
            "dependency g06datum from comparability to BlueDogHABScience::chemistry;",
            "dependency g06datum from comparability to BlueDogHABScience::ecosystem;",
        )
        column = "Data product"
    model = parse_model(sources, strict=True)
    table = model.run_document_query("BlueDogHABQueries::GapTraceChecks")
    index = table.columns.index(column)
    row = next(r for r in table if r.element.id == "BlueDogHABGaps::comparability")
    assert tuple(row.cells[index]) == (False,)
