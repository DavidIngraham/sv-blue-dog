"""Derive load cases and maneuver histories from frozen H1 prebuild simulations."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from .prebuild import write_csv


def read_run(folder):
    """Check exact bytes against the run manifest before selecting any cases."""
    raw = (folder / "provenance.json").read_bytes()
    artifacts = json.loads(raw)["artifacts"]
    if {p.name for p in folder.glob("*-nominal-*-bench.json")} - set(artifacts):
        raise ValueError("Unexpected trace outside the run manifest")
    for name, digest in artifacts.items():
        if hashlib.sha256((folder / name).read_bytes()).hexdigest() != digest:
            raise ValueError("Changed trial file: " + name)
    return hashlib.sha256(raw).hexdigest()


def flatten(leg, seed, frame):
    """Preserve signed body-frame inputs, outputs and their common command clock."""
    sample = dict(leg=leg, seed=seed)
    for field, v in frame.items():
        if isinstance(v, list):
            sample.update(
                {field + "_" + axis: x for axis, x in zip("xyz", v, strict=True)}
            )
        else:
            sample[field] = v
    return sample | dict(
        air_speed_mps=math.hypot(*frame["air_flu_mps"]),
        resultant_n=math.hypot(*frame["force_flu_n"]),
    )


def select(samples):
    """Pick paired signs of shaft load and both edges with and without table support."""
    rows = []
    for leg in ("home", "survey"):
        active = [
            r for r in samples if r["leg"] == leg and r["mode"] in ("Sail", "Tack")
        ]
        for field, func in (("shaft_nm", min), ("shaft_nm", max), ("resultant_n", max)):
            rows.append(
                dict(selection=func.__name__ + "_" + field)
                | func(active, key=lambda r: r[field])
            )
        for reverse in (False, True):
            for supported in (False, True):
                group = [
                    r
                    for r in active
                    if r["reverse"] == reverse and r["in_range"] == supported
                ]
                if group:
                    rows.append(
                        dict(selection="edge_peak")
                        | max(group, key=lambda r: abs(r["shaft_nm"]))
                    )
    return rows


def export(folder, out):
    """Write representative input points, contiguous tack windows and an HTML summary."""
    digest = read_run(folder)
    out.mkdir(parents=True, exist_ok=False)
    samples = []
    for path in sorted(folder.glob("*-nominal-*-bench.json")):
        leg, _, seed, _ = path.stem.split("-")
        frames = json.loads(path.read_text())
        if (
            not frames
            or frames[0]["ms"] != 0
            or any(b["ms"] - a["ms"] != 100 for a, b in zip(frames, frames[1:]))
        ):
            raise ValueError("Discontinuous trace")
        samples.extend(flatten(leg, int(seed), f) for f in frames)
    points = select(samples)
    write_csv(out / "loads.csv", points)
    windows = []
    for leg in ("survey", "home"):
        active = [s for s in samples if s["leg"] == leg]
        assists = [
            s
            for a, s in zip(active, active[1:])
            if a["seed"] == s["seed"] and a["assists"] < s["assists"]
        ]
        if assists:
            center = max(assists, key=lambda s: abs(s["shaft_nm"]))
            windows.extend(
                dict(relative_ms=s["ms"] - center["ms"]) | s
                for s in active
                if s["seed"] == center["seed"]
                and -5000 <= s["ms"] - center["ms"] <= 18000
            )
    if windows:
        write_csv(out / "tacks.csv", windows)
    with (folder / "summary.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    with (folder / "legs.csv").open(newline="") as f:
        legs = list(csv.DictReader(f))
    settings = json.loads((folder / "settings.json").read_text())["stress"]
    fraction = settings["wingFraction"]
    error = settings["largerErrorMps"]
    labels = dict(
        nominal="Nominal",
        no_assist="No neutral command",
        strong_wing=f"Wing +{fraction:.0%}",
        weak_wing=f"Wing −{fraction:.0%}",
        current=f"Current −{settings['currentErrorMps']:.2f} m/s",
        larger_current=f"Current −{error:.2f} m/s",
        combined=f"Wing −{fraction:.0%} and current −{error:.2f} m/s",
    )
    page = """<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
    <title>H1 prebuild trials</title><style>
    body{font:16px/1.5 system-ui;background:#f6f8f7;color:#123344;max-width:1020px;margin:4vw auto;padding:0 4vw}
    h1{line-height:1.08;letter-spacing:-.04em;font-size:clamp(30px,5vw,52px)}h2{margin-top:1.6em}
    small{color:#086b62;font-weight:700;letter-spacing:.08em}p{max-width:80ch}
    section{overflow:auto}table{font-size:14px;background:white;border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
    td,th{padding:11px;border-bottom:1px solid #d8e1df;text-align:right} th:first-child,td:first-child{text-align:left}
    thead{background:#173b50;color:white}tbody tr:hover{background:#e9f4f1}
    i{display:inline-block;width:14px;height:14px;margin:2px;border-radius:3px}
    .ok{background:#137567}.miss{background:#df8e28}.fail{background:#ae3d45}
    </style><small>SC-01 · H1 · SIMULATION ONLY</small>
    <h1>Can the boat still get home?</h1>
    <p>Each column of squares follows the same weather draw down the table. Green means the boat finished, amber means it finished below forecast speed, red means it failed. Hover over a square for details.</p>"""
    for name, title in (("home", "Upwind return"), ("survey", "Upwind sampling")):
        page += f"<h2>{title}</h2><section><table><thead><tr><th>Trial</th><th>Matched draws</th><th>Finished</th>"
        page += (
            "<th>Below forecast or failed</th>"
            if name == "home"
            else "<th>Full lines</th><th>Sections</th>"
        )
        page += "<th>Wh spent</th><th>Wh per finish</th></tr></thead><tbody>"
        for r in rows:
            if r["leg"] != name:
                continue
            page += f"<tr><th>{labels[r['case']]}</th><td style='white-space:nowrap'>"
            for m in legs:
                if m["leg"] != name or m["case"] != r["case"]:
                    continue
                style = (
                    "fail"
                    if m["finished"] != "True"
                    else "miss"
                    if m["missed_floor"] == "True"
                    else "ok"
                )
                page += f"""<i class="{style}" title="Seed {m["seed"]} · {m["terminal"]} · {m["seconds"]} s · {float(m["progress_mps"]):.3f} m/s"></i>"""
            page += f"</td><td>{r['finished']}/{r['attempts']}</td>"
            page += (
                f"<td>{r['missed_floor']}</td>"
                if name == "home"
                else f"<td>{r['full']}</td><td>{r['cells']}/{6 * int(r['attempts'])}</td>"
            )
            ratio = f"{float(r['wh_per_finish']):.3f}" if r["wh_per_finish"] else "—"
            page += f"<td>{float(r['wh']):.3f}</td><td>{ratio}</td></tr>"
        page += "</tbody></table></section>"
    floor = float(next(m["forecast_floor_mps"] for m in legs if m["leg"] == "home"))
    page += f"""<p>The return forecast uses {floor:.3f} m/s. Extra opposing current begins after the decision. The wing cases scale both aerodynamic force and moment. Each table charges its own leg only, including unsuccessful attempts. These two tables cover different courses.</p>
    <h2>Bench preparation</h2><p>Control-rate histories include the signed wing force and shaft torque, achieved angle, apparent airflow and attitude. The largest sampled active load across both nominal legs was {max(p["resultant_n"] for p in points):.2f} N. The largest absolute shaft moment was {max(abs(p["shaft_nm"]) for p in points):.2f} N·m. These simulated observations cannot establish fixture ratings or safe limits.</p>
    <p><a href="loads.csv">Load cases</a> · <a href="tacks.csv">Tack histories</a></p></html>"""
    (out / "index.html").write_text(page, encoding="utf-8")
    (out / "source.json").write_text(
        json.dumps(
            dict(
                run_manifest=digest,
                driver=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            )
        )
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    export(args.folder, args.out)
