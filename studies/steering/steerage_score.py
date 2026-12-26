"""Check pairing and compute verified finishes for the fixed-wing steering study."""

import csv
import gzip
import json
from hashlib import sha256
from math import sqrt
from pathlib import Path

from .feather_score import CASES, summary
from .reach import e, old
from .steerage import OUT

ROOT = Path(__file__).parent
PAIR = ("yaw", "both")
FACTORS = ("yaw", "antenna", "floor", "both")
BOUNDARY = ("smaller", "between", "near", "swell", "strong")
SUITES = {
    "factor": (("swell",), (621, 734), FACTORS),
    "repeat": (tuple(k for k in BOUNDARY if k != "swell"), (621, 734), PAIR),
    "fresh": (BOUNDARY, (853, 962), PAIR),
    "screen": (CASES, (407, 512), PAIR),
}


def digest(path):
    """Fingerprint the file bytes, including unpublished working tree edits."""
    return sha256(path.read_bytes()).hexdigest()


def stats(rows, minimum):
    """Weight navigation and speed diagnostics by available samples through each stop."""

    def total(key):
        return sum(r[key] for r in rows)

    measured = total("nav")
    result = summary(rows)
    result.update(
        positionM=sqrt(total("error2") / measured),
        velocityMps=sqrt(total("velocity2") / measured),
        validFraction=measured / total("samples"),
        agedFraction=total("aged") / total("samples"),
        rejected=total("rejected"),
        positionPeakM=max(r["positionPeak"] for r in rows),
        maxAgeMs=max(r["maxAge"] for r in rows),
        missingLocation=sum(
            r["terminal"] == "Stale" and r["reason"] == 13 for r in rows
        ),
        staleWind=sum(r["terminal"] == "Stale" and not r["windFresh"] for r in rows),
        excessFraction=total("excess") / total("active"),
        positiveW=10 * total("positive") / total("active"),
    )
    if rows[0]["mode"] in ("both", "floor"):
        result["deficientFraction"] = total("deficient") / total("active")
        result["shortfallMps"] = total("shortfall") / total("active")
    if minimum is not None:
        assert len({r["wind"] for r in rows}) == 1
        draws = sorted({r["draw"] for r in rows})
        counts = [
            sum(r["draw"] == d and r["terminal"] == "finish" for r in rows)
            for d in draws
        ]
        result.update(draws=draws, counts=counts, meets=min(counts) >= minimum)
    return result


def score(records, modes, minimum):
    """Count paired gains and losses by site without pooling weather as independent."""
    results = {m: stats([r for r in records if r["mode"] == m], minimum) for m in modes}
    hits = {
        m: {
            (r["draw"], r["site"])
            for r in records
            if r["mode"] == m and r["terminal"] == "finish"
        }
        for m in PAIR
    }
    results["gained"] = sorted(hits["both"] - hits["yaw"])
    results["lost"] = sorted(hits["yaw"] - hits["both"])
    return results


def main():
    """Reject partial or mismatched runs and archive the scores with their exact inputs."""
    grid = json.loads((OUT / "fixed.json").read_bytes())
    cartridge = old.FLEET / "sim/cartridge.json"
    previous = ROOT / "yaw.json.gz"
    archived = json.loads(gzip.decompress(previous.read_bytes()))
    assert grid["runtime"] == e.REVISION == archived["grid"]["runtime"]
    assert grid["cartridge"] == digest(cartridge) == archived["grid"]["cartridge"]
    for name in ("feather", "power", "yaw", "reach"):
        assert grid[name] == archived["grid"][name]
    assert grid["minimumMps"] == grid["feather"]["steerageMps"]
    minimum = grid["feather"]["minimumFinishes"]
    identity = dict(
        solver=digest(OUT / "candidate.wasm"),
        engine=digest(old.FLEET / "sim/engine.js"),
        script=digest(ROOT / "steerage.mjs"),
        grid=digest(OUT / "fixed.json"),
    )
    assert identity["engine"] == archived["identity"]["engine"]
    sites = tuple(json.loads(cartridge.read_bytes())["jobs"])
    assert len(sites) == 6
    records = []
    files = {}
    sources = None
    inputs = {}
    for phase, (cases, draws, modes) in SUITES.items():
        jobs = {}
        for path in sorted(OUT.glob(phase + "-*.json")):
            doc = json.loads(path.read_bytes())
            files[path.name] = digest(path)
            if any(doc[k] != v for k, v in identity.items()):
                raise ValueError(path)
            sources = sources or doc["sourceIds"]
            assert sources == doc["sourceIds"]
            for r in doc["rows"]:
                key = (r["wind"], r["draw"], r["site"], r["mode"])
                if key in jobs or r["trip"] or r["name"] != grid["fit"]["name"]:
                    raise ValueError(key)
                jobs[key] = dict(suite=phase, **r)
        inputs[phase] = len(jobs)
        for case in cases:
            for draw in draws:
                for site in sites:
                    batch = [jobs.pop((case, draw, site, m)) for m in modes]
                    assert (
                        len({(r["seed"], r["windMps"], r["hsM"]) for r in batch}) == 1
                    )
                    if phase == "factor":
                        assert batch[0]["matchesPrevious"]
                    records.extend(batch)
        if jobs:
            raise ValueError(list(jobs)[:3])
    assert len({r["input"] for r in records}) == len(records)
    assert sources == {k: digest(Path("projects/simulation/src") / k) for k in sources}
    scores = {}
    for phase in (*SUITES, "all"):
        modes = FACTORS if phase == "factor" else PAIR
        group = scores[phase] = {}
        for case in CASES:
            v = [
                r
                for r in records
                if r["wind"] == case
                and (phase == "all" or r["suite"] == phase)
                and r["mode"] in modes
            ]
            if not v:
                continue
            assert len(v) == 6 * len(modes) * len({r["draw"] for r in v})
            group[case] = score(v, modes, minimum)
            print(phase, case, [group[case][m]["counts"] for m in modes])
    # New draws have the same weather coverage for both pilots. Keep
    # this matched total separate from the broader reused height sweep.
    comparison = {
        mode: stats(
            [r for r in records if r["suite"] == "fresh" and r["mode"] == mode], None
        )
        for mode in PAIR
    }
    for key in ("gained", "lost"):
        comparison[key] = sum(len(t[key]) for t in scores["fresh"].values())
    archive = dict(
        freshComparison=comparison,
        grid=grid,
        identity=identity,
        sources=sources,
        files=files,
        inputs=inputs,
        previous=digest(previous),
        scorer=digest(Path(__file__)),
        summary=digest(ROOT / "feather_score.py"),
        scores=scores,
        records=records,
    )
    (ROOT / "steerage.json.gz").write_bytes(
        gzip.compress(
            json.dumps(archive, allow_nan=False, separators=(",", ":")).encode(),
            mtime=0,
        )
    )
    fields = list(dict.fromkeys(k for r in records for k in r))
    with (OUT / "departures.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)


if __name__ == "__main__":
    main()
