"""Check paired steering trials and isolate instantaneous load and shaft errors."""

import argparse
import csv
import gzip
import json
from collections import Counter
from hashlib import sha256
from math import isfinite
from pathlib import Path

from .assist_score import check_pair, summarize
from .moments import OUT
from .progress_score import BOUNDARY, case_id, digest, measures, ratio
from .reach import e, old

ROOT = Path(__file__).parent
FRESH = (1961, 2072)
EXPLORATORY = (1739, 1850)
AXES = ("sail", "rudder")
TIMES = (100, 600)


def verify_checks(row):
    """Require time-aligned paired observations. The branch is censored at leg end."""
    keys = {
        f"{t}/{axis}/{kind}"
        for t in TIMES
        for axis in AXES
        for kind in ("reverse", "other")
    }
    checks = row["checks"]
    assert checks.keys() <= keys
    for key, sums in checks.items():
        assert all(isfinite(x) and x >= 0 for x in sums.values())
        n = sums["count"]
        assert 0 < n <= row["requests"]
        for name in ("old", "new"):
            assert sums[name + "Sign"] <= n
            # The absolute errors do not add. The signed components must
            # nevertheless satisfy both triangle inequalities in aggregate.
            force, shaft, total = (sums[name + k] for k in ("Force", "Shaft", "Total"))
            assert abs(force - shaft) - 1e-7 <= total <= force + shaft + 1e-7
        if key.startswith("100/"):
            # No later command can have reached the physical shafts yet.
            assert sums["travel"] <= 1e-4 * n and sums["replan"] <= 0.002 * n
    last = row["requests"]
    for t in TIMES:
        counts = [
            sum(v["count"] for k, v in checks.items() if k.startswith(f"{t}/{a}/"))
            for a in AXES
        ]
        assert counts[0] == counts[1] and 0 <= counts[0] <= last
        assert row["requests"] - counts[0] <= t // 100
        last = counts[0]


def diagnostics(rows):
    """Pool absolute differences per checkpoint, axis and reversal, retaining counts."""
    result = {}
    for t in TIMES:
        for axis in AXES:
            for kind in ("all", "reverse", "other"):
                total = Counter()
                for r in rows:
                    for key, sums in r["checks"].items():
                        if key.startswith(f"{t}/{axis}/") and (
                            kind == "all" or key.endswith("/" + kind)
                        ):
                            total.update(sums)
                if total:
                    n = total.pop("count")
                    result[f"{t}/{axis}/{kind}"] = {
                        "count": n,
                        **{k: v / n for k, v in total.items()},
                    }
    return result


def read_rows(phase, identity):
    """Verify each worker's exact build, scenario and driver, excluding probes."""
    runs = {"repeat" if phase == "gated" else "progress": {}, "assist": {}}
    for path in sorted(OUT.glob(f"{phase}-*.json")):
        block = json.loads(path.read_bytes())
        assert block["identity"] == identity, path
        for r in block["rows"]:
            key = case_id(r)
            mode = runs[r["mode"]]
            assert key not in mode, key
            if "checks" in r:
                verify_checks(r)
            mode[key] = r
    return runs


def collect(runs, history, sites, grid):
    """Check complete coverage, exact baseline replays and fresh-wave independence."""
    novel = {(w, d, s) for w in BOUNDARY for d in FRESH for s in sites}
    assert novel.isdisjoint(history)
    expected = set(history) | novel
    assert set(runs["assist"]) == expected
    replay = {key for key in history if key[2] == sites[key[1] % len(sites)]}
    assert set(runs["progress"]) == replay | novel
    pairs = []
    for key in sorted(expected):
        revised = runs["assist"][key]
        assert ("checks" in revised) == (key in novel)
        ran = key in runs["progress"]
        base = runs["progress"][key] if ran else history[key]
        if key in replay:
            for field, value in history[key].items():
                if field in base and field not in ("input", "paired"):
                    assert base[field] == value, (key, field)
        check_pair(base, revised, grid, ran, FRESH)
        pairs.append(
            (
                dict(base, source="replay" if ran else "archive"),
                dict(revised, source="trial"),
            )
        )
    return pairs


def validate_sources(grid, cart):
    """Match the prepared model, installation inputs, and pinned native revision."""
    assert grid["runtime"] == e.REVISION
    assert grid["cartridge"] == digest(cart)
    for key in (
        "models/configurations/gorge-waves.sysml",
        "studies/steering/moments.py",
        "studies/steering/assist_flow.py",
        "studies/steering/assist.py",
        "studies/steering/progress.py",
    ):
        assert grid["sources"][key] == e.source(Path(key)), key
    assert grid["bladeSlope"] > 0


def snapshots(first, prior):
    """Capture the changing pilot, physical model and driver as actually executed."""
    sources = [
        *prior["identity"]["sourceIds"],
        "stability/moments.rs",
        "river/section.rs",
        "river/world.rs",
    ]
    paths = ["projects/simulation/src/" + key for key in sources]
    paths += [
        "studies/steering/assist.mjs",
        "models/configurations/gorge-waves.sysml",
    ]
    current = {name: Path(name).read_bytes().decode("utf8") for name in paths}
    assert first.keys() == current.keys()
    for key in paths:
        if not key.endswith(("/assist.mjs", "/stability.rs", "/moments.rs")):
            assert first[key] == current[key], key
    return current


def identity(files, solver):
    """Reconstitute the exact driver and model bindings for a simulation batch."""

    def hashed(name):
        return sha256(files[name].encode()).hexdigest()

    src = "projects/simulation/src/"
    return {
        "baseline": digest(ROOT / "assist.json.gz"),
        "followup": digest(ROOT / "assist_flow.json.gz"),
        "engine": digest(old.FLEET / "sim/engine.js"),
        "solver": digest(OUT / solver),
        "grid": digest(OUT / "fixed.json"),
        "script": hashed("studies/steering/assist.mjs"),
        "measure": digest(ROOT / "performance.mjs"),
        "sourceIds": {
            k.removeprefix(src): hashed(k) for k in files if k.startswith(src)
        },
    }


def exploratory(rows, flow, sites):
    """Require the first replay to reproduce the unchanged live pilot on all known draws."""
    previous = {case_id(r): r for r in flow["records"] if r["mode"] == "assist"}
    extra = {(w, d, s) for w in BOUNDARY for d in EXPLORATORY for s in sites}
    assert set(rows) == set(previous) | extra and not set(previous) & extra
    for key, row in rows.items():
        assert "checks" in row
        if key in previous:
            for field, val in previous[key].items():
                if field in row and field not in ("input", "paired"):
                    assert row[field] == val, (key, field)
    return [rows[key] for key in sorted(rows)]


def flattened(pairs):
    """Derive per-leg ratios with the same denominators as the progress review."""
    for pair in pairs:
        for r in pair:
            yield r | dict(
                vmgMps=ratio(r["east"], r["ms"] / 1000),
                driveJPerM=ratio(3600 * r["driveWh"], r["east"]),
                controlFraction=ratio(r["controlMs"], r["ms"]),
                recoveryCount=len(r["recoveryMs"]),
            )


def paired_draws(pairs):
    """Compare six-site control fractions by common phase without treating ticks as trials."""
    summary = {}
    for wind in sorted({a["wind"] for a, b in pairs}):
        rows = [p for p in pairs if p[0]["wind"] == wind]
        draws = sorted({a["draw"] for a, b in rows})
        summary[wind] = []
        for draw in draws:
            group = [p for p in rows if p[0]["draw"] == draw]
            assert len(group) == 6 and len({a["site"] for a, b in group}) == 6
            a, b = map(measures, zip(*group))
            summary[wind].append(
                dict(
                    draw=draw,
                    change=b["controlFraction"] - a["controlFraction"],
                    arrivals=b["arrivals"],
                    control=b["controlFraction"],
                    knockdowns=b["knockdowns"],
                )
            )
    return summary


def turn_only(runs, pairs, sites, grid):
    """Verify all 120 restricted trials and replay the first selection rule at 20 sites and phases."""
    controls = {case_id(a): (a, b) for a, b in pairs}
    assert set(runs["assist"]) == controls.keys()
    repeats = {k for k in controls if k[2] == sites[k[1] % len(sites)]}
    assert set(runs["repeat"]) == repeats
    result = []
    for k, (base, trial) in controls.items():
        gated = runs["assist"][k]
        assert gated["paired"] == trial["paired"] and gated["input"] != trial["input"]
        check_pair(base, gated, grid, base["source"] == "replay", FRESH)
        if k in repeats:
            for field, value in runs["repeat"][k].items():
                if field != "mode":
                    assert trial[field] == value, (k, field)
        result.append(gated)
    return result


def main():
    """Reject incomplete experiments before generating either report or local CSV."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--initial",
        type=Path,
        help="Reuse the isolated preliminary replay from this retained archive, keeping its own fingerprints.",
    )
    retained = parser.parse_args().initial
    cart = old.FLEET / "sim/cartridge.json"
    grid = json.loads((OUT / "fixed.json").read_bytes())
    validate_sources(grid, cart)
    sites = [
        s["name"] for s in json.loads(cart.read_bytes())["renderer"]["atlas"]["sites"]
    ]
    assert len(set(sites)) == 6
    prior, flow = [
        json.loads(gzip.decompress((ROOT / name).read_bytes()))
        for name in ("assist.json.gz", "assist_flow.json.gz")
    ]
    if retained:
        archive = json.loads(gzip.decompress(retained.read_bytes()))
        historical = archive["initial"]
        for name in (
            "assist",
            "progress",
            "cartridge",
            "runtime",
            "bladeSlope",
            "feather",
            "power",
            "minimumMps",
            "reach",
            "yaw",
        ):
            assert historical["grid"][name] == grid[name], name
        first = archive["snapshots"] | historical["snapshots"]
        start = historical["identity"]
        for key, d in start["sourceIds"].items():
            assert (
                sha256(first["projects/simulation/src/" + key].encode()).hexdigest() == d
            )
        assert (
            sha256(first["studies/steering/assist.mjs"].encode()).hexdigest()
            == start["script"]
        )
        assert start["followup"] == digest(ROOT / "assist_flow.json.gz")
    else:
        first = json.loads((OUT / "initial_sources.json").read_bytes())
        start = identity(first, "initial.wasm")
    current = snapshots(first, flow)
    frozen = OUT / "forecast_sources.json"
    final = json.loads(frozen.read_bytes()) if frozen.exists() else current
    assert current.keys() == final.keys()
    for key in current:
        if not key.endswith(("/assist.mjs", "/stability.rs", "/moments.rs")):
            assert current[key] == final[key], key
    end = identity(final, "candidate.wasm")
    restricted = identity(current, "gated.wasm")
    for ref in (prior, flow):
        for field in (
            "reach",
            "power",
            "yaw",
            "minimumMps",
            "feather",
            "progress",
            "runtime",
            "cartridge",
        ):
            assert grid[field] == ref["grid"][field]
        for field in ("measure", "engine"):
            assert end[field] == ref["identity"][field]
    assert grid["assist"] == flow["grid"]["assist"]
    if retained:
        previous = {case_id(r): r for r in historical["records"]}
        assert len(previous) == len(historical["records"])
        for r in previous.values():
            verify_checks(r)
    else:
        audit = read_rows("audit", start)
        assert not audit["progress"]
        previous = audit["assist"]
    original = exploratory(previous, flow, sites)
    history = {
        case_id(r): r
        for ref in (prior, flow)
        for r in ref["records"]
        if r["mode"] == "progress"
    }
    assert len(history) == 432
    pairs = collect(read_rows("paired", end), history, sites, grid)
    groups = summarize(pairs, FRESH)
    records = list(flattened(pairs))
    common = {case_id(r) for r in flow["records"]}
    shared = [(a, b) for a, b in pairs if case_id(a) in common]
    assert len(shared) == 120
    gated = read_rows("gated", restricted)
    limited = turn_only(gated, shared, sites, grid)
    comparison = {
        "progress": flow["groups"]["all"]["total"]["progress"],
        "flow": flow["groups"]["all"]["total"]["assist"],
        "moments": measures([b for a, b in shared]),
        "turnOnly": measures(limited),
    }
    checks = {
        "initial": diagnostics(original),
        "final": diagnostics([b for a, b in pairs if b["draw"] in FRESH]),
    }
    end["scorer"] = digest(Path(__file__))
    end["helpers"] = {
        name: digest(ROOT / name) for name in ("assist_score.py", "progress_score.py")
    }
    result = dict(
        identity=end,
        grid=grid,
        records=records,
        groups=groups,
        checks=checks,
        common=comparison,
        gated=dict(
            identity=restricted,
            records=limited,
            repeats=sorted(gated["repeat"]),
            snapshots={k: v for k, v in current.items() if v != final[k]},
        ),
        byDraw=paired_draws(pairs),
        snapshots=final,
        initial=dict(
            identity=start,
            grid=historical["grid"] if retained else grid,
            records=original,
            snapshots={k: v for k, v in first.items() if v != final[k]},
        ),
    )
    payload = json.dumps(
        result, sort_keys=True, allow_nan=False, separators=(",", ":")
    ).encode()
    (ROOT / "moments.json.gz").write_bytes(gzip.compress(payload, mtime=0))
    with (OUT / "moments.csv").open("w", newline="", encoding="utf8") as out:
        writer = csv.DictWriter(
            out, fieldnames=sorted(set().union(*(r.keys() for r in records)))
        )
        writer.writeheader()
        for r in records:
            writer.writerow(
                {
                    k: json.dumps(v) if isinstance(v, (dict, list)) else v
                    for k, v in r.items()
                }
            )
    for label, group in groups.items():
        print(
            label,
            group["total"]["progress"]["arrivals"],
            group["total"]["assist"]["arrivals"],
        )
    for key, row in checks["final"].items():
        if key.endswith("/all"):
            print(key, row["count"], row["oldTotal"], row["newTotal"])


if __name__ == "__main__":
    main()
