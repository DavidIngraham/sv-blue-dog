"""Separate equipment-bay detection, onboard action and passive retrieval exposure.

Replay the two exact developmental leak challenges with per-cycle instrumentation.
The records are for a vented two-tank H1 sensitivity. No actual insertion,
opening size, assessor response time or containment credit is implied.
"""

import argparse
import gzip
import json
import math
from pathlib import Path
from . import voyages as v


def cutoff(case, rows):
    """Stop at the first observed flooded-deck sample or invalid dynamics.

    Check earlier motion and the local request only. A 100 ms sample grid
    supplies an upper bound to first wetting in this diagnostic. Missing
    confirmations, distinct cases and shorter traces remain indeterminate.
    """
    measurements = {}
    confirmed = None
    request = None
    indicator = False
    clearance = float("inf")
    changes = []
    for row in rows:
        ms = row["ns"] // 1_000_000
        detector = row["ingress"]
        position = row["p"][:2]
        if (
            not all(math.isfinite(x) for x in position)
            or detector["freeboard_m"] is None
        ):
            raise ArithmeticError("Missing required trace fields")
        if row["forces_flu"]["immersed_deck"] or detector["freeboard_m"] <= 0:
            if confirmed is None or request is None:
                return dict(outcome="invalid before local alarm", censoredMs=ms)
            return dict(
                profile=case["profile"],
                outcome="censored at first sampled deck immersion",
                censorMs=ms,
                samplePeriodMs=100,
                onboardOnly=True,
                contactsMs=changes,
                localAlarm=measurements,
                waterAtExitKg=detector["water_kg"],
                centerFreeboardAtExitMm=1000 * detector["freeboard_m"],
                sinceFirstContactMs=ms - changes[0]["ms"],
                sinceRequestMs=ms - confirmed,
                contactToCutoffM=math.dist(changes[0]["positionM"], position),
                requestToCutoffM=math.dist(request, position),
                minimumGeographicClearanceM=clearance,
                operatorTimeMs=None,
                recoveryFeasible=None,
                physicalTimeToContactMs=None,
            )
        truth = row["geography"]["truth"]
        if any(truth[k] for k in ("restricted", "vegetation", "ground")):
            raise ArithmeticError("Stop at earlier geographic hazard")
        clearance = min(clearance, truth["min_ukc_m"])
        if detector["contact"] != indicator:
            indicator = not indicator
            changes.append(
                dict(
                    ms=ms,
                    wet=indicator,
                    positionM=position,
                    depthMm=1000 * detector["depth_m"],
                )
            )
        if request is None and detector["confirmed_ms"] is not None:
            confirmed = detector["confirmed_ms"]
            request = position
            measurements = {
                k: detector[k]
                for k in (
                    "since_ms",
                    "confirmed_ms",
                    "gap_ms",
                    "requested_ms",
                    "delivered_ms",
                )
            }
            if any(
                measurements[k] != confirmed
                for k in ("gap_ms", "requested_ms", "delivered_ms")
            ):
                raise ValueError(
                    "Gap or local request not concurrent with confirmation"
                )
        if confirmed is not None and detector["post_gap_samples"]:
            raise ValueError("Suspension incomplete")
    return dict(
        outcome="no exposure limit found before trace end", recoveryFeasible=None
    )


def summarize():
    """Retain only pre-exit outcomes and the censoring observation."""
    path = v.WORK / "pickup.json.gz"
    raw = json.loads(gzip.decompress(path.read_bytes()))
    challenge = v.WORK / "challenges.json.gz"
    run = json.loads(gzip.decompress(challenge.read_bytes()))
    if run["manifest"] != raw["manifest"]:
        raise ValueError("Counterfactual mismatch")
    bounded = []
    for r in raw["results"]:
        original = next(
            row["result"] for row in run["results"] if row["case"] == r["case"]
        )
        row = cutoff(r["case"], r["trace"])
        domain = original["metrics"]["domain"]
        row["firstUnsupportedFoilMs"] = domain["first_unsupported_ms"]
        event = domain.get("first_event")
        if event and event["ms"] <= row["censorMs"]:
            raise ArithmeticError("Earlier dynamics limit, withhold exposure")
        if any(
            p["actuating"]
            for p in original["points"]
            if row["localAlarm"]["requested_ms"] <= p["ms"] < row["censorMs"]
        ):
            raise ArithmeticError("Unexpected active control after alarm")
        bounded.append(dict(bays=r["bay"], **row))
    data = dict(
        solver=raw["manifest"]["rustSha256"],
        runtime=raw["manifest"]["runtime"],
        sources=raw["manifest"]["sources"]
        | {Path(__file__).relative_to(v.ROOT).as_posix(): v.digest(Path(__file__))},
        level="Equivalent vented H1 tanks, simulated SC-020 software response. No field pickup time.",
        cases=bounded,
    )
    v._store(v.DIR / "pickup.json", data)


def replay(binary):
    """Capture water and clearance telemetry at the host sample cadence."""
    reference = json.loads(
        gzip.decompress((v.WORK / "challenges.json.gz").read_bytes())
    )
    manifest = v.frozen(binary)
    if reference["manifest"] != manifest:
        raise ValueError("Repeat control with same binary")
    baseline = [
        entry
        for entry in reference["results"]
        if entry["case"]["challenge"] == "leak + transfer"
    ]
    source = json.loads(gzip.decompress(v.INPUTS.read_bytes()))
    batch = source["batch"] | dict(workers=2)
    cases = [
        (name, j)
        for name, j in v.challenges(source, v.protocol())
        if name["challenge"] == "leak + transfer"
    ]
    chosen = v.admit(binary, batch, [j for _, j in cases])
    results = v.solve(binary, batch, [j | dict(trace=True) for j, _ in chosen])
    objective = []
    for (case, j), prior, r in zip(cases, baseline, results, strict=True):
        base = prior["result"]
        if (
            r["points"] != base["points"]
            or r["metrics"]["ingress"] != base["metrics"]["ingress"]
        ):
            raise ValueError("Instrumentation changed the trajectory")
        objective.append(dict(case=case, bay=j["ingress"], trace=r["trace"]))
    v._store(v.WORK / "pickup.json.gz", dict(manifest=manifest, results=objective))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path)
    options = parser.parse_args()
    if options.binary:
        replay(options.binary)
    summarize()
