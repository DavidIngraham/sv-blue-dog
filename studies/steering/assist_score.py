"""Compare sail-assisted steering with the progress pilot on matched wave draws."""

import argparse
import csv
import gzip
import json
from collections import Counter
from math import isfinite
from pathlib import Path

from .assist import OUT
from .progress_score import BOUNDARY, CASES, case_id, digest, measures, ratio
from .reach import e, old

ROOT = Path(__file__).parent
NEW_DRAWS = (1295, 1406)
FLOW_DRAWS = (1517, 1628)
MODES = ("progress", "assist")


def effects(pairs):
    """Return paired changes and forecast checks through the first recorded stop.

    Each element is (progress pilot, assisted pilot). Time steps are correlated.
    Count completed legs, stops and forecast observations separately.
    """
    controls, trials = zip(*pairs)

    def total(field):
        return sum(r[field] for r in trials)

    obs = total("observed")
    calls = total("requests")
    modes = Counter()
    for r in trials:
        modes.update(r["byMode"])
    return {
        "progress": measures(controls),
        "assist": measures(trials),
        "gained": sum(
            a["terminal"] != "finish" and b["terminal"] == "finish" for a, b in pairs
        ),
        "lost": sum(
            a["terminal"] == "finish" and b["terminal"] != "finish" for a, b in pairs
        ),
        "avoidedKnockdowns": sum(
            a["knockdownMs"] is not None and b["knockdownMs"] is None for a, b in pairs
        ),
        "newKnockdowns": sum(
            a["knockdownMs"] is None and b["knockdownMs"] is not None for a, b in pairs
        ),
        "requests": calls,
        "triggeredLegs": sum(r["requests"] > 0 for r in trials),
        "byMode": dict(modes),
        "beforeLoss": total("early"),
        "beforeLossLegs": sum(r["early"] > 0 for r in trials),
        "exposedAtSpeed": total("exposed"),
        "predictedSlow": total("slow"),
        "predictedBacking": total("backing"),
        "meanAbsGapNm": ratio(total("gapSum"), calls),
        "forecastAligned": ratio(total("helpful"), calls),
        "observed": obs,
        "plantAligned": ratio(total("aligned"), obs),
        "wetMAE": ratio(total("wetError"), obs),
        "helmMAENm": ratio(total("helmError"), obs),
        "sailMAENm": ratio(total("sailError"), obs),
    }


def summarize(pairs, new_draws=NEW_DRAWS):
    """Keep previously used forcing and unused wave phases distinct."""
    groups = {}
    for cohort in ("prior", "new", "all"):
        subset = [
            p
            for p in pairs
            if cohort == "all" or (p[0]["draw"] in new_draws) == (cohort == "new")
        ]
        groups[cohort] = {"total": effects(subset)}
        for case in CASES:
            rows = [p for p in subset if p[0]["wind"] == case]
            if rows:
                groups[cohort][case] = effects(rows)
    return groups


def check_pair(base, trial, grid, replay, new_draws=NEW_DRAWS):
    """Require matching physics and a bounded, well-timed observation chain."""
    for k in ("site", "draw", "seed", "wind", "hsM", "windMps"):
        assert base[k] == trial[k], (k, base[k], trial[k])
    assert trial["mode"] == "assist" and base["mode"] == "progress"
    assert trial["input"] != trial["paired"]
    if replay:
        assert base["input"] == trial["paired"]
        assert base["requests"] == 0
    else:
        assert trial["draw"] not in new_draws
    for row in (base, trial):
        assert 0 < row["ms"] <= grid["progress"]["observeS"] * 1000
        assert (
            0
            <= row["controlMs"]
            <= min(row[k + "Ms"] for k in ("heading", "speed", "heel", "enabled"))
        )
        assert all(isfinite(row[k]) for k in ("east", "driveWh", "peakDeg", "marginWh"))
        if row["terminal"] == "knockdown":
            assert 0 <= row["ms"] - row["knockdownMs"] <= 100
        for ext in row["extensions"]:
            assert (
                ext["granted"] - ext["start"]
                == grid["progress"]["normalS"] * 1000 + 100
            )
            if ext["completed"] is not None:
                assert (
                    ext["completed"] - ext["start"] <= grid["progress"]["limitS"] * 1000
                )
    count = trial["requests"]
    assert count == sum(trial["byMode"].values())
    assert 0 <= trial["aligned"] <= trial["observed"] <= count
    assert 0 <= trial["early"] <= count and 0 <= trial["helpful"] <= count
    assert 0 <= trial["backing"] <= trial["slow"] <= count - trial["exposed"]
    assert (trial["firstAssist"] is not None) == (count > 0)
    if count:
        first = trial["firstAssist"]
        assert first["required_nm"] * first["gap_nm"] > 0
        assert 0 <= first["wet"] <= 1 and 0 < first["time_s"] <= 1.01
    for field in ("sailError", "helmError", "wetError", "gapSum"):
        assert isfinite(trial[field]) and trial[field] >= 0


def collect(grid, previous, identity, sites, out, flow):
    """Reject stale shards, partial grids and inexact replays of old controls."""
    history = {case_id(r): r for r in previous["records"] if r["mode"] == "progress"}
    if flow:
        history = {k: v for k, v in history.items() if k[1] in NEW_DRAWS}
    new_draws = FLOW_DRAWS if flow else NEW_DRAWS
    assert len(history) == (60 if flow else 312)
    expected = set(history) | {
        (k, d, s) for k in BOUNDARY for d in new_draws for s in sites
    }
    runs = {m: {} for m in MODES}
    for path in sorted(out.glob("paired-*.json")):
        data = json.loads(path.read_bytes())
        assert data["identity"] == identity, path
        for r in data["rows"]:
            key = case_id(r)
            run = runs[r["mode"]]
            assert key in expected and key not in run, key
            run[key] = r

    assert set(runs["assist"]) == expected
    audit = {k for k in history if sites[k[1] % len(sites)] == k[2]}
    assert len(audit) == (10 if flow else 52)
    assert set(runs["progress"]) == audit | (expected - set(history))
    pairs = []
    for key in sorted(expected):
        trial = runs["assist"][key]
        replay = key in runs["progress"]
        base = runs["progress"][key] if replay else history[key]
        if key in audit:
            archived = history[key]
            for field, value in archived.items():
                if field in base and field not in ("paired", "input"):
                    assert base[field] == value, (key, field)
        check_pair(base, trial, grid, replay, new_draws)
        base = dict(base, source="replay" if replay else "archive")
        trial = dict(trial, source="trial")
        pairs.append((base, trial))
    return pairs


def main():
    """Save the provenance, measured pairs and cohort comparisons plus a local CSV."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--flow",
        action="store_true",
        help="Compare adverse stern phase and observed deceleration on the boundary cases.",
    )
    flow = parser.parse_args().flow
    out = OUT.with_name("assist-flow") if flow else OUT
    archive = ROOT / ("assist.json.gz" if flow else "progress.json.gz")
    prior = json.loads(gzip.decompress(archive.read_bytes()))
    grid = json.loads((out / "fixed.json").read_bytes())
    assert grid["runtime"] == e.REVISION == prior["grid"]["runtime"]
    for field in ("reach", "power", "yaw", "minimumMps", "feather", "progress"):
        assert grid[field] == prior["grid"][field]
    for path in (
        "models/configurations/gorge-waves.sysml",
        "studies/steering/assist.py",
    ):
        assert grid["sources"][path] == e.source(Path(path))
    cart = old.FLEET / "sim/cartridge.json"
    assert grid["cartridge"] == digest(cart) == prior["grid"]["cartridge"]
    sites = [
        s["name"] for s in json.loads(cart.read_bytes())["renderer"]["atlas"]["sites"]
    ]
    assert len(set(sites)) == 6
    identity = {
        "baseline": digest(archive),
        "engine": digest(old.FLEET / "sim/engine.js"),
        "solver": digest(out / "candidate.wasm"),
        "grid": digest(out / "fixed.json"),
        "script": digest(ROOT / "assist.mjs"),
        "measure": digest(ROOT / "performance.mjs"),
        "sourceIds": {
            name: digest(Path("projects/simulation/src") / name)
            for name in prior["identity"]["sourceIds"]
        },
    }
    for name in ("measure", "engine"):
        assert identity[name] == prior["identity"][name]
    if flow:
        assert grid["assist"]["flowLeadS"] == grid["reach"]["leadS"]
        assert grid["sources"]["studies/steering/assist_flow.py"] == e.source(
            Path("studies/steering/assist_flow.py")
        )
        assert {k: v for k, v in grid["assist"].items() if k != "flowLeadS"} == prior[
            "grid"
        ]["assist"]
    else:
        assert digest(ROOT / "progress_score.py") == prior["identity"]["scorer"]
    pairs = collect(grid, prior, identity, sites, out, flow)
    groups = summarize(pairs, FLOW_DRAWS if flow else NEW_DRAWS)
    records = []
    for pair in pairs:
        for r in pair:
            records.append(
                r
                | dict(
                    vmgMps=ratio(r["east"], r["ms"] / 1000),
                    driveJPerM=ratio(3600 * r["driveWh"], r["east"]),
                    controlFraction=ratio(r["controlMs"], r["ms"]),
                    recoveryCount=len(r["recoveryMs"]),
                )
            )
    identity["scorer"] = digest(Path(__file__))
    result = dict(identity=identity, grid=grid, records=records, groups=groups)
    # Preserve the exact inputs changed between the two builds, alongside
    # the full set of fingerprints, even in an uncommitted checkout.
    files = [
        "libraries/autonomy/src/stability.rs",
        "models/configurations/gorge-waves.sysml",
        "studies/steering/assist.mjs",
    ]
    result["snapshots"] = {
        name: Path(name).read_bytes().decode("utf8") for name in files
    }
    data = json.dumps(
        result, sort_keys=True, allow_nan=False, separators=(",", ":")
    ).encode()
    (ROOT / ("assist_flow.json.gz" if flow else "assist.json.gz")).write_bytes(
        gzip.compress(data, mtime=0)
    )
    with (out / "assist.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(
            f, fieldnames=sorted(set().union(*(r.keys() for r in records)))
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
        both = group["total"]
        print(
            label,
            both["progress"]["arrivals"],
            both["assist"]["arrivals"],
            "gained",
            both["gained"],
            "lost",
            both["lost"],
            "requests",
            both["requests"],
        )


if __name__ == "__main__":
    main()
