"""Render the authored simulator/firmware SysML views without redrawing their graph.

Run from the repository with ``python -m projects.simulation.architecture.render``.
The pinned native client resolves all model and view sources and produces DOT.
Graphviz writes SVG and PNG previews from that unmodified native output. Artifacts
and source/runtime provenance go to build/analysis/simulator-architecture. Failure
to parse, resolve, render or locate Graphviz stops the command; no fallback graph
or independent SysML relationship interpretation is used.
"""

from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import ROOT, model_files, parse_model
from tools.publishing.build import blocks
from tools.publishing.views import ViewBlock


def main():
    """Render current authored architecture views and retain native graph data."""
    article = ROOT / "docs/mission-simulation.md"
    selected = [
        ViewBlock.parse(token.info, token.content)
        for token in blocks(article.read_text(encoding="utf-8"))
        if token.info.startswith(
            ("sysml-view Page_simulator_", "sysml-view Page_firmware_")
        )
    ]
    if not selected:
        raise ValueError("No authored simulator views found")
    sources = [(str(p), p.read_text(encoding="utf-8")) for p in model_files()]
    sources.extend(
        (f"simulator-view-{index}.sysml", block.source)
        for index, block in enumerate(selected)
    )
    model = parse_model(sources, strict=True)
    if model.diagnostics:
        raise ValueError([str(d) for d in model.diagnostics])
    dot = shutil.which("dot")
    if not dot:
        raise RuntimeError("Graphviz dot must be installed for native DOT previews")
    output = ROOT / "build/analysis/simulator-architecture"
    output.mkdir(parents=True, exist_ok=True)
    for block in selected:
        view = model.render_view(
            block.target,
            form="dot",
            direction=block.direction,
            show=["keywords", "typings", "edge-labels"],
            compartments="most",
        )
        stem = block.target.replace("::", "-")
        path = output / f"{stem}.dot"
        path.write_text(view.text, encoding="utf-8")
        (output / f"{stem}.json").write_text(
            json.dumps(asdict(view), default=str, indent=2), encoding="utf-8"
        )
        for form in ("svg", "png"):
            subprocess.run(
                [dot, f"-T{form}", str(path), "-o", str(output / f"{stem}.{form}")],
                check=True,
            )
        print(
            f"Rendered {block.target}: {len(view.nodes)} nodes, {len(view.edges)} edges"
        )
    (output / "provenance.json").write_text(
        json.dumps(
            {
                "runtimeRevision": REVISION,
                "modelHash": model.hash,
                "sources": {
                    name: hashlib.sha256(text.encode("utf-8")).hexdigest()
                    for name, text in sources
                },
                "views": [block.target for block in selected],
            },
            indent=2,
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
