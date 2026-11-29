"""Exercise the shared companion against public facts from stock OpenSysML."""

import pytest
from tools.boat_analysis.model.runtime import ROOT
from tools.failure_analysis import runtime
from tools.failure_analysis.graph import FaultTreeError

FIXTURES = ROOT / "tests/tooling/fixtures/failure-analysis"


@pytest.mark.parametrize(
    "name,nodes,edges,notices",
    [
        ("PowerSupply::tree", 6, 6, 0),
        ("PowerSupply::partial", 1, 0, 1),
        ("PartialGate::tree", 3, 1, 1),
        ("Nested::tree", 3, 1, 0),
        ("Reordered::tree", 2, 1, 0),
        ("ReferenceCause::tree", 2, 1, 0),
    ],
)
def test_portable_trees(name, nodes, edges, notices):
    """Render synthetic connector, alias and shared-node fixture shapes."""
    drawing = runtime.render_view((FIXTURES / "valid.sysml",), name)
    assert (len(drawing.nodes), len(drawing.edges), len(drawing.notices)) == (
        nodes,
        edges,
        notices,
    )
    assert all(node.semanticId == node.id for node in drawing.nodes)
    assert all(edge.semanticId == edge.id for edge in drawing.edges)
    names = {node.id: node.name for node in drawing.nodes}
    if name == "Reordered::tree":
        assert [(names[edge.from_id], names[edge.to_id]) for edge in drawing.edges] == [
            ("Reordered::a", "Reordered::b")
        ]
    if name == "ReferenceCause::tree":
        assert names[drawing.edges[0].from_id] == "ReferenceCause::a"
    if name == "PowerSupply::tree":
        assert (
            sum(names[edge.from_id] == "PowerSupply::common" for edge in drawing.edges)
            == 2
        )


@pytest.mark.parametrize(
    "name,message",
    [
        ("InvalidTree::tree", "Causal cycle"),
        ("ExtraCause::tree", "absent from executable gate inputs"),
        ("Inherited::tree", "inherits failure members"),
        ("Ambiguous::tree", "conflicting AND/OR"),
        ("DuplicateCause::tree", "Duplicate causal input"),
        ("UnboundAlias::tree", "statically bound event expression"),
        ("UnsupportedGate::tree", "no supported AND/OR gate"),
        ("FilteredExposure::tree", "Filtered failure views"),
    ],
)
def test_invalid_trees_fail_closed(name, message):
    """Reject invalid synthetic causal graphs with a specific diagnostic."""
    with pytest.raises(FaultTreeError, match=message):
        runtime.render_view((FIXTURES / "invalid.sysml",), name)


def test_versioned_archive_preserves_native_report(tmp_path):
    """Bundling the library preserves native output for a synthetic report."""
    import subprocess
    from tools.failure_analysis.library import archive
    from tools.boat_analysis.model.install import binary_path

    bundle = archive(tmp_path / "FailureAnalysis-0.1.0.kpar")
    repeated = archive(tmp_path / "repeated.kpar")
    assert bundle.read_bytes() == repeated.read_bytes()
    result = subprocess.run(
        [
            str(binary_path(profile=runtime.PROFILE)),
            str(bundle),
            str(FIXTURES / "review-example.sysml"),
            "-render-document",
            "PowerReport::Report",
        ],
        capture_output=True,
        check=True,
    )
    assert result.stdout.decode("utf-8").replace("\r\n", "\n") == runtime.native(
        "-render-document",
        "PowerReport::Report",
        models=(FIXTURES / "review-example.sysml",),
    )


def test_reusable_review_query_and_image_rendering():
    """Preserve native row values and render the referenced failure-tree image."""
    paths = (FIXTURES / "review-example.sysml",)
    model = runtime.load_model(paths)
    rows = list(model.run_document_query("PowerReview::Rows"))
    assert len(rows) == 1
    assert list(rows[0].cells[0]) == [
        model.eval("PowerReview::review::outage.identifier")
    ]
    text = runtime.native("-render-document", "PowerReport::Report", models=paths)
    assert "```mermaid" in runtime.render_images(text, paths)


def test_cli_extracts_native_shared_cause_identities():
    """Preserve one shared synthetic node's identity across CLI serialization."""
    import json
    import subprocess
    import sys

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "tools.failure_analysis.cli",
            str(FIXTURES / "valid.sysml"),
            "--view",
            "PowerSupply::tree",
            "--format",
            "json",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
        timeout=180,
    )
    drawing = json.loads(result.stdout)
    shared = next(
        node["id"] for node in drawing["nodes"] if node["name"] == "PowerSupply::common"
    )
    assert sum(edge["from"] == shared for edge in drawing["edges"]) == 2


def test_cli_refuses_a_cycle_without_emitting_a_drawing():
    """Return the CLI error status and no partial drawing for a synthetic cycle."""
    import subprocess
    import sys

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "tools.failure_analysis.cli",
            str(FIXTURES / "invalid.sysml"),
            "--view",
            "InvalidTree::tree",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert result.returncode == 2
    assert "Causal cycle" in result.stderr
    assert not result.stdout
