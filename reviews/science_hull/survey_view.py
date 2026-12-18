"""Render the survey CSV as a standalone comparison by sea state and course."""

import argparse
import csv
from pathlib import Path

PILOTS = {
    "original": "Adaptive · prior wing",
    "economy": "Economy",
    "damped": "Damped",
    "adaptive": "Adaptive",
    "heel": "Heel control",
    "survey": "Survey",
    "selective": "Selective survey",
    "passage": "Upwind intervals",
    "approach": "Endpoint trim + tack recovery",
}
BLOCKS = {
    "swell-pass": "With swell",
    "coupled-pass": "Without added swell",
    "swell-holdout": "Fresh draws in swell",
    "swell-fine": "5 ms in swell",
}
COURSES = dict(
    all="All courses",
    beat="Upwind",
    straight="Straight",
    rough="Rough",
    jibe="Downwind",
)
PAGE = """<!doctype html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width, initial-scale=1">
<title>H1 • Power and sampling</title>
<style>
body{margin:4vw auto;padding:0 4vw;max-width:1060px;color:#152f40;background:#f6f8f6;font:16px/1.5 system-ui}
h1{font-size:clamp(26px,4vw,46px);line-height:1.1;letter-spacing:-.04em;margin:.35em 0}
small{font-weight:bold;color:#14685c;letter-spacing:.09em}
p{max-width:86ch}
select{font:inherit;background:white;color:inherit;border:1px solid #98b4b2;border-radius:5px;padding:8px;margin:4px 16px 4px 4px}
div{overflow:auto;margin:20px 0}
table{width:100%;border-collapse:collapse;font-size:15px;background:white;font-variant-numeric:tabular-nums}
th,td{border-bottom:1px solid #d9e3df;text-align:right;padding:13px 9px}
th:first-child,td:first-child{text-align:left;white-space:nowrap}
td:nth-child(2){min-width:135px}
thead{font-size:13px;color:white;background:#163d50}
tr:hover{background:#edf6f5}
i{display:block;background:#e3efec;height:7px;border-radius:2px}
b{display:block;background:#168979;height:100%;border-radius:2px}
footer{border-top:1px solid #acbfbc;font-size:14px;margin-top:24px}
</style>
<small>SC-01 &nbsp; / &nbsp; H1 &nbsp; / &nbsp; SIMULATION</small>
<h1>What does a well-sampled pass cost?</h1>
<p>Each 55 m pass has six sections. A reading counts here only if the boat meets the sampling limits for a full second leading up to a scheduled check. A complete pass covers all six sections and reaches the finish.</p>
"""


def row(r):
    """Render pack and shaft demand and charge missed sections to the same group."""
    cells = int(r["settledCells"])
    total = 6 * int(r["n"])
    cost = r["perCellMWh"]
    ratio = f"{float(cost):.2f}" if cost else "—"
    return f"""<tr><th>{PILOTS[r["pilot"]]}</th>
<td>{cells} / {total}<i><b style="width:{100 * cells / total:.2f}%"></b></i></td>
<td>{r["settledFull"]} / {r["n"]}</td><td>{float(r["seconds"]):,.0f}</td>
<td>{float(r["wh"]):.3f}</td><td>{ratio}</td>
<td>{1000 * float(r["wingW"]):.0f}</td><td>{1000 * float(r["rudderW"]):.0f}</td>
<td>{float(r["peakDriveW"]):.2f}</td><td>{100 * float(r["supported"]):.0f}%</td></tr>"""


def render(source, output):
    """Build a portable offline page from the verified survey export."""
    with source.open(encoding="utf-8") as f:
        records = list(csv.DictReader(f))
    with output.open("x", encoding="utf-8") as f:
        f.write(PAGE)
        if "adverseStarts" in records[0]:
            check = next(r for r in records if r["adverseStarts"])
            f.write(
                f"""<p><strong>{check["adverseDenied"]} of {check["adverseStarts"]} adverse-current departures refused.</strong> The endpoint pilot checks four independent return forecasts before each leg. A failed forecast or insufficient progress after a 10% speed reduction prevents dispatch. These trials assume the same current and wind regime persists.</p>"""
            )
        if "deniedReserve" in records[0]:
            faults = [
                r
                for r in records
                if r["block"] == "swell-fault" and r["course"] == "all"
            ]
            blocked = sum(int(r["deniedReserve"]) for r in faults)
            total = sum(int(r["reserveChallenges"]) for r in faults)
            f.write(
                f"<p><strong>{blocked} of {total} low-charge departures refused</strong> before motion across all pilots. These separate challenges do not contribute to the ordinary passage totals.</p>"
            )
        for name, choices in (("Sea", BLOCKS), ("Course", COURSES)):
            f.write(f"<label>{name}<select id={name}>")
            for key, label in choices.items():
                f.write(f"<option value={key}>{label}</option>")
            f.write("</select></label>")
        for block in BLOCKS:
            for course in COURSES:
                group = [
                    r for r in records if (r["block"], r["course"]) == (block, course)
                ]
                if not group:
                    raise ValueError((block, course))
                f.write(f'<div id="{block}-{course}" hidden>')
                f.write("""<table><thead><tr><th>Pilot</th><th>Sections</th><th>Complete<br>passes</th>
<th>Total<br>s</th><th>Pack<br>Wh</th><th>mWh per<br>section</th>
<th>Wing<br>mW</th><th>Helm<br>mW</th><th>Peak<br>W</th><th>In range</th></tr></thead><tbody>""")
                f.write("".join(map(row, group)) + "</tbody></table>")
                if "visits1" in group[0]:
                    f.write(
                        "<h2>Where did the boat settle?</h2><p>Passes with a settled reading in each section, out of "
                        + group[0]["n"]
                        + ".</p>"
                    )
                    f.write("<table><thead><tr><th>Pilot</th>")
                    for i in range(6):
                        f.write(f"<th>{10 * i}–{min(55, 10 * i + 10)} m</th>")
                    f.write("</tr></thead><tbody>")
                    for r in group:
                        f.write(f"<tr><th>{PILOTS[r['pilot']]}</th>")
                        for i in range(1, 7):
                            count = int(r[f"visits{i}"])
                            f.write(
                                f"""<td style="background:rgba(22,137,121,{0.4 * count / int(r["n"]):.2f})">{count}</td>"""
                            )
                        f.write("</tr>")
                    f.write("</tbody></table>")
                if group[0].get("returned"):
                    f.write("""<h2>Out and back</h2><p>Only the outward leg earns coverage. Both legs cost energy. The home trial carries forward the battery charge and restarts motion in the reverse direction. It excludes the turnaround.</p>
                    <table><thead><tr><th>Pilot</th><th>Returned</th><th>Complete and returned</th><th>Combined Wh</th><th>Wh per complete return</th></tr></thead><tbody>""")
                    for r in group:
                        cost = r["perCompleteReturnedWh"]
                        unit = f"{float(cost):.3f}" if cost else "—"
                        f.write(
                            f"""<tr><th>{PILOTS[r["pilot"]]}</th><td>{r["returned"]} / {r.get("scheduled") or r["n"]}</td><td>{r["completeReturned"]}</td><td>{float(r["combinedWh"]):.3f}</td><td>{unit}</td></tr>"""
                        )
                    f.write(
                        "</tbody></table><p>Upwind intervals briefly ease the wing while the boat coasts along a tack. Each leg requires a fresh energy decision. The low-charge challenge is recorded separately as deniedReserve in the CSV.</p>"
                    )
                f.write("</div>")
        f.write("""<p>Pack energy includes every attempt. Wing and helm show average electrical demand. Peak combines both drives over one hull step. In range shows the share of control updates inside the nominal aerodynamic limits.</p>
<p>Selective survey leaves downwind trim to adaptive. Upwind intervals ease the wing during a tack's steady portion. The endpoint pilot also targets the first and last sections, helps stalled turns and prioritizes steering on the way home. Fresh draws use four other seeds per course. The 5 ms check uses the first two ordinary seeds per course.</p>
<footer><p>These opportunities have no instrument or reference validation. The independent swell has 0.12 m significant height and a 5 s peak period. The rough course also includes a local wind sea. Fault and reserve trials are separate in the CSV.</p></footer>
<script>
const sea=document.getElementById('Sea'),course=document.getElementById('Course');
function show(){for(const d of document.querySelectorAll('div'))d.hidden=d.id!==sea.value+'-'+course.value}
sea.onchange=course.onchange=show;show()
</script></html>""")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    render(args.source, args.output)
