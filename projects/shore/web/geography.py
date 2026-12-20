"""Pack the retained 3DEP and NAIP crops for token-free Cesium playback.

Usage: python -m projects.shore.web.geography build/analysis/shore/geography.
Local files are data for display only. No chart, gauge or clearance datum is
derived from the appearance or elevation of the pictured shoreline.
"""

import hashlib
import json
from pathlib import Path
import argparse

import numpy as np

SOURCE = Path(__file__).resolve().parents[3] / "evidence/course/hood-lyle"


def build(folder):
    """Validate both retained derivatives and write a north-first, little-endian DEM."""
    spec = json.loads((SOURCE / "sources.json").read_bytes())
    folder.mkdir(exist_ok=True, parents=True)
    for entry in ("imagery", "elevation"):
        item = spec[entry]
        if (
            hashlib.sha256((SOURCE / item["file"]).read_bytes()).hexdigest()
            != item["sha256"]
        ):
            raise ValueError("Changed retained " + entry)
    # Cesium's combined ESM distribution eagerly imports the legacy widget UI.
    # Knockout probes the global with indirect eval even without any widgets.
    # Keep both the pinned upstream copyright and the site's strict CSP. Only
    # use CesiumWidget, never the expression-evaluating Viewer bindings.
    cesium = Path(__file__).resolve().parent / "node_modules/cesium"
    engine = (cesium / "Build/Cesium/index.js").read_bytes()
    probe = b'(0,eval)("this")'
    if engine.count(probe) != 1:
        raise ValueError("Review Cesium's global binding before updating")
    version = json.loads((cesium / "package.json").read_bytes())["version"]
    note = f"// SV Blue Dog uses globalThis for the Knockout global probe in CesiumJS {version}.\n"
    (folder / "engine.js").write_bytes(
        note.encode() + engine.replace(probe, b"globalThis")
    )
    terrain = spec["elevation"]
    with np.load(SOURCE / terrain["file"]) as dem:
        x, y, z = (dem[k] for k in ("x", "y", "z"))
    if not (
        np.isfinite(z).all()
        and z.shape == (len(y), len(x))
        and np.allclose(np.diff(x), 1 / 3600)
        and np.allclose(np.diff(y), -1 / 3600)
    ):
        raise ValueError("Expected north-first 3DEP crop in arc-seconds")
    image = (SOURCE / spec["imagery"]["file"]).read_bytes()
    height = z.astype("<f4").tobytes()
    meta = dict(
        west=x[0],
        north=y[0],
        width=len(x),
        height=len(y),
        bounds=spec["bounds"],
        water=terrain["visualZeroM"],
        sites=spec["sites"],
        sha256=hashlib.sha256(height).hexdigest(),
        photo=spec["imagery"]["sha256"],
        credit=spec["rights"]["credit"],
    )
    (folder / "imagery.jpg").write_bytes(image)
    (folder / "relief.bin").write_bytes(height)
    (folder / "region.json").write_text(
        json.dumps(meta, indent=2) + "\n", encoding="utf8"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    build(parser.parse_args().out)
