"""Package M1 as one local HTML file using the replay project's Three.js."""

import base64
import json
from pathlib import Path

from hashlib import sha256


def main():
    """Fail on stale CAD inputs before embedding the geometry and MIT license."""
    out = Path("projects/vessel/rig/mast/cad")
    info = json.loads((out / "geometry.json").read_text())
    for file, stamp in info["sha256"].items():
        if sha256(Path(file).read_bytes()).hexdigest() != stamp:
            raise ValueError(file)
    three = Path("projects/simulation/replay/node_modules/three")
    library = (three / "build/three.cjs").read_text(encoding="utf8")
    license_text = (three / "LICENSE").read_text(encoding="utf8")
    glb = base64.b64encode((out / "M1.glb").read_bytes()).decode()
    page = Path(__file__).with_suffix(".html").read_text(encoding="utf8")
    page = page.replace("/*THREE*/", "/*" + license_text + "*/\n" + library)
    page = page.replace("__GLB__", glb).replace("__PARTS__", json.dumps(info["parts"]))
    (out / "Explore.html").write_text(page, encoding="utf8")


if __name__ == "__main__":
    main()
