"""Validate matched yaw-work comparisons and retain forecast and motion diagnostics."""

import csv
import gzip
import json
from collections import Counter
from hashlib import sha256
from math import degrees
from pathlib import Path

from .feather_score import CASES, DRAWS, summary
from .reach import old, e
from .yaw import OUT

ROOT = Path(__file__).parent
FRESH = ("swell", "smaller", "near", "strong")
MODES = ("direct", "continuous", "yaw")
SITES = tuple(json.loads((old.FLEET / "sim/cartridge.json").read_bytes())["jobs"])


def sha(file):
    """Hash the actual bytes consumed by Node, including binary data."""
    return sha256(file.read_bytes()).hexdigest()


def diagnostic(rows):
    """Compute one-tick absolute error on observed changes in shaft direction."""

    def total(k):
        return sum(r[k] for r in rows)

    def axis(k, i):
        return sum(r[k][i] for r in rows)

    result = dict(
        excess=total("excess"),
        attempts=total("limited"),
        positiveW=10 * total("positive") / total("active"),
    )
    for i, axis_name in enumerate(("wing", "helm")):
        n = axis("checked", i)
        result[axis_name] = dict(
            n=n,
            lagDeg=degrees(axis("revErr", i) / n) if n else None,
            immediateDeg=degrees(axis("revInstantErr", i) / n) if n else None,
        )
    return result


def score(rows, draws, minimum):
    """Summarize each paired control and retain gains and losses at identical sites."""
    table = {}
    for m in MODES:
        sample = [r for r in rows if r["mode"] == m]
        per_draw = [
            sum(r["terminal"] == "finish" and r["draw"] == d for r in sample)
            for d in draws
        ]
        s = summary(sample)
        s.update(counts=per_draw, meets=min(per_draw) >= minimum)
        if m == "yaw":
            s.update(diagnostic(sample))
        table[m] = s
    return table


def main():
    """Check complete pairing and source identities before writing any results."""
    grid = json.loads((OUT / "fixed.json").read_bytes())
    source = ROOT / "continuous.json.gz"
    baseline = json.loads(gzip.decompress(source.read_bytes()))
    assert grid["runtime"] == baseline["grid"]["runtime"] == e.REVISION
    assert (
        grid["cartridge"]
        == baseline["grid"]["cartridge"]
        == sha(old.FLEET / "sim/cartridge.json")
    )
    assert (
        grid["feather"] == baseline["grid"]["feather"]
        and grid["power"] == baseline["grid"]["power"]
    )
    common = dict(
        solver=sha(OUT / "candidate.wasm"),
        script=sha(ROOT / "yaw.mjs"),
        engine=sha(old.FLEET / "sim/engine.js"),
        grid=sha(OUT / "fixed.json"),
    )
    assert common["engine"] == baseline["identity"]["engine"]
    files = {}
    groups = {}
    inputs = {}
    scores = {}
    ids = None
    for phase, cases, draws, modes in [
        ("parity", ("swell",), (71,), MODES[:2]),
        ("tune", ("swell",), (71, 158, 243, 326), ("yaw",)),
        ("screen", CASES, DRAWS, ("yaw",)),
        ("fresh", FRESH, (621, 734), MODES),
    ]:
        jobs = {}
        for path in sorted(OUT.glob(phase + "-*.json")):
            doc = json.loads(path.read_bytes())
            files[path.name] = sha(path)
            if any(doc[k] != v for k, v in common.items()):
                raise ValueError(path)
            ids = ids or doc["sourceIds"]
            if doc["sourceIds"] != ids:
                raise ValueError("Different Rust sources")
            for r in doc["rows"]:
                key = (r["wind"], r["draw"], r["site"], r["mode"])
                if key in jobs or r["name"] != grid["fit"]["name"] or r["trip"]:
                    raise ValueError(key)
                jobs[key] = r
        inputs[phase] = len(jobs)
        if phase == "parity":
            for site in SITES:
                for m in modes:
                    r = jobs.pop(("swell", 71, site, m))
                    old_run = next(
                        t
                        for t in baseline["groups"]["development"]
                        if (t["draw"], t["site"], t["mode"]) == (71, site, m)
                    )
                    for k in ("terminal", "ms", "east", "peak", "driveWh"):
                        assert r[k] == old_run[k]
        else:
            groups[phase] = {}
            scores[phase] = {}
            for case in cases:
                rows = []
                if phase != "fresh":
                    rows.extend(
                        baseline["groups"]["development" if phase == "tune" else case]
                    )
                for draw in draws:
                    for site in SITES:
                        for m in modes:
                            rows.append(jobs.pop((case, draw, site, m)))
                        pair = [
                            r for r in rows if (r["draw"], r["site"]) == (draw, site)
                        ]
                        assert Counter(r["mode"] for r in pair) == Counter(MODES)
                        assert (
                            len(
                                {
                                    (r["name"], r["seed"], r["windMps"], r["hsM"])
                                    for r in pair
                                }
                            )
                            == 1
                        )
                groups[phase][case] = rows
                t = score(rows, draws, grid["feather"]["minimumFinishes"])
                scores[phase][case] = t
                print(phase, case, [t[m]["counts"] for m in MODES])
        if jobs:
            raise ValueError(list(jobs)[:3])

    assert ids == {n: sha(Path("projects/simulation/src") / n) for n in ids}
    assert len(SITES) == 6
    archive = dict(
        grid=grid,
        identity=common,
        sources=ids,
        files=files,
        baseline=sha(source),
        scoring=sha(Path(__file__)),
        inputs=inputs,
        scores=scores,
        groups=groups,
    )
    (ROOT / "yaw.json.gz").write_bytes(
        gzip.compress(
            json.dumps(archive, allow_nan=False, separators=(",", ":")).encode(),
            mtime=0,
        )
    )
    fields = list(
        dict.fromkeys(
            k
            for suite in groups.values()
            for rows in suite.values()
            for r in rows
            for k in r
        )
    )
    with (OUT / "departures.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["suite", "source", *fields])
        writer.writeheader()
        for phase, suite in groups.items():
            for rows in suite.values():
                for r in rows:
                    origin = (
                        "yaw"
                        if phase == "fresh" or r["mode"] == "yaw"
                        else "continuous.json.gz"
                    )
                    writer.writerow(dict(suite=phase, source=origin, **r))


if __name__ == "__main__":
    main()
