"""Challenge the frozen W105 assembly with changed integration steps and a jam replay."""

import argparse
from pathlib import Path
from time import monotonic

from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis.evidence.records import digest, validate
from tools.boat_analysis.optimization import rig

from . import worm_assembly_study as study


def records(index, rows):
    """Extract outcomes at every resolution, including failures."""
    for item in index:
        for arm, key in item["arms"].items():
            m = rows[key]["metrics"]
            w = m.get("worm", {})
            d = m["dynamic_power"]
            yield dict(
                case=item["case"],
                stepMs=item["stepMs"],
                arm=arm,
                innerMs=rows[key]["job"].get("worm", {}).get("innerMs"),
                tMs=m["time_ms"],
                terminal=m["terminal"],
                cells=m["cells"],
                eligible=m["eligible"],
                trip=w.get("tripped"),
                health=m.get("worm_health", {}).get("reason"),
                wakes=w.get("wakes"),
                peakW=w.get("peakW"),
                wingWh=d["wh"]["wing"],
                busWh=d["wh"]["bus"],
                wingW=d["wh"]["wing"] * 3600 / d["elapsed_s"],
            )


def run(output, jam, evidence):
    """Reintegrate immutable inputs using the exact recorded solver, checking the original outcomes.

    Confirm the parent artifact hashes and executable. Bind derived records
    to that study's native configuration and source snapshot, independently
    identifying current replay tools. A later checkout need not represent
    the same installation. No live model re-evaluation or retuning here.
    """
    if output.exists() or jam.exists():
        raise ValueError("Use fresh output folders")
    start = monotonic()
    receipt = evidence / "provenance.json"
    parent = study.sha(receipt)
    m = study.read(receipt)

    def checked(name):
        if study.sha(evidence / name) != m["artifacts"][name]:
            raise ValueError(f"Changed {name}")
        return study.read(evidence / name)

    p = checked("selected.json")
    if p["v2"] is None:
        raise ValueError("Need a V2 assembly")
    stored = checked("coupled/batch.json")
    layout = checked("coupled/index.json")
    archived = checked("coupled/results.json")
    binary = loop.WORK / "target/release/river"
    relative = "../../../build/analysis/sailing-loop/target/release/river"

    def verify():
        if study.sha(receipt) != parent or study.sha(binary) != m["build"]["sha256"]:
            raise ValueError("Changed parent or executable")

    verify()
    sources = {
        Path(f).resolve().relative_to(loop.ROOT).as_posix(): digest(f)
        for f in (
            __file__,
            study.__file__,
            study.bank.__file__,
            study.old.__file__,
            rig.__file__,
            loop.__file__,
            *(k for k in (loop.CRATE / "replay").glob("*") if k.is_file()),
        )
    }
    cfg = stored["config"]

    def choose(case):
        i = next(i for i in layout if i["case"] == case)
        key = i["arms"]["candidate"]
        j = stored["jobs"][key]
        ref = stored["jobs"][i["arms"]["reference"]]
        if j != ref | dict(worm=p) or j["step_ms"] != 10:
            raise ValueError("Unmatched original jobs")
        return key, ref

    def schedule():
        for case in ("beat", "rough"):
            key, ref = choose(case)
            for h in (20, 10, 5):
                yield (
                    dict(case=case, stepMs=h, stress=False, original=key),
                    ref | dict(step_ms=h),
                )

    batch, index = study.old.schedule(
        list(schedule()),
        {"reference": None, "selected": p, "half": p | dict(innerMs=p["innerMs"] / 2)},
        {},
        2,
        cfg,
    )
    rows = loop.execute(relative, batch)
    study.check_batch(rows, index, batch)
    for i in index:
        if (
            i["stepMs"] == 10
            and rows[i["arms"]["selected"]]["metrics"]
            != archived[i["original"]]["metrics"]
        ):
            raise ValueError("Original integration changed")
    key, _ = choose("Stuck")
    j = stored["jobs"][key] | dict(trace=True)
    jb = dict(schema=1, config=cfg, jobs=[j], workers=1)
    (row,) = loop.execute(relative, jb)
    if (
        row["metrics"] != archived[key]["metrics"]
        or row["metrics"]["worm_health"]["reason"] != "stall"
    ):
        raise ValueError("Jam evidence differs")
    for path, schedule_data, data in [(output, batch, rows), (jam, jb, [row])]:
        path.mkdir(parents=True)
        loop.write(path / "batch.json", schedule_data)
        loop.write(path / "results.json", data)
    loop.write(output / "index.json", index)
    loop.write(output / "summary.json", list(records(index, rows)))
    loop.bundle_html(
        jam / "replay.html",
        "view",
        dict(row=row, config=rig.display(cfg, j["rig"]), pivot=j["rig"]["pivot"]),
        "Seized wing replay",
    )
    verify()
    validate(sources)
    for path in (output, jam):
        artifacts = {k.name: study.sha(k) for k in path.iterdir() if k.is_file()}
        loop.write(
            path / "provenance.json",
            dict(
                sourceStudy=str(evidence),
                sourceStudyHash=parent,
                modelHash=m["modelHash"],
                runtime=m["runtime"],
                build=m["build"],
                sources=sources,
                selected=m["artifacts"]["selected.json"],
                artifacts=artifacts,
                seconds=monotonic() - start,
            ),
        )
    print(row["metrics"]["worm_health"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("evidence", "output", "jam"):
        parser.add_argument("--" + option, type=Path, required=True)
    run(**vars(parser.parse_args()))
