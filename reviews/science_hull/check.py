"""Cross-check the tick reduction against the exported CAD under static heel.

Use a completed H1 run directory. The deck is sealed, trim is fixed and all
loads are rigid. Resolve sinkage at each heel, excluding appendage displacement,
wing buoyancy, flooding, free surfaces and wave effects. No capsize acceptance.
"""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np
import trimesh
from scipy.optimize import brentq
from scipy.spatial.transform import Rotation


def digest(path):
    """SHA-256 of an exact file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def submerged(vertices, faces, height):
    """Integrate oriented tetrahedra with their apex in the cut plane.

    The missing waterplane cap contributes zero signed volume and first moment
    because all its vertices lie in that plane. Return m³ and centroid in
    the rotated frame at the original construction datum.
    """
    origin = np.array([0.0, 0.0, height])
    v, f, _ = trimesh.intersections.slice_faces_plane(
        vertices, faces, [0.0, 0.0, -1.0], origin
    )
    if not len(f):
        return 0.0, np.zeros(3)
    tri = v[f] - origin
    dv = np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])) / 6
    volume = dv.sum()
    if volume <= 0:
        return 0.0, np.zeros(3)
    return volume, origin + np.einsum("i,ij->j", dv, tri.sum(axis=1)) / (4 * volume)


def band_arm(r, c, s):
    """Positive restoring lever (m) of the simulator columns in flat water."""
    lo, hi, area, _, _, sy = np.array(r["bands"]).T
    weight, offset, _, _ = np.array(r["strips"]).T
    y = np.r_[-offset, offset][:, None] * sy
    area = np.tile(weight, 2)[:, None] * area
    mid = (lo + hi) / 2

    def wet(level):
        return np.clip((hi - lo) / 2 + (level - y * s - mid * c) / abs(c), 0.0, hi - lo)

    level = brentq(lambda h: np.sum(wet(h) * area / 2) - r["volumeM3"], -2, 2)
    thickness = wet(level)
    z = mid - np.sign(c) * (hi - lo - thickness) / 2
    return (
        np.sum(thickness * area / 2 * ((z - r["cgM"][2]) * s - y * c)) / r["volumeM3"]
    )


def check(mesh, r, angle):
    """Solve fixed-trim immersion and compare righting arms at heel in degrees."""
    rotation = Rotation.from_euler("x", angle, degrees=True)
    v = rotation.apply(mesh.vertices)
    f = mesh.faces
    target = r["volumeM3"]
    h = brentq(
        lambda z: submerged(v, f, z)[0] - target,
        v[:, 2].min() - 0.001,
        v[:, 2].max() + 0.001,
        xtol=1e-9,
    )
    vol, cb = submerged(v, f, h)
    cg = rotation.apply(np.array(r["cgM"]) + [0, 0, r["waterlineM"]])
    rad = np.deg2rad(angle)
    return dict(
        heelDeg=angle,
        cadGZm=cg[1] - cb[1],
        bandGZm=band_arm(r, np.cos(rad), np.sin(rad))
        if abs(np.cos(rad)) > 1e-8
        else None,
        levelM=h,
        trimResidualM=cb[0] - cg[0],
        volumeResidualM3=vol - target,
    )


def audit(run, chord):
    """Return a fingerprinted comparison for an existing, intact CAD export."""
    manifest = json.loads((run / "provenance.json").read_text())
    for name in ("candidate.json", "H1.sc"):
        if digest(run / name) != manifest["artifacts"][name]:
            raise ValueError(f"Changed {name}")
    data = json.loads((run / "candidate.json").read_text())
    if data["fingerprint"] != manifest["fingerprint"]:
        raise ValueError("Mixed candidates")
    r = data["geometry"]
    with tempfile.TemporaryDirectory(dir=run.parent) as directory:
        path = Path(directory) / "shell.stl"
        subprocess.run(
            [
                "solidcraft-cli",
                "run",
                "--in",
                str(run / "H1.sc"),
                "--out",
                str(path),
                "--chord",
                str(chord),
                "--quiet",
            ],
            check=True,
        )
        mesh = trimesh.load_mesh(path)
        mesh.apply_scale(0.001)
        if not mesh.is_volume:
            raise ValueError("CAD tessellation is not a watertight volume")
        return dict(
            fingerprint=data["fingerprint"],
            runtime=manifest["runtime"],
            driver=digest(Path(__file__)),
            cad=digest(run / "H1.sc"),
            stl=digest(path),
            chordMm=chord,
            solidcraft=subprocess.check_output(
                ["solidcraft-cli", "--version"], text=True
            ).strip(),
            trimesh=trimesh.__version__,
            triangles=len(mesh.faces),
            enclosedM3=mesh.volume,
            rows=[
                check(mesh, r, a)
                for a in [0, 5, 15, 35, 49, 60, 75, 90, 120, 150, 175, 180]
            ],
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--chord", type=float, default=0.3)
    args = parser.parse_args()
    print(json.dumps(audit(args.run, args.chord), indent=2, allow_nan=False))
