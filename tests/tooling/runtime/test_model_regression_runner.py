"""Negative controls for native discovery, execution completeness and sensitivity."""

import pytest

from tests.native_edits import edit_sources, set_values, replace_unique
from tests.native_regressions import discover_cases, execute_case
from tools.boat_analysis.model.runtime import model_files, parse_model

pytestmark = pytest.mark.integration
SCOPE = "BlueDogRegression"


@pytest.fixture(scope="module")
def sources():
    """Load real discovery metadata with synthetic execution controls, without edits."""
    probe = """package RunnerProbe {
        private import BlueDogRegression::Case;
        analysis succeeds {
            metadata regression : Case { purpose = "Runner success control"; }
            attribute accepted : ScalarValues::Boolean = true;
            objective expected { require constraint { accepted } }
        }
        analysis empty {
            metadata regression : Case { purpose = "Runner empty-objective control"; }
            out attribute transported : ScalarValues::Real = 1;
        }
        analysis missing {
            metadata regression : Case {
                purpose = "Runner missing-input control";
                expectedEvaluated = false;
                expectedHolds = false;
                expectedError = "x";
            }
            attribute x : ScalarValues::Real;
            objective expected { require constraint { x > 0 } }
        }
        requirement missingRequirement {
            metadata regression : Case {
                purpose = "Requirement missing-input transport control";
                expectedEvaluated = false;
                expectedHolds = false;
                expectedError = "x";
            }
            attribute x : ScalarValues::Real;
            require constraint { x > 0 }
        }
    }"""
    return (
        *((str(p), p.read_text(encoding="utf-8")) for p in model_files()),
        ("runner-probe.sysml", probe),
    )


def selected(model, identity):
    """Require exactly one native case with the requested identity."""
    return next(c for c in discover_cases(model) if c.element.id == identity)


def test_native_failed_objective_is_rejected(sources):
    """The runner must propagate a native failed verdict from a synthetic case."""
    original = parse_model(sources, strict=True)
    execute_case(original, selected(original, "RunnerProbe::succeeds"))
    changed = set_values(
        sources,
        {"RunnerProbe::succeeds::accepted": "false"},
    )
    model = parse_model(changed, strict=True)
    with pytest.raises(AssertionError):
        execute_case(model, selected(model, "RunnerProbe::succeeds"))


def test_removed_objective_cannot_be_a_successful_regression(sources):
    """Executing a case without its acceptance objective must fail closed."""
    model = parse_model(sources, strict=True)
    with pytest.raises(AssertionError, match="no objectives evaluated"):
        execute_case(model, selected(model, "RunnerProbe::empty"))


@pytest.mark.parametrize(
    "identity",
    [
        "RunnerProbe::missing",
        "RunnerProbe::missingRequirement",
    ],
)
def test_unrelated_failure_cannot_satisfy_expected_missing_input(sources, identity):
    """Missing-input expectations must identify the actual native failure."""
    original = parse_model(sources, strict=True)
    execute_case(original, selected(original, identity))
    changed = set_values(
        sources,
        {identity + "::regression::expectedError": '"unrelated failure"'},
    )
    model = parse_model(changed, strict=True)
    with pytest.raises(AssertionError):
        execute_case(model, selected(model, identity))


@pytest.mark.parametrize("kind", ["analysis", "part"])
def test_new_nested_cases_are_discovered_and_unsupported_kinds_rejected(sources, kind):
    """Discovery must expose new nested cases and reject unsupported execution kinds."""
    owner = SCOPE + "::DiscoveryProbe"

    def extend(editor):
        editor.add_member(SCOPE, "package", "DiscoveryProbe")
        editor.add_member(owner, kind, "sample")
        editor.add_metadata(
            owner + "::sample",
            SCOPE + "::Case",
            name="regression",
            values={"purpose": '"Native discovery control"'},
        )
        if kind == "analysis":
            editor.add_objective(owner + "::sample", "expected")
            editor.add_require_constraint(
                owner + "::sample::expected", "true", name="holds"
            )

    model = parse_model(edit_sources(sources, extend, owner=SCOPE), strict=True)
    if kind == "part":
        with pytest.raises(AssertionError):
            discover_cases(model)
    else:
        execute_case(model, selected(model, SCOPE + "::DiscoveryProbe::sample"))


def test_empty_native_inventory_is_rejected(sources):
    """A valid query returning no cases must never produce a green test run."""

    changed = replace_unique(
        sources,
        "DocumentQueries::Named(qualifiedName = packageNames)",
        'DocumentQueries::Named(qualifiedName = "BlueDog")',
    )
    model = parse_model(changed, strict=True)
    with pytest.raises(AssertionError, match="inventory is empty"):
        discover_cases(model)


@pytest.mark.parametrize(
    "source,columns,passes",
    [
        (
            'Named(qualifiedName = "BlueDog")',
            'Column(name = "Holds", cell = { in row : KerML::Root::Element; true })',
            True,
        ),
        (
            'Named(qualifiedName = "BlueDog")',
            'Column(name = "Holds", cell = { in row : KerML::Root::Element; false })',
            False,
        ),
        (
            'WhereType(source = Named(qualifiedName = "BlueDog"), type = "RequirementUsage")',
            'Column(name = "Holds", cell = { in row : KerML::Root::Element; true })',
            False,
        ),
        ('Named(qualifiedName = "BlueDog")', None, False),
        (
            'Named(qualifiedName = "BlueDog")',
            'Column(name = "Missing", cell = { in row : KerML::Root::Element; row.declaredShortName })',
            False,
        ),
        (
            'Named(qualifiedName = "BlueDog")',
            'Column(name = "Text", cell = { in row : KerML::Root::Element; "true" })',
            False,
        ),
        (
            'Named(qualifiedName = "BlueDog")',
            'Column(name = "Multiple", cell = { in row : KerML::Root::Element; Named(qualifiedName = ("BlueDog", "GorgeChallenge"))->ControlFunctions::collect { in e : KerML::Root::Element; true } })',
            False,
        ),
    ],
    ids=[
        "true",
        "false",
        "empty-rows",
        "empty-columns",
        "missing-cell",
        "text-cell",
        "multiple-values",
    ],
)
def test_query_cases_require_nonempty_singleton_boolean_objectives(
    sources, source, columns, passes
):
    """Only evaluated Boolean query objectives can make structural cases pass."""
    identity = SCOPE + "::QueryProbe"

    def extend(editor):
        expression = (
            source
            if columns is None
            else f"DocumentQueries::Project(source = {source}, columns = ({columns}))"
        )
        editor.add_import(SCOPE, "DocumentQueries::*", visibility="private")
        editor.add_member(
            SCOPE,
            "calc def",
            "QueryProbe",
            specializes="DocumentQueries::Query",
            expression=expression,
        )
        editor.add_metadata(
            identity,
            SCOPE + "::Case",
            name="regression",
            values={"purpose": '"Query execution completeness control"'},
        )

    model = parse_model(edit_sources(sources, extend, owner=SCOPE), strict=True)
    case = selected(model, identity)
    if passes:
        execute_case(model, case)
    else:
        with pytest.raises(AssertionError):
            execute_case(model, case)


def test_calculation_without_query_specialization_cannot_pass(sources):
    """The native query API must reject an ordinary annotated calculation."""
    from opensysml.errors import InvalidRequestError

    identity = SCOPE + "::NotAQuery"

    def extend(editor):
        editor.add_member(SCOPE, "calc def", "NotAQuery", expression="true")
        editor.add_metadata(
            identity,
            SCOPE + "::Case",
            name="regression",
            values={"purpose": '"Query specialization control"'},
        )

    model = parse_model(edit_sources(sources, extend, owner=SCOPE), strict=True)
    with pytest.raises(InvalidRequestError, match="Query"):
        execute_case(model, selected(model, identity))


def test_native_metadata_query_detects_missing_record_basis(sources):
    """The retained model completeness objective detects an empty rationale source."""
    record = "BlueDogOperationalAllocations::decisionLiftMass"
    changed = set_values(sources, {record + "::source": '""'})
    model = parse_model(changed, strict=True)
    with pytest.raises(AssertionError):
        execute_case(
            model,
            selected(model, "BlueDogRegressionRequirementQueries::allocationClosure"),
        )
