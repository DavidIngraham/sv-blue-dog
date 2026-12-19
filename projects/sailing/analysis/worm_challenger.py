"""Compare a frozen alternative speed response without changing the original ranking.

Choose only from completed development cohorts. A speed family with no
recorded false shutdown and no paired cell loss on either design cohort
is a useful challenger even at slightly higher mean draw. Keep all other
drive parameters identical. The second invocation runs the same schedule,
stress variants, replay and verification as the original primary.
"""

import argparse
from pathlib import Path
from time import monotonic

from sysml_python import execution_session

from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis import sailing_navigation as nav
from tools.boat_analysis.evidence.records import digest
from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import analysis_values, load_model
from tools.boat_analysis.optimization.wing import signature
from tools.boat_analysis.optimization import worm_assembly as bank

from . import worm_assembly_study as v2
from . import worm_gain as gain
from . import worm_study as old
from .avoidance_challenge import read, sha


def challenger(design, primary):
    """Select the highest ranked alternate changing only speed response."""
    rows = read(design / "replay.json")
    plan = read(design / "leader.json")
    cohort = ["coupled", "validation"]
    pairs = [read(design / k / "paired.json") for k in cohort]
    rough = read(design / "rough/paired.json")
    ordinary = [
        read(design / k)["ordinary"] for k in ("development.json", "validation.json")
    ]
    unsafe = {
        rows[int(name[5:])]["profile"]["speedTauS"]
        for result in ordinary
        for name, group in result.items()
        if name.startswith("trial") and group["worm"]["trips"]
    }
    for row in plan["order"]:
        name = row["label"]
        p = rows[row["replayIndex"]]["profile"]
        if (
            p == primary
            or p["speedTauS"] in unsafe
            or p != primary | dict(speedTauS=p["speedTauS"])
        ):
            continue
        if any(row["rank"][:5]) or any(row["rank"][6:9]):
            continue
        if any(
            entry[name][arm]["lost"]
            for entry in pairs
            for arm in ("reference", "previous")
        ):
            continue
        if any(
            rough[name][arm]["lost"] > rough[plan["order"][0]["label"]][arm]["lost"]
            for arm in ("reference", "previous")
        ):
            continue
        return name, p
    raise ValueError("No clean matched alternative in development")


@execution_session()
def run(design, out, freeze=None, workers=6):
    """Freeze the alternate or challenge its sealed identity on independent weather."""
    start = monotonic()
    if out.exists() or not 1 <= workers <= 32:
        raise ValueError("Fresh output folder and 1..32 workers required")
    p = v2.limits()
    gain.schedules(p)
    binding, c, jobs = v2.cases(p, freeze is not None)
    t = analysis_values(v2.HEALTH)
    inputs = dict(
        sources=gain._sources(),
        runtime=REVISION,
        modelHash=load_model().hash,
        binding=binding,
        limits=p,
        transport=t,
        previous=v2.prior(),
        hardware=nav.worm_assemblies(),
    )
    primary, expected = gain.frozen(design, inputs)
    name, selection = challenger(design, primary)
    receipt = inputs | dict(
        sources=inputs["sources"]
        | {
            Path(__file__).resolve().relative_to(loop.ROOT).as_posix(): digest(__file__)
        },
        designManifest=sha(design / "provenance.json"),
        label=name,
    )
    if freeze is None:
        out.mkdir(parents=True)
        gain._archive(out, "selected", selection)
        old._write_record(out, receipt | dict(stage="challenger"), expected, start)
        print("Frozen alternate", name, selection["speedTauS"], flush=True)
        return
    record = read(freeze / "provenance.json")
    if (
        record["stage"] != "challenger"
        or any(signature(record[k]) != signature(v) for k, v in receipt.items())
        or record["build"] != expected
        or sha(freeze / "selected.json") != record["artifacts"]["selected.json"]
        or read(freeze / "selected.json") != selection
    ):
        raise ValueError("Different alternate or source set")
    binary = loop.build()
    if sha((loop.CRATE / binary).resolve()) != expected["sha256"]:
        raise ValueError("Different executable")
    drives = dict(previous=inputs["previous"], candidate=selection)
    extra = nav.worm_v2_stress(selection, p)
    all_drives = drives | extra
    bench = {
        k: r["dyno"]
        for k, r in zip(
            all_drives,
            bank.evaluate(binary, list(all_drives.values()), workers),
            strict=True,
        )
    }
    checks = bank.inspect(binary, [selection], p, workers, nav.worm_v2_stress)[0]
    arms = {"reference": None} | drives
    out.mkdir(parents=True)
    rows, batch, index, build = v2.coupled(
        out / "coupled", c, jobs, arms, extra, workers, t
    )
    monitor, actual = v2.transport_checks(
        out / "monitor", selection, p, t, c, workers, jobs, rows, index
    )
    if build != expected or actual != expected:
        raise ValueError("Different solver during comparison")
    report = v2.summary(rows, index, arms, extra, t)
    report["paired"] = gain.compare_cells(rows, index, arms)
    report["native"] = v2.verify(report, checks, monitor)
    report["monitor"] = monitor
    repeat = old._repeat(rows, batch, index, binary)
    for key, value in dict(
        summary=report, bench=bench, hold=checks, selected=selection
    ).items():
        gain._archive(out, key, value)
    (out / "assembly.svg").write_text(v2.chart(report, p), encoding="utf-8")
    (out / "upwind.svg").write_text(gain.energy_chart(report), encoding="utf-8")
    if gain._sources() != inputs["sources"] or load_model().hash != inputs["modelHash"]:
        raise ValueError("Input changed during challenge")
    old._write_record(
        out,
        receipt
        | dict(
            stage="confirmation",
            challengerManifest=sha(freeze / "provenance.json"),
            repeat=repeat,
        ),
        build,
        start,
    )
    print(report["native"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", type=Path, required=True)
    parser.add_argument("--freeze", type=Path)
    parser.add_argument("--output", dest="out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=6)
    run(**vars(parser.parse_args()))
