"""Matched local CFD screen of the actual R1 and reference rudder sections.

The solver is deliberately laminar at Re110 = 120. Its local force directions,
ordering and grid dependence can expose a bad shape or a numerical artifact.
Never transfer these coefficients to Gorge operating speeds. No vegetation,
free surface, turbulence, ventilation or finite span is resolved here.
"""

from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess

import numpy as np
import shapely as sh
from shapely import affinity, ops

from .rudder import WORK, FOLDER, LABELS, digest, inputs


def mesh(path, chord):
    """Tessellate the actual solid at specified chord tolerance into named triangles."""
    obj = WORK / (path.stem + f"-{chord}.obj")
    subprocess.run(
        ["solidcraft-cli", "run", path, "--chord", str(chord), "--out", obj, "--quiet"],
        check=True,
    )
    groups = {}
    vertices = []
    for line in obj.read_text(encoding="utf8").splitlines():
        if line.startswith("o "):
            group = groups.setdefault(line[2:], [])
        if line.startswith("v "):
            vertices.append([float(x) for x in line.split()[1:]])
        if line.startswith("f "):
            nodes = [int(x.split("/")[0]) - 1 for x in line.split()[1:]]
            if len(nodes) != 3:
                raise ValueError("Expected triangle faces")
            group.append(nodes)
    v = np.asarray(vertices)
    return {name: v[np.array(ids)] for name, ids in groups.items()}


def profile(triangles, z):
    """Section solids at a non-vertex plane and return filled exterior in mm."""
    lines = []
    for tri in triangles:
        a = tri[:, :, 2]
        for face in tri[(a.min(axis=1) < z) & (a.max(axis=1) > z)]:
            hits = []
            for x, y in zip(face, np.roll(face, 1, axis=0), strict=True):
                if (x[2] < z) != (y[2] < z):
                    hits.append(
                        np.round((x + (y - x) * (z - x[2]) / (y[2] - x[2]))[:2], 6)
                    )
            if len(hits) == 2 and not np.array_equal(*hits):
                lines.append(sh.LineString(hits))
    section = sh.union_all(list(ops.polygonize(sh.union_all(lines))))
    if section.is_empty or not section.is_valid:
        raise ValueError("Missing closed section")
    return section


def sections(p):
    """Use a common draw of chord, stock diameter and hull station for both trials."""
    shapes = mesh(FOLDER / "R1.sc", 0.06)

    def at(keys, z):
        s = profile([shapes[LABELS[i]] for i in keys], z)
        return affinity.translate(s, xoff=-p["stockX"])

    blade = at([3, 4, 6, 10, 11], p["bladeTop"] - 55.123)
    gland = at([0, 5, 15], p["bladeTop"] + 30.123)
    chord = p["chord"]
    thick = p["bladeThicknessMm"]
    reference = sh.box(-chord / 2, -thick / 2, chord / 2, thick / 2)
    stock = sh.Point(0, 0).buffer(p["stockDiameterMm"] / 2, quad_segs=40)
    for key, shape, expected in [
        ("blade", blade, chord),
        ("carrier", gland, p["housingDiameterMm"]),
    ]:
        xmin, ymin, xmax, ymax = shape.bounds
        if not math.isclose(
            (xmax - xmin if key == "blade" else ymax - ymin), expected, abs_tol=0.15
        ):
            raise ValueError(f"Unexpected {key} section {shape.bounds}")
    # Lattice x increases downstream. Center each section before rotating.
    cases = {"blank": sh.Polygon(), "stock": stock, "gland": gland}
    for angle in [0, 12]:
        for name, section in [("square", reference), ("swept", blade)]:
            cases[name + str(angle)] = affinity.rotate(section, angle, origin="center")
    return cases


def trial(exe, name, section, step, chord, reynolds=120):
    """Mean and four adjacent time-window outputs over final three chords."""
    extent = section.bounds
    origin_x = (extent[0] + extent[2]) / 2 if not section.is_empty else 0.0
    x = np.arange(-1.5 * chord, 2.5 * chord, step) + step / 2
    y = np.arange(-chord, chord, step) + step / 2
    mask = sh.contains_xy(section, origin_x - x[None, :], y[:, None])
    speed = 0.06
    tau = 0.5 + 3 * speed * chord / step / reynolds
    steps = 8 * math.ceil(6 * chord / (step * speed * 8))
    raw = mask.astype(np.uint8).tobytes()
    args = [exe, *map(str, (x.size, y.size, steps, speed, tau))]
    output = subprocess.run(args, input=raw, capture_output=True, check=True)
    loads = np.fromstring(output.stdout.decode(), sep=" ").reshape((5, 2))
    if not np.isfinite(loads).all():
        raise ValueError("Non-finite CFD")
    # Force divided by lattice dynamic pressure yields equivalent drag width.
    width = loads[:4] * 2 * step / speed**2
    if name == "blank" and abs(width).max() > 1e-10:
        raise ValueError("Spurious free stream force")
    if name != "blank" and (not mask.any() or width[:, 0].mean() <= 0):
        raise ValueError("Invalid solid load")
    return dict(
        section=name,
        dxMm=step,
        re=reynolds,
        steps=steps,
        tau=tau,
        latticeSpeed=speed,
        cells=[x.size, y.size],
        solid=int(mask.sum()),
        mask=sha256(raw).hexdigest(),
        density=loads[4].tolist(),
        windowsMm=width.tolist(),
        meanDragMm=float(width[:, 0].mean()),
        meanLiftMm=float(width[:, 1].mean()),
    )


def main():
    """Compile only the numerical kernel and sample two resolutions sequentially."""
    p, model = inputs()
    WORK.mkdir(parents=True, exist_ok=True)
    driver = Path(__file__)
    source = driver.with_suffix(".cpp")
    exe = WORK / "rudder-flow.exe"
    build = [
        "g++",
        "-std=c++17",
        "-O3",
        "-Wall",
        "-Wextra",
        "-Werror",
        str(source),
        "-o",
        str(exe),
    ]
    subprocess.run(build, check=True)
    cases = sections(p)
    rows = []
    for step in [2.0, 1.5]:
        for name, section in cases.items():
            result = trial(exe, name, section, step, p["chord"])
            rows.append(result)
            print(
                step,
                name,
                round(result["meanDragMm"], 3),
                round(result["meanLiftMm"], 3),
                flush=True,
            )
    data = dict(
        inputs=p,
        model=model,
        files={
            f.name: digest(f)
            for f in [
                FOLDER / "R1.sc",
                driver,
                source,
                driver.with_name("rudder.py"),
                exe,
            ]
        },
        compiler=subprocess.check_output(["g++", "--version"], text=True).splitlines()[
            0
        ],
        rows=rows,
    )
    (WORK / "flow.json").write_text(json.dumps(data, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
