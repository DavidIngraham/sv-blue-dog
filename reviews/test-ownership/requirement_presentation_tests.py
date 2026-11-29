"""Replace Python requirement expectations with native-rendering boundary checks.

Use the standard Markdown parser only for rendered table cells. Native APIs own
model relationships, graph lowering, case discovery and diagram generation.
"""

import ast
import json

from inventory import ROOT, LEDGER, scan

HELPERS = '''
@pytest.fixture(scope="module")
def rendering_model(model_sources):
    """Load shared immutable native sources and the authored architecture views once."""
    from markdown_it import MarkdownIt
    from tools.boat_analysis.model.runtime import ROOT

    blocks = [token.content for token in MarkdownIt().parse((ROOT / "docs/architecture.md").read_text(encoding="utf-8")) if token.type == "fence" and token.info.startswith("sysml-view ")]
    return parse_model((*model_sources,
        (str(ROOT / "tools/publishing/reference.sysml"), (ROOT / "tools/publishing/reference.sysml").read_text(encoding="utf-8")),
        (str(ROOT / "tests/fixtures/regression-views.sysml"), (ROOT / "tests/fixtures/regression-views.sysml").read_text(encoding="utf-8")),
        ("architecture-rendering.sysml", "\\n".join(blocks))), strict=True)


def pytest_generate_tests(metafunc):
    """Discover the model-owned view/behavior pairs without a Python scenario catalog."""
    if "scenario_contract" in metafunc.fixturenames:
        from tools.boat_analysis.model.runtime import load_model

        rows = load_model().run_document_query("BlueDogRegressionRequirementPresentationScenarios::Scenarios")
        assert rows
        metafunc.parametrize("scenario_contract", list(rows), ids=[row.element.id for row in rows])


def rendered_rows(markdown):
    """Read rendered table cells with Markdown's parser, including empty cells."""
    from markdown_it import MarkdownIt

    result = []
    row = None
    for token in MarkdownIt("commonmark").enable("table").parse(markdown):
        if token.type == "tr_open":
            row = []
        elif token.type == "inline" and row is not None:
            row.append("".join("\\n" if child.type in {"softbreak", "hardbreak"} or (child.type == "html_inline" and child.content == "<br>") else child.content for child in token.children or ()).strip())
        elif token.type == "tr_close":
            result.append(tuple(row))
            row = None
    return result


def native_row(row):
    """Represent native scalar/reference cells as the publisher's plain table text."""
    def display(value):
        return value.id.rsplit("::", 1)[-1] if hasattr(value, "id") else str(value)

    return tuple(", ".join(display(value) for value in cell).strip() for cell in row.cells)
'''

REPLACEMENTS = {
    "test_use_case_and_satisfaction_traceability": '''def test_use_case_and_satisfaction_traceability(rendering_model):
    """Compare native use-case/satisfaction rows and operation labels with rendering."""
    text = rendering_model.render_document("BlueDogDocuments::Traceability")
    rows = rendered_rows(text)
    for query in ("UseCaseLinks", "SatisfactionLinks"):
        expected = rendering_model.run_document_query("BlueDogRequirementDocuments::" + query)
        assert expected.rows
        for row in expected:
            assert native_row(row) in rows
    diagram = rendering_model.render_view("Page_architecture_2::operations", form="dot", show=["qualifiers", "typings"]).text
    assert "// kind: case" in diagram
    observations = rendering_model.run_document_query("BlueDogRegressionRequirementPresentationScenarios::Operations")
    for row in observations:
        for label in row.cells[0]:
            assert label in diagram
        for actor in row.cells[1]:
            assert actor.id.rsplit("::", 1)[-1] in diagram
''',
    "test_register_preserves_ids_status_and_relationships": '''def test_register_preserves_ids_status_and_relationships(published_model):
    """Preserve every native identifier, status and relationship cell in the register."""
    ids = re.findall(r"^\\| ([CHEMPNSRQLT]-[0-9]+) \\|", published_model.markdown, re.MULTILINE)
    expected = set(published_model.ids)
    assert len(expected) == len(published_model.ids)
    assert set(ids) == expected
    assert len(ids) == len(expected)
    rows = rendered_rows(published_model.markdown)
    expected_rows = [native_row(row) for name in ("Requirements", "Derivations") for row in published_model.tables[name]]
    assert len(rows) == len(expected_rows) + 2
    for row in expected_rows:
        assert row in rows
''',
    "test_statements_exclude_supporting_material": '''def test_statements_exclude_supporting_material(published_model, rendering_model):
    """Keep all statement/context columns in their native document sections."""
    rows = rendered_rows(published_model.markdown)
    for row in published_model.tables["Requirements"]:
        assert native_row(row) in rows
    context = rendering_model.render_document("BlueDogDocuments::RequirementContext")
    for heading in ("Qualification conditions (normative)", "## Rationale", "## Open issues"):
        assert heading in context
    context_rows = rendered_rows(context)
    for name in ("Conditions", "Notes", "RationaleRows", "IssueRows", "VerificationSpecifications"):
        for row in rendering_model.run_document_query("BlueDogRequirementDocuments::" + name):
            assert native_row(row) in context_rows
''',
    "test_oosem_scenarios_render_declared_behavior": '''def test_oosem_scenarios_render_declared_behavior(scenario_contract, rendering_model):
    """Compare rendered action typings and control edges with native graph lowering."""
    view = scenario_contract.cells[0][0]
    behavior = scenario_contract.cells[1][0]
    diagram = rendering_model.render_view(view, form="mermaid", show=["qualifiers", "typings"]).text
    graph = json.loads(rendering_model.export_graphs(behavior).content)
    action = next(row for row in graph["actions"] if row["name"] == behavior)
    nodes = {node["id"]: node for node in action["nodes"]}
    rendered = re.findall(r'subgraph (n\\d+) \\["`\\*«action»\\* \\*\\*(\\w+) : (\\w+)\\*\\*', diagram)
    assert {(name, definition) for _, name, definition in rendered} == {
        (node["name"], node["performs"][0].rsplit("::", 1)[-1]) for node in nodes.values()
    }
    by_id = {identity: name for identity, name, _ in rendered}
    control = {(by_id[left], by_id[right]) for left, right in re.findall(r"(n\\d+)_anchor -\\.-> (n\\d+)_anchor", diagram)}
    assert control == {(nodes[edge["source"]]["name"], nodes[edge["target"]]["name"]) for edge in action["edges"]}
''',
    "test_oosem_context_exposes_mission_participants": '''def test_oosem_context_exposes_mission_participants(rendering_model):
    """Preserve native participant typings in the rendered mission context."""
    diagram = rendering_model.render_view("Page_architecture_0::context", form="mermaid", show=["qualifiers", "typings"]).text
    rows = rendering_model.run_document_query("BlueDogRegressionRequirementPresentationScenarios::Participants")
    assert rows
    for row in rows:
        for definition in row.cells[0]:
            assert ": " + definition.id.rsplit("::", 1)[-1] in diagram
''',
}


def main():
    """Stage scoped Python simplification after native authoring preflight succeeds."""
    receipt = json.loads(
        (ROOT / "build/analysis/requirement-presentation-authoring.json").read_text()
    )
    assert receipt["preflightCases"]
    before_path = ROOT / "build/analysis/requirement-presentation-before.json"
    assert not before_path.exists(), "Retirement staging is a one-time guarded edit"
    before_path.write_text(json.dumps(scan(), indent=2) + "\n", encoding="utf-8")
    path = ROOT / "tests/test_requirements.py"
    source = path.read_text(encoding="utf-8")
    replacements = dict(REPLACEMENTS)
    tree = ast.parse(source)
    fixture = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "published_model"
    )
    fixture_source = ast.get_source_segment(source, fixture).replace(
        "native_documents", "rendering_model"
    )
    fixture_source = fixture_source.replace(
        "model.dot = native_graph()",
        'model.dot = rendering_model.render_view("BlueDogViews::requirements", form="dot", show=["qualifiers", "typings"]).text',
    )
    fixture_source = fixture_source.replace(
        "model.markdown = native_register()",
        'model.markdown = rendering_model.render_document("BlueDogDocuments::RequirementsRegister")',
    )
    fixture_source = fixture_source.replace(
        "    return model",
        '    model.tables = {name: rendering_model.run_document_query("BlueDogRequirementDocuments::" + name) for name in ("Requirements", "Derivations")}\n    return model',
    )
    replacements["published_model"] = (
        '@pytest.fixture(scope="module")\n' + fixture_source + "\n"
    )
    lines = source.splitlines(keepends=True)
    for node in reversed(tree.body):
        if isinstance(node, ast.FunctionDef) and node.name in replacements:
            start = (
                min(node.lineno, *(d.lineno for d in node.decorator_list))
                if node.decorator_list
                else node.lineno
            )
            lines[start - 1 : node.end_lineno] = [replacements[node.name]]
    path.write_text("".join(lines) + HELPERS, encoding="utf-8")
    print(
        "Simplified five requirement tests; shared native rendering and model-discovered scenarios"
    )


def review():
    """Record ownership only after all native cases and rendering checks pass."""
    import xml.etree.ElementTree as ET

    receipt = ET.parse(ROOT / "build/analysis/requirement-presentation-focused.xml")
    assert not receipt.findall(".//failure") and not receipt.findall(".//error")
    passed = {
        node.attrib["name"] for node in receipt.findall(".//testcase") if not list(node)
    }
    native = {
        name[len("test_model_regression[") : -1]
        for name in passed
        if name.startswith("test_model_regression[")
    }
    authored = json.loads(
        (ROOT / "build/analysis/requirement-presentation-authoring.json").read_text()
    )["preflightCases"]
    assert set(authored) <= native
    mappings = {
        "test_use_case_and_satisfaction_traceability": (
            "Objective",
            "Subject",
            "unclaimedSatisfaction",
            "trafficParticipant",
        ),
        "test_register_preserves_ids_status_and_relationships": (
            "registerScope",
            "definitionStatus",
            "derivationStatus",
        ),
        "test_statements_exclude_supporting_material": (
            "statementSeparation",
            "qualificationContext",
            "vegetationObjectives",
        ),
        "test_oosem_scenarios_render_declared_behavior": ("Order",),
        "test_oosem_context_exposes_mission_participants": ("missionParticipants",),
    }
    before = json.loads(
        (ROOT / "build/analysis/requirement-presentation-before.json").read_text()
    )
    current = scan()
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    reviewed = {}
    helpers = {
        "published_model",
        "rendering_model",
        "pytest_generate_tests",
        "rendered_rows",
        "native_row",
    }
    for identity, record in current.items():
        filename, name = identity.split("::", 1)
        if filename != "tests/test_requirements.py":
            continue
        if name not in mappings and name not in helpers:
            assert record["sha256"] == before[identity]["sha256"], identity
            continue
        entry = dict(
            sha256=record["sha256"],
            disposition="retain",
            reason="Native requirement/scenario cases own engineering scope, context, relationships and ordering. Python only discovers model scenarios and compares rendered table/graph serialization with canonical native results.",
        )
        if identity in before:
            entry["previousSha256"] = before[identity]["sha256"]
        if name in mappings:
            assert any(
                test == name or test.startswith(name + "[") for test in passed
            ), name
            entry["nativeCases"] = sorted(
                case
                for case in native
                if any(case.endswith(suffix) for suffix in mappings[name])
            )
            assert entry["nativeCases"], name
        ledger[identity] = entry
        reviewed[identity] = entry
    LEDGER.write_text(json.dumps(ledger, indent=2) + "\n", encoding="utf-8")
    (ROOT / "build/analysis/requirement-presentation-review.json").write_text(
        json.dumps(reviewed, indent=2) + "\n", encoding="utf-8"
    )
    print("Reviewed five simplified tests and five native rendering/discovery helpers")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review", action="store_true")
    if parser.parse_args().review:
        review()
    else:
        main()
