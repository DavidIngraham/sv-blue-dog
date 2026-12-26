"""Summarize paired sea trials without assigning binary departure grades."""

import csv
import gzip
import json
from collections import Counter
from hashlib import sha256
from math import isfinite
from pathlib import Path
from statistics import median

from .progress import OUT
from .reach import e, old

ROOT = Path(__file__).parent
MODES = ("fixed", "progress")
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
BOUNDARY = ("smaller", "between", "near", "swell", "strong")
NEW = (1073, 1184)


def digest(path):
    """Return the SHA-256 of the source bytes, including local edits."""
    return sha256(path.read_bytes()).hexdigest()


def ratio(x, exposure):
    """Leave missing measurements undefined, including energy per nonpositive metre."""
    return x / exposure if exposure > 0 else None


def measures(rows):
    """Pool intervals, signed displacement and drive joules over observed exposure.

    Recovery time includes the confirming dwell. Report unfinished episodes
    separately, without assuming their eventual outcome or dropping the boats
    that never acquired control. A knockdown and a fault can coincide.
    """

    def total(k):
        return sum(r[k] for r in rows)

    elapsed = total("ms")
    east = total("east")
    recovered = [v / 1000 for r in rows for v in r["recoveryMs"]]
    unresolved = sum(r["openRecoveryMs"] is not None for r in rows)
    stops = Counter(r["terminal"] for r in rows)
    extensions = [p for r in rows for p in r["extensions"]]
    return {
        "departures": len(rows),
        "exposureS": elapsed / 1000,
        "controlS": total("controlMs") / 1000,
        **{
            k + "Fraction": ratio(total(k + "Ms"), elapsed)
            for k in ("control", "heading", "speed", "heel", "enabled")
        },
        "medianControl": median(r["controlMs"] / r["ms"] for r in rows),
        "vmgMps": ratio(east, elapsed / 1000),
        "meanEastM": east / len(rows),
        "driveJPerM": ratio(total("driveWh") * 3600, east),
        "noProgress": sum(r["east"] <= 0 for r in rows),
        "acquired": sum(r["acquiredMs"] is not None for r in rows),
        "recovered": len(recovered),
        "unresolved": unresolved,
        "recoveryFraction": ratio(len(recovered), len(recovered) + unresolved),
        "recoveryMedianS": median(recovered) if recovered else None,
        "faults": dict(Counter(r["fault"] for r in rows if r["fault"])),
        "interventions": sum(bool(r["fault"]) for r in rows),
        "knockdowns": sum(r["knockdownMs"] is not None for r in rows),
        "stalls": sum(r["fault"] == "Servo" and r["health"] == "stall" for r in rows),
        "lostWind": sum(
            r["windGapMs"] > 0 or (r["fault"] == "Stale" and not r["windFresh"])
            for r in rows
        ),
        "lostNav": sum(
            r["navGapMs"] > 0 or (r["fault"] == "Stale" and not r["navValid"])
            for r in rows
        ),
        "stops": len(rows) - stops["finish"] - stops["timeout"],
        "open": stops["timeout"],
        "arrivals": stops["finish"],
        "events": dict(stops),
        "extended": len(extensions),
        "turnsCompleted": sum(p["completed"] is not None for p in extensions),
    }


def summarize(records):
    """Keep historical draws, new draws, sites and conditions distinguishable."""
    groups = {}
    for label in ("prior", "new", "all"):
        rows = [
            r
            for r in records
            if label == "all" or (r["draw"] in NEW) == (label == "new")
        ]
        groups[label] = {}
        for case in ("total", *CASES):
            selected = [r for r in rows if case == "total" or r["wind"] == case]
            if selected:
                groups[label][case] = {
                    k: measures([r for r in selected if r["mode"] == k]) for k in MODES
                }
    return groups


def case_id(row):
    """Match physical realizations independently of controller selection."""
    return row["wind"], row["draw"], row["site"]


def validate_pair(fixed, trial, grid):
    """Check the branch point, time bounds, missing data and matched inputs."""
    assert fixed["input"] == trial["paired"] == fixed["paired"] != trial["input"]
    assert fixed["seed"] == trial["seed"] and not fixed["extensions"]
    assert not trial.get("sharedPrefix")
    p = grid["progress"]
    for r in (fixed, trial):
        assert 0 < r["ms"] <= p["observeS"] * 1000
        assert all(
            isfinite(r[k]) for k in ("east", "driveWh", "peakDeg", "hsM", "marginWh")
        )
        assert (
            0
            <= r["controlMs"]
            <= min(r[k + "Ms"] for k in ("enabled", "speed", "heel", "heading"))
        )
        assert all(
            0 <= r[k + "Ms"] <= r["ms"]
            for k in ("enabled", "speed", "heel", "heading", "navGap", "windGap")
        )
        assert r["controlMs"] <= r["ms"]
        assert r["driveWh"] >= 0
        if r["terminal"] == "timeout":
            assert r["ms"] == p["observeS"] * 1000
        if r["terminal"] == "knockdown":
            assert 0 <= r["ms"] - r["knockdownMs"] <= 100
        if r["terminal"] == "Turn":
            assert r["turnChecks"]
        for ext in r["extensions"]:
            assert ext["granted"] - ext["start"] == p["normalS"] * 1000 + 100
            if ext["completed"] is not None:
                assert (
                    ext["granted"]
                    <= ext["completed"]
                    <= ext["start"] + p["limitS"] * 1000
                )
    if fixed.get("sharedPrefix"):
        assert (
            not trial["turnChecks"]
            and not trial["extensions"]
            and fixed["draw"] not in NEW
        )
    if not trial["extensions"]:
        omit = {"input", "mode", "sharedPrefix"}
        assert {k: v for k, v in fixed.items() if k not in omit} == {
            k: v for k, v in trial.items() if k not in omit
        }
    else:
        assert fixed["terminal"] == "Turn"
        assert fixed["ms"] == trial["extensions"][0]["granted"]
        assert fixed["turnChecks"][0] == trial["turnChecks"][0]


def verify_reference(row, original, replay):
    """Check fixed-pilot endpoints against the 150 s and extended recordings."""
    assert original["seed"] == row["seed"]
    if row["terminal"] == "knockdown":
        # A plant event can precede the old batch terminal, including when
        # the supervisor previously stopped the recorder on the same tick.
        assert original["terminal"] != "finish"
        end = replay.get(original["input"], original)
        assert row["ms"] <= end["ms"]
        return "firstKnockdown"
    if original["terminal"] == "timeout":
        assert row["at150"]["east"] == original["east"]
        original = replay[original["input"]]
    for name in ("ms", "terminal", "east", "driveWh"):
        assert row[name] == original[name], (
            case_id(row),
            name,
            row[name],
            original[name],
        )
    return "exactEndpoint"


def main():
    """Reject mixed builds and missing pairs, then export reproducible diagnostics."""
    baseline = ROOT / "steerage.json.gz"
    historical = json.loads(gzip.decompress(baseline.read_bytes()))
    prior = {case_id(r): r for r in historical["records"] if r["mode"] == "both"}
    clocks = ROOT / "time_limits.json.gz"
    replay = json.loads(gzip.decompress(clocks.read_bytes()))["replay"]["standard"]
    grid = json.loads((OUT / "fixed.json").read_bytes())
    cart = old.FLEET / "sim/cartridge.json"
    sites = tuple(json.loads(cart.read_bytes())["jobs"])
    assert len(prior) == 252 and len(sites) == 6
    assert grid["cartridge"] == digest(cart) == historical["grid"]["cartridge"]
    assert grid["runtime"] == e.REVISION == historical["grid"]["runtime"]
    for key in ("feather", "minimumMps", "power", "yaw", "reach"):
        assert grid[key] == historical["grid"][key]
    for name in (
        "models/configurations/gorge-waves.sysml",
        "studies/steering/progress.py",
    ):
        assert grid["sources"][name] == e.source(Path(name))
    paths = dict(
        solver=OUT / "candidate.wasm",
        grid=OUT / "fixed.json",
        engine=old.FLEET / "sim/engine.js",
        script=ROOT / "progress.mjs",
        measure=ROOT / "performance.mjs",
        baseline=baseline,
    )
    identity = {name: digest(path) for name, path in paths.items()}
    assert identity["engine"] == historical["identity"]["engine"]
    pairs = {}
    for path in sorted(OUT.glob("paired-*.json")):
        shard = json.loads(path.read_bytes())
        if "sourceIds" not in identity:
            identity["sourceIds"] = {
                n: digest(Path("projects/simulation/src") / n)
                for n in shard["identity"]["sourceIds"]
            }
        assert shard["identity"] == identity, path
        for row in shard["rows"]:
            pair = pairs.setdefault(case_id(row), {})
            assert row["mode"] in MODES and row["mode"] not in pair
            pair[row["mode"]] = row
    expected = set(prior) | {(c, d, s) for c in BOUNDARY for d in NEW for s in sites}
    assert len(expected) == 312 and set(pairs) == expected, (
        len(pairs),
        expected - set(pairs),
    )
    records = []
    comparisons = Counter()
    for key, pair in sorted(pairs.items()):
        fixed, trial = (pair[m] for m in MODES)
        validate_pair(fixed, trial, grid)
        if key in prior:
            comparisons[verify_reference(fixed, prior[key], replay)] += 1
        for row in (fixed, trial):
            row.update(
                sharedPrefix=bool(row.get("sharedPrefix")),
                vmgMps=ratio(row["east"], row["ms"] / 1000),
                driveJPerM=ratio(row["driveWh"] * 3600, row["east"]),
                controlFraction=ratio(row["controlMs"], row["ms"]),
                recoveryCount=len(row["recoveryMs"]),
            )
            records.append(row)
    groups = summarize(records)
    identity.update(scorer=digest(Path(__file__)), clocks=digest(clocks))
    result = dict(
        identity=identity,
        grid=grid,
        records=records,
        groups=groups,
        comparison=comparisons,
    )
    data = json.dumps(
        result, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()
    (ROOT / "progress.json.gz").write_bytes(gzip.compress(data, mtime=0))
    with (OUT / "progress.csv").open("w", newline="", encoding="utf8") as handle:
        writer = csv.DictWriter(handle, fieldnames=sorted(records[0]))
        writer.writeheader()
        for r in records:
            writer.writerow(
                {
                    k: json.dumps(v) if isinstance(v, (dict, list)) else v
                    for k, v in r.items()
                }
            )
    print(comparisons, "shared trajectories", sum(r["sharedPrefix"] for r in records))
    for name, group in groups.items():
        print(name, group["total"]["progress"])


if __name__ == "__main__":
    main()
