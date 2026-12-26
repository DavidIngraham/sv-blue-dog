"""Package SC-01 virtual diagnostics without upgrading their evidence class."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path

from sysml_python import execution_session

from projects.vessel.assembly.analysis import integrated as sim, gorge_checks, sea_trial
from tools.boat_analysis.optimization import gorge as trade


def read(path):
    """Read the exact bytes of one native JSON artifact."""
    return json.loads(path.read_bytes())


def selected(rows):
    """Retain per-run denominators, protective events and wind errors."""
    for r in rows:
        wind = r["wind"]
        carry = r.get("carry") or {}
        score = wind.get("scores", {})
        yield {
            k: r[k]
            for k in (
                "seed",
                "terminal",
                "fault",
                "valid",
                "knock",
                "invert",
                "recovery",
                "peak",
                "outside",
                "tacks",
                "progress",
                "seconds",
                "wh",
                "labWh",
                "solarWh",
                "driveWh",
                "reserve",
                "spray",
                "stop",
                "hazard",
                "exclusion",
                "collision",
            )
        } | dict(
            safe=trade.safe(r),
            stall=r["wing"]["reason"] == "stall",
            attempts=wind.get("attempts"),
            accepted=score.get("accepted"),
            beyond=score.get("beyond_target"),
            wetReject=wind.get("wet_rejected"),
            adcJ=wind.get("acquisition_j"),
            weed=carry.get("weed"),
            film=carry.get("film"),
        )


def combine(folder, reserve):
    """Reconcile independent release decisions, actual travel and failed attempts."""
    summary = read(folder / "passage.json")
    summary["legs"] = {}
    energy = Counter()
    for leg in ["out", "home"]:
        decisions = read(folder / (leg + "-decisions.json"))
        allowed = [d["seed"] for d in decisions if d["permitted"]]
        rows = read(folder / (leg + "-results.json")) if allowed else []
        assert allowed == [r["job"]["seed"] for r in rows]
        legs = []
        for r in rows:
            m = r["metrics"]
            sim.verify_energy(m)
            job = r["job"]
            assert (
                job["leg"]["permitted"]
                and job["leg"]["start_wh"]
                > job["leg"]["segment_wh"] + job["leg"]["return_wh"] + reserve
            )
            if leg == "home":
                assert job["sea"]["carry"] == next(
                    x["carry"]
                    for x in summary["legs"]["out"]
                    if x["seed"] == job["seed"] - 2000
                )
            e = m["integrated"]
            energy.update(
                {
                    key: e[key + "_wh"]
                    for key in (
                        "drive",
                        "solar",
                        "pump",
                        "service",
                        "lab",
                        "radio",
                        "dissipation",
                        "rejected",
                    )
                }
            )
            legs.append(
                dict(
                    seed=job["seed"],
                    terminal=m["terminal"],
                    elapsed=m["time_ms"],
                    valid=e["valid"],
                    cells=e["valid_cells"],
                    totalCells=m["total_cells"],
                    net=m["used_wh"],
                    reserveMargin=m["reserve_margin_wh"],
                    carry=m["sea"]["carry"],
                )
            )
        summary["legs"][leg] = legs
        summary[leg + "Withheld"] = [d["seed"] for d in decisions if not d["permitted"]]
    summary["energyWh"] = dict(energy)
    return summary


@execution_session()
def cross_check(out):
    """Separate the spar and controller contributions without reranking the study."""
    provenance = read(out / "provenance.json")
    sim.validate(provenance["sources"])
    setup = read(out / "setup.json")
    binary = "../../build/analysis/sailing-loop/target/release/river"
    if sim.hull_study.digest(sim.loop.CRATE / binary) != provenance["binary"]:
        raise ValueError("Use the original native binary")
    for option in trade.choices(setup["trial"]):
        if option[0] not in {"installed-longer", "intermediate-current"}:
            continue
        path = out / ("gated-" + option[0])
        if path.exists():
            raise FileExistsError(path)
        sea_trial.passage(
            out,
            binary,
            setup["batch"],
            setup["trial"],
            setup["base"],
            option,
            provenance["confirmation"],
        )


def run(out, dest):
    """Check matched seed sets and source identities before writing review files."""
    provenance = read(out / "provenance.json")
    sim.validate(provenance["sources"])
    setup = read(out / "setup.json")
    assert not provenance["hardwareAccepted"]
    groups = {}
    table = []
    paths = {}
    for f in sorted(out.glob("*.json")):
        paths[f.name] = sim.hull_study.digest(f)
        if f.stem not in setup["base"] and not f.stem.startswith("fit-"):
            continue
        names = read(f)
        seeds = provenance["training" if f.stem.startswith("fit-") else "confirmation"]
        groups[f.stem] = {}
        for name, data in names.items():
            rows = data["rows"]
            assert [r["seed"] for r in rows] == seeds
            assert trade.summary(rows) == data["summary"]
            groups[f.stem][name] = data["summary"] | dict(
                terminal=dict(Counter(r["terminal"] for r in rows))
            )
            for r in selected(rows):
                table.append(dict(course=f.stem, arm=name) | r)
    assert set(setup["base"]).issubset(groups)
    checks = out / "checks"
    adc = read(checks / "adc.json")
    dsp = {}
    for wet in (False, True):
        a = [r for r in adc["rows"] if r["case"][2:4] == [2.5, 29] and r["wet"] == wet]
        dsp["wet" if wet else "dry"] = dict(Counter(str(r["status"]) for r in a))
    ref = {
        k: dict(
            summary=v["summary"],
            tilts=[x["peak"] for x in v["rows"]],
            firstMs=[x["knock"] for x in v["rows"]],
        )
        for k, v in read(checks / "refinement.json").items()
    }
    passages = {
        f.name: combine(f, setup["batch"]["config"]["reserve"])
        for f in out.glob("gated-*")
    }
    provenance["sources"].update(
        {
            str(p.relative_to(sim.ROOT).as_posix()): sim.hull_study.digest(p)
            for p in [Path(__file__).resolve(), Path(gorge_checks.__file__).resolve()]
        }
    )
    with dest.with_suffix(".csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(table[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(table)
    result = dict(
        provenance=provenance,
        artifacts=paths,
        trial=setup["trial"],
        ranking=read(out / "ranking.json"),
        groups=groups,
        passages=passages,
        checks=ref,
        stockFirmware=dsp,
        stimulus=adc["stimulus"],
        waveformSource=adc["fixture"],
        firmwareSource=adc["source"],
        geometryCheck={
            k: v["wingM3"] for k, v in read(checks / "geometry.json").items()
        },
        checksums={
            f.name: sim.hull_study.digest(f) for f in sorted(checks.glob("*.json"))
        },
        righting={k: read(checks / (k + ".json")) for k in ["righting", "righting960"]},
    )
    sim.loop.write(dest.with_suffix(".json"), result)
    print(
        len(table),
        "screen and paired jobs",
        sum(s["n"] for g in groups.values() for s in g.values()),
        len(passages),
        "paired passage variants",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("study", type=Path)
    p.add_argument(
        "--cross", action="store_true", help="Also run the two crossed return arms once"
    )
    args = p.parse_args()
    if args.cross:
        cross_check(args.study)
    run(args.study, Path(__file__).resolve())
