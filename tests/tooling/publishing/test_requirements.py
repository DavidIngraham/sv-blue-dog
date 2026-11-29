"""Integration checks for the native publishing outputs, not a second SysML parser."""

from tools.boat_analysis.model.runtime import parse_model

from types import SimpleNamespace
import json
from pathlib import Path
import re
import pytest


@pytest.fixture(scope="module")
def published_model(rendering_model):
    """Pair native relationships and register IDs with their rendered representations."""
    model = SimpleNamespace()
    model.dot = rendering_model.render_view(
        "BlueDogViews::requirements", form="dot", show=["qualifiers", "typings"]
    ).text
    model.markdown = rendering_model.render_document(
        "BlueDogDocuments::RequirementsRegister"
    )
    coverage = rendering_model.run_document_query("BlueDogAudit::Coverage")
    identities = {
        row.element.id for row in coverage if row.element.type == "RequirementUsage"
    }
    # The publisher uses shortened labels. Reject ambiguity before comparing them.
    assert len({name.rsplit("::", 1)[-1] for name in identities}) == len(identities)
    derivations = rendering_model.run_document_query("BlueDogAudit::Derivations")
    model.edges = [
        (original.id.rsplit("::", 1)[-1], derived.id.rsplit("::", 1)[-1])
        for row in derivations
        for original in row.cells[0]
        for derived in row.cells[1]
    ]
    refinements = rendering_model.run_document_query(
        "BlueDogDocuments::RefinementLinks"
    )
    model.refinements = {
        (client.id.rsplit("::", 1)[-1], supplier.id.rsplit("::", 1)[-1])
        for row in refinements
        for client in row.cells[0]
        for supplier in row.cells[1]
        if client.id in identities and supplier.id in identities
    }
    requirements = rendering_model.run_document_query("BlueDogDocuments::Requirements")
    model.ids = [row.cells[0][0] for row in requirements]
    model.tables = {
        name: rendering_model.run_document_query("BlueDogRequirementDocuments::" + name)
        for name in ("Requirements", "Derivations")
    }
    return model


def test_native_inventory_discovers_nested_same_named_requirements(model_sources):
    """Add two isolated namesakes and require discovery of both complete identities."""
    from tests.native_edits import edit_sources

    sources = model_sources
    baseline = {
        row.element.id
        for row in parse_model(sources, strict=True).run_document_query(
            "BlueDogAudit::Coverage"
        )
        if row.element.type == "RequirementUsage"
    }
    owners = (
        "BlueDogRequirementsStructure",
        "BlueDogRequirementsCommunications",
    )

    for owner in owners:

        def add_probes(editor):
            editor.add_member(
                owner,
                "requirement",
                "inventoryProbe",
                type="BlueDogRequirementsSurvival::MotorQualificationInvariant",
            )

        sources = edit_sources(sources, add_probes, owner=owner)
    model = parse_model(sources, strict=True)
    found = {
        row.element.id
        for row in model.run_document_query("BlueDogAudit::Coverage")
        if row.element.type == "RequirementUsage"
    }
    assert {owner + "::inventoryProbe" for owner in owners} <= found
    assert found == baseline | {owner + "::inventoryProbe" for owner in owners}


def test_diagram_preserves_expected_derivations(published_model):
    """Rendered derivation edges match native relationships without duplication."""
    nodes = dict(
        re.findall(r'"(n[0-9]+)" \[.*?<b>([A-Za-z0-9_:]+) :', published_model.dot)
    )
    nodes = {key: name.rsplit("::", 1)[-1] for key, name in nodes.items()}
    rendered = [
        (nodes[b], nodes[a])
        for a, b in re.findall(
            r'"(n[0-9]+)" -> "(n[0-9]+)" \[label="«derive»"', published_model.dot
        )
    ]
    expected = set(published_model.edges)
    assert set(rendered) == expected
    assert len(rendered) == len(expected)


def test_use_case_and_satisfaction_traceability(rendering_model):
    """Compare native use-case/satisfaction rows and operation labels with rendering."""
    text = rendering_model.render_document("BlueDogDocuments::Traceability")
    rows = rendered_rows(text)
    for query in ("UseCaseLinks", "SatisfactionLinks"):
        expected = rendering_model.run_document_query(
            "BlueDogRequirementDocuments::" + query
        )
        assert expected.rows
        for row in expected:
            assert native_row(row) in rows
    diagram = rendering_model.render_view(
        "Page_architecture_2::operations", form="dot", show=["qualifiers", "typings"]
    ).text
    assert "// kind: case" in diagram
    observations = rendering_model.run_document_query(
        "BlueDogRegressionRequirementPresentationScenarios::Operations"
    )
    for row in observations:
        for label in row.cells[0]:
            assert label in diagram
        for actor in row.cells[1]:
            assert actor.id.rsplit("::", 1)[-1] in diagram


def test_register_preserves_ids_status_and_relationships(published_model):
    """Preserve every native identifier, status and relationship cell in the register."""
    ids = re.findall(
        r"^\| ([CHEMPNSRQLT]-[0-9]+) \|", published_model.markdown, re.MULTILINE
    )
    expected = set(published_model.ids)
    assert len(expected) == len(published_model.ids)
    assert set(ids) == expected
    assert len(ids) == len(expected)
    rows = rendered_rows(published_model.markdown)
    expected_rows = [
        native_row(row)
        for name in ("Requirements", "Derivations")
        for row in published_model.tables[name]
    ]
    assert len(rows) == len(expected_rows) + 2
    for row in expected_rows:
        assert row in rows


def test_focused_views_cover_all_derivations(published_model, rendered_site):
    # The full native graph is an oracle only; readers receive bounded views.
    """Reconcile bounded article views with the native relationship inventory."""
    edges = set()
    refinements = set()
    pages = [
        rendered_site / "imports/docs/requirements" / p.name
        for p in Path("docs/requirements").glob("requirements-*.md")
    ]
    assert pages
    for page in pages:
        import re

        for diagram in re.findall(
            r"```mermaid\n(.*?)```", page.read_text(encoding="utf-8"), re.S
        ):
            from tools.publishing.relationships import diagram_nodes

            nodes = diagram_nodes(diagram)
            nodes = {key: name.rsplit("::", 1)[-1] for key, name in nodes.items()}
            assert nodes, page
            assert "flowchart BT" in diagram
            for child, parent in re.findall(
                r'(n[0-9]+) -\.->\|"«derive»"\| (n[0-9]+)', diagram
            ):
                edges.add((nodes[parent], nodes[child]))
            for detail, abstract in re.findall(
                r'(n[0-9]+) -\.->\|"«refine»"\| (n[0-9]+)', diagram
            ):
                refinements.add((nodes[detail], nodes[abstract]))
    assert edges == set(published_model.edges)
    assert refinements == published_model.refinements


def test_statements_exclude_supporting_material(published_model, rendering_model):
    """Keep all statement/context columns in their native document sections."""
    rows = rendered_rows(published_model.markdown)
    for row in published_model.tables["Requirements"]:
        assert native_row(row) in rows
    context = rendering_model.render_document("BlueDogDocuments::RequirementContext")
    for heading in (
        "Qualification conditions (normative)",
        "## Rationale",
        "## Open issues",
    ):
        assert heading in context
    context_rows = rendered_rows(context)
    for name in (
        "Conditions",
        "Notes",
        "RationaleRows",
        "IssueRows",
        "VerificationSpecifications",
    ):
        for row in rendering_model.run_document_query(
            "BlueDogRequirementDocuments::" + name
        ):
            assert native_row(row) in context_rows


def test_oosem_scenarios_render_declared_behavior(scenario_contract, rendering_model):
    """Compare rendered action typings and control edges with native graph lowering."""
    view = scenario_contract.cells[0][0]
    behavior = scenario_contract.cells[1][0]
    diagram = rendering_model.render_view(
        view, form="mermaid", show=["qualifiers", "typings"]
    ).text
    graph = json.loads(rendering_model.export_graphs(behavior).content)
    action = next(row for row in graph["actions"] if row["name"] == behavior)
    nodes = {node["id"]: node for node in action["nodes"]}
    rendered = re.findall(
        r'subgraph (n\d+) \["`\*«action»\* \*\*(\w+) : (\w+)\*\*', diagram
    )
    assert {(name, definition) for _, name, definition in rendered} == {
        (node["name"], node["performs"][0].rsplit("::", 1)[-1])
        for node in nodes.values()
    }
    by_id = {identity: name for identity, name, _ in rendered}
    control = {
        (by_id[left], by_id[right])
        for left, right in re.findall(r"(n\d+)_anchor -\.-> (n\d+)_anchor", diagram)
    }
    assert control == {
        (nodes[edge["source"]]["name"], nodes[edge["target"]]["name"])
        for edge in action["edges"]
    }


def test_oosem_context_exposes_mission_participants(rendering_model):
    """Preserve native participant typings in the rendered mission context."""
    diagram = rendering_model.render_view(
        "Page_architecture_0::context", form="mermaid", show=["qualifiers", "typings"]
    ).text
    rows = rendering_model.run_document_query(
        "BlueDogRegressionRequirementPresentationScenarios::Participants"
    )
    assert rows
    for row in rows:
        for definition in row.cells[0]:
            assert ": " + definition.id.rsplit("::", 1)[-1] in diagram


@pytest.fixture(scope="module")
def rendering_model(model_sources):
    """Load shared immutable native sources and the authored architecture views once."""
    from markdown_it import MarkdownIt
    from tools.boat_analysis.model.runtime import ROOT

    blocks = [
        token.content
        for token in MarkdownIt().parse(
            (ROOT / "docs/architecture.md").read_text(encoding="utf-8")
        )
        if token.type == "fence" and token.info.startswith("sysml-view ")
    ]
    return parse_model(
        (
            *model_sources,
            (
                str(ROOT / "tools/publishing/reference.sysml"),
                (ROOT / "tools/publishing/reference.sysml").read_text(encoding="utf-8"),
            ),
            (
                str(ROOT / "tests/tooling/fixtures/regression-views.sysml"),
                (ROOT / "tests/tooling/fixtures/regression-views.sysml").read_text(
                    encoding="utf-8"
                ),
            ),
            ("architecture-rendering.sysml", "\n".join(blocks)),
        ),
        strict=True,
    )


def pytest_generate_tests(metafunc):
    """Discover the model-owned view/behavior pairs without a Python scenario catalog."""
    if "scenario_contract" in metafunc.fixturenames:
        from tools.boat_analysis.model.runtime import load_model

        rows = load_model().run_document_query(
            "BlueDogRegressionRequirementPresentationScenarios::Scenarios"
        )
        assert rows
        metafunc.parametrize(
            "scenario_contract", list(rows), ids=[row.element.id for row in rows]
        )


def rendered_rows(markdown):
    """Read rendered table cells with Markdown's parser, including empty cells."""
    from markdown_it import MarkdownIt

    result = []
    row = None
    for token in MarkdownIt("commonmark").enable("table").parse(markdown):
        if token.type == "tr_open":
            row = []
        elif token.type == "inline" and row is not None:
            row.append(
                "".join(
                    "\n"
                    if child.type in {"softbreak", "hardbreak"}
                    or (child.type == "html_inline" and child.content == "<br>")
                    else child.content
                    for child in token.children or ()
                ).strip()
            )
        elif token.type == "tr_close":
            result.append(tuple(row))
            row = None
    return result


def native_row(row):
    """Represent native scalar/reference cells as the publisher's plain table text."""

    def display(value):
        return value.id.rsplit("::", 1)[-1] if hasattr(value, "id") else str(value)

    return tuple(
        ", ".join(display(value) for value in cell).strip() for cell in row.cells
    )
