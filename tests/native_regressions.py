"""Native regression transport and completeness checks, without engineering policy."""

from opensysml.errors import AnalysisRunError

QUERY = "BlueDogRegression::Cases"


def discover_cases(model, *, suite=None):
    """Collect every annotated case, rejecting an empty or ambiguous inventory."""
    packages = [
        package.id
        for root in model.roots
        for package in root.children()
        if package.kind == "package"
    ]
    cases = list(model.run_document_query(QUERY, bindings={"packageNames": packages}))
    assert cases, "Native regression inventory is empty"
    identities = [row.element.id for row in cases]
    assert len(cases) == len(set(identities)), (
        "Native regression identities are duplicated"
    )
    for case in cases:
        assert case.element.type in (
            "AnalysisCaseUsage",
            "RequirementUsage",
            "CalculationDefinition",
        ), case
    for case in cases:
        assert len(case.cells) == 6 and len(case.cells[5]) == 1, case
        assert case.cells[5][0] in {"model", "tooling"}, case
    if suite is not None:
        assert suite in {"model", "tooling"}, suite
        cases = [case for case in cases if case.cells[5][0] == suite]
        assert cases, f"Native {suite} inventory is empty"
    return sorted(cases, key=lambda row: row.element.id)


def execute_case(model, case):
    """Require evaluated native objectives; an empty or partial run cannot pass."""
    assert len(case.cells) == 6 and all(len(cell) == 1 for cell in case.cells), case
    evaluated, holds, expected_error, purpose, needs_context, suite = [
        cell[0] for cell in case.cells
    ]
    assert type(evaluated) is bool and type(holds) is bool and purpose, case
    assert type(needs_context) is bool, case
    arguments = {}
    if needs_context:
        from tools.boat_analysis.model.external_tools import execution_arguments

        arguments = {"named_arguments": execution_arguments(model)}
    if case.element.type == "CalculationDefinition":
        # The upstream API requires a Query specialization. It owns relationship
        # traversal, expression evaluation and typed cells; no Python policy.
        assert evaluated and holds and not expected_error and not needs_context, case
        result = model.run_document_query(case.element.id)
        assert result.columns and result.rows, (
            f"{case.element.id}: no query objectives evaluated"
        )
        for row in result.rows:
            assert len(row.cells) == len(result.columns), row
            assert all(
                len(cell) == 1 and type(cell[0]) is bool for cell in row.cells
            ), row
            assert all(cell[0] for cell in row.cells), row
    elif case.element.type == "RequirementUsage":
        assert not needs_context, case
        result = model.verify_requirement(case.element.id)
        assert result.evaluated is evaluated, result
        if evaluated:
            assert result.holds is holds, result
        else:
            assert expected_error and expected_error in result.error, result
    else:
        assert case.element.type == "AnalysisCaseUsage", case
        if not evaluated:
            assert expected_error and not holds, case
            # Native output failures can raise, while an undetermined objective
            # can return an ordinary result with an unevaluated verdict.
            transport_error = ""
            try:
                result = model.run_analysis(case.element.id, **arguments)
            except AnalysisRunError as failure:
                result = failure.result
                transport_error = str(failure)
            assert result.verdicts and not result.satisfied, result
            failures = [v for v in result.verdicts if not v.evaluated]
            assert failures, result
            errors = "\n".join([transport_error, *(v.error for v in failures)])
            assert expected_error in errors, result
            return
        assert holds and not expected_error, case
        result = model.run_analysis(case.element.id, **arguments)
        assert result.verdicts, f"{case.element.id}: no objectives evaluated"
        assert all(v.evaluated for v in result.verdicts), result
        assert result.satisfied, result


def discover_fixtures(model):
    """Discover input variants for adapter comparisons, without executing objectives."""
    packages = [
        package.id
        for root in model.roots
        for package in root.children()
        if package.kind == "package"
    ]
    rows = list(
        model.run_document_query(
            "BlueDogRegression::Fixtures", bindings={"fixturePackages": packages}
        )
    )
    assert rows, "Native transport fixture inventory is empty"
    assert len(rows) == len({row.element.id for row in rows}), (
        "Duplicate fixture identity"
    )
    return sorted(rows, key=lambda row: row.element.id)
