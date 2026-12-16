"""Check every remaining admissible development setting against known sample losses.

Read the sealed gain study, preserving settings and schedules. Test the
historical rough-weather case with the most missed cells first. A single
miss disqualifies an arm from preserving *every* paired cell. Run all
remaining cases for the survivors. Do not load confirmation weather or
edit the frozen selection.
"""

import argparse
from pathlib import Path
from time import monotonic

from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis.evidence.records import digest, validate

from . import worm_gain as study
from .avoidance_challenge import read, sha


def run(folder: Path, out: Path, workers: int = 6):
    """Save disjoint coupled-stage diagnostics and a source/artifact receipt."""
    start = monotonic()
    if out.exists() or not 1 <= workers <= 32:
        raise ValueError("Use a new output folder and 1..32 workers")
    manifest = read(folder / "provenance.json")
    key = sha(folder / "provenance.json")
    if (
        manifest["stage"] != "gain"
        or study._sources() != manifest["sources"]
        or any(
            sha(folder / path) != expected
            for path, expected in manifest["artifacts"].items()
        )
    ):
        raise ValueError("Stale or modified development inputs")
    sources = manifest["sources"] | {
        Path(__file__).resolve().relative_to(loop.ROOT).as_posix(): digest(__file__)
    }
    validate(sources)
    batch = read(folder / "rough/batch.json")
    index = read(folder / "rough/index.json")
    paired = read(folder / "rough/paired.json")
    replay = read(folder / "replay.json")
    jobs = []
    for pair in index:
        arms = pair.pop("arms")
        jobs.append((pair, batch["jobs"][arms["reference"]]))
    previous = study.challenge_ids(replay)
    eligible = [
        i
        for i, r in enumerate(replay)
        if all(r["benchFlags"].values())
        and r["trackingOK"]
        and not r["ordinary"]["trips"]
    ]
    tested = set(previous)
    if set(paired) != {"reference", "previous"} | {f"trial{i}" for i in previous}:
        raise ValueError("Missing earlier challenge scores")
    extras = [i for i in eligible if i not in tested]
    misses = [0] * len(index)
    for i in previous:
        for event in paired[f"trial{i}"]["reference"]["misses"]:
            misses[event["attempt"]] += len(event["cells"])
    first = misses.index(max(misses))
    out.mkdir(parents=True, exist_ok=False)

    def challenge(name, ids, cases):
        if not ids:
            return []
        drives = {"reference": None, "previous": manifest["previous"]} | {
            f"trial{i}": replay[i]["profile"] for i in ids
        }
        rows, _, schedule, build = study.v2.coupled(
            out / name,
            batch["config"],
            cases,
            drives,
            {},
            workers,
            manifest["transport"],
        )
        if build != manifest["build"]:
            raise ValueError("Different executable")
        scores = study.compare_cells(rows, schedule, drives)
        study._archive(out / name, "paired", scores)
        return [i for i in ids if not scores[f"trial{i}"]["reference"]["lost"]]

    remaining = challenge("first", extras, [jobs[first]])
    passed = challenge("rest", remaining, [j for k, j in enumerate(jobs) if k != first])
    passed.extend(i for i in previous if not paired[f"trial{i}"]["reference"]["lost"])
    summary = dict(
        screened=len(eligible),
        priorTrials=len(previous),
        priorMisses=misses,
        firstCase=first,
        extraTrials=len(extras),
        survivors=len(remaining),
        passed=passed,
    )
    study._archive(out, "summary", summary)
    if sha(folder / "provenance.json") != key:
        raise ValueError("Design manifest changed")
    study.old._write_record(
        out,
        dict(
            stage="coverage",
            sources=sources,
            designManifest=key,
            modelHash=manifest["modelHash"],
            runtime=manifest["runtime"],
        ),
        manifest["build"],
        start,
    )
    print(summary, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", dest="folder", type=Path, required=True)
    parser.add_argument("--output", dest="out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=6)
    run(**vars(parser.parse_args()))
