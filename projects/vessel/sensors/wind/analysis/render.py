"""Draw the W1 packaging concept from a fingerprinted native study export.

Run after ``projects.vessel.sensors.wind.analysis.study``. Outputs SVG, PNG and a private HTML
report preview under build/analysis/ultrasonic-wind. Dimensions come from native outputs; the drawing
is a packaging illustration, not tolerance-controlled CAD or a flow solution.
Rejects a stale source snapshot before drawing. Does not access hardware.
"""

import hashlib
import json
import math
import os
from urllib.parse import urlsplit

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, Rectangle

from tools.boat_analysis.model.runtime import ROOT
from tools.publishing.build import body_html


def render_report(directory):
    """Render the report with the shared renderer and verify its local links.

    The shared site builder resolves links relative to docs, whereas this report
    lives in studies. Resolve from the actual Markdown file and preserve relative
    paths from the private HTML preview. No public site is created or deployed.
    """
    source = ROOT / "projects/vessel/sensors/wind/analysis/README.md"

    def resolve_link(target, image):
        parsed = urlsplit(target)
        if parsed.scheme or not parsed.path:
            return target
        destination = (source.parent / parsed.path).resolve()
        if not destination.exists():
            raise ValueError(f"Broken local report link: {target}")
        relative = os.path.relpath(destination, directory).replace(os.sep, "/")
        return relative + ("#" + parsed.fragment if parsed.fragment else "")

    body = body_html(source.read_text(encoding="utf-8"), resolve_link)
    style = (
        "body{font:16px/1.55 system-ui,sans-serif;max-width:1050px;margin:2em auto;padding:0 1em;color:#172536}"
        "table{border-collapse:collapse;width:100%;font-size:.92em}td,th{border:1px solid #cbd5e1;padding:.45em;text-align:left}"
        "th{background:#eef4f8}img{max-width:100%}pre{background:#eef4f8;padding:1em;overflow:auto}"
        "a{color:#176b9b}h1,h2{line-height:1.2}"
    )
    page = (
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>W1 masthead sensor design</title><style>{style}</style><body>{body}</body></html>"
    )
    (directory / "w1-design.html").write_text(page, encoding="utf-8")


def main():
    """Write orthographic concept views using millimetres and native dimensions."""
    directory = ROOT / "build/analysis/ultrasonic-wind"
    report = json.loads((directory / "study.json").read_text(encoding="utf-8"))
    for name, expected in report["sourceHashes"].items():
        text = (ROOT / name).read_text(encoding="utf-8")
        if hashlib.sha256(text.encode("utf-8")).hexdigest() != expected:
            raise ValueError(f"Stale native study input: {name}")
    geometry = report["outputs"]["BlueDogAnalysisUltrasonicWindW1::Timing"]
    spacing = geometry["separationM"] * 1000
    gap = geometry["gapM"] * 1000
    radius = geometry["headDiameterM"] * 500
    reflector = geometry["reflectorDiameterM"] * 500
    element = geometry["transducerDiameterM"] * 500
    height = geometry["headHeightM"] * 1000
    cant = math.radians(geometry["inwardCantDeg"])
    figure, (top, side) = plt.subplots(1, 2, figsize=(12, 5.7))
    figure.suptitle("W1 masthead sensor: reflected-path packaging concept", fontsize=16)
    blue, orange = "#176b9b", "#be6a1b"
    top.add_patch(Circle((0, 0), radius, fill=False, linewidth=2, color="#334155"))
    top.add_patch(
        Circle((0, 0), reflector, fill=False, linestyle="--", color="#94a3b8")
    )
    locations = (
        (-spacing / 2, 0, "W", blue),
        (spacing / 2, 0, "E", blue),
        (0, -spacing / 2, "S", orange),
        (0, spacing / 2, "N", orange),
    )
    for x, y, label, color in locations:
        top.add_patch(
            Circle((x, y), element, facecolor="#e2e8f0", edgecolor=color, linewidth=2)
        )
        top.text(x, y, label, ha="center", va="center", color=color, weight="bold")
    top.plot([-spacing / 2, spacing / 2], [0, 0], color=blue, alpha=0.6)
    top.plot([0, 0], [-spacing / 2, spacing / 2], color=orange, alpha=0.6)
    for angle in (45, 135, 225, 315):
        theta = math.radians(angle)
        top.add_patch(
            Circle(
                (24 * math.cos(theta), 24 * math.sin(theta)), 1.6, facecolor="#475569"
            )
        )
    top.scatter([0], [0], marker="x", color="#111827")
    top.text(
        0,
        -radius - 6,
        "Two pairs share a clear central reflection region.\nSupport locations are illustrative.",
        ha="center",
        va="top",
        fontsize=9,
    )
    top.set_title("Plan view — four 14 mm elements")
    side.plot([-reflector, reflector], [0, 0], color="#64748b", linewidth=5)
    side.add_patch(
        Rectangle(
            (-radius, height - 13),
            radius * 2,
            13,
            facecolor="#e2e8f0",
            edgecolor="#475569",
        )
    )
    side.plot([-25, 25], [height - 5, height - 5], color="#19856b", linewidth=3)
    side.text(0, height - 8, "50 mm PCB + sealed cap", ha="center", fontsize=9)
    for sign in (-1, 1):
        center = (sign * spacing / 2, gap)
        normal = (sign * math.sin(cant), math.cos(cant))
        tangent = (math.cos(cant), -sign * math.sin(cant))
        corners = [
            (
                center[0] + offset * tangent[0] + back * normal[0],
                center[1] + offset * tangent[1] + back * normal[1],
            )
            for offset, back in (
                (-element, 0),
                (element, 0),
                (element, 9),
                (-element, 9),
            )
        ]
        side.add_patch(
            Polygon(corners, closed=True, facecolor="#cbd5e1", edgecolor="#334155")
        )
        side.annotate(
            "",
            xy=(0, 0) if sign < 0 else center,
            xytext=center if sign < 0 else (0, 0),
            arrowprops={"arrowstyle": "->", "color": blue, "lw": 2},
        )
    side.text(0, gap + 3, "20° inward cant", ha="center", fontsize=9)
    side.annotate(
        "",
        xy=(-spacing / 2, -5),
        xytext=(spacing / 2, -5),
        arrowprops={"arrowstyle": "<->", "color": "#334155"},
    )
    side.text(0, -8, f"{spacing:.0f} mm centre spacing", ha="center", fontsize=9)
    side.annotate(
        "",
        xy=(radius + 3, 0),
        xytext=(radius + 3, gap),
        arrowprops={"arrowstyle": "<->", "color": "#334155"},
    )
    side.text(radius + 5, gap / 2, f"{gap:.0f} mm", va="center", fontsize=9)
    side.text(
        0,
        -16,
        "Reciprocal path reverses these arrows.\nNo centre support through the reflection region.",
        ha="center",
        va="top",
        fontsize=9,
    )
    side.set_title("Section through one pair — ideal flat reflector")
    for axis in (top, side):
        axis.set_aspect("equal")
        axis.set_xlabel("mm")
        axis.set_ylabel("mm")
        axis.grid(alpha=0.15)
    top.set_xlim(-42, 42)
    top.set_ylim(-49, 39)
    side.set_xlim(-39, 46)
    side.set_ylim(-26, height + 7)
    figure.text(
        0.5,
        0.02,
        "Approx. Ø62 × 50 mm envelope. Layout, seals, acoustic coupling and airflow remain unqualified.",
        ha="center",
        fontsize=10,
    )
    figure.tight_layout(rect=(0, 0.07, 1, 0.94))
    for extension in ("svg", "png"):
        figure.savefig(directory / f"w1-layout.{extension}", dpi=180)
    plt.close(figure)
    render_report(directory)
    print(directory / "w1-layout.svg")


if __name__ == "__main__":
    main()
