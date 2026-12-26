"""Retain earlier request timing and course results with original provenance.

Summarize existing outputs. Do not repeat any registered departure. The
reciprocal comparison uses the historical 4 m benchmark, including failures.
"""

import json
import gzip
from statistics import median
from pathlib import Path
from . import voyages as v


def _direction():
    """First five seconds of transit, retaining early losses as separate rows.

    Positive windward progress is westward for this common east-flowing wind.
    An aborted track cannot contribute a fictitious five-second endpoint.
    """
    d = json.loads(gzip.decompress((v.WORK / "directions.json.gz").read_bytes()))
    if d["manifest"] != _read(v.MANIFEST):
        raise ValueError("Direction inputs changed")
    start = v.protocol()["dispatchMs"]
    groups = {}
    for row in d["results"]:
        c, r = row["case"], row["result"]
        sign = 1 if c["east_m"] > 0 else -1
        label = " ".join([c["weather"], c["profile"], "east" if sign == 1 else "west"])
        group = groups.setdefault(label, dict(rows=[]))
        leg = [
            p
            for p in r.get("points", [])
            if start <= p["ms"] <= start + 5000
            and (p["ms"] == start or p["phase"] == "transit")
        ]
        item = dict(seed=c["seed"], stage=r["stage"], ms=0)
        group["rows"].append(item)
        if len(leg) < 2:
            continue
        if not (
            leg[0]["ms"] == start and leg[-1]["ms"] - start == (len(leg) - 1) * 100
        ):
            raise ValueError("Missing or interrupted transit segment")
        dt = leg[-1]["ms"] - start
        dx = leg[-1]["position"][0] - leg[0]["position"][0]
        item.update(
            ms=dt, towardsMps=sign * dx * 1000 / dt, windwardMps=-dx * 1000 / dt
        )
    for s in groups.values():
        eligible = [r for r in s["rows"] if r["ms"] == 5000]
        if len(s["rows"]) != 8:
            raise ValueError("Incomplete heading cell")
        s["atFive"] = len(eligible)
        s["medianTowardsMps"] = (
            median(q["towardsMps"] for q in eligible) if eligible else None
        )
        s["medianWindwardMps"] = (
            median(q["windwardMps"] for q in eligible) if eligible else None
        )
    return groups


def _read(path):
    return json.loads(path.read_bytes())


def _common(reference, final):
    """Compare completed legs only for the same seeds at the original gate."""
    cohort = sorted(set(reference["home"]) & set(final["home"]))
    out = {"seeds": cohort}
    for label, r in [("historical", reference), ("screen", final)]:
        rows = [r[d][s] for s in cohort for d in ("out", "home")]
        if not all(p["originalMarkGate"] for p in rows):
            raise ValueError("Incomplete reciprocal")
        out[label] = {
            k: sum(p[k] for p in rows)
            for k in (
                "timeMs",
                "tacks",
                "eligibleModelReadings",
                "netWh",
                "grossWh",
                "unsupportedMs",
            )
        }
        out[label]["serviceWh"] = {
            k: sum(p["service"][k] for p in rows) for k in rows[0]["service"]
        }
    return out


def _trim():
    """Preserve all 320 non-registered preventive ease comparisons."""
    data = json.loads(gzip.decompress((v.WORK / "trim.json.gz").read_bytes()))
    if data["manifest"] != _read(v.MANIFEST):
        raise ValueError("Unknown preventive command basis")
    rows = []
    plan = v.protocol()
    for row in data["results"]:
        label = row["case"]
        if label["seed"] not in plan["development"]["seeds"]:
            raise ValueError("Unexpected sample")
        score = v.score(row["result"], plan)
        rows.append(label | dict(departure=row["departure"]) | score)
    if len(rows) != 320 or any(
        sum(r["trim"] == i for r in rows) != 64 for i in range(5)
    ):
        raise ValueError("Incomplete block")
    return rows


def collect():
    """Require unchanged engineering fields in the frozen-development rerun."""
    original = _read(v.DIR / "upwind.json")
    reciprocal = _read(v.WORK / "reciprocal.json")
    if reciprocal["manifest"] != _read(v.MANIFEST):
        raise ValueError("Final control has wrong sources")
    study = v.WORK / "wind-comparison"
    historical = _read(study / "identity.json")
    drift = _read(v.WORK / "drift.json")
    active = historical["sensitivity"]["300"]["sha"]
    arms = {
        "platform": active,
        "platform-initial-500": historical["sensitivity"]["500"]["sha"],
    }
    if original["installed"]["solver"] != active or any(
        r["solver"] != arms[r["arm"]] for r in drift
    ):
        raise ValueError("Unmatched historical experiment")
    for label, current in reciprocal["outcomes"]["development"].items():
        for k in original[label].keys() - {"logs", "solver"}:
            if current[k] != original[label][k]:
                raise ValueError("Different engineering outcome", label, k)
    records = {}
    for tag in ("initial", "secondary", "passages-initial", "passages-secondary"):
        path = study / (tag + ".json")
        doc = _read(path)
        if doc.pop("manifest") != historical:
            raise ValueError("Different builds within historical timing set", tag)
        records[tag] = dict(doc, rawSource=v.digest(path))
    out = dict(
        summaryScript=v.digest(Path(__file__)),
        directions=_direction(),
        trim=_trim(),
        historicalTiming=historical,
        timing=records,
        historicalContact=drift,
        reciprocal=reciprocal,
        matched=_common(original["control"], original["installed"]),
    )
    print(out["matched"])
    v._store(v.DIR / "controls.json.gz", out)


if __name__ == "__main__":
    collect()
