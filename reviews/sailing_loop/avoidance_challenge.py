"""Replay the frozen upwind intercept and evaluate matched encounter variants.

Use a prebuilt Rust river executable. No compilation, active model changes,
or controller substitutions are performed. Every job uses v1 observations.
"""

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
from statistics import mean

from tools.boat_analysis import sailing_loop as loop

HERE = Path(__file__).resolve().parent
OUT = loop.WORK / "avoidance-challenge"
ANCHOR = "upwind-1.45"
DEFAULT = loop.WORK / "target/release/river"


def sha(path):
    """Identify exact delivered bytes."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path, expected=None):
    """Reject mismatched archives before consuming a study artifact."""
    if expected is not None and sha(path) != expected:
        raise ValueError(f"Unexpected input {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def reference(folder):
    """Restore the previous study's job order and 96 retained outcomes."""
    pairs = read(HERE / "upwind-pairs.json")
    study = read(HERE / "upwind-study.json", pairs["study"])

    def batch(label):
        key = label + "/batch.json"
        return read(folder / key, study["artifacts"][key])

    data = batch("challenge-line")
    ref = batch(ANCHOR)
    if ref["config"] != data["config"] or len(data["jobs"]) != 96:
        raise ValueError("Invalid archived challenge")
    rows = read(
        folder / "pairs" / (ANCHOR + ".json"), pairs["artifacts"][ANCHOR + ".json"]
    )[-96:]
    for r, orig in zip(rows, data["jobs"], strict=True):
        j = r["job"]
        if (
            j["scenario"] != orig["scenario"]
            or j["seed"] != orig["seed"]
            or j["policy"] != "upwind"
            or j["section"]["installation"]["rate"] != 1.45
            or j["trace"]
        ):
            raise ValueError("Unexpected anchor")
    ordinary = next(
        j["scenario"] for j in ref["jobs"] if j["scenario"]["name"] == "beat"
    )
    return study, data["config"], rows, ordinary


def variants(j, ordinary):
    """Yield one-at-a-time controls, then challenge geometries in ENU m and m/s."""
    s = j["scenario"]
    if s["name"] == "beat":
        yield "no_actor", dict(actor=None)
        yield "blind", dict(visibility=0)
        yield "higher_visibility", dict(visibility=ordinary["visibility"])
        yield "faster_reports", dict(latency=ordinary["latency"])
        yield "without_swell", dict(jonswap=s["jonswap"] | dict(swell=None))
        yield (
            "ordinary_intercept",
            dict(
                latency=ordinary["latency"],
                visibility=ordinary["visibility"],
                jonswap=s["jonswap"] | dict(swell=None),
            ),
        )
        yield "scan_loss", dict(fault="ScanLoss", onset=2.0)
        yield "interacting_loss", dict(fault="Combined", onset=2.0)
        yield (
            "late_intercept",
            dict(
                actor=s["actor"] | dict(start=[8.0, s["actor"]["start"][1] * 1.5, 0.0])
            ),
        )
        yield (
            "intercept_kayak",
            dict(actor=s["actor"] | {"class": "Kayak", "radius": 0.6}),
        )
    else:
        yield "blind_crossing", dict(visibility=0)
        sign = 1 if s["current"][1] > 0 else -1

        def actor(kind, radius, x, y, u, v):
            return {
                "class": kind,
                "radius": radius,
                "start": [x, y * sign, 0.0],
                "velocity": [u, v * sign, 0.0],
            }

        yield "head_on", dict(actor=actor("Boat", 1.4, 35.0, 0.0, -1.4, 0.0))
        yield "overtaken", dict(actor=actor("Boat", 1.4, -16.0, 1.8, 1.9, 0.0))
        yield (
            "drifting_debris",
            dict(
                actor=actor(
                    "Debris", 0.35, 21.0, -1.0, s["current"][0], abs(s["current"][1])
                )
            ),
        )
        yield "oblique", dict(actor=actor("Boat", 1.4, 27.0, -19.0, -0.45, 1.0))
        yield "departing", dict(actor=actor("Boat", 1.4, 19.0, 8.0, 1.5, 0.8))


def cases(rows, ordinary):
    """Keep anchor indices stable. All variations retain seed, aero bracket and direction."""
    families = {}
    indexed = [
        (
            i,
            "intercept" if r["job"]["scenario"]["name"] == "beat" else "crossing",
            r["job"],
        )
        for i, r in enumerate(rows)
    ]
    for i, r in enumerate(rows):
        j = r["job"]
        for name, overrides in variants(j, ordinary):
            case = j | dict(scenario=j["scenario"] | overrides)
            families.setdefault(name, []).append((i, name, case))
    for group in families.values():
        if len(group) != 48:
            raise ValueError("Incomplete pair block")
        indexed.extend(group)
    return indexed


def hazards(m):
    """Count near passages, swept contact, exclusion entry, shoreline or invalid dynamics."""
    return {key for key in ["near", "collision", "entered_exclusion"] if m[key]} | (
        {m["terminal"]}
        if m["terminal"] in {"shore", "outside_model", "empty", "false_finish"}
        else set()
    )


def score(ids, rows, base):
    """Keep unsuccessful runs in every denominator. Compare exact matching baseline jobs."""
    values = [rows[i]["metrics"] for i in ids]
    pairs = [(m, base[i]["metrics"]) for i, m in zip(ids, values, strict=True)]

    def minimum(k):
        return min((m[k] for m in values if m[k] is not None), default=None)

    return dict(
        n=len(ids),
        terminal=dict(Counter(m["terminal"] for m in values)),
        byFault=dict(Counter(m["fault"] for m in values)),
        avoided=sum(m["avoid_ms"] is not None for m in values),
        latestFirstAvoidMs=max(
            (m["avoid_ms"] for m in values if m["avoid_ms"] is not None), default=None
        ),
        minClearanceM=minimum("min_clearance_m"),
        minBankM=minimum("min_bank_m"),
        minReserveWh=minimum("reserve_margin_wh"),
        meanWh=mean(m["used_wh"] for m in values),
        meanLongestGapS=mean(m["longest_gap_ms"] for m in values) / 1000,
        meanRmsCrossM=mean(m["rms_cross_m"] for m in values),
        allCells=sum(m["cells"] == m["total_cells"] for m in values),
        both=sum(
            m["terminal"] == "finish" and m["cells"] == m["total_cells"] for m in values
        ),
        eligible=sum(m["eligible"] for m in values),
        attempts=sum(m["attempts"] for m in values),
        requests=sum(m["retrieval_requests"] for m in values),
        hazards=dict(Counter(h for m in values for h in sorted(hazards(m)))),
        newHazards=[
            i for i, (m, b) in zip(ids, pairs, strict=True) if hazards(m) - hazards(b)
        ],
        lostCells=sum(
            bool(set(b["eligible_cells"]) - set(m["eligible_cells"])) for m, b in pairs
        ),
        lostFinishes=sum(
            b["terminal"] == "finish" and m["terminal"] != "finish" for m, b in pairs
        ),
        lostRequests=sum(
            bool(b["retrieval_requests"] and not m["retrieval_requests"])
            for m, b in pairs
        ),
        gainedFinishes=sum(
            b["terminal"] != "finish" and m["terminal"] == "finish" for m, b in pairs
        ),
    )


def run(args):
    """Run the locked baseline or compare a separate candidate on equivalent inputs."""
    binary = args.binary.resolve()
    runner = os.path.relpath(binary, loop.CRATE).replace("\\", "/")
    study, config, ref, ordinary = reference(args.loaded)
    if not args.tag.isidentifier():
        raise ValueError("Use a simple tag")
    baseline = args.tag == "baseline"
    exe = sha(binary)
    if baseline and exe != study["executable"]:
        raise ValueError("Use the original executable for baseline")
    jobs = cases(ref, ordinary)
    batch = dict(
        schema=1, config=config, workers=args.workers, jobs=[j for _, _, j in jobs]
    )
    base_dir = OUT / "baseline"
    if not baseline:
        frozen = read(base_dir / "summary.json")
        if (
            frozen["binary"] != study["executable"]
            or read(base_dir / "batch.json", frozen["batch"])["jobs"] != batch["jobs"]
        ):
            raise ValueError("Expected a matched frozen baseline")
        base = read(base_dir / "results.json", frozen["results"])
    out = OUT / args.tag
    out.mkdir(parents=True, exist_ok=False)
    loop.write(out / "batch.json", batch)
    loop.write(
        out / "index.json",
        [
            dict(
                index=i,
                anchor=n,
                case=key,
                seed=j["seed"],
                stress=j["section"]["stress"],
            )
            for i, (n, key, j) in enumerate(jobs)
        ],
    )
    print("Executing", len(jobs), "jobs in", out, flush=True)
    rows = loop.execute(runner, batch)
    if sha(binary) != exe or [r["job"] for r in rows] != batch["jobs"]:
        raise ValueError("Changed executable or job order")
    if baseline:
        if any(r["metrics"] != rows[i]["metrics"] for i, r in enumerate(ref)):
            raise ValueError("Original 96 metrics changed")
        base = rows
    loop.write(out / "results.json", rows)
    reports = {}
    for name in dict.fromkeys(key for _, key, _ in jobs):
        ids = [i for i, (_, key, _) in enumerate(jobs) if key == name]
        v = score(ids, rows, base)
        reports[name] = v
        print(
            name,
            v["terminal"],
            v["hazards"],
            v["allCells"],
            len(v["newHazards"]),
            flush=True,
        )
    summary = dict(
        runtime=study["runtime"],
        configuration=study["configuration"],
        study=sha(HERE / "upwind-study.json"),
        pairs=sha(HERE / "upwind-pairs.json"),
        source=sha(Path(__file__)),
        binary=exe,
        batch=sha(out / "batch.json"),
        results=sha(out / "results.json"),
        index=sha(out / "index.json"),
        cases=reports,
    )
    loop.write(out / "summary.json", summary)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--loaded", type=Path, default=loop.WORK / "loaded")
    p.add_argument("--tag", default="baseline")
    p.add_argument("--binary", type=Path, default=DEFAULT)
    p.add_argument("--workers", type=int, choices=range(1, 7), default=6)
    run(p.parse_args())
