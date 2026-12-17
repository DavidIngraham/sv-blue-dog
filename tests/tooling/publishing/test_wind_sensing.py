"""Sensor configuration separation and complete mission-to-detail publication."""

import re
from tools.publishing.relationships import basis_links, include_basis, diagram_nodes


def test_plain_dependencies_are_not_relabelled_as_derivations():
    """Preserve the distinction between dependency and derivation labels."""
    links = [
        ("BlueDogRequirements::trim", "BlueDogRequirements::navigation"),
        ("BlueDogRequirements::external", "BlueDogRequirements::navigation"),
    ]
    diagram = '```mermaid\nflowchart BT\nn1("`*«requirement»*\n**BlueDogRequirements::trim : Trim**`")\nn2("`*«requirement»*\n**BlueDogRequirements::navigation : Navigation**`")\n```'
    result = include_basis(diagram, links)
    assert 'n1 -.->|"dependency"| n2' in result
    assert "derive" not in result and "external" not in result


def test_compact_labels_retain_native_identity():
    """Check that compact display names still identify a specific requirement."""
    text = '```mermaid\nflowchart BT\nn0("`*«requirement»*\n**BlueDogRequirementsWind::windObservation : WindObservation**`")\n```\n\n**E-009 WindObservation** — statement'
    result = include_basis(text, [])
    assert "**E-009 Wind Observation**" in result
    assert diagram_nodes(result) == {"n0": "BlueDogRequirementsWind::windObservation"}


def test_all_requirement_views_include_their_upstream_context(
    rendered_site, native_documents
):
    # Query model relationships directly; only the rendered side is decoded below.
    """Match the archived requirement diagrams to native upstream relationships."""
    coverage = native_documents.run_document_query("BlueDogAudit::Coverage")
    names = {
        row.element.id for row in coverage if row.element.type == "RequirementUsage"
    }
    derivations = native_documents.run_document_query("BlueDogAudit::Derivations")
    refinements = native_documents.run_document_query(
        "BlueDogDocuments::RefinementLinks"
    )
    edges = {
        (derived.id, original.id)
        for row in derivations
        for original in row.cells[0]
        for derived in row.cells[1]
    }
    edges |= {
        (client.id, supplier.id)
        for row in refinements
        for client in row.cells[0]
        for supplier in row.cells[1]
        if client.id in names and supplier.id in names
    }
    dependencies = {
        (a, b) for a, b in basis_links(native_documents) if a in names and b in names
    }
    deferred_types = {
        row.element.id
        for row in native_documents.run_document_query("BlueDogAudit::Deferred")
    }
    deferred = {
        row.element.id
        for row in coverage
        if any(definition.id in deferred_types for definition in row.cells[1])
    }
    for page in (rendered_site / "imports/docs/archive/requirements").glob("*.md"):
        for diagram in re.findall(r"```mermaid\n(.*?)```", page.read_text(), re.S):
            node_names = diagram_nodes(diagram)
            visible = set(node_names.values())
            future_scope = bool(visible & deferred)
            assert visible, page.name
            drawn_dependencies = {
                (node_names[a], node_names[b])
                for a, b in re.findall(r'(n\d+) -\.->\|"dependency"\| (n\d+)', diagram)
            }
            for child, parent in edges:
                if child in visible:
                    if parent in deferred and not future_scope:
                        continue  # Shared criteria do not import a deferred mission.
                    assert parent in visible, (page.name, child, parent)
            # Focused views need not expand the complete change-impact network.
            # A plain basis is shown whenever both of its endpoints are visible.
            for child, parent in dependencies:
                if {child, parent} <= visible:
                    assert (child, parent) in drawn_dependencies, (
                        page.name,
                        child,
                        parent,
                    )


def test_same_named_requirements_keep_their_native_ids():
    """Resolve homonyms using their complete native paths."""
    diagram = """```mermaid
flowchart BT
n0("`*«requirement»*
**GorgeChallenge::communicationOutageAutonomy : OutageAutonomy**`")
n1("`*«requirement»*
**BlueDogRequirementsOperation::outageAutonomy : OutageAutonomy**`")
```"""
    labels = {
        "GorgeChallenge::communicationOutageAutonomy": "C-020",
        "BlueDogRequirementsOperation::outageAutonomy": "E-121",
        "OutageAutonomy": "E-121",
    }
    result = include_basis(diagram, [], labels)
    assert result.count("**C-020 Outage Autonomy**") == 1
    assert result.count("**E-121 Outage Autonomy**") == 1


def test_native_common_namespace_elision_keeps_basis_edges():
    """Check the rendering of shortened member names across a shared namespace."""
    diagram = """```mermaid
flowchart BT
n0("`*«requirement»*
**navigationRules : NavigationRules**`")
n1("`*«requirement»*
**operatorSafetyIntervention : OperatorSafetyIntervention**`")
```"""
    labels = {
        "GorgeChallenge::navigationRules": "C-007",
        "GorgeChallenge::operatorSafetyIntervention": "C-031",
    }
    result = include_basis(
        diagram, [("operatorSafetyIntervention", "navigationRules")], labels
    )
    assert 'n1 -.->|"dependency"| n0' in result
    assert diagram_nodes(result)["n1"] == "GorgeChallenge::operatorSafetyIntervention"
