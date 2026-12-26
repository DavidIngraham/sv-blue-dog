"""Validate inline native views, report formatting and atomic publication."""

import pytest

from tools.boat_analysis.model.runtime import ROOT
from tools.publishing.build import render_page
from tools.publishing.views import ViewBlock


def test_view_blocks_cannot_redeclare_requirements():
    """Reject inline engineering definitions before the native view is built."""
    with pytest.raises(ValueError, match="engineering elements"):
        ViewBlock.parse("sysml-view Page::view", "package Page { requirement copied; }")


def test_native_publication_adds_context_and_formats_only_report_tables():
    """Keep table formatting separate from the text of the native diagram."""
    from tools.publishing.build import materialize

    source = "# Sailing decision\n\nDrive must balance drag.\n\n```sysml-report Example::Report\n```\n"
    raw = "| Mass | Passed |\n| --- | --- |\n| 40.94515734520988 | false |\n\nExact identifier: 40.94515734520988\n"
    result = materialize(source, [raw])
    assert "| 40.95 | No |" in result
    assert "Exact identifier: 40.94515734520988" in result
    view = source.replace("sysml-report Example::Report", "sysml-view Example::View")
    result = materialize(view, ["```mermaid\nflowchart BT\n A --> B\n```"])
    assert "accTitle: Sailing decision" in result
    assert "accDescr: Drive must balance drag." in result


def test_reference_disclosure_preserves_heading_anchor():
    """Make headings inside collapsed reference material linkable."""
    from tools.publishing.build import body_html

    result = body_html(
        "<details>\n<summary>Evidence</summary>\n\n## Wing sweeps\n\nResults.\n\n</details>"
    )
    assert '<h2 id="wing-sweeps">' in result
    assert "<details>" in result


def test_bad_view_options_fail():
    """Fail on unknown directions instead of silently changing the layout."""
    with pytest.raises(ValueError):
        ViewBlock.parse("sysml-view Page::view direction=sideways", "")


def test_inline_view_resolves_science_passage_and_requirements(tmp_path):
    """Exercise native coverage rendering with the active science requirements."""
    source = (ROOT / "docs/methods/modeling.md").read_text(encoding="utf-8")
    result = render_page(source, tmp_path)
    assert 'class="mermaid"' in result
    assert "protectedReturn" in result and "reachAdmission" in result
    assert "flowchart BT" in result
    assert "sysml-view" not in result


def test_unresolved_model_reference_fails_build(tmp_path):
    """Propagate a missing model identity to the site build."""
    source = """```sysml-view MissingPage::view
package MissingPage {
 private import StandardViewDefinitions::*;
 view view : GeneralView { expose Missing::requirement; }
}
```"""
    with pytest.raises(RuntimeError, match="OpenSysML"):
        render_page(source, tmp_path)


def test_ordinary_code_fence_is_preserved(tmp_path):
    """Leave code samples outside the model-view pipeline."""
    result = render_page('```python\nprint("test")\n```', tmp_path)
    assert '<code class="language-python">' in result
    assert "</code></pre>" in result


def test_rebuild_removes_stale_pages_and_exports_blog_markdown(tmp_path):
    """Compare successive page and import inventories after a source is retired."""
    from tools.publishing.build import build

    source, output = tmp_path / "authored", tmp_path / "site"
    source.mkdir()
    (source / "first.md").write_text("# First\n")
    build(source, output)
    (source / "first.md").unlink()
    (source / "second.md").write_text("# Second\n")
    build(source, output)
    assert not (output / "first.html").exists()
    assert not (output / "imports/docs/first.md").exists()
    assert (output / "imports/docs/second.md").read_text() == "# Second\n"


def test_failed_build_preserves_last_complete_site(tmp_path):
    """Protect the last successful build when an authored link breaks."""
    from tools.publishing.build import build

    source, output = tmp_path / "authored", tmp_path / "site"
    source.mkdir()
    page = source / "index.md"
    page.write_text("# Complete\n")
    build(source, output)
    before = (output / "index.html").read_bytes()
    page.write_text("# Broken\n[missing](not-a-real-source-file.md)\n")
    with pytest.raises(ValueError, match="Broken source link"):
        build(source, output)
    assert (output / "index.html").read_bytes() == before
