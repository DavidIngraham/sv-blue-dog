"""Render a local, offline comparison from a verified H1 experiment and direction audit."""

import argparse
import json
from pathlib import Path
from tools.boat_analysis import hull_study
from .sea_checks import checked
from .steering import PILOTS

LABELS = {
    "reference": "Original H1",
    "polar": "Crescent · simple drives",
    "servo": "Crescent · V2 drives",
    "coupled": "V2 · sectional loads",
    "reference_swell": "Original H1 + swell",
    "servo_swell": "V2 · point loads + swell",
    "swell": "V2 · sectional loads + swell",
}
COURSES = {
    "ordinary": "All four courses",
    "ordinary/straight": "Straight",
    "ordinary/rough": "Rough water",
    "ordinary/beat": "Upwind",
    "ordinary/jibe": "Downwind",
}


def table(rows):
    """Draw power on a common 1.5 W scale and keep all values visible in text."""
    parts = [
        "<div><table><thead><tr><th>Trial</th><th>Wing + rudder · mW</th><th>Peak W</th><th>Time s</th><th>Pack Wh</th><th>Eligible / checks</th><th>Full passes</th><th>mWh / eligible</th><th>Polar support</th></tr></thead><tbody>"
    ]
    for name, m in rows:
        w, r = m["wingW"], m["rudderW"]
        cost = m["perReadingMWh"]
        polar = m.get("section")
        ratio = f"{polar['supported'] / polar['ticks']:.1%}" if polar else "—"
        per = f"{cost:.2f}" if cost is not None else "—"
        parts.append(f"""<tr><td>{name}</td><td><b style="width:{w / 1.5:.3%}"></b><i style="width:{r / 1.5:.3%}"></i><br>{1000 * w:.0f} + {1000 * r:.0f} ≈ <strong>{1000 * (w + r):.0f}</strong></td>
        <td>{m["peakDriveW"]:.2f}</td><td>{m["seconds"]:.1f}</td><td>{m["wh"]:.4f}</td>
        <td>{m["eligible"]} / {m["attempts"]}</td><td>{m["full"]} / {m["n"]}</td><td>{per}</td><td>{ratio}</td></tr>""")
    return "".join(parts) + "</tbody></table></div>"


def render(folder, seas, out):
    """Fail closed on changed run files or a direction study from another parent."""
    run = checked(folder)
    child = json.loads((seas / "provenance.json").read_text())
    if child["parent"] != hull_study.digest(folder / "provenance.json") or child[
        "artifacts"
    ]["checks.json"] != hull_study.digest(seas / "checks.json"):
        raise ValueError("Direction check does not match this H1 run")
    direction = json.loads((seas / "checks.json").read_text())
    data = {k: json.loads((folder / k / "summary.json").read_text()) for k in LABELS}
    html = [
        """<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>H1 · Steering under load</title>
<style>
body{margin:3% auto;padding:0 3%;max-width:1180px;background:#f5f7f6;color:#123344;font:16px/1.5 system-ui}
h1{font: bold 2.6rem Georgia;margin:0}h2{margin-top:2rem}p{max-width:80ch}
small,summary{font-weight:650;letter-spacing:.03em;color:#13665e}summary{cursor:pointer;padding:12px}
div{overflow:auto}table{border-collapse:collapse;width:100%;font:14px/1.45 system-ui;font-variant-numeric:tabular-nums;background:white}
td,th{border-bottom:1px solid #dce4e3;padding:9px;text-align:right;white-space:nowrap}
th{background:#123344;color:white}td:first-child,th:first-child,td:nth-child(2){text-align:left}
td:nth-child(2){min-width:148px}tr:hover{background:#e5f1ed}
b,i{height:9px;display:inline-block;background:#167d73}i{background:#dc8837}
details{background:#fff;margin:6px 0}a{color:#13665e}
</style><body><small>BLUE DOG &nbsp; / &nbsp; SC-01 &nbsp; / &nbsp; H1</small>
<h1>Steering under load</h1>
<p>Compare the same 55 m passages. Each pilot has eight draws per course. Full coverage needs at least one eligible check in each of six sections. The 8.6° tilt screen is provisional. No check earns field science credit.</p>
<p><b style="width:22px"></b> Wing &nbsp; <i style="width:22px"></i> Rudder &nbsp; · &nbsp; 1.5 W scale. Peak is combined drive power averaged over a 10 ms step. Pack energy includes all attempts and the other average loads.</p>
<h2>All pilots with sectional loads</h2>"""
    ]
    html.append(
        table(
            [
                (p.title() + suffix, data[k]["ordinary"][p])
                for k, suffix in (("coupled", ""), ("swell", " + swell"))
                for p in PILOTS
            ]
        )
    )
    html.append(
        """<p>The wave case adds a 0.12 m, 5 s swell to each course. The rough course already has a 0.23 m wind sea. Polar support counts control instants inside the section model's limits. Outside those limits the solver blends or returns to the simple foil.</p><h2>What changed by course?</h2>"""
    )
    for k, course in COURSES.items():
        for pilot in PILOTS:
            opened = " open" if k == "ordinary" and pilot == "adaptive" else ""
            html.append(
                f"<details{opened}><summary>{course} · {pilot.title()}</summary>"
                + table([(label, data[tag][k][pilot]) for tag, label in LABELS.items()])
                + "</details>"
            )
    html.append(
        "<h2>Swell direction</h2><p>Two draws per course, measured relative to the eastbound survey line. Compare these rows with each other. Their exposure differs from the 32-pass totals.</p>"
    )
    html.append(
        table(
            [
                (p.title() + " · " + tag, direction[tag]["ordinary"][p])
                for tag in ("following", "beam", "head")
                for p in PILOTS
            ]
        )
    )
    html.append(
        f"<p>Development simulation · OpenSysML {run['runtime'][:10]} · runner {run['runner'][:12]} · VSPAERO {run['solver'][:12]}</p></body></html>"
    )
    out.write_text("".join(html), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("folder", "seas", "out"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    render(args.folder, args.seas, args.out)
