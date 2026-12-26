"""Compare active release, unpowered drift observation and Paired W1G films.

No nominal registration row enters these comparisons. The unmodified controller
remains inhibited. Check every active result against the isolated host before
using its engineering telemetry. Case rows are matched by site, direction and
seed, including refusals, rather than selected by successful outcome.
"""

import argparse
from collections import Counter
import gzip
import json
import math
from pathlib import Path

import numpy as np

from . import voyages as v, cross_site as cross
from .sensitivity import TRIAL

BRANCHES = (
    "service",
    "drive",
    "radio",
    "pump",
    "lab",
    "solar",
    "dissipation",
    "rejected",
)


def read(tag):
    """Load one immutable comparison, identified by the active or private host."""
    doc = json.loads(gzip.decompress((cross.CROSS / (tag + ".json.gz")).read_bytes()))
    baseline = json.loads(v.MANIFEST.read_bytes())
    expected = (
        baseline["rustSha256"] if not tag.endswith("-observer") else v.digest(TRIAL)
    )
    if (
        doc["manifest"]["sources"] != baseline["sources"]
        or doc["manifest"]["rustSha256"] != expected
    ):
        raise ValueError("Stale host", tag)
    return doc["results"]


def compare(reference, observed):
    """Exclude clock timing and additive diagnostics from the strict identity test."""
    for a, b in zip(reference, observed, strict=True):
        if (
            a["case"] != b["case"]
            or a["departure"] != b["departure"]
            or a["previews"] != b["previews"]
        ):
            raise ValueError("Different mission, seed or departure")
        p, q = a["result"], b["result"]
        for key in p:
            if key == "points":
                for s, t in zip(p[key], q[key], strict=True):
                    if any(t[k] != datum for k, datum in s.items()):
                        raise ValueError("Telemetry changed", a["case"], s["ms"])
            elif key == "metrics":
                for sub in p[key]:
                    if sub != "host" and p[key][sub] != q[key][sub]:
                        raise ValueError("Score changed", sub, a["case"])
            elif p[key] != q[key]:
                raise ValueError("Different basis", key, a["case"])


def next_condition(r):
    """Find the first clearance, report and return opportunity without rearming.

    A single unsafe or unknown interval closes the passive possibility. All
    timeouts are measured from the actual request. No wait is introduced.
    """
    m = r.get("metrics", {})
    at = m.get("request_ms")
    if at is None:
        return None
    frames = r.get("points") or r.get("observer_only", [])
    q = [p for p in frames if at <= p["ms"] <= at + 6000]
    if not q or q[0]["ms"] != at:
        return {"requestMs": at, "stop": "request frame unavailable"}
    first = q[0]
    out = dict(
        requestMs=at,
        initialReason=m["geography"]["reason"],
        firstWindMs=None,
        firstAllMs=None,
        firstOpportunityMs=None,
        firstRelapseMs=None,
        freshSuffixMs=0,
        lastMeasuredMs=q[-1]["ms"],
        sampledSeparationM=max(math.dist(first["position"], p["position"]) for p in q),
        stoppedMs=None,
        stop=None,
        clearSeconds=0,
    )
    continuous_from = None
    for i, p in enumerate(q):
        offset = p["ms"] - at
        signals = p.get("audit")
        if (
            not signals
            or p["actuating"]
            or not signals["inhibited"]
            or offset != 100 * i
        ):
            raise ValueError("Unobserved or armed output", at, offset, p["mode"])
        if p["wind_fresh"] and out["firstWindMs"] is None:
            out["firstWindMs"] = offset
        if signals["fresh"] and out["firstAllMs"] is None:
            out["firstAllMs"] = offset
        status = signals["sweep"]
        if out["stop"] is None:
            suspension = next(
                (
                    why
                    for why, failed in [
                        (
                            "different inhibit",
                            out["initialReason"] != 14 or m["fault"] != "Stale",
                        ),
                        ("position", not signals["located"]),
                        (
                            "sweep or level",
                            status["reason"] != 14 or status["hazard"] != 0,
                        ),
                        ("contact or late scan", not signals["clear"]),
                        (
                            "system",
                            not signals["health"]
                            or not signals["status"]
                            or signals["tilt"]
                            or signals["emergency"],
                        ),
                        ("power", signals["protectedMarginWh"] <= 0),
                    ]
                    if failed
                ),
                None,
            )
            if suspension is not None:
                out.update(stop=suspension, stoppedMs=offset)
            else:
                out["clearSeconds"] = offset / 1000
        if (
            out["stop"] is None
            and signals["fresh"]
            and signals["returnCheck"] in ("within", "clear")
        ):
            if out["firstOpportunityMs"] is None:
                out["firstOpportunityMs"] = offset
            if continuous_from is None:
                continuous_from = offset
            out["freshSuffixMs"] = offset - continuous_from
        else:
            if continuous_from is not None and out["firstRelapseMs"] is None:
                out["firstRelapseMs"] = offset
            continuous_from = None
            out["freshSuffixMs"] = 0
    return out


def energy(p, initial):
    """Reconcile discounted generation and spill in Wh at the same clock tick."""
    if p["bill"] is None:
        raise ValueError("Missing ledger")
    b = dict(zip(BRANCHES, p["bill"], strict=True))
    gross = sum(p["bill"][:5])
    net = initial - p["wh"]
    residual = gross + b["dissipation"] + b["rejected"] - b["solar"] - net
    if abs(residual) > max(1e-7, gross * 0.01):
        raise ValueError("Energy imbalance", p["ms"], residual)
    return dict(gross=gross, net=net, error=residual, **b)


def paired_energy(runs, plan, initial):
    """Full paired bills at launch decision, shorter follow-up and joint return.

    The first draw ends the shared exposure on the first refusal, loss of
    authority or stop. Never compare the cost of longer survival with the cost
    of a shorter failure as though the legs were equivalent.
    """
    comparisons = []
    grouped = {}
    for row in runs:
        case = row["case"]
        key = (case["site"], case["east_m"], case["seed"])
        group = grouped.setdefault(key, {})
        if case["profile"] in group:
            raise ValueError("Duplicate arm")
        group[case["profile"]] = row
    for key, group in grouped.items():
        if set(group) != {"science", "platform"}:
            raise ValueError("Paired member missing")
        if group["science"]["departure"] != group["platform"]["departure"]:
            raise ValueError("Incomparable departure", key)
        legs = {key: row["result"] for key, row in group.items()}
        screens = {k: v.score(r, plan) for k, r in legs.items()}
        if not all("metrics" in r for r in legs.values()):
            comparisons.append(dict(key=key, admitted=False))
            continue
        equal = min((row["request_ms"] or row["t_ms"]) for row in screens.values())
        equal = equal // 100 * 100
        marks = {"platform": {}, "science": {}}
        for label, r in legs.items():
            frame = {p["ms"]: p for p in r.get("points", r.get("observer_only", []))}
            for name, ms in [("t8", 8000), ("untilFirst", equal)]:
                if ms not in frame:
                    raise ValueError("Unobserved tick", key, ms)
                marks[label][name] = energy(frame[ms], initial)
            if all(s["passed"] for s in screens.values()):
                s = screens[label]
                marks[label]["return"] = dict(
                    gross=s["gross_wh"],
                    net=s["net_wh"],
                    **{k: s[k + "_wh"] for k in BRANCHES},
                    error=s["residual_wh"],
                )
                marks[label]["timeMs"] = s["t_ms"]
                marks[label]["distanceM"] = s["sailed_m"]
            if label == "platform" and (
                r["metrics"]["attempts"] or r["metrics"]["integrated"]["lab_wh"]
            ):
                raise ValueError("Platform attempted science")
        comparisons.append(dict(key=key, admitted=True, equalMs=equal, **marks))
    return comparisons


def summarize(rows):
    """Report completed pairs, equal-time charges, causes and sampled eligibility."""
    out = {}
    for key in ("t8", "untilFirst", "return"):
        subset = [r for r in rows if r["admitted"] and key in r["platform"]]

        def aggregate(label):
            if not subset:
                return {}
            return {
                m: math.fsum(row[label][key][m] for row in subset)
                for m in (*BRANCHES, "gross", "net", "error")
            }

        duration = (
            8000 * len(subset) if key == "t8" else sum(row["equalMs"] for row in subset)
        )
        out[key] = dict(
            n=len(subset),
            science=aggregate("science"),
            platform=aggregate("platform"),
            maxErrorWh=max(
                (
                    abs(row[label][key]["error"])
                    for row in subset
                    for label in ("science", "platform")
                ),
                default=None,
            ),
        )
        if key == "return":
            for arm in ("science", "platform"):
                out[key][arm + "Seconds"] = math.fsum(
                    r[arm]["timeMs"] / 1000 for r in subset
                )
                out[key][arm + "M"] = math.fsum(r[arm]["distanceM"] for r in subset)
        else:
            out[key]["combinedSeconds"] = duration / 1000
    return out


def matrix(weather):
    """Verify observation does not change any original read or simulation step."""
    results = read(weather + "-observer")
    if weather in ("calm", "nominal"):
        compare(read(weather), results)
    initial = json.loads(gzip.decompress(v.INPUTS.read_bytes()))["batch"]["config"][
        "initial"
    ]
    plan = v.protocol()
    summary = {}
    for label in ("science", "platform"):
        rows = [r for r in results if r["case"]["profile"] == label]
        screens = [v.score(r["result"], plan) for r in rows]
        watch = [next_condition(row["result"]) for row in rows]
        lost = [x for x in watch if x]
        opportunity = [
            q["firstOpportunityMs"]
            for q in lost
            if q.get("firstOpportunityMs") is not None
        ]
        summary[label] = dict(
            runs=len(rows),
            counts=dict(Counter(q["result"] for q in screens)),
            lost=len(lost),
            clearSweepFull=sum(q.get("clearSeconds") == 6 for q in lost),
            stops=dict(Counter(q["stop"] for q in lost if q.get("stop"))),
            reacquiredByDeadline=sum(q.get("firstWindMs") is not None for q in lost),
            opportunity=len(opportunity),
            relapsed=sum(q.get("firstRelapseMs") is not None for q in lost),
            freshAtEnd=sum(
                q.get("freshSuffixMs", 0) > 0 and q.get("clearSeconds") == 6
                for q in lost
            ),
            opportunityMedianMs=float(np.median(opportunity)) if opportunity else None,
            maxSeparationM=max(
                (q.get("sampledSeparationM", 0) for q in lost), default=None
            ),
            matchedAnyAuthority=False,
        )
        summary[label]["allConditionsFresh"] = sum(
            q.get("firstAllMs") is not None for q in lost
        )
        print(weather, label, summary[label], flush=True)
    pairs = paired_energy(results, plan, initial)
    if len(pairs) != 60:
        raise ValueError("Missing setup or duplicated weather pair")
    by_key = {tuple(pair["key"]): pair for pair in pairs}
    for r in results:
        case = r["case"]
        pair = by_key[(case["site"], case["east_m"], case["seed"])]
        arm = pair.setdefault(case["profile"], {})
        arm["launchM"] = r["departure"]
        arm["verdict"] = v.score(r["result"], plan)
        arm["afterInhibit"] = next_condition(r["result"])
    v._store(cross.CROSS / (weather + "-pairs.json"), pairs)
    return dict(cases=summary, energy=summarize(pairs))


def interactions(workers):
    """Diagnose the same blocking and restart examples; exclude the flood trajectory."""
    plan = v.protocol()
    data = json.loads(gzip.decompress(v.INPUTS.read_bytes()))
    batch = data["batch"] | dict(workers=workers)
    cases = [
        (case, j)
        for case, j in v.challenges(data, plan)
        if case["challenge"] != "leak + transfer"
    ]
    approved = v.admit(TRIAL, batch, [j for _, j in cases])
    trials = v.solve(TRIAL, batch, [j for j, _ in approved])
    control = json.loads(gzip.decompress((v.WORK / "challenges.json.gz").read_bytes()))
    source = [
        row
        for row in control["results"]
        if row["case"]["challenge"] != "leak + transfer"
    ]
    obs = [
        dict(
            case=case, departure=job["scenario"]["end"], previews=probes, result=result
        )
        for (case, _), (job, probes), result in zip(
            cases, approved, trials, strict=True
        )
    ]
    compare(source, obs)
    v._store(cross.CROSS / "interactions.json.gz", dict(results=obs))


def report():
    """Separate any short restoration of readings from a complete mission outcome."""
    report = dict(
        audit=json.loads((cross.CROSS / "observer.json").read_bytes()),
        synthetic=True,
        reviewedManeuver=False,
        motionAuthority=False,
        physicalQualification=False,
        windowS=6,
        sourceSha256=v.digest(Path(__file__)),
        energyUnits="Wh",
        summary={},
    )
    for weather in (
        "nominal",
        "calm",
        "film-25",
        "film-00",
        "raw-wet",
        "raw-calm",
        "raw-00",
    ):
        report["summary"][weather] = matrix(weather)
    matrix_path = cross.CROSS / "interactions.json.gz"
    interactions = json.loads(gzip.decompress(matrix_path.read_bytes()))["results"]
    report["faults"] = [
        dict(
            case=r["case"],
            result=v.score(r["result"], v.protocol())["result"],
            passive=next_condition(r["result"]),
        )
        for r in interactions
    ]
    archive = v.DIR / "passive-pairs.json.gz"
    v._store(
        archive,
        {
            k: json.loads((cross.CROSS / (k + "-pairs.json")).read_bytes())
            for k in report["summary"]
        },
    )
    report["pairsSha256"] = v.digest(archive)
    v._store(v.DIR / "passive.json", report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--interactions", action="store_true")
    parser.add_argument("--workers", type=int, choices=range(1, 17), default=4)
    args = parser.parse_args()
    if args.interactions:
        interactions(args.workers)
    else:
        report()
