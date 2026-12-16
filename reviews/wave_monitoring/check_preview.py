"""Check links, fragments and images within the ten-page review build.

Links to intentionally omitted articles are listed separately and checked against
authored files. Their unrendered fragments are outside this scoped check; the full
publication test remains the CI gate. No missing in-scope link is ignored.
"""

import argparse
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import posixpath
import shutil
from urllib.parse import unquote, urlsplit

from tools.boat_analysis.model.runtime import ROOT


class Links(HTMLParser):
    """Collect rendered anchors and local document/image references."""

    def __init__(self, text):
        super().__init__()
        self.ids, self.links, self.images = set(), [], []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        """Retain only attributes relevant to local reader navigation."""
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if tag == "a" and "href" in attrs:
            self.links.append(attrs["href"])
        if tag == "img" and "src" in attrs:
            self.images.append(attrs["src"])


def main():
    """Write a scope-explicit receipt or fail for missing rendered destinations."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preview", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--localize-images", action="store_true")
    args = parser.parse_args()
    preview = args.preview.resolve()
    localized = 0
    if args.localize_images:
        # Publishing intentionally pins repository images to Git. A local preview
        # of uncommitted figures instead copies the existing authored bytes; it
        # never downloads media or changes the publishing implementation.
        revision = json.loads((preview / "build.json").read_text())["revision"]
        prefix = (
            f"https://raw.githubusercontent.com/DavidIngraham/sv-blue-dog/{revision}/"
        )
        for page in preview.rglob("*.html"):
            text = page.read_text(encoding="utf-8")
            for image in Links(text).images:
                if not image.startswith(prefix):
                    continue
                relative = Path(unquote(image[len(prefix) :]))
                source = (ROOT / relative).resolve()
                assert source.is_relative_to(ROOT) and source.is_file(), image
                destination = (preview / "source-assets" / relative).resolve()
                assert destination.is_relative_to(preview / "source-assets"), image
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, destination)
                href = posixpath.relpath(
                    destination.relative_to(preview).as_posix(),
                    page.parent.relative_to(preview).as_posix(),
                )
                text = text.replace(
                    'src="' + escape(image, quote=True) + '"',
                    'src="' + escape(href, quote=True) + '"',
                )
                localized += 1
            page.write_text(text, encoding="utf-8")
    pages = {p: Links(p.read_text(encoding="utf-8")) for p in preview.rglob("*.html")}
    omitted, checked, images = set(), 0, 0
    for page, content in pages.items():
        for href in content.links:
            url = urlsplit(href)
            if url.scheme or url.netloc:
                continue
            target = (page.parent / unquote(url.path)).resolve() if url.path else page
            if target not in pages and target.suffix == ".html":
                authored = (
                    ROOT / "docs" / target.relative_to(preview).with_suffix(".md")
                )
                assert authored.exists(), (page, href)
                omitted.add(str(target.relative_to(preview)))
                continue
            assert target.exists(), (page, href)
            if url.fragment and target in pages:
                assert unquote(url.fragment) in pages[target].ids, (page, href)
            checked += 1
        for src in content.images:
            url = urlsplit(src)
            if url.scheme or url.netloc:
                continue
            assert (page.parent / unquote(url.path)).is_file(), (page, src)
            images += 1
    report = dict(
        renderedPages=len(pages),
        renderedLinksChecked=checked,
        localImagesChecked=images,
        sourceImagesLocalized=localized,
        omittedArticles=sorted(omitted),
        scope="Rendered targets/fragments and images; omitted article existence only",
    )
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
