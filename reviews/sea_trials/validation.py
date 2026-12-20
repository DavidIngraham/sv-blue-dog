"""Development checks on the locked full host, separate from the 60 departures.

The first eight repeat the controls. The next eight are the timing comparison.
A third block, 4217–4224, has not informed tuning. Each station uses independent
sensor and plant streams, paired across loadouts. These are software draws
around one chart, not independent water trials.
"""

import argparse
from collections import Counter
import gzip
import json
from pathlib import Path

from sysml_python import execution_session

from . import cadence, upwind, voyages as v


def blocks():
    """Return disjoint draw IDs and reject reuse of any registration member."""
    blocks = {
        "development": cadence.seeds(),
        "timing": cadence.seeds(True),
        "validation": tuple(range(4217, 4225)),
    }
    seen = {s for proposal in v.protocol()["cases"] for s in proposal["seeds"]}
    for seeds in blocks.values():
        for seed in seeds:
            if seed in seen:
                raise ValueError("Overlapping registration")
            seen.add(seed)
    return blocks


def geographic(binary, workers):
    """Repeat dry and nominal starts at the same mark and with identical dispatch."""
    plan = v.protocol()
    inputs = json.loads(gzip.decompress(v.INPUTS.read_bytes()))
    if inputs["source"] != plan["sourceSha256"]:
        raise ValueError("Departure pack differs")
    batch = inputs["batch"] | dict(workers=workers)
    manifest = v.frozen(binary)
    runs = []
    for name, seeds in list(blocks().items())[1:]:
        for weather in ("nominal", "calm"):
            entries = [
                v._case(
                    inputs,
                    plan,
                    plan["development"]["site"],
                    s,
                    blank,
                    weather,
                    [40, 0],
                    0,
                )
                for s in seeds
                for blank in (False, True)
            ]
            choices = v.admit(binary, batch, [job for _, job in entries])
            results = v.solve(binary, batch, [j for j, _ in choices])
            for (case, _), (job, previews), r in zip(
                entries, choices, results, strict=True
            ):
                runs.append(
                    dict(
                        case=case,
                        block=name,
                        departure=job["scenario"]["end"],
                        previews=previews,
                        result=r,
                    )
                )
            print(
                name,
                weather,
                Counter(v.score(r, plan)["result"] for r in results),
                flush=True,
            )
    if manifest["sources"] != v._sources():
        raise ValueError("Solver input changed")
    v._store(v.WORK / "validation.json.gz", dict(manifest=manifest, results=runs))
    rows = [
        r["case"]
        | dict(block=r["block"], departure=r["departure"])
        | v.score(r["result"], plan)
        for r in runs
    ]
    v.publish(rows, "validation")


@execution_session()
def reciprocal(binary, workers):
    """Confirm unchanged uncharted legacy gates under the new chart-only guard."""
    stored = json.loads((v.DIR / "upwind.json").read_bytes())
    primary, batch, settings = upwind._inputs()
    if settings != stored["settings"]:
        raise ValueError("Settings changed since reciprocal control")
    manifest = v.frozen(binary)
    outcomes = {}
    for name, seeds in blocks().items():
        if name == "timing":
            continue
        jobs = [j | dict(seed=s) for j, s in zip(primary, seeds, strict=True)]
        outcomes[name] = {}
        for label, pack in (
            ("installed", jobs),
            ("platform", [v.kit.blank_job(j) for j in jobs]),
        ):
            r = upwind.product(
                binary,
                label + "-proof-" + name,
                pack,
                batch | dict(workers=workers),
                settings,
            )
            if label == "platform" and any(
                x["attempted"] or x["eligibleModelReadings"] or x["service"]["lab"]
                for direction in ("home", "out")
                for x in r[direction].values()
            ):
                raise ValueError("Platform-only kit attempted observations")
            if name == "development":
                # Compare every engineering result. Keep both unedited raw
                # hashes, which include wall-clock profiling and worker count.
                previous = stored[label]
                compared = json.loads(json.dumps(r))

                def engineering(run):
                    return {
                        k: value
                        for k, value in run.items()
                        if k not in ("solver", "logs")
                    }

                if engineering(compared) != engineering(previous):
                    v._store(v.WORK / (label + "-mismatch.json"), r)
                    raise ValueError("Uncharted comparison changed", label)
            outcomes[name][label] = r
            print(name, label, r["originalMarkGate"], r["usableReadings"], flush=True)
    if manifest["sources"] != v._sources():
        raise ValueError("Solver changed")
    v._store(v.WORK / "reciprocal.json", dict(manifest=manifest, outcomes=outcomes))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trial", choices=["geographic", "reciprocal"])
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--workers", type=int, choices=range(1, 33), default=4)
    args = parser.parse_args()
    (geographic if args.trial == "geographic" else reciprocal)(
        args.binary, args.workers
    )
