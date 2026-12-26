"""Bind one measured SC-01 shipset to a Gorge run, preserving the H1 controls.

An off-line balance reads native material masses and centres in millimetres.
Large body inertia uses its tessellated shape about its own centre, with the
kernel mass and centroid restored. Smaller unresolved inertia uses a uniform
box and is bounded separately. Added water and identified exposure stay the
responsibility of the plant.
"""

from copy import deepcopy
from functools import lru_cache
from hashlib import sha256
import json

import numpy as np
from sysml_python import execution_session

from . import production as cad


def _digest(file):
    return sha256(file.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def configuration(model):
    """Resolve the selected files, identities and SI span from the science model."""
    prefix = "BlueDogScienceHull::installedLoad."
    return {
        key: model.eval(prefix + key)
        for key in (
            "serviceId",
            "serviceSpanM",
            "reserveId",
            "reserveSpanM",
            "ledger",
            "geometry",
            "loading",
        )
    }


def principal(items, groups, allocation):
    """Calculate diagonal inertia at the as-loaded centre. Return SI and coverage.

    Positive mass remainders are lumped at their booked group centroids. Bound
    each unmeshed body's own variance between zero and the product of distances
    from the centroid to opposite box faces. Neither bound moves the mass.
    """
    from scipy.optimize import linear_sum_assignment
    import trimesh

    entries = []
    covered = 0.0
    for key, item in items.items():
        part = item["name"]
        solids = item["bodies"]
        own = {}
        if part in ("Skin", "Backbone", "Rig960", "Rig720", "R1", "Shoulders"):
            path = cad.WORK / (part + "-loaded.obj")
            cad.invoke("run", "--in", cad.ROOT / key, "--out", path, "--chord", 0.14)
            meshes = list(
                trimesh.load_scene(path, group_material=False).geometry.values()
            )
            vol = np.array([m.volume for m in meshes])
            loc = np.array([m.center_mass for m in meshes])
            V = np.array([b["massG"] * 1000 / b["density"] for b in solids])
            X = np.array([b["centerMm"] for b in solids])
            error = np.abs(vol[None, :] / V[:, None] - 1)
            shift = np.linalg.norm(loc[None, :, :] - X[:, None, :], axis=2)
            ii, jj = linear_sum_assignment(np.nan_to_num(error + shift * 0.01, nan=1e6))
            for i, j in zip(ii, jj, strict=True):
                if error[i, j] > 0.015 or shift[i, j] > 1.0:
                    continue
                m = meshes[j]
                m.merge_vertices(merge_norm=True)
                if not m.is_volume:
                    continue
                radii2 = m.moment_inertia.diagonal() / m.volume
                if np.min(radii2) < 0:
                    continue
                own[i] = radii2 * 0.000001
        for i, b in enumerate(solids):
            w = b["massG"] * 0.001
            loc = np.array(b["centerMm"])
            d = b["bounds"]
            lo = np.array(d["min"])
            hi = np.array(d["max"])
            var = (hi - lo) ** 2 / 12 * 1e-6
            upper = np.maximum(0.0, (hi - loc) * (loc - lo)) * 1e-6
            x = (loc + np.array(item["translateMm"])) * 1e-3
            if i in own:
                covered += w
                intrinsic = np.array([own[i]] * 3)
            else:
                intrinsic = np.array([[0.0] * 3, var.sum() - var, upper.sum() - upper])
            entries.append((w, x, intrinsic, allocation(part, b["name"])))
    for key, row in groups.items():
        if row["holdG"] > 0:
            entries.append(
                (
                    row["holdG"] * 0.001,
                    np.array(row["positionMm"]) * 0.001,
                    np.zeros((3, 3)),
                    key,
                )
            )
    mass = sum(w for w, *_ in entries)
    cg = sum(w * x for w, x, *_ in entries) / mass
    total = np.zeros((3, 3))
    for w, x, terms, _ in entries:
        d2 = (x - cg) ** 2
        total += w * (terms + d2.sum() - d2)
    return dict(
        massKg=mass,
        cgM=cg.tolist(),
        meshResolvedKg=covered,
        inertiaKgM2=total[1].tolist(),
        inertiaRadiiM=np.sqrt(total[1] / mass).tolist(),
        localShapeLowerKgM2=total[0].tolist(),
        localShapeUpperKgM2=total[2].tolist(),
    )


@execution_session()
def installed(reef=False):
    """Return the checked shipset in the native construction frame, in SI."""
    d = configuration(cad.sim.science.science_model())
    path = cad.ROOT / d["ledger"]
    if (
        d["loading"] != "withProvision"
        or (cad.ROOT / d["geometry"]).resolve() != cad.OUT / "Assembly-index.json"
    ):
        raise ValueError("Unreviewed load case")
    return _resolve(
        reef,
        d["reserveId" if reef else "serviceId"],
        d["reserveSpanM" if reef else "serviceSpanM"],
        str(path),
        _digest(path),
    )


@lru_cache(maxsize=4)
def _resolve(reef, identity, span, path, key):
    from pathlib import Path

    summary = json.loads(Path(path).read_bytes())
    if summary["runtime"] != cad.sim.science.REVISION:
        raise ValueError("Runtime changed")
    for name, digest in summary["inputs"].items():
        if _digest(cad.ROOT / name) != digest:
            raise ValueError("Stale load calculation " + name)
    source = summary["cases"]["SC01-storm" if reef else "SC01"]
    measured = source["withProvision"]
    record = source["inertia"]
    if not np.isclose(
        record["massKg"], measured["massKg"], atol=1e-7, rtol=0
    ) or not np.allclose(
        record["cgM"], np.array(measured["cgMm"]) * 0.001, atol=1e-7, rtol=0
    ):
        raise ValueError("Inertia and ledger disagree")
    return dict(
        identity=identity,
        spanM=span,
        massKg=measured["massKg"],
        cgM=record["cgM"],
        inertiaRadiiM=record["inertiaRadiiM"],
        waterlineM=measured["waterlineMm"] * 0.001,
        pitchDeg=measured["pitchDeg"],
        ledgerSha256=key,
    )


def load(q, reef=False):
    """Copy a matched sea_trial input tuple and relocate the optical probe arm.

    The legacy control loft must still validate before sea installation.
    A separate bind() applies each final sea trial and never edits the shared
    H1 config. Calling load twice on an already installed tuple is an error.
    """
    current = installed(reef)
    data, batch, base, states = deepcopy(q)
    if "installedLoad" in data:
        raise ValueError("Duplicate installation")
    data["installedLoad"] = deepcopy(current)
    before = np.array(batch["config"]["cg"], dtype=float)
    before[2] -= batch["config"]["deck"] - 0.125
    delta = before - np.array(current["cgM"])
    for key, j in base.items():
        arm = np.array(q[2][key]["integrated"]["probe"], dtype=float)
        j["integrated"]["probe"] = (arm + delta).tolist()
    return data, batch, base, states


def bind(profile, reef=False):
    """Attach a complete installation only to an explicitly selected span."""
    current = installed(reef)
    if "installed" in profile or profile.get("spanM") != current["spanM"]:
        raise ValueError("Wrong span or duplicate payload")
    collar = profile.get("storm") or {}
    if (collar.get("radiusM", 0) > 0) != reef:
        raise ValueError("Shoulder placement does not match measured kit")
    return profile | dict(installed=deepcopy(current))
