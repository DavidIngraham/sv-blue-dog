"""Keep reader navigation valid when documents are consolidated or regenerated."""

import re
from math import isclose
from pathlib import Path
from urllib.parse import unquote, urlsplit

from tools.boat_analysis.model.runtime import ROOT


def test_repository_markdown_links_resolve():
    """Resolve local authoring links against the files they actually reference."""
    pages = [
        ROOT / "README.md",
        ROOT / "TESTING.md",
        *ROOT.joinpath("brand").rglob("README.md"),
        ROOT / "libraries/README.md",
        ROOT / "libraries/boot/README.md",
        ROOT / "tools/peripherals/README.md",
        ROOT / "projects/shore/README.md",
        ROOT / "projects/shore/API.md",
        ROOT / "projects/shore/web/README.md",
        ROOT / "projects/shore/edge/README.md",
        *ROOT.joinpath("reviews", "fleet_gcs").glob("*.md"),
        *ROOT.joinpath("reviews", "sea_trials").glob("*.md"),
        *ROOT.joinpath("projects").glob("*/cad/**/*.md"),
        *ROOT.joinpath("projects").glob("*/analysis/**/*.md"),
        *ROOT.joinpath("projects").glob("*/firmware/**/*.md"),
        ROOT / "projects/README.md",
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
    index = (ROOT / "docs/archive/requirements.md").read_text(encoding="utf-8")
    links = set(re.findall(r"requirements/(requirements-[a-z]+\.md)", index))
    pages = {
        p.name for p in (ROOT / "docs/archive/requirements").glob("requirements-*.md")
    }
    assert links == pages


def test_firmware_sequences_reach_both_publication_formats(rendered_site):
    """Preserve native sequence views in both the blog import and the HTML page."""
    for name in ("imports/docs/architecture.md", "architecture.html"):
        page = (rendered_site / name).read_text(encoding="utf-8")
        assert page.count("sequenceDiagram") == 6
        assert "restoreKnownGoodLocally" in page
        assert "sysml-view BlueDogScienceUpdates" not in page
        assert "isolatePreviousOwner" not in page
    assert "isolatePreviousOwner" in (
        rendered_site / "archive/architecture.html"
    ).read_text(encoding="utf-8")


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
            if target.is_dir() and url.path.endswith("/"):
                target = (target / "index.html").resolve()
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
        assert "## Archived passage" not in source
        archived = (pages / "archive" / f"{page}.md").read_text(encoding="utf-8")
        assert "sysml-report" not in source
        assert "Gorge baseline" in archived
        for number in range(1, 38):
            assert f"{prefix}{number:03d}" in source
    architecture = (pages / "architecture.md").read_text(encoding="utf-8")
    assert "rotatingMast" in architecture and "labCarrier" in architecture
    results = (pages / "results.md").read_text(encoding="utf-8")
    assert "sysml-report" not in results
    for lab in ("HAB-01A", "HAB-01B", "HAB-01C", "GHG-01M", "GHG-01C", "SMP-01"):
        assert lab in results


def test_public_site_uses_only_the_science_manifest(tmp_path):
    """Exercise the deployment build independently of the combined regression site."""
    from tools.publishing.build import build

    site = tmp_path / "science"
    build(ROOT / "docs", site)
    check_public_site(site)


def check_public_site(site):
    """Check the exact SC-01 directory selected for upload, including all local links."""
    import json

    info = json.loads((site / "build.json").read_text())
    assert info["modelScope"] == "SC-01"
    for name in ("index.html", "mission-simulation.html"):
        text = (site / name).read_text(encoding="utf-8")
        assert 'href="fleet/?view=watch"' in text and 'href="fleet/?boats=3"' in text
    from tools.shore.pages import ALIASES, PRIVATE, verify

    verify(site, info["demonstrations"])
    # Articles and their embedded explanatory illustrations stay available.
    # No launcher or alternate product page may sit beside the one GCS.
    redirects = json.loads((ROOT / "tools/publishing/redirects.json").read_bytes())
    articles = {
        Path(name).with_suffix(".html").as_posix()
        for name in [*info["pages"], *redirects]
    }
    documents = {
        path.relative_to(site).as_posix()
        for path in site.rglob("*.html")
        if not path.is_relative_to(site / "fleet/cesium")
    }
    assert documents == articles | {"fleet/index.html", *ALIASES}
    for page in ("index", "mission-simulation", "simulation-studies"):
        article = (site / f"{page}.html").read_text(encoding="utf8")
        for name in ("solar", "h1"):
            assert f'href="fleet/?experiment={name}"' in article
        assert all(
            f'href="{old}"' not in article
            for old in ("watch/", "solar.html", "sail.html")
        )
    research = PRIVATE / "research"
    solar = (research / "solar.html").read_text(encoding="utf8")
    deck = json.loads(solar.split('id="data">', 1)[1].split("</script>", 1)[0])
    assert deck["blogHome"] == "index.html" and deck["wasm"]
    a = deck["installedWiring"]["array"]
    assert a["arrayId"] == "PV2"
    for j in deck["installedScenes"].values():
        p = j["integrated"]
        assert isclose(p["deckArea"] * p["efficiency"] * 1000, a["effectiveW"])
        assert p["deckFraction"] == 1 and p["irradiance"] > 0
    lab = (research / "sail.html").read_text(encoding="utf8")
    payload = json.loads(lab.split('id="data">', 1)[1].split("</script>", 1)[0])
    assert payload["blogHome"] == "index.html"
    assert payload["wasm"] and payload["coverage"]["results"]["Leak"]
    # Compare the production dock payload to independently exercised offline
    # fixtures without shipping another HTML document or a duplicate solver.
    from tools.shore.experiments import shared

    fleet = json.loads((site / "fleet/sim/cartridge.json").read_bytes())
    for tool, reference in (("h1", payload), ("solar", deck)):
        assert (
            shared(reference, fleet, tool)
            == (site / f"fleet/sim/{tool}.json").read_bytes()
        )
    assert not (site / "ingress-jobs.json").exists()
    assert "archive.md" in info["pages"]
    assert not any(p.startswith("archive/") for p in info["pages"])
    assert not (site / "archive").exists()
    assert not (site / "assets/risk").exists()
    assert not list((site / "assets").glob("design-explorer*"))
    assert not list((site / "assets").glob("risk-explorer*"))
    study = json.loads((site / "assets/science.json").read_text(encoding="utf8"))
    assert study["configuration"] == info["modelScope"]
    assert len({tuple(h["index"]) for h in study["hulls"]}) == 27
    assert sum(h["screened"] for h in study["hulls"]) == 18
    assert study["passages"]["blockedReturn"]["returnHours"] is None
    assert study["passages"]["late"]["fits"]
    assert not study["passages"]["late"]["firstSlotReachable"]
    for page, view in (
        ("restarting-sv-blue-dog", "hull"),
        ("mission-simulation", "passage"),
    ):
        source = (site / f"imports/docs/{page}.md").read_text(encoding="utf8")
        assert f'```science-explorer\n{{"view":"{view}"}}' in source
        assert "language-science-explorer" in (site / f"{page}.html").read_text(
            encoding="utf8"
        )
    for page in (site / "imports/docs").rglob("*.md"):
        article = page.read_text(encoding="utf8")
        assert not re.search(
            r"\b(?:IC-?0[123]|NR-?01)\b|\x60{3}design-explorer", article, re.I
        ), page
        if page.name != "archive.md":
            assert "Gorge Challenge" not in article, page
    assert (site / "assets/masthead.css").is_file()
    for asset in ("blue-dog.svg", "blue-dog-small-on-blue.svg"):
        expected = (ROOT / "brand" / asset).read_bytes()
        assert (site / "assets" / asset).read_bytes() == expected
    for name, prefix in (("index.html", ""), ("methods/modeling.html", "../")):
        html = (site / name).read_text(encoding="utf8")
        assert f'src="{prefix}assets/blue-dog.svg"' in html
        assert f'href="{prefix}assets/blue-dog-small-on-blue.svg"' in html
        assert f'href="{prefix}assets/masthead.css"' in html
        assert f'href="{prefix}restarting-sv-blue-dog.html"' in html
    pages = site / "imports/docs"
    assert not any(
        "## Archived passage" in p.read_text(encoding="utf8")
        for p in pages.rglob("*.md")
    )
    passage = (pages / "simulation-studies.md").read_text(encoding="utf8")
    assert "Following current, no return headway" in passage
    assert "BlueDogSciencePassage::Comparison" not in passage
    assert "restoreKnownGoodLocally" in (site / "architecture.html").read_text(
        encoding="utf8"
    )
    test_rendered_internal_links_and_fragments_resolve(site)
