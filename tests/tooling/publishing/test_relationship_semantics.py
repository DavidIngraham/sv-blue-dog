"""Check published native semantics and their bounded embedded views."""

from pathlib import Path
import re

import pytest


@pytest.mark.parametrize(
    "published,canonical",
    [
        ("BlueDogDocuments::ModelElements", "BlueDogAudit::GoverningElements"),
        (
            "BlueDogDocuments::RefinementDependencies",
            "BlueDogAudit::GoverningRefinements",
        ),
        ("BlueDogDocuments::DesignBasisLinks", "BlueDogAudit::GoverningDesignBasis"),
        ("BlueDogVerificationDocuments::Plans", "BlueDogVerificationQueries::Plans"),
        (
            "BlueDogVerificationDocuments::PlannedVerdicts",
            "BlueDogVerificationQueries::PlannedVerdicts",
        ),
        (
            "BlueDogVerificationDocuments::IntegrationConfigurations",
            "BlueDogVerificationQueries::IntegrationConfigurations",
        ),
    ],
)
def test_publication_queries_preserve_canonical_native_rows(
    native_documents, published, canonical
):
    """Publishing aliases preserve the shared query's identities and projected cells."""
    actual = native_documents.run_document_query(published)
    expected = native_documents.run_document_query(canonical)
    assert [row.element for row in actual] == [row.element for row in expected]
    if expected.columns:
        assert actual.columns == expected.columns
        assert [row.cells for row in actual] == [row.cells for row in expected]


def test_mixed_compact_and_native_diagram_identities():
    """Resolve compact labels and native source annotations in the same diagram."""
    from tools.publishing.relationships import diagram_nodes

    diagram = """n0("`*«requirement»*\n**C-000 Challenge**`")
n1("`*«requirement»*\n**BlueDogRequirements::roundTrip : RoundTrip**`")
%% source-node n0 GorgeChallenge::transGorgeChallenge
"""
    assert diagram_nodes(diagram) == {
        "n0": "GorgeChallenge::transGorgeChallenge",
        "n1": "BlueDogRequirements::roundTrip",
    }


def test_common_namespace_labels_resolve_through_unique_native_identities():
    """Resolve shortened labels only when the native identity is unambiguous."""
    from tools.publishing.relationships import include_basis

    diagram = """```mermaid
flowchart BT
  n0["`*«package»*\n**DesignIntent**`"]
  n1("`*«requirement»*\n**desktopManufacture : DesktopManufacture**`")
```"""
    labels = {"BlueDogRequirements::desktopManufacture": "P-002"}
    output = include_basis(
        diagram,
        [("desktopManufacture", "DesignIntent")],
        labels,
        {"BlueDog::DesignIntent", *labels},
    )
    assert 'n1 -.->|"dependency"| n0' in output
    assert "%% source-node n1 BlueDogRequirements::desktopManufacture" in output
    with pytest.raises(ValueError, match="Ambiguous native diagram identity"):
        include_basis(
            diagram, [], labels, {"BlueDog::DesignIntent", "Other::DesignIntent"}
        )


def test_authored_pages_contain_views_not_copied_diagrams(rendered_site):
    """Require native view fences and their rendered provenance in maintained pages."""
    from tools.publishing.build import blocks

    for name in [
        "architecture",
        "energy",
        "reliability",
        "archive/architecture",
        "archive/energy",
        "archive/reliability",
    ]:
        source = Path(f"docs/{name}.md").read_text(encoding="utf-8")
        sketches = re.findall(r"```mermaid\n(.*?)```", source, re.S)
        for sketch in sketches:
            # Method illustrations may coexist with native semantics, but must
            # not copy the generated model's identities or requirement edges.
            assert "accTitle:" in sketch and "accDescr:" in sketch
            assert not re.search(
                r'BlueDog\w*::|GorgeChallenge::|[CHEMPNSRQL]-\d{3}|"(?:derive|refine|satisfy|verify)"',
                sketch,
            )
        assert blocks(source)
        rendered = (rendered_site / f"imports/docs/{name}.md").read_text(
            encoding="utf-8"
        )
        assert "```sysml-view" not in rendered
        views = [
            block for block in blocks(source) if block.info.startswith("sysml-view ")
        ]
        assert "```sysml-report" not in rendered
        for block in views:
            assert f"%% {block.info.split()[1]} " in rendered


def test_typed_native_nodes_disambiguate_identical_display_suffixes():
    """Use native type identity to resolve equal display suffixes."""
    from tools.publishing.relationships import include_basis

    diagram = '```mermaid\nflowchart BT\n n0("`*«requirement»*\n**transGorgeChallenge : TransGorgeChallenge**`")\n```'
    output = include_basis(
        diagram,
        [],
        {"GorgeChallenge::transGorgeChallenge": "C-000"},
        {"GorgeChallenge::transGorgeChallenge", "Other::transGorgeChallenge"},
        native_nodes={"n0": "GorgeChallenge::transGorgeChallenge"},
    )
    assert "%% source-node n0 GorgeChallenge::transGorgeChallenge" in output
    import pytest

    with pytest.raises(ValueError, match="omitted diagram node identities"):
        include_basis(diagram, [], native_nodes={})
