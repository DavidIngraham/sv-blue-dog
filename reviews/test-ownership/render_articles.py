"""Render selected prose articles and check their local links without publication.

Native view fences require --native, which uses the publishing pipeline's native
renderer and materializer. Without it, this checks prose-only articles.
Rendered HTML and a link-count receipt are generated under build/analysis.
"""

import argparse
import json
from pathlib import Path
from urllib.parse import unquote, urlsplit

from tools.boat_analysis.model.runtime import ROOT
from tools.publishing.build import body_html, materialize, scoped_blocks
from tools.publishing.views import render_blocks


def main():
    """Render each selected repository article and reject missing local targets."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prefix", required=True)
    parser.add_argument("--native", action="store_true")
    parser.add_argument("articles", nargs="+")
    args = parser.parse_args()
    output = ROOT / "build/analysis"
    receipt = {}
    for filename in args.articles:
        article = (ROOT / filename).resolve()
        if not article.is_relative_to(ROOT):
            raise ValueError("Article must belong to the repository")
        source = article.read_text(encoding="utf-8")
        blocks = scoped_blocks(source)
        if blocks:
            if not args.native:
                raise ValueError(
                    "Native view articles require --native materialization"
                )
            directory = output / (args.prefix + "-native-views") / Path(filename).stem
            directory.mkdir(parents=True, exist_ok=True)
            source = materialize(source, render_blocks(blocks, directory))
        links = []

        def link(target, image):
            """Resolve repository links while leaving remote and fragment URLs intact."""
            parsed = urlsplit(target)
            if parsed.path and not parsed.scheme and not parsed.netloc:
                path = (article.parent / unquote(parsed.path)).resolve()
                if not path.exists():
                    raise ValueError(f"Missing link from {filename}: {target}")
                links.append(target)
            return target

        rendered = body_html(source, link)
        name = Path(filename).stem
        destination = output / (args.prefix + "-" + name + ".html")
        destination.write_text(rendered, encoding="utf-8")
        receipt[filename] = dict(
            localLinks=len(links),
            nativeViews=len(blocks),
            html=str(destination.relative_to(ROOT)),
        )
        (output / (args.prefix + "-articles.partial.json")).write_text(
            json.dumps(receipt, indent=2) + "\n", encoding="utf-8"
        )
        print("Rendered", filename, flush=True)
    path = output / (args.prefix + "-articles.json")
    path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
