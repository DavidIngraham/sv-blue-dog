"""Bind the sealed platform kit to both browser displays.

Regenerate the retained blank proxy with
`uv run python -m projects.shore.web.blank --refresh <SolidCraft OBJ path>`.
The mesh must be exported from this checkout's K1-Blank.sc in the original
millimetre frame. Ordinary publication needs no vendor CAD installation.
The original loaded display mesh remains immutable.
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from projects.vessel.assembly.analysis import rig_view, sea_trials
from studies.fleet.pose import encode

PROXY = Path(__file__).with_name("blank-mesh.json")
NAME = "K1 blank"
REMOVED = frozenset({"Lab cover", "Optical probe"})


def source():
    """Require the current unbored cover and the same trial mass evidence."""
    sha = hashlib.sha256(
        sea_trials.PART.read_bytes().replace(b"\r\n", b"\n")
    ).hexdigest()
    fit = json.loads(sea_trials.EVIDENCE.read_bytes())
    if (
        sha != fit["inputs"]["projects/vessel/assembly/cad/K1/K1-Blank.sc"]
        or fit["component"]["name"] != NAME
    ):
        raise ValueError("Regenerate blank-fit.json from the installed CAD")
    return sha, fit["component"]


def _check(mesh):
    sha, part = source()
    if mesh["sha256"] != sha or mesh["name"] != NAME:
        raise ValueError("Mismatch between blank cover drawing and display asset")
    points = np.array(mesh["points"], dtype=np.float64).reshape(-1, 3) / 100
    faces = np.asarray(mesh["faces"], dtype=np.int64).reshape(-1, 3)
    if faces.min() < 0 or faces.max() >= len(points):
        raise ValueError("Invalid blank topology")
    a, b, c = points[faces].transpose(1, 0, 2)
    signed = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6
    v = signed.sum()
    low, high = points.min(axis=0), points.max(axis=0)
    if (
        not np.allclose(low, part["bounds"]["min"], atol=0.01)
        or not np.allclose(high, part["bounds"]["max"], atol=0.01)
        or not np.isclose(abs(v) * part["density"] / 1000, part["massG"], rtol=0.0001)
        or not np.allclose(
            ((a + b + c) * signed[:, None]).sum(axis=0) / (4 * v),
            part["centerMm"],
            atol=0.01,
        )
    ):
        raise ValueError(
            "Blank display mass, bounds or centroid differs from the checked CAD"
        )
    return mesh


def refresh(path):
    """Retain one checked SolidCraft display body at 0.01 mm resolution."""
    [(name, tint, points, faces)] = rig_view.read_obj(path)
    mesh = dict(
        sha256=source()[0],
        name=name,
        color=tint,
        points=np.rint(points * 100).astype(int).ravel().tolist(),
        faces=faces.ravel().tolist(),
    )
    _check(mesh)
    PROXY.write_text(
        json.dumps(mesh, separators=(",", ":")) + "\n", encoding="ascii", newline="\n"
    )


def platform(data):
    """Return new jobs, service identity, and replacements for the loaded keel.

    The browser applies a checked body removal and insertion to its existing
    K1 display array. The instrument reads just its precomputed keel groups.
    Both shifts use the selected provisioned CG and waterline. No authority,
    predictions or coverage are inherited from the loaded installation.
    """
    mesh = _check(json.loads(PROXY.read_bytes()))
    jobs = {k: sea_trials.blank_job(v) for k, v in data["jobs"].items()}
    load = jobs[data["initial"]]["sea"]["installed"]
    if any(v["sea"]["installed"] != load for v in jobs.values()):
        raise ValueError("Unexpected installation change between launch sites")
    raw, indices, bodies = data["renderer"]["production"]["roots"]["K1"]
    points = np.asarray(raw, dtype=np.int64).reshape(-1, 3)
    faces = np.asarray(indices, dtype=np.int64).reshape(-1, 3)
    if any(sum(1 for n, *_ in bodies if n == name) != 1 for name in REMOVED):
        raise ValueError("Unexpected K1 interface")
    keel = []
    start = 0
    for name, count, tint in bodies:
        high = start + count
        if name in {"Ballast shoe", "Sealed blade"}:
            ix = faces[(faces[:, 0] >= start) & (faces[:, 0] < high)] - start
            if ix.min() < 0 or ix.max() >= count:
                raise ValueError("Cross-component face in keel")
            keel.append(
                ["keel", tint, encode(points[start:high], True), encode(ix, False)]
            )
        start = high
    if len(keel) != 2 or start != len(points):
        raise ValueError("Missing fixed keel bodies")
    keel.append(
        [
            "keel",
            mesh["color"],
            encode(mesh["points"], True),
            encode(mesh["faces"], False),
        ]
    )
    return dict(
        jobs=jobs,
        service={name: sea_trials.service_profile(job) for name, job in jobs.items()},
        index=data["index"],
        mesh=mesh,
        removed=sorted(REMOVED),
        pose=dict(
            index=data["index"],
            model=load["identity"],
            ledger=load["ledgerSha256"],
            cg=load["cgM"],
            waterline=load["waterlineM"],
            keel=keel,
        ),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", type=Path, required=True)
    refresh(parser.parse_args().refresh)
