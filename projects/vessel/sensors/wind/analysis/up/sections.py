"""Check manufactured-shape proxies on horizontal slices of the SolidCraft loft mesh."""

import json
import subprocess
import numpy as np
from projects.vessel.sensors.wind.analysis.up.masthead import WORK, OUT, digest


def measure(snapshot):
    """Sample boundary intersections in mm, excluding pocket and bore surfaces."""
    (body,) = json.loads(snapshot.read_text())["bodies"]
    sides = [f["triangles"] for f in body["faces"] if f["surface"]["type"] == "nurbs"]
    triangles = np.vstack(sides)
    edges = np.concatenate(
        (triangles[:, [0, 1]], triangles[:, [1, 2]], triangles[:, [2, 0]])
    )
    a, b = np.asarray(body["positions"])[edges].transpose(1, 0, 2)
    yaw = np.deg2rad([-45, -20, 0, 20, 45])
    widths = []
    wall = []
    heights = np.linspace(-62 + 1e-5, -6.7 - 1e-5, 121)
    for z in heights:
        crossing = (a[:, 2] <= z) & (b[:, 2] > z)
        start = a[crossing]
        span = b[crossing] - start
        xy = start[:, :2] + span[:, :2] * ((z - start[:, 2]) / span[:, 2])[:, None]
        widths.append(np.ptp(xy @ np.stack((-np.sin(yaw), np.cos(yaw))), axis=0))
        if z >= -20:
            wall.append(float(np.linalg.norm(xy, axis=1).min() - 20.8))
    area = np.trapezoid(widths, heights, axis=0)
    if min(wall) < 1.9:
        raise ValueError("Check blend clearance at the PCB pocket")
    return dict(
        yawDeg=[-45, -20, 0, 20, 45],
        projectedMm2=area.round(2).tolist(),
        meanWidthMm=round(float(area.mean() / 55.3), 3),
        minSampledRadialWallMm=round(min(wall), 3),
    )


if __name__ == "__main__":
    cad = OUT / "W1G-Tip.sc"
    mesh = WORK / "taper.json"
    subprocess.run(
        [
            "solidcraft-cli",
            "export-snapshot",
            cad,
            "--body",
            "H1 transition",
            "--out",
            mesh,
            "--tolerance",
            "0.02",
        ],
        check=True,
    )
    result = measure(mesh)
    result["sourceSha256"] = digest(cad)
    (OUT / "Sections.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result)
