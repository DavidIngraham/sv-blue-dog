"""Exercise native methane trace checks against broken evidence and product links."""

import pytest

from tests.native_edits import delete_symbols, replace_unique
from tools.boat_analysis.model.runtime import parse_model


@pytest.mark.parametrize("mutation", ["missing-paper", "wrong-product-kind"])
def test_methane_concept_checks_reject_broken_basis(model_sources, mutation):
    """An unsupported mapper or a context question cannot stand in for a datum."""
    if mutation == "missing-paper":
        sources = delete_symbols(
            model_sources, "BlueDogMethaneMonitoring::mapperEvidence"
        )
        column = "Evidence source"
    else:
        sources = replace_unique(
            model_sources,
            "dependency mapperProduct from dissolvedMapper to BlueDogMethaneScience::dissolvedMethane;",
            "dependency mapperProduct from dissolvedMapper to BlueDogMethaneScience::questions;",
        )
        column = "Data product"
    model = parse_model(sources, strict=True)
    table = model.run_document_query("BlueDogMethaneQueries::ConceptChecks")
    index = table.columns.index(column)
    row = next(
        r for r in table if r.element.id == "BlueDogMethaneMonitoring::dissolvedMapper"
    )
    assert tuple(row.cells[index]) == (False,)
