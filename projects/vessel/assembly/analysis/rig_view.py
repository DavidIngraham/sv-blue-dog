"""Tessellate the linked SC-01 documents for display, retaining the numerical trial.

Run with python -m projects.vessel.assembly.analysis.rig_view and SolidCraft + fast-simplification
0.1.13 for regeneration only. Native world coordinates are in mm. In the retained
mesh a coordinate is 0.01 mm. Translation precedes rig and helm rotation and W1G
moves with its mast. The detail level is for a browser, never a contact surface.
"""

import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from tools.boat_analysis.model.runtime import ROOT

CAD = ROOT / "projects/vessel/assembly/candidates/reference/cad"
INDEX = CAD / "Assembly-index.json"
MESH = Path(__file__).parent / "fixtures/sea/display.json.gz"
WORK = ROOT / "build/analysis/gorge-reach/scene"
DRIVES = ROOT / "projects/vessel/actuation/servo/cad/Mechanical-Checks.json"
HELM = {"R1-03", "R1-04", "R1-06", "R1-10", "R1-11", "R1-13"}


def group(part, body, axes):
    """Map the drawing's moving body inventory into the browser frame."""
    if part in {"Rig720", "Rig960", "Shoulders", "Radio"}:
        return part
    if part == "W1G-Stock":
        return "W1G"
    if part in axes and body in axes[part]["rotating"]:
        return {"Drive-Wing": "Spar", "Drive-Rudder": "Rudder"}[part]
    if part == "R1" and body.split()[0] in HELM:
        return "Rudder"
    return "K1"


def inventory():
    """Reject changed linked solids, missing assemblies or inconsistent configurations."""
    index = json.loads(INDEX.read_bytes())
    for key, digest in index["sha256"].items():
        if (
            key.endswith(".sc")
            and hashlib.sha256((ROOT / key).read_bytes()).hexdigest() != digest
        ):
            raise ValueError(f"Rebuild assembly index for {key}")
    regular, storm = index["parts"], index["stormParts"]
    for key in set(regular) & set(storm):
        a, b = regular[key], storm[key]
        if a == b:
            continue
        if (
            a["name"] not in {"W1G-Stock", "Radio"}
            or a | {"translateMm": b["translateMm"]} != b
            or a["translateMm"][:2] != b["translateMm"][:2]
        ):
            raise ValueError(f"Separate display transforms needed for {key}")
    for key, axis in json.loads(DRIVES.read_bytes())["axes"].items():
        path = axis["output"]
        if axis["files"][".sc"] != index["sha256"][path] or not set(
            axis["rotating"]
        ) <= {b["name"] for b in regular[path]["bodies"]}:
            raise ValueError("Stale actuator motion list " + key)
    return index


def sources():
    """List the retained render asset, its generator, ledger and native geometry."""
    index = json.loads(INDEX.read_bytes())
    return [
        Path(__file__).resolve(),
        MESH.resolve(),
        INDEX,
        DRIVES,
        ROOT / "projects/vessel/actuation/servo/cad/S1-Rudder.step",
        *(ROOT / k for k in index["sha256"] if k.endswith(".sc")),
    ]


def properties(parts):
    """Raw CAD mass and local gravity center before external load adjustments."""
    total = 0.0
    moment = np.zeros(3)
    count = 0
    for part in parts.values():
        for body in part["bodies"]:
            count += 1
            m = body["massG"]
            total += m
            moment += m * (np.array(body["centerMm"]) + part["translateMm"])
    head = next(p for p in parts.values() if p["name"] == "W1G-Stock")
    return dict(
        bodies=count,
        massKg=total * 0.001,
        cgMm=(moment / total).tolist(),
        face=head["translateMm"][2],
        feed=next(p["translateMm"][2] for p in parts.values() if p["name"] == "Radio"),
    )


def read_obj(path):
    """Read SolidCraft's per-body materials, millimetre coordinates and triangle order."""
    colors = {}
    for row in path.with_suffix(".mtl").read_text(encoding="utf-8").splitlines():
        if row.startswith("newmtl "):
            key = row[7:]
        if row.startswith("Kd "):
            colors[key] = int(
                "".join(f"{round(float(a) * 255):02x}" for a in row.split()[1:]), 16
            )
    base = 0
    for body in path.read_text(encoding="utf-8").split("\no ")[1:]:
        lines = body.splitlines()
        ps, fs = [], []
        for line in lines:
            if line.startswith("usemtl "):
                color = colors[line[7:]]
            elif line.startswith("v "):
                ps.append(line[2:])
            elif line.startswith("f "):
                fs.append([int(x.split("/")[0]) for x in line.split()[1:]])
        points = np.fromstring(" ".join(ps), sep=" ").reshape(-1, 3)
        triangles = np.asarray(fs, dtype=np.int32) - base - 1
        if (
            triangles.shape[1] != 3
            or triangles.min() < 0
            or triangles.max() >= len(points)
        ):
            raise ValueError("Unexpected SolidCraft triangle order")
        yield lines[0], color, points, triangles
        base += len(points)


def lod(points, triangles, part):
    """Reduce repeated vertices and detail. Bound extent loss and keep tiny parts."""
    import fast_simplification as mesh

    points, ix = np.unique(np.round(points, 5), return_inverse=True, axis=0)
    faces = ix.reshape(-1)[triangles].astype(np.int32)
    target = {
        "Skin": 5500,
        "Rig960": 6500,
        "Rig720": 6500,
        "W1G-Stock": 720,
        "R1": 310,
        "Shoulders": 1100,
        "PV2-Lanes": 72,
    }.get(part, 80)
    # Prevent small e.g. connector or sail-tip features disappearing entirely.
    bounds = np.array([points.min(axis=0), points.max(axis=0)])
    while target < len(faces):
        xyz, idx = mesh.simplify(points.copy(), faces.copy(), target_count=target)
        if (
            len(idx) >= 4
            and np.max(abs(np.array([xyz.min(axis=0), xyz.max(axis=0)]) - bounds))
            < 0.45
        ):
            return xyz, idx
        target *= 2
    return points, faces


def digest():
    """Preserve the cross-platform digest of the authoritative assembly manifest."""
    return hashlib.sha256(
        b"".join(path.read_bytes().replace(b"\r\n", b"\n") for path in [INDEX, DRIVES])
    ).hexdigest()


def components(path, part, axes):
    """Recover the helm tub from the same indexed STEP if native triangulation skips it."""
    found = False
    for name, color, xyz, ix in read_obj(path):
        found |= name == "S1-10 Service tub"
        yield name, color, xyz, ix
    if part != "Drive-Rudder" or found:
        return
    gear = axes[part]
    exchange = (ROOT / gear["output"]).with_suffix(".step")
    identifier = gear["files"][".step"]
    if (
        hashlib.sha256(exchange.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        != identifier
    ):
        raise ValueError("Stale exchange for helm tub")
    file = WORK / (identifier + "-0.065.obj")
    if not file.exists() or not file.with_suffix(".mtl").exists():
        subprocess.run(
            [
                "solidcraft-cli",
                "run",
                "--in",
                str(exchange),
                "--out",
                str(file),
                "--chord",
                "0.065",
            ],
            timeout=150,
            check=True,
            capture_output=True,
        )
    for name, _, xyz, ix in read_obj(file):
        if name == "S1-10 Service tub":
            yield name, 0x226173, xyz, ix
            return


def build():
    """Regenerate the only retained visual derivative from matched linked documents."""
    sys.path.insert(0, str(ROOT / ".tools/mesh-export"))
    import importlib.metadata as metadata

    if metadata.version("fast-simplification") != "0.1.13":
        raise ValueError("Use fast-simplification 0.1.13")
    WORK.mkdir(exist_ok=True, parents=True)
    index = inventory()
    axes = json.loads(DRIVES.read_bytes())["axes"]
    parts = index["stormParts"] | index["parts"]
    layers = {}
    for key, part in parts.items():
        chord = (
            "0.035"
            if part["name"]
            in {"Rig720", "Rig960", "Radio", "Drive-Wing", "Drive-Rudder"}
            else "0.35"
        )
        path = WORK / (index["sha256"][key] + "-" + chord + ".obj")
        if not path.exists() or not path.with_suffix(".mtl").exists():
            subprocess.run(
                [
                    "solidcraft-cli",
                    "run",
                    "--in",
                    str(ROOT / key),
                    "--out",
                    str(path),
                    "--chord",
                    chord,
                ],
                check=True,
                timeout=150,
                capture_output=True,
            )
        bodies = {b["name"]: b for b in part["bodies"]}
        for name, color, xyz, ix in components(path, part["name"], axes):
            box = bodies.pop(name)["bounds"]
            if not np.allclose(
                [xyz.min(axis=0), xyz.max(axis=0)], [box["min"], box["max"]], atol=0.7
            ):
                raise ValueError(f"OBJ extent mismatch {key}: {name}")
            xyz, ix = lod(xyz, ix, part["name"])
            layer = group(part["name"], name, axes)
            coords, faces, material = layers.setdefault(layer, [[], [], []])
            faces.extend((ix + len(coords) // 3).reshape(-1).tolist())
            coords.extend(
                np.rint((xyz + part["translateMm"]) * 100)
                .astype(int)
                .reshape(-1)
                .tolist()
            )
            material.append([name, len(xyz), color])
        if bodies:
            raise ValueError(f"Missing {list(bodies)} in {key}")
    data = dict(
        index=digest(),
        normal=properties(index["parts"]),
        storm=properties(index["stormParts"]),
        roots=layers,
    )
    MESH.write_bytes(
        gzip.compress(
            json.dumps(data, separators=(",", ":")).encode(), compresslevel=9, mtime=0
        )
    )
    print({k: len(v[1]) // 3 for k, v in layers.items()}, MESH.stat().st_size)


def browser():
    """Fail closed on stale display data, keeping simulation loading independent."""
    index = inventory()
    data = json.loads(gzip.decompress(MESH.read_bytes()))
    if data["index"] != digest():
        raise ValueError("Regenerate the native display mesh")
    for key, kit in [("parts", "normal"), ("stormParts", "storm")]:
        manifest = properties(index[key])
        if manifest != data[kit]:
            raise ValueError("CAD identity mismatch")
        group_set = {"K1", "Rudder", "Spar", "W1G", "Radio"} | (
            {"Rig720", "Shoulders"} if kit == "storm" else {"Rig960"}
        )
        if (
            sum(len(data["roots"][group][2]) for group in group_set)
            != manifest["bodies"]
        ):
            raise ValueError("Incomplete body set")
    return data


if __name__ == "__main__":
    build()
