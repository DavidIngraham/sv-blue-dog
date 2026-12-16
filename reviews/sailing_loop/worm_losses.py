"""Retrieve same-epoch trace samples for cells lost in an already sealed comparison."""

import argparse
import math
from pathlib import Path
from time import monotonic

from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis.evidence.records import digest, validate

from . import worm_study as old
from .avoidance_challenge import read, sha


def run(folder: Path, out: Path):
    """Re-run each paired loss with tracing. Keep the original eligibility decision.

    Expose the reference and candidate positions, tilt and vertical acceleration
    at every sampling opportunity near a missed cell. The index in the
    existing simulator's eligible list remains authoritative.
    """
    start = monotonic()
    manifest = read(folder / "provenance.json")
    if (
        out.exists()
        or manifest["stage"] != "confirmation"
        or any(sha(folder / f) != h for f, h in manifest["artifacts"].items())
    ):
        raise ValueError("Changed comparison or existing output")
    # This is historical trace recovery. No active model query or
    # re-binding. Require identical scripts, simulator and full input
    # batch. Report model drift explicitly instead of implying currency.
    source = {k: v for k, v in manifest["sources"].items() if not k.endswith(".sysml")}
    validate(source)
    drift = [
        k
        for k, v in manifest["sources"].items()
        if k.endswith(".sysml")
        and (not (loop.ROOT / k).is_file() or digest(loop.ROOT / k) != v)
    ]
    batch = read(folder / "coupled/batch.json")
    rows = read(folder / "coupled/results.json")
    pairs = read(folder / "coupled/index.json")
    lost = read(folder / "summary.json")["paired"]["candidate"]["reference"]["misses"]
    binary = loop.build()
    if sha((loop.CRATE / binary).resolve()) != manifest["build"]["sha256"]:
        raise ValueError("Different executable from the archived batch")
    cfg = batch["config"]
    diagnostic = []
    for case in lost:
        i = pairs[case["attempt"]]
        ids = [i["arms"][k] for k in ("reference", "candidate")]
        tasks = [batch["jobs"][k] | dict(trace=True) for k in ids]
        results = loop.execute(binary, batch | dict(jobs=tasks, workers=1))
        traces = []
        for k, r in zip(ids, results, strict=True):
            if rows[k]["metrics"] != r["metrics"]:
                raise ValueError("Trace altered the matched outcome")
            samples = r["metrics"]["samples_ms"]
            moments = []
            for f in r["trace"]["frames"]:
                ms = f["ns"] // 1_000_000
                if ms % (1000 * cfg["samplePeriodS"]) != 0:
                    continue
                x, y, _ = f["p"]
                moments.append(
                    dict(
                        ms=ms,
                        x=x,
                        y=y,
                        tilt=math.acos(math.cos(f["pitch"]) * math.cos(f["roll"])),
                        az=f["az"],
                        eligible=ms in samples,
                    )
                )
            if [m["ms"] for m in moments if m["eligible"]] != samples:
                raise ValueError("Trace did not cover every accepted sample")
            traces.append(moments)
        diagnostic.append(
            dict(
                attempt=i, cells=case["cells"], reference=traces[0], candidate=traces[1]
            )
        )
    out.mkdir(parents=True)
    loop.write(out / "samples.json", diagnostic)
    old._write_record(
        out,
        dict(
            sources=source
            | {
                Path(__file__).resolve().relative_to(loop.ROOT).as_posix(): digest(
                    __file__
                )
            },
            stage="losses",
            confirmationManifest=sha(folder / "provenance.json"),
            archivedModelHash=manifest["modelHash"],
            changedModelPaths=drift,
            runtime=manifest["runtime"],
        ),
        manifest["build"],
        start,
    )
    print(len(diagnostic), "paired losses replayed exactly")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--comparison", dest="folder", type=Path, required=True)
    parser.add_argument("--output", dest="out", type=Path, required=True)
    run(**vars(parser.parse_args()))
