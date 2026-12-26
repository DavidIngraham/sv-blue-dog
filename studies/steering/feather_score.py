"""Verify fixed-wing trial pairing and compare repeatable success across weather cells."""

import csv
import gzip
import json
from collections import Counter, defaultdict
from hashlib import sha256
from math import sqrt, degrees
from pathlib import Path

from .continuous import OUT
from .feather_refine import SUBDIVISIONS, interpolate
from .reach import old, e

DRAWS = (407, 512)
CASES = (
    "light",
    "mid",
    "lower",
    "gentler",
    "smaller",
    "between",
    "near",
    "swell",
    "larger",
    "strong",
    "storm",
)
MODES = ("direct", "continuous")


def summary(v):
    """Summarize all stops. Fractions and mean power weight by observed duration."""

    def total(k):
        return sum(r[k] for r in v)

    if not v or any(r["trip"] for r in v) or not total("active"):
        raise ValueError(
            "Electrical trip or no forecasts, inspect individual departures"
        )
    n = len(v)
    return dict(
        n=n,
        finish=sum(r["terminal"] == "finish" for r in v),
        early=sum(r["first"] == "finish" for r in v),
        stops=dict(Counter(r["terminal"] for r in v)),
        noGrants=sum(r["active"] == 0 for r in v),
        provisional=sum(r["unconfirmed"] > 0 for r in v),
        eastM=total("east") / n,
        rollRmsDeg=total("rms") / n,
        yawRmsDeg=degrees(sqrt(total("yawSq") / total("samples"))),
        peakDeg=max(r["peak"] for r in v),
        slow=total("slow") / total("samples"),
        reverse=total("reverse") / total("samples"),
        driveW=total("driveWh") * 3600000 / total("ms"),
        sideN=total("side") / total("active"),
        thrustN=total("drive") / total("active"),
        rollW=total("rollWork") * 10 / total("active"),
        yawW=total("yawWork") * 10 / total("active"),
        changes=total("sideChange"),
        meanWet=total("wet") / total("samples"),
    )


def main():
    """Reject missing jobs, mixed solvers and different forcing before saving the screen."""
    root = Path(__file__).parent

    def sha(p):
        return sha256(p.read_bytes()).hexdigest()

    grid = json.loads((OUT / "fixed.json").read_bytes())
    assert grid["runtime"] == e.REVISION
    assert grid["cartridge"] == sha(old.FLEET / "sim/cartridge.json")
    identity = dict(
        grid=sha(OUT / "fixed.json"),
        solver=sha(OUT / "candidate.wasm"),
        script=sha(root / "continuous.mjs"),
        engine=sha(old.FLEET / "sim/engine.js"),
    )
    files = {}
    jobs = {}
    extra = {}
    for phase in ["core", "repeat", "edge", "mild", *SUBDIVISIONS]:
        suite = identity
        folder = OUT
        prefix = phase
        if phase in SUBDIVISIONS:
            folder = OUT / phase
            prefix = "edge"
            target = interpolate(grid, phase)
            assert json.loads((folder / "fixed.json").read_bytes()) == target
            suite = identity | dict(grid=sha(folder / "fixed.json"))
            extra[phase] = dict(grid=suite["grid"], parameters=target["feather"])
        for path in sorted(folder.glob(prefix + "-*.json")):
            doc = json.loads(path.read_bytes())
            if any(doc[k] != v for k, v in suite.items()):
                raise ValueError(path)
            files[path.relative_to(OUT).as_posix()] = dict(
                sha256=sha(path), sources=doc["sourceIds"]
            )
            for r in doc["rows"]:
                if phase in SUBDIVISIONS:
                    assert r["wind"] == "smaller"
                    r["wind"] = phase
                k = r["wind"], r["draw"], r["site"], r["mode"]
                if k in jobs or r["name"] != grid["fit"]["name"]:
                    raise ValueError(k)
                jobs[k] = r
    source_ids = {
        n: sha(Path("projects/simulation/src") / n)
        for n in next(iter(files.values()))["sources"]
    }
    if any(x["sources"] != source_ids for x in files.values()):
        raise ValueError("Different source trees")
    sites = list(json.loads((old.FLEET / "sim/cartridge.json").read_bytes())["jobs"])
    if len(sites) != 6:
        raise ValueError(sites)
    groups = defaultdict(list)
    pairs = defaultdict(Counter)
    baseline = [
        r
        for (w, draw, site, mode), r in jobs.items()
        if w == "swell" and draw == 407 and mode == "direct"
    ]
    for w in CASES:
        for draw in (*DRAWS, 71, 158, 243, 326) if w == "swell" else DRAWS:
            key = "development" if draw not in DRAWS else w
            for site in sites:
                a, b = (jobs.pop((w, draw, site, m)) for m in MODES)
                assert all(
                    a[k] == b[k] for k in ("seed", "hsM", "windMps", "site", "name")
                )
                if w in SUBDIVISIONS:
                    base = next(r for r in baseline if r["site"] == site)
                    ratio = 1.0 - extra[w]["parameters"]["waveStepFraction"]
                    assert (
                        a["windMps"] == base["windMps"]
                        and abs(a["hsM"] - base["hsM"] * ratio) < 1e-9
                    )
                pairs[key][
                    ("both" if a["terminal"] == "finish" else "gain")
                    if b["terminal"] == "finish"
                    else ("loss" if a["terminal"] == "finish" else "neither")
                ] += 1
                groups[key].extend([a, b])
    if jobs:
        raise ValueError(list(jobs))
    scores = {}
    for key, rows in groups.items():
        table = {}
        for mode in MODES:
            group = [r for r in rows if r["mode"] == mode]
            by_draw = {
                i: summary([r for r in group if r["draw"] == i])["finish"]
                for i in sorted({r["draw"] for r in group})
            }
            table[mode] = summary(group) | dict(
                draws=by_draw,
                clears=key != "development"
                and min(by_draw.values()) >= grid["feather"]["minimumFinishes"],
            )
        scores[key] = table
        print(
            key,
            [
                (
                    m,
                    x["finish"],
                    x["draws"],
                    round(x["rollRmsDeg"], 1),
                    round(x["eastM"], 1),
                    round(x["slow"], 2),
                )
                for m, x in table.items()
            ],
        )
    archive = dict(
        grid=grid,
        subdivisions=extra,
        refineScript=e.source(root / "feather_refine.py"),
        identity=identity,
        files=files,
        scoreScript=e.source(Path(__file__)),
        scores=scores,
        pairs=pairs,
        groups=groups,
    )
    (root / "continuous.json.gz").write_bytes(
        gzip.compress(
            json.dumps(archive, allow_nan=False, separators=(",", ":")).encode(),
            mtime=0,
        )
    )
    with (OUT / "departures.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=groups["swell"][0])
        writer.writeheader()
        for rows in groups.values():
            writer.writerows(rows)


if __name__ == "__main__":
    main()
