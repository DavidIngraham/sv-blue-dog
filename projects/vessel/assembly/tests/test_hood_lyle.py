"""Offline registration of the visual mesh, six launch presets and approved chart."""

from base64 import b64decode
import json
import numpy as np
import pytest
from projects.vessel.assembly.analysis import hood_lyle as geo, rig_view


def test_display_geometry():
    """Track every assigned native body, including the moving radio, shaft and R1."""
    display = rig_view.browser()
    index = rig_view.inventory()
    assert display["normal"]["face"] - display["storm"]["face"] == pytest.approx(240)
    assert display["normal"]["feed"] - display["storm"]["feed"] == pytest.approx(120)
    axes = json.loads(rig_view.DRIVES.read_bytes())["axes"]
    for kit, name in (("normal", "SC01"), ("storm", "SC01-storm")):
        check = index["checks"][name]
        assert display[kit]["bodies"] == check["checked"]
        assert display[kit]["massKg"] == pytest.approx(check["massG"] * 0.001)
    groups = {}
    for layer, (xyz, ix, palette) in display["roots"].items():
        n = len(xyz) // 3
        assert n == sum(run[1] for run in palette) and len(ix) % 3 == 0
        assert min(ix) >= 0 and max(ix) < n
        groups[layer] = set(run[0] for run in palette)
    for part in index["parts"].values():
        for b in part["bodies"]:
            name = b["name"]
            if part["name"] == "Radio":
                assert name in groups["Radio"]
            if part["name"] in axes:
                selected = axes[part["name"]]["rotating"]
                layer = "Spar" if part["name"] == "Drive-Wing" else "Rudder"
                assert name in groups[layer if name in selected else "K1"]
            if part["name"] == "R1":
                assert (name in groups["Rudder"]) == (name.split()[0] in rig_view.HELM)
    assert {"Wing spar end", "Spar insert", "Rain reflector"} <= groups["W1G"]
    assert {"S1-10 Service tub", "SW-01 Driving pinion"} <= groups["K1"]
    assert {"SW-02 Mast wheel", "SW-03 Hollow spindle"} <= groups["Spar"]
    assert {"SR-04 Split clamp 0", "SR-04 Split clamp 1"} <= groups["Rudder"]


@pytest.fixture(scope="module")
def scene():
    """Build the reviewed atlas once without network or model mutations."""
    spec = geo.read_spec(geo.MANIFEST)
    package = geo.charts.load_package()
    return geo.compile_atlas(spec, package), package


def test_visual_frame(scene):
    """Check west/east ordering and shared scene, chart, terrain and bridge coordinates."""
    atlas, (data, meta) = scene
    assert [atlas["longitude"], atlas["latitude"]] == pytest.approx(meta["origin"])
    f = geo.reach.LocalFrame(*meta["origin"])
    sites = atlas["sites"]
    assert [s["name"] for s in sites] == [s["name"] for s in meta["sites"]]
    assert all(s["x"] < t["x"] for s, t in zip(sites, sites[1:]))
    for site, entry in zip(sites, meta["sites"], strict=True):
        e, n = f.project(site["longitude"], site["latitude"])
        assert [e, n] == pytest.approx([site["x"], site["y"]])
        assert site["minimum"] > 0
        assert (
            geo.cell_cm(data, meta, e, n)
            == entry["cellCm"]
            == round(100 * site["depth"])
        )
        assert all(0 < m <= 12000 for m in site["fetch"])
        for w in site["weather"].values():
            assert w["jonswap"]["depth"] == site["depth"]
    parts = np.array(atlas["bridge"])
    assert np.max(np.linalg.norm(parts[:-1, 1] - parts[1:, 0], axis=1)) < 2
    assert 1200 < np.linalg.norm(parts[:, 1] - parts[:, 0], axis=1).sum() < 1300
    mesh = atlas["mesh"]
    vertices = np.frombuffer(b64decode(mesh["vertices"]), dtype="<u2").reshape(-1, 3)
    triangles = np.frombuffer(
        b64decode(mesh["indices"]), dtype="<u4" if mesh["wide"] else "<u2"
    ).reshape(-1, 3)
    assert triangles.max() < len(vertices)
    assert vertices[:, 2].min() == 0 and vertices[:, 2].max() > 5000
    assert atlas["imagery"].startswith("data:image/jpeg;base64,")


def test_regional_departures(scene):
    """All regional departures share the BD02 pin while preserving the local fixtures."""
    atlas, (_, meta) = scene
    scenes = {"clear": {"scenario": {}}}
    maps = {"clear": {"policy": {}, "levels": [[0, {}]], "package": [1]}}
    first = geo.install(scenes, maps, atlas, "Hood River Bridge")
    assert scenes["Hood River Bridge"] is first
    assert maps["clear"]["package"] == [1]
    for site in atlas["sites"]:
        chart = scenes[site["name"]]["reach"]
        assert chart["region"]["origin"] == [site["x"], site["y"]]
        assert chart["region"]["target"] == [50, 0]
        assert (
            chart["policy"]["reach"] == chart["levels"][0][1]["reach"] == meta["reach"]
        )
        assert chart["policy"]["reference"] == meta["reference"]
        assert chart["checksum"] == meta["crc32"] and not chart["package"]
    with pytest.raises(ValueError):
        geo.install(scenes, maps, atlas, "Missing")
