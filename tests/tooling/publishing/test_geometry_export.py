"""Check export geometry independently of the browser renderer."""

import numpy as np
import pytest
import trimesh
from tools.boat_analysis.geometry.export import exterior, TO_GLTF


def test_tetrahedron_exterior_is_closed_outward_and_volume_preserving():
    t = np.array([[[0, 0, 0], [2, 0, 0], [0, 3, 0], [0, 0, 4]]], dtype=float)
    for order in ([0, 1, 2, 3], [3, 1, 2, 0]):
        mesh = exterior(t[:, order])
        assert mesh.is_watertight and mesh.is_winding_consistent
        assert mesh.volume == pytest.approx(4.0)
        assert np.allclose(mesh.bounds, [[0, 0, 0], [2, 3, 4]])


def test_shared_internal_face_is_removed():
    t = np.array(
        [
            [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]],
            [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, -1]],
        ],
        float,
    )
    mesh = exterior(t)
    assert len(mesh.faces) == 6
    assert mesh.volume == pytest.approx(1 / 3)
    assert np.linalg.det(TO_GLTF) == pytest.approx(1)


def test_glb_preserves_hull_volume_and_dimensions(tmp_path):
    """Check coordinate convention and float32 round-trip on a synthetic tapered hull."""
    from tools.boat_analysis.geometry.hull import tapered_hull_geometry

    cells = tapered_hull_geometry(1.1, 0.45, 0.16, 0.12, 1.5)
    original = exterior(cells)
    shown = original.copy()
    shown.vertices = shown.vertices @ TO_GLTF.T
    path = tmp_path / "hull.glb"
    trimesh.Scene({"hull": shown}).export(path)
    mesh = trimesh.load(path, force="scene").geometry["hull"]
    assert mesh.is_watertight
    assert mesh.volume == pytest.approx(original.volume, rel=1e-5)
    recovered = mesh.vertices @ TO_GLTF
    assert np.allclose(recovered.min(axis=0), original.bounds[0], atol=1e-6)
    assert np.allclose(recovered.max(axis=0), original.bounds[1], atol=1e-6)
