"""Independent matched two-way trial sites. The registered 60 are excluded.

Use five fresh seeds for each of six places and each mark direction. Match
weather, seeds, mark, selected launch policy and trial duration between both
kits. No new mission, observation award, field authority or collision waiver.
"""

from collections import Counter
import argparse
import gzip
import json
from pathlib import Path
from . import voyages as v, validation

CROSS = v.WORK / "paired"
FIRST = 4230


def rows(data, plan, weather):
    """The sample index pairs the jobs. Never search for a different site."""
    reserved = {s for entry in plan["cases"] for s in entry["seeds"]}
    for block in validation.blocks().values():
        reserved.update(block)
    base = (
        "calm"
        if weather == "raw-calm"
        else ("nominal" if weather.startswith(("film-", "raw-")) else weather)
    )
    for i, c in enumerate(plan["cases"]):
        for draw in range(5):
            seed = FIRST + i * 5 + draw
            if seed in reserved:
                raise ValueError("Overlapping reservation")
            for blank in (False, True):
                case, job = v._case(
                    data, plan, c["site"], seed, blank, base, c["targetEN"], 0
                )
                if weather.startswith(("film-", "raw-")):
                    job["scenario"]["name"] = weather
                    case["weather"] = weather
                yield case, job


def run(binary, weather, workers):
    """Evaluate immutable rows, including denials. No retries after release."""
    plan = v.protocol()
    manifest = v.frozen(binary)
    active = json.loads(v.MANIFEST.read_bytes())
    if manifest["sources"] != active["sources"]:
        raise ValueError("Active configuration changed")
    diagnostic = manifest["rustSha256"] != active["rustSha256"]
    if diagnostic:
        identity = json.loads((CROSS / "observer.json").read_bytes())
        if (
            manifest["rustSha256"] != identity["observer"]
            or identity["active"] != active["rustSha256"]
        ):
            raise ValueError("Unbound sensitivity")
    elif weather.startswith(("film-", "raw-")):
        raise ValueError("Film scaling is unavailable on the release solver")
    blob = json.loads(gzip.decompress(v.INPUTS.read_bytes()))
    if blob["source"] != plan["sourceSha256"]:
        raise ValueError("Unregistered departure pack")
    batch = blob["batch"] | dict(workers=workers)
    cases = list(rows(blob, plan, weather))
    results = []
    for start in range(0, len(cases), 12):
        selected = cases[start : start + 12]
        approved = v.admit(binary, batch, [j for _, j in selected])
        trials = v.solve(binary, batch, [j for j, _ in approved])
        for (case, _), (job, probes), trial in zip(
            selected, approved, trials, strict=True
        ):
            results.append(
                dict(
                    case=case,
                    departure=job["scenario"]["end"],
                    previews=probes,
                    result=trial,
                )
            )
        print(weather, len(results), flush=True)
    label = weather + ("-observer" if diagnostic else "")
    if v._sources() != active["sources"]:
        raise ValueError("Configuration changed mid-run")
    v._store(CROSS / (label + ".json.gz"), dict(manifest=manifest, results=results))
    summary = [
        row["case"] | dict(departure=row["departure"]) | v.score(row["result"], plan)
        for row in results
    ]
    v.publish(summary, "paired-" + label)
    print(label, Counter((r["profile"], r["result"]) for r in summary), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "weather",
        choices=[
            "nominal",
            "calm",
            "no-spray",
            "film-25",
            "film-00",
            "raw-wet",
            "raw-calm",
            "raw-00",
        ],
        nargs="+",
    )
    parser.add_argument("--workers", type=int, default=4, choices=range(1, 17))
    parser.add_argument("--binary", type=Path, required=True)
    args = parser.parse_args()
    for weather in args.weather:
        run(args.binary, weather, args.workers)
