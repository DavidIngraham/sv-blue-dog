"""Extract the 960 mm SC-01 operational instrument from the checked CAD display.

Run ``uv run python -m studies.fleet.pose`` from the checkout. Only --write
updates the self-contained browser payload. Coordinates and marker positions
come from the same assembly as the sailing cartridge. This is a display LOD.
"""

import argparse
import base64
from collections import Counter
import hashlib
import json
from pathlib import Path

import numpy as np

from projects.vessel.assembly.analysis import rig_view

CONCEPT = Path(__file__).with_name("concept")
STATION = rig_view.ROOT / "projects/shore/web"
SCALE = 25000  # 40 micrometres per signed 16-bit step, construction frame in m.


def component(layer, name, vertices):
    """Select visible bodies plus two internal devices for reported fault location."""
    if layer == "K1":
        if name == "Closed hull":
            return "hull"
        if name in {"Ballast shoe", "Sealed blade", "Optical probe"}:
            return "keel"
        if name.startswith("PV2 "):
            # The protective transparent face is omitted to show actual cut cells.
            if " cut " in name:
                return "cell"
            if " tap " in name or name.endswith(("carrier", "circuit")):
                return "panel"
        elif name == "Local leak electrodes" or name.startswith("Wet sense "):
            return "leak"
        elif name.startswith("R1-") or vertices[:, 2].max() >= 12450:
            return "deck"
    if layer == "W1G":
        return "wind"
    if layer == "Rudder":
        return "rudder"
    if layer == "Radio" and name.startswith(("LTE ", "SARA-R510S")):
        return "modem"
    if layer == "Rig960" and name in ("Wing wrap", "Crown cap", "Root cap"):
        return "sail"
    if layer == "Spar" and name == "SW-03 Hollow spindle":
        return "shaft"
    return None


def encode(array, signed):
    """Pack values in little-endian order after rejecting overflow."""
    a = np.asarray(array)
    if signed:
        a = np.rint(a * (SCALE / 100000))
    if np.min(a) < (-32768 if signed else 0) or np.max(a) >= (
        32768 if signed else 65536
    ):
        raise ValueError("16-bit display range exceeded")
    return base64.b64encode(a.astype("<i2" if signed else "<u2").tobytes()).decode()


def geometry():
    """Bind body identity, movement axes, fault markers and CG to checked SC-01."""
    model = rig_view.browser()
    ledger = rig_view.CAD / "Checks.json"
    checks = json.loads(ledger.read_bytes())
    manifest = rig_view.INDEX.read_bytes().replace(b"\r\n", b"\n")
    if (
        hashlib.sha256(manifest).hexdigest()
        != checks["inputs"]["projects/vessel/assembly/candidates/reference/cad/Assembly-index.json"]
    ):
        raise ValueError("Assembly and loading do not match")
    case = checks["cases"]["SC01"]["withProvision"]
    parts = json.loads(manifest)["parts"]

    def centre(name):
        matches = [
            np.add(body["centerMm"], part["translateMm"])
            for part in parts.values()
            for body in part["bodies"]
            if body["name"] == name
        ]
        (xyz,) = matches
        return np.round(xyz * 0.001, 7).tolist()

    mast = centre("Spar")[:2]
    helm = centre("R1-06 Stock")[:2]
    if mast != centre("Wing spar end")[:2] or mast[1] or helm[1]:
        raise ValueError("Recheck off-centre pivots")
    anchors = {
        "Wind sensor": centre("Rain reflector"),
        "Leak": centre("Local leak electrodes"),
        "Cat-M": centre("SARA-R510S-01B"),
        "Helm": np.mean(
            [centre("R1-04 Port cheek"), centre("R1-04 Starboard cheek")], axis=0
        ).tolist(),
    }
    counts = Counter()
    batches = {}
    for layer in ("K1", "Spar", "Rig960", "W1G", "Rudder", "Radio"):
        raw, ix, bodies = model["roots"][layer]
        vertices = np.asarray(raw).reshape(-1, 3)
        triangles = np.asarray(ix).reshape(-1, 3)
        low = 0
        for name, count, tint in bodies:
            high = low + count
            points = vertices[low:high]
            group = component(layer, name, points)
            if group:
                faces = (
                    triangles[(triangles[:, 0] >= low) & (triangles[:, 0] < high)] - low
                )
                if faces.min() < 0 or faces.max() >= count:
                    raise ValueError("Cross-component triangle in " + name)
                coords, indices = batches.setdefault((group, tint), ([], []))
                indices.extend((faces + len(coords)).tolist())
                coords.extend(points.tolist())
                counts[group] += 1
            low = high
        if low != len(vertices):
            raise ValueError("Invalid body partition")
    if counts["cell"] != 144 or counts["wind"] != 17 or counts["rudder"] != 17:
        raise ValueError("Recheck panel and moving group membership")
    return dict(
        model="SC-01-PV2-960",
        index=model["index"],
        ledger=hashlib.sha256(ledger.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
        scale=SCALE,
        counts=counts,
        cg=(np.array(case["cgMm"]) * 0.001).tolist(),
        waterline=case["waterlineMm"] * 0.001,
        mast=mast[0],
        helm=helm[0],
        anchors=anchors,
        groups=[
            [role, tint, encode(xyz, True), encode(idx, False)]
            for (role, tint), (xyz, idx) in batches.items()
        ],
    )


def main():
    """Check the current payload or replace it on explicit request."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    data = geometry()
    script = "// SC-01 CAD derivative. Generated by studies/fleet/pose.py\n"
    script += (
        "globalThis.poseGeometry=" + json.dumps(data, separators=(",", ":")) + ";\n"
    )
    outputs = {
        STATION / "pose-geometry.js": script,
        CONCEPT / "pose-geometry.js": script,
        CONCEPT / "pose.js": (STATION / "pose.js").read_text(encoding="utf-8"),
    }
    for path, body in outputs.items():
        if args.write:
            path.write_text(body, encoding="utf-8", newline="\n")
        elif path.read_text(encoding="utf-8") != body:
            raise ValueError(f"Rebuild stale {path} with --write")
    print(
        data["model"],
        data["index"],
        sum(data["counts"].values()),
        "bodies",
        len(script),
        "bytes",
    )


if __name__ == "__main__":
    main()
