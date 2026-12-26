"""Compare HAB-01A positions on the unchanged SC-01 sail displacement.

Run with an output directory. Writes immersion.json and two PNGs. Positive roll
raises port. Dimensions in mm except the SI hydrostatic model. The two deeper
stations, sight distance and probe envelopes are review inputs only. See the
F1 study for manufacturer links and integration constraints.
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from tools.boat_analysis.geometry import chassis, fairing, science_hull
from . import righting

TRIAL = dict(
    deeperZ=-230,
    aftX=-285,
    aftZ=-270,
    path=50,
    localFall=50,
    triluxLength=140,
    triluxDiameter=26.5,
    cFluorLength=132.4,
)


def stations(width, d, trial):
    """Return sampled window patches and an axial cylinder's end disk on H1."""
    x = d["centreX"]
    u = np.linspace(-0.5, 0.5, 15) * d["opticSide"]
    dx, dz = (v.ravel() for v in np.meshgrid(u, u))

    def patch(z):
        y = width(x + dx, z + dz)
        if not np.all(y > 0):
            raise ValueError("Window leaves the hull")
        return np.column_stack([x + dx, y, z + dz])

    a = np.deg2rad(np.arange(360))
    radius = trial["triluxDiameter"] / 2
    disk = np.column_stack(
        [
            trial["aftX"] + radius * np.cos(a),
            radius * np.sin(a),
            np.full_like(a, trial["aftZ"]),
        ]
    )
    return patch(d["centreZ"]), patch(trial["deeperZ"]), disk


def coverage(row, points, path):
    """Signed minimum vertical water cover. Positive values are submerged.

    Extend the F1 patch along +y through the stated distance. The shallower
    of the two ends bounds the entire straight prism in a planar free surface.
    """
    roll, pitch = np.deg2rad([row["rollDeg"], row["pitchDeg"]])
    up = np.array(
        [-np.sin(pitch), np.cos(pitch) * np.sin(roll), np.cos(pitch) * np.cos(roll)]
    )
    f1, deep, aft = points

    def cover(p):
        return 1000 * row["levelM"] - np.max(p @ up)

    edge = cover(f1)
    return dict(
        centre=cover(f1[len(f1) // 2]),
        edge=edge,
        path=edge - max(0, path * up[1]),
        lowerEdge=cover(deep),
        lowerPath=cover(deep) - max(0, path * up[1]),
        aftDisk=cover(aft),
    )


def run(n, data, points, trial, angles):
    """Solve intact heave and pitch independently on both sides at fixed heel."""
    r = data["geometry"]
    body = righting.Body(righting.surfaces(data, n)["intact"])
    cg = np.array(r["cgM"]) + [0, 0, r["waterlineM"]]
    target = r["massKg"] / data["inputs"]["waterDensity"]
    rows = []
    for side in (1, -1):
        row = None
        for angle in angles:
            if side < 0 and angle == 0:
                continue
            row = righting.attitude(body, target, cg, side * angle, row)
            rows.append(
                dict(
                    rollDeg=row["rollDeg"],
                    pitchDeg=row["pitchDeg"],
                    levelMm=1000 * row["levelM"],
                    **coverage(row, points, trial["path"]),
                )
            )
    return sorted(rows, key=lambda r: r["rollDeg"])


def limiting_height(row, width, d, trial):
    """Find port window centre z (mm) giving zero remaining sight-path cover.

    The bracket spans the current face down to the deeper trial plus 60 mm.
    This is a position target only. No cut in the sealed cell is implied.
    """
    attitude = row | dict(levelM=row["levelMm"] / 1000)

    def margin(z):
        points = stations(width, d | dict(centreZ=z), trial)
        return coverage(attitude, points, trial["path"])["path"] - trial["localFall"]

    return brentq(margin, trial["deeperZ"] - 60, d["centreZ"])


def study(diagram=None):
    """Load the native model and compare two resolutions at the same angles."""
    p, c, d, _, source = fairing.inputs()
    r = science_hull.evaluate(p)
    data = dict(inputs=p, chassis=c, geometry=r)
    if diagram is not None:
        side_view(p, c, d, r, diagram)
    points = stations(chassis.sections(r), d, TRIAL)
    angles = range(0, 61, 5)
    coarse, fine = [run(n, data, points, TRIAL, angles) for n in (6, 12)]
    change = max(
        abs(a[k] - b[k])
        for a, b in zip(coarse, fine, strict=True)
        for k in ("centre", "edge", "path", "lowerEdge", "lowerPath", "aftDisk")
    )
    box = [d[k] for k in ("shoeLength", "shoeHeight", "shoeDepth")]
    files = [Path(m.__file__) for m in (fairing, chassis, righting)] + [Path(__file__)]
    return dict(
        configuration="SC-01 H1 sail, intact, no wing buoyancy, fixed roll, free pitch and heave",
        provenance=source,
        sha256={f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in files},
        massKg=r["massKg"],
        densityKgM3=p["waterDensity"],
        trialMm=TRIAL,
        boxMm=box,
        diagonalMm=np.linalg.norm(box),
        f1CentreMm=points[0][len(points[0]) // 2].tolist(),
        windowMm=d["opticSide"],
        portLimitZmm={
            int(row["rollDeg"]): limiting_height(row, chassis.sections(r), d, TRIAL)
            for row in fine
            if row["rollDeg"] in (30, 40, 45)
        },
        resolution=[6, 12],
        maxChangeMm=change,
        coverMm=[{k: round(float(v), 5) for k, v in row.items()} for row in fine],
    )


def chart(rows, path):
    """Plot the two tacks with the free-surface crossing as a common datum."""
    from matplotlib.figure import Figure

    fig = Figure(figsize=(9, 4.9), layout="constrained")
    ax = fig.subplots()
    for key, label, color, style in (
        ("aftDisk", "Aft centreline probe", "#00746b", "-"),
        ("lowerEdge", "Lower side window", "#5366aa", "-"),
        ("edge", "F1 window", "#a7470b", "-"),
        ("path", "F1 with 50 mm sight path", "#a7470b", "--"),
    ):
        ax.plot(
            [r["rollDeg"] for r in rows],
            [r[key] for r in rows],
            label=label,
            color=color,
            linestyle=style,
            linewidth=2.4,
        )
    ax.axhspan(-115, 0, color="#fff0e6")
    ax.axhline(0, color="#253949")
    ax.axvline(0, color="#a9b6bc", lw=1)
    ax.set(
        ylim=(-115, 265),
        xlim=(-60, 60),
        xticks=range(-60, 61, 15),
        ylabel="Minimum water cover (mm)",
        xlabel="Port down                         Heel (degrees)                         Port up",
    )
    ax.text(-57, -30, "Above still water", color="#8e3c10")
    ax.grid(axis="y", alpha=0.22)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=2, frameon=False)
    fig.savefig(path, dpi=160)


def side_view(p, c, d, r, path):
    """Compare the trial longitudinal positions against the H1 side silhouette."""
    from matplotlib.figure import Figure
    from matplotlib.patches import Rectangle
    from scipy.interpolate import PchipInterpolator

    st = np.asarray(r["stationsM"]) * 1000
    z = np.linspace(st[0, 0], st[-1, 0], 501)
    a, b = PchipInterpolator(st[:, 0], st[:, 1:3])(z).T
    fig = Figure(figsize=(9, 5.6), layout="constrained")
    ax = fig.subplots()
    ax.fill_betweenx(z, a, b, color="#eef2f4")
    cap = c["capTop"] * 1000
    ax.fill_betweenx(z, a, b, where=z <= cap, color="#cddbe3")
    ax.fill_betweenx(
        z, a, b, where=z <= z[0] + 1000 * p["ballastHeight"], color="#7d93a5"
    )
    ax.plot(a, z, b, z, color="#405b6c", lw=1.5)
    ax.plot([a[0], b[0]], [z[0]] * 2, color="#405b6c")
    ax.axhline(1000 * r["waterlineM"], color="#137aab", lw=1.4)
    ax.text(
        305,
        1000 * r["waterlineM"] + 9,
        "Upright waterline",
        ha="right",
        color="#137aab",
    )
    ax.text(-133, -325, "Sealed cell", ha="center", color="#334957")
    ax.text(-130, -423, "Ballast zone", ha="center", color="white")
    ax.text(-243, cap - 21, "Fixed lid", color="#334957")
    ax.plot([1000 * p["aft"], np.interp(cap, z, b)], [cap, cap], color="#334957", lw=2)

    def rect(x, y, w, h, color):
        ax.add_patch(
            Rectangle((x - w / 2, y), w, h, facecolor=color, edgecolor="#253949")
        )

    x = d["centreX"]
    rect(x, d["centreZ"] - d["height"] / 2, d["length"], d["height"], "#efc39b")
    for y, color, label in [
        (d["centreZ"], "#a7470b", "F1 window"),
        (TRIAL["deeperZ"], "#5366aa", "Lower side trial"),
    ]:
        rect(x, y - d["opticSide"] / 2, d["opticSide"], d["opticSide"], color)
        ax.annotate(
            label,
            (x + 10, y),
            (45, y),
            va="center",
            color=color,
            arrowprops=dict(arrowstyle="-", color=color),
        )
    x, y = TRIAL["aftX"], TRIAL["aftZ"]
    rect(x, y, TRIAL["triluxDiameter"], TRIAL["triluxLength"], "#00746b")
    ax.annotate(
        "Aft trial\nØ26.5 × 140",
        (x - 15, y + 70),
        (-329, y + 70),
        ha="right",
        va="center",
        color="#00746b",
        arrowprops=dict(arrowstyle="-", color="#00746b"),
    )
    ax.annotate(
        "", (x, y - 48), (x, y), arrowprops=dict(arrowstyle="->", color="#00746b", lw=2)
    )
    ax.set(
        xlim=(-495, 325),
        ylim=(-480, 42),
        xlabel="Longitudinal position (mm)      → bow",
        ylabel="Height in H1 frame (mm)",
        aspect="equal",
    )
    ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(path, dpi=160)


def main():
    """Write the comparison and plot to a review directory."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    dest = parser.parse_args().output
    dest.mkdir(parents=True, exist_ok=True)
    result = study(dest / "hab-positions.png")
    (dest / "immersion.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf8"
    )
    chart(result["coverMm"], dest / "hab-immersion.png")


if __name__ == "__main__":
    main()
