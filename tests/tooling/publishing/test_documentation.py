"""Keep reader navigation valid when documents are consolidated or regenerated."""

import re
from urllib.parse import unquote, urlsplit

from tools.boat_analysis.model.runtime import ROOT


def test_repository_markdown_links_resolve():
    """Resolve local authoring links against the files they actually reference."""
    pages = [
        ROOT / "README.md",
        *ROOT.joinpath("docs").rglob("*.md"),
        *ROOT.joinpath("models").rglob("*.md"),
    ]
    missing = []
    for page in pages:
        text = re.sub(r"```.*?```", "", page.read_text(encoding="utf-8"), flags=re.S)
        for target in re.findall(r"\]\((<[^>]+>|[^\s)]+)\)", text):
            target = target.strip("<>")
            url = urlsplit(target)
            if url.scheme or url.netloc or not url.path:
                continue
            path = (page.parent / unquote(url.path)).resolve()
            if not path.exists():
                missing.append(f"{page.relative_to(ROOT)} -> {target}")
    assert not missing, "\n".join(missing)


def test_generated_index_links_every_focused_requirement_page():
    """Require the index to cover the available requirement articles."""
    index = (ROOT / "docs/requirements.md").read_text(encoding="utf-8")
    links = set(re.findall(r"requirements/(requirements-[a-z]+\.md)", index))
    pages = {p.name for p in (ROOT / "docs/requirements").glob("requirements-*.md")}
    assert links == pages


def test_firmware_sequences_reach_both_publication_formats(rendered_site):
    """Preserve native sequence views in both the blog import and the HTML page."""
    for name in ("imports/docs/architecture.md", "architecture.html"):
        page = (rendered_site / name).read_text(encoding="utf-8")
        assert page.count("sequenceDiagram") >= 7
        assert "restoreKnownGoodLocally" in page
        assert "sysml-view BlueDogFirmwareService" not in page


def test_rendered_internal_links_and_fragments_resolve(rendered_site):
    """Resolve UTF-8 publication links and fragments across generated pages."""
    from html.parser import HTMLParser

    class Links(HTMLParser):
        def __init__(self, text):
            super().__init__()
            self.links, self.ids = [], set()
            self.feed(text)

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if "id" in attrs:
                self.ids.add(attrs["id"])
            if tag == "a" and "href" in attrs:
                self.links.append(attrs["href"])

    pages = {
        p.resolve(): Links(p.read_text(encoding="utf-8"))
        for p in rendered_site.rglob("*.html")
    }
    missing = []
    for page, parsed in pages.items():
        for link in parsed.links:
            url = urlsplit(link)
            if url.scheme or url.netloc:
                continue
            target = (page.parent / unquote(url.path)).resolve() if url.path else page
            if target not in pages or (
                url.fragment and unquote(url.fragment) not in pages[target].ids
            ):
                missing.append(f"{page.relative_to(rendered_site)} -> {link}")
    assert not missing, "\n".join(missing)


def test_science_is_the_published_design(rendered_site):
    """Require native SC-01 statements, matching trials and a distinct historical scope."""
    pages = rendered_site / "imports/docs"
    index = (pages / "index.md").read_text(encoding="utf-8")
    assert "SC-01" in index and "archive.md" in index
    for page, prefix in [("requirements", "SC-"), ("validation-plan", "V-SC-")]:
        source = (pages / f"{page}.md").read_text(encoding="utf-8")
        active, archived = source.split("## Archived passage", 1)
        assert "sysml-report" not in active
        assert "Gorge baseline" in archived
        for number in range(1, 15):
            assert f"{prefix}{number:03d}" in active
    architecture = (pages / "architecture.md").read_text(encoding="utf-8")
    assert "rotatingMast" in architecture.split("## Archived passage", 1)[0]
