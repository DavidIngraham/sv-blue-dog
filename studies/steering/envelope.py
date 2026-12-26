"""Summarize matched SC-01 software trials. Never reopen a registered attempt.

Read complete immutable Rust histories and produce compact one-row-per-trial
diagnostics. Lever correction is a retrospective sensitivity only. The observer
does not know the truth fields, pickup assumptions or comparison labels.
"""

import argparse
from collections import Counter, defaultdict
import gzip
import json
import math
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation

from . import voyages as v


def read(tag):
    """Load host results from the named local run and verify the source freeze."""
    data = json.loads(gzip.decompress((v.WORK / (tag + ".json.gz")).read_bytes()))
    if data["manifest"]["sources"] != v._sources():
        raise ValueError("Inputs changed after " + tag)
    return data


def fixture():
    """Save one successful software decision with only its transition samples."""
    source = read("challenges")
    row = next(
        s
        for s in source["results"]
        if s["case"]["profile"] == "platform" and s["case"]["challenge"] == "one gap"
    )
    r = row["result"]
    if not v.score(r, v.protocol())["passed"]:
        raise ValueError("One-gap regression")
    transitions = {ms for ms, _ in r["phases"]}
    points = [p for p in r["points"] if p["ms"] in transitions]
    if len(points) != len(transitions):
        raise ValueError("Incomplete phase log")
    document = dict(
        solver=source["manifest"]["rustSha256"],
        case=row["case"],
        result=r | dict(points=points),
    )
    v._store(v.DIR / "one-gap.json.gz", document)


def arm(job, deck):
    """Vector from moving CG to configured antenna (FLU, metres)."""
    cg = np.array(job["sea"]["installed"]["cgM"])
    cg[2] += deck - 0.125
    fix = job["integrated"]
    return np.array([fix["fixArmM"], 0, fix["fixHeightM"]]) - cg


def projection(point, a):
    """Diagnostic only. Rotate the FLU vector to ENU at fix epoch plus age.

    Assuming constant body rate, compare horizontal centre to the preloaded
    origin. This uses only estimate fields. The installed phase centre, attitude
    calibration and cross-covariances have not been measured.
    """
    qw, *xyz = point["nav_q"]
    heading = Rotation.from_quat([*xyz, qw])
    extrapolated = heading * Rotation.from_rotvec(
        np.asarray(point["nav_rate"]) * point["nav_age_ms"] * 0.001
    )
    base = np.asarray(point["estimate"])
    norm = float(np.linalg.norm(a))
    spread = 2 * point["nav_sigma_m"]
    uncorrected = math.hypot(*base)
    rotated = math.hypot(*(base - extrapolated.apply(a)[:2]))
    return dict(
        uncorrected=uncorrected + spread,
        projected=rotated + spread,
        conservative=uncorrected + spread + norm,
    )


def lever(r, a, plan):
    """Find the first sample eligible by each rule prior to any intervention."""
    returned = next(
        (ms for ms, phase in r.get("phases", []) if phase == "return"), None
    )
    if returned is None:
        return None
    first = {}
    radius = plan["homeRadiusM"]
    for p in r["points"]:
        if p["ms"] <= returned or p["estimate"] is None:
            continue
        if p["phase"] not in ("return", "complete"):
            break
        for label, bound in projection(p, a).items():
            if label not in first and bound <= radius:
                first[label] = dict(
                    ms=p["ms"],
                    upperM=bound,
                    truthM=math.hypot(*p["position"]),
                    ageMs=p["nav_age_ms"],
                )
        if len(first) == 3:
            break
    return first


def diagnostics(result):
    """Keep first inhibited decision and affected channel, including pre-arm refusal."""
    m = result.get("metrics", {})
    screen = result.get("screen", {})
    failure = screen.get("first_loss") or {}
    wind = m.get("sea", {}).get("wind", {})
    chart = m.get("geography", {})
    last = failure.get("last_solution")
    phase = result.get("phases", [])
    if result["stage"] != "voyage":
        leg = result["stage"]
    else:
        leg = phase[-2][1] if len(phase) > 1 else phase[0][1]
    at = chart.get("inhibited_ms")
    exposure = result.get("exposure") or {}
    points = result.get("points", [])
    request = next((p for p in points if at is not None and p["ms"] >= at), None)
    distance = (
        math.dist(request["position"], exposure["position_m"][:2])
        if request and exposure
        else None
    )
    if exposure.get("powered"):
        raise ValueError("Unexpected powered extension")
    return dict(
        leg=leg,
        windHardware=failure.get("hardware", wind.get("hardware_rejected")),
        windWet=failure.get("wet", wind.get("wet_rejected")),
        windReceiver=failure.get("receiver", wind.get("receiver_rejected")),
        windOutside=failure.get("outside", wind.get("outside_incidence")),
        lossMs=failure.get("ms"),
        solutionMs=last,
        lossAgeMs=failure["ms"] - last if last is not None else None,
        stageKnown=chart.get("level_known"),
        stageM=chart.get("stage_m"),
        stageAgeS=chart.get("level_age_s"),
        ukcAtDecisionM=chart["ukc_m"]
        if chart.get("position_known") and chart.get("level_known")
        else None,
        positionKnown=chart.get("position_known"),
        hazard=chart.get("hazard"),
        projection=chart.get("projection"),
        passiveExposureS=exposure.get("after_request_ms", 0) / 1000
        if exposure
        else None,
        extensionRestriction=exposure.get("truth", {}).get("restricted"),
        extensionDisplacementM=distance,
    )


def report():
    """Compact the complete run set without using the nominal rows to tune any rule."""
    root = v.DIR / "envelope.json"
    baseline = json.loads(v.MANIFEST.read_bytes())
    archive = json.loads(gzip.decompress(v.INPUTS.read_bytes()))
    reference = archive["jobs"][v.protocol()["development"]["site"]]
    deck = archive["batch"]["config"]["deck"]
    arms = {
        "science": arm(v.kit.screen_job(reference), deck),
        "platform": arm(v.kit.blank_job(reference), deck),
    }
    goals = v.protocol()
    records = []
    shifts = defaultdict(list)
    digest = {}
    pickup = json.loads((v.DIR / "pickup.json").read_bytes())
    for tag in (
        "sensors",
        "directions",
        "replay",
        "challenges",
        "validation",
        "paired/nominal",
        "paired/calm",
        "nominal",
    ):
        control = read(tag)
        if control["manifest"] != baseline:
            raise ValueError("Wrong reference executable", tag)
        digest[tag] = v.digest(v.WORK / (tag + ".json.gz"))
        for item in control["results"]:
            r = item["result"]
            q = item["case"]
            row = dict(
                study=tag, block=item.get("block"), **q, departure=item["departure"]
            )
            if q.get("challenge") == "leak + transfer":
                cut = next(x for x in pickup["cases"] if x["profile"] == q["profile"])
                records.append(
                    row
                    | dict(
                        result="censored",
                        passed=False,
                        request_ms=cut["localAlarm"]["requested_ms"],
                        t_ms=cut["censorMs"],
                        all_failures="ingress, sampled deck immersion",
                    )
                )
                continue
            score = v.score(r, goals)
            if q["profile"] == "platform" and (
                r.get("metrics", {}).get("attempts") or score.get("lab_wh")
            ):
                raise ValueError("Unexpected laboratory activity")
            row.update(score)
            row.update(diagnostics(r))
            row.pop("first_loss", None)
            if tag in {
                "sensors",
                "validation",
                "paired/nominal",
                "paired/calm",
                "nominal",
            }:
                sensitivity = lever(r, arms[q["profile"]], goals)
                if sensitivity is not None:
                    shifts[tag].append(sensitivity)
                    for name, criterion in sensitivity.items():
                        row[name + "Ms"] = criterion["ms"]
                        row[name + "TrueM"] = criterion["truthM"]
            records.append(row)
    path = v.publish(records, "screen")
    (v.DIR / "screen.csv.gz").write_bytes(gzip.compress(path.read_bytes(), mtime=0))
    report = dict(
        runtime=baseline["runtime"],
        hardware=False,
        binary=baseline["rustSha256"],
        sources={
            p.name: v.digest(p)
            for p in [
                Path(__file__),
                v.MANIFEST,
                v.DIR / "pickup.json",
                v.DIR / "screen.csv.gz",
            ]
        },
        controls=digest,
        leverM={name: list(a) for name, a in arms.items()},
        sensitivity={},
        outcomes={},
    )
    for tag in digest:
        group = [r for r in records if r["study"] == tag]
        report["outcomes"][tag] = dict(
            total=len(group),
            byProfile={
                p: dict(Counter(x["result"] for x in group if x["profile"] == p))
                for p in arms
            },
            maximumLedgerError=max(
                (x.get("ledger_error_fraction", 0) for x in group), default=None
            ),
        )
    for tag, events in shifts.items():
        comparisons = dict(afterReturn=len(events))
        for name in ["uncorrected", "projected", "conservative"]:
            first = [episode[name] for episode in events if name in episode]
            delta = [
                (e["conservative"]["ms"] - e[name]["ms"])
                for e in events
                if "conservative" in e and name in e
            ]
            comparisons[name] = dict(
                eligible=len(first),
                falseDeclarations=sum(
                    o["truthM"] > goals["homeRadiusM"] for o in first
                ),
                peakTrueM=max((o["truthM"] for o in first), default=None),
                medianLeadMs=float(np.median(delta)) if delta else None,
                peakLeadMs=max(delta, default=None),
            )
        report["sensitivity"][tag] = comparisons
    if (
        digest["nominal"]
        != json.loads((v.DIR / "nominal.json").read_bytes())["rawSha256"]
    ):
        raise ValueError("Registered nominal trace changed")
    v._store(root, report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", action="store_true")
    fixture() if parser.parse_args().fixture else report()
