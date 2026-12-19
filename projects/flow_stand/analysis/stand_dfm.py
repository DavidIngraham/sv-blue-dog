"""Audit the generated FlowStand meshes, P1S projects and local Bambu proof paths."""

from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile

import numpy as np

from .stand_slice import CAD, OUT, APP


def digest(p):
    """Hash the artefact on disk, including uncommitted changes."""
    return sha256(p.read_bytes()).hexdigest()


def honeycomb(layer, offset=0):
    """Check mid-wall deposits in all three directions across the tile interior.

    Use straight positive relative-E moves at one layer. Locations in mm are
    relative to the measured toolpath extent to allow plate translation.
    This samples midpoints, not adhesion, junction continuity or wall thickness.
    """
    prev = None
    edges = []
    for line in layer.splitlines():
        match = re.match(r"G1 X([\d.]+) Y([\d.]+)(?: E([.\d]+))?", line)
        if match:
            q = np.array([float(match[1]), float(match[2])])
            if match[3] and float(match[3]) > 0 and prev is not None:
                edges.append((prev, q))
            prev = q
    points = np.array(edges)
    origin = (points.min(axis=(0, 1)) + points.max(axis=(0, 1))) / 2
    origin[0] += offset
    start = points[:, 0]
    v = points[:, 1] - start
    errors = []
    for i in range(-6, 7):
        for j in range(-5, 6):
            for angle in np.arange(3) * np.pi / 3:
                d = (
                    origin
                    + [
                        i * 8 * np.sqrt(3) + 8 * np.sin(angle),
                        16 * (j + 0.5 * (i % 2)) + 8 * np.cos(angle),
                    ]
                    - start
                )
                fraction = np.clip(
                    (v * d).sum(1) / np.maximum(1e-10, (v * v).sum(1)), 0, 1
                )
                errors.append(np.linalg.norm(d - v * fraction[:, None], axis=1).min())
    assert max(errors) < 0.3
    return dict(samples=len(errors), max_offset_mm=round(float(max(errors)), 4))


def main():
    """Reject stale geometry or profiles and retain layer flags for workshop review."""
    report = json.loads((CAD / "slicing.json").read_text())
    parts = {}
    sources = {}
    for key, driver in [
        ("geometry", "stand_parts"),
        ("desk", "stand_desk"),
        ("plate", "stand_plate"),
        ("swap", "stand_swap"),
    ]:
        data = json.loads((CAD / f"{key}.json").read_text())
        assert data["source"] == digest(Path(__file__).with_name(driver + ".py"))
        parts.update(data["parts"])
    assert data["base"] == digest(CAD / "desk.json")
    assert json.loads((CAD / "desk.json").read_text())["base"] == digest(
        CAD / "geometry.json"
    )
    assert json.loads((CAD / "plate.json").read_text())["base"] == digest(
        CAD / "geometry.json"
    )
    assert json.loads((CAD / "plate.json").read_text())["tile_source"] == digest(
        Path(__file__).with_name("stand_desk.py")
    )
    assert set(report) == set(parts)
    for f in ("stand_dfm.py", "stand_slice.py"):
        sources[f] = digest(Path(__file__).with_name(f))
    for f in ("geometry.json", "desk.json", "swap.json", "plate.json", "slicing.json"):
        sources[f] = digest(CAD / f)
    rows = {}
    for name, meta in report.items():
        assert (
            digest(CAD / "parts" / (name + ".stl"))
            == meta["stl"]
            == parts[name]["sha256"]
        )
        assert digest(CAD / "projects" / (name + ".3mf")) == meta["project"]
        proof = OUT / ("proof-" + name + ".3mf")
        with ZipFile(proof) as z:
            raw = z.read("Metadata/plate_1.gcode")
        g = raw.decode(errors="replace")
        profile = dict(re.findall(r"^; (\w+) = (.+)$", g, re.M))
        light = name in ("20-spreader", "21-frame", "22-grid")
        loops = (
            2
            if light
            else 6
            if name.startswith(("08-", "11-", "16-"))
            else 12
            if name.startswith("13-")
            else 4
        )
        expected = dict(
            layer_height="0.2",
            enable_support="0",
            filament_type="PETG",
            wall_loops=str(loops),
            sparse_infill_density="10%" if light else "40%" if loops == 6 else "25%",
            brim_type="no_brim" if name.startswith(("12-", "22-")) else "outer_only",
        )
        if light:
            expected.update(
                top_shell_layers="3",
                bottom_shell_layers="3",
                top_shell_thickness="1",
                sparse_infill_pattern="gyroid",
            )
        for k, v in expected.items():
            assert profile[k] == v, (name, k, profile[k])
        layers = g.split("; Z_HEIGHT: ")[1:]
        assert (
            layers
            and abs(
                float(layers[-1].splitlines()[0])
                - parts[name].get("bounds", parts[name].get("bounds_mm"))[2]
            )
            <= 0.11
        )
        features = {
            feature: [
                float(b.splitlines()[0]) for b in layers if "; FEATURE: " + feature in b
            ]
            for feature in ("Bridge", "Overhang wall", "Support")
        }
        assert not features["Support"]
        if not name.startswith(("11-", "16-")):
            assert not features["Overhang wall"]
        row = dict(
            layers=len(layers),
            profile=expected,
            flags_mm=features,
            gcode_sha256=sha256(raw).hexdigest(),
        )
        if name in ("12-honeycomb", "22-grid"):
            assert profile["wall_generator"] == "arachne"
            row["walls"] = {
                i + 1: honeycomb(layers[i], 2 if name == "22-grid" and i < 30 else 0)
                for i in (1, 90, 179)
            }
        rows[name] = row
        print(name, len(layers), features)
    (CAD / "dfm.json").write_text(
        json.dumps(
            dict(inputs=sources, slicer_sha256=digest(APP), parts=rows), indent=2
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
