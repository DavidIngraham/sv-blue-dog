"""Rank the bounded wing search, then evaluate the selected boat on fresh departures."""

import gzip
from hashlib import sha256
import json
import sys
from collections import Counter
from pathlib import Path
import numpy as np
from sysml_python import execution_session
from .reach import OUT, old, e

WINDS = ("light", "mid", "swell")
REFERENCE = "B530R280S960X105"
MIDDLE = "B430R280S840X105"


def summarize(rows):
    """Report all terminal events, including unsuccessful departures in the power average."""
    if not rows or any(r["trip"] for r in rows):
        raise ValueError("Missing departures or electrical trip")

    def total(k):
        return sum(r[k] for r in rows)

    times = [r["ms"] / 1000 for r in rows if r["terminal"] == "finish"]
    return dict(
        n=len(rows),
        arrivals=len(times),
        by60=sum(r["first"] == "finish" for r in rows),
        stops=dict(Counter(r["terminal"] for r in rows)),
        medianS=float(np.median(times)) if times else None,
        meanEastM=total("east") / len(rows),
        rmsDeg=total("rms") / len(rows),
        maxHeelDeg=max(r["peak"] for r in rows),
        driveW=total("driveWh") * 3600000 / total("ms"),
        maxCrossM=max(r["cross"] for r in rows),
        unload=total("unload"),
        active=total("active"),
        jibes=total("jibes"),
        brakingFraction=total("brake") / total("samples"),
        reverseFraction=total("reverse") / total("samples"),
    )


def collect(phase, names, modes, sites, files):
    """Reject mismatched binaries, repeated or missing site/seed/condition pairs."""
    rows = []
    for f in sorted(OUT.glob(phase + "-*.json")):
        doc = json.loads(f.read_bytes())
        files[f.name] = {
            k: doc[k] for k in ("solver", "engine", "script", "grid")
        } | dict(sha256=e.source(f))
        rows.extend(doc["rows"])
    draw = 0 if phase == "screen" else 71
    required = {
        (name, m, w, site, draw, seed + draw * 7919)
        for name in names
        for m in modes
        for w in WINDS
        for site, seed in sites.items()
    }
    actual = {
        (r["name"], r["mode"], r["wind"], r["site"], r["draw"], r["seed"]) for r in rows
    }
    if len(rows) != len(required) or actual != required:
        raise ValueError((phase, len(rows), len(required), list(required - actual)[:3]))
    return rows


def score(cfg, grid, solar, a, rows):
    """Keep wind strata separate. Use the time-weighted total duty for service screening."""
    bywind = {w: summarize([r for r in rows if r["wind"] == w]) for w in WINDS}
    pooled = summarize(rows)
    power = old.energy(cfg, grid, solar, a["panelKey"], pooled["driveW"])
    return dict(
        name=a["name"],
        mode=rows[0]["mode"],
        byWind=bywind,
        total=pooled,
        minArrivals=min(s["arrivals"] for s in bywind.values()),
        clear=power["six"]["clear"],
        power=power,
        mass=a["installed"]["massKg"],
    )


def rank(r):
    """Maximize weakest condition first, then total arrivals, endurance and progress."""
    return (
        r["minArrivals"],
        r["total"]["arrivals"],
        r["clear"],
        r["total"]["meanEastM"],
        -r["total"]["rmsDeg"],
    )


def main():
    """Validate the full factorial screen before unblinding the six-site repeat."""
    with execution_session():
        cfg = e.inputs(e.science_model())
    grid = json.loads((OUT / "rigs.json").read_bytes())
    solar = np.load(OUT / "solar.npz")
    if solar["grid"] != old.digest(grid["candidates"]) or grid["runtime"] != e.REVISION:
        raise ValueError("Mismatched deck or runtime")
    cfg.dates = solar["dates"]
    files = {}
    designs = {a["name"]: a for a in grid["candidates"]}
    if len(designs) != 54:
        raise ValueError("Incomplete design grid")
    sites = {
        s: 4201 + i * 101
        for i, s in enumerate(
            [
                "Hood River Bridge",
                "Koberg Beach",
                "Eighteenmile Island",
                "Mosier",
                "Memaloose Island",
                "Lyle Sandbar",
            ]
        )
    }
    rows = collect(
        "screen",
        designs,
        ["reach"],
        {s: sites[s] for s in ("Mosier", "Lyle Sandbar")},
        files,
    )
    table = [
        score(cfg, grid, solar, a, [r for r in rows if r["name"] == name])
        for name, a in designs.items()
    ]
    table.sort(key=rank, reverse=True)
    for r in table:
        r["front"] = not any(
            all(x >= y for x, y in zip(rank(t), rank(r))) and rank(t) != rank(r)
            for t in table
        )
    winner = table[0]["name"]
    for r in table[:6]:
        print(r["name"], rank(r), flush=True)
    old.save("ranking.json", table)
    tests = []
    if "final" in sys.argv:
        finalists = [winner, table[1]["name"]]
        for phase, names, modes in [
            ("old", [REFERENCE], ["old"]),
            ("reference", [REFERENCE], ["direct", "reach"]),
            ("middle", [MIDDLE], ["direct", "reach"]),
            ("holdout", finalists, ["direct", "reach"]),
        ]:
            fresh = collect(phase, names, modes, sites, files)
            for name in names:
                for mode in modes:
                    t = score(
                        cfg,
                        grid,
                        solar,
                        designs[name],
                        [r for r in fresh if r["mode"] == mode and r["name"] == name],
                    )
                    tests.append(t)
                    print(
                        name,
                        mode,
                        [s["arrivals"] for s in t["byWind"].values()],
                        t["clear"],
                        flush=True,
                    )
            rows.extend(fresh)
    if (
        len(
            {
                tuple(v[k] for k in ["solver", "engine", "grid", "script"])
                for v in files.values()
            }
        )
        != 1
    ):
        raise ValueError("Mixed inputs")
    root = Path(__file__).parent
    sample = next(iter(files.values()))
    for field, p in dict(
        script=root / "reach.mjs",
        solver=OUT / "candidate.wasm",
        grid=OUT / "rigs.json",
        engine=old.FLEET / "sim/engine.js",
    ).items():
        if sample[field] != sha256(p.read_bytes()).hexdigest():
            raise ValueError((field, p))
    src = Path("projects/simulation/src")
    sources = {
        p.as_posix(): e.source(p)
        for p in [
            src / f
            for f in [
                "stability.rs",
                "lib.rs",
                "guidance.rs",
                "river/main.rs",
                "river/sea.rs",
                "river/plant.rs",
            ]
        ]
        + [
            Path("models/configurations/gorge-waves.sysml"),
            Path("studies/steering/reach_score.py"),
        ]
    }
    result = dict(
        inputs=files,
        sources=sources,
        solar=sha256((OUT / "solar.npz").read_bytes()).hexdigest(),
        target=vars(cfg.target),
        schedule=e.duty(cfg, "scheduled"),
        screen=table,
        comparison=tests,
    )
    old.save("score.json", result)
    if tests:
        (root / "reach.json.gz").write_bytes(
            gzip.compress(
                json.dumps(
                    dict(grid=grid, rows=rows, **result),
                    allow_nan=False,
                    separators=(",", ":"),
                ).encode(),
                mtime=0,
            )
        )


if __name__ == "__main__":
    main()
