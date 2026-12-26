"""Compare approved steering selectors at held mission and return policy.

Use only the SC01 960 mm service kit on passages. The 720 mm shoulder
installation excludes ordinary legs in storm.rs, so its one-way replay is
a separate diagnostic and earns no authorization or return marker.
"""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import json
from sysml_python import execution_session

from projects.vessel.assembly.analysis import (
    production_load as load,
    sea_trial as sea,
    integrated as sim,
    storm,
)
from . import rotating, installed
from .cartridges import SEEDS

WORK = installed.WORK.parent / "steering"
OUT = rotating.shop.S1 / "Steering-Checks.json"


def count(rows):
    """First veto counts are exclusive in native order. Dwell follows eligibility."""
    ms = [r["metrics"] for r in rows]

    def total(key):
        return sum(m[key] for m in ms)

    veto = {
        k: sum(m["first_rejection"][k] for m in ms)
        for k in ("disabled", "tilt", "vertical", "cross", "along", "deck")
    }
    if sum(veto.values()) + total("eligible") != total("attempts"):
        raise ValueError("Unexplained sample loss")
    settled = sum(m["survey"]["settled"] for m in ms)
    valid = sum(m["integrated"]["valid"] for m in ms)
    if not 0 <= valid <= settled <= total("eligible"):
        raise ValueError("Invalid sample accounting")
    return dict(
        jobs=len(rows),
        attempts=total("attempts"),
        veto=veto,
        eligible=total("eligible"),
        settled=settled,
        valid=valid,
        seconds=total("time_ms") / 1000,
        tacks=total("tacks"),
        lowReserveWh=min((m["reserve_margin_wh"] for m in ms), default=None),
        rawCells=[m["integrated"]["valid_cells"] for m in ms],
        netWh=total("used_wh"),
        driveWh=sum(m["integrated"]["drive_wh"] for m in ms),
        stalls=sum(m["worm_health"]["reason"] == "stall" for m in ms),
    )


def audited(out, tag, passage):
    """Match saved outward and return rows and charge all energy to the study."""
    folder = out / ("gated-" + tag)

    def get(name, n):
        if not n:
            return []
        rows = json.loads((folder / (name + "-results.json")).read_bytes())
        if len(rows) != n:
            raise ValueError("Stale gate result")
        return rows

    outward = get("out", passage["authorized"])
    home = get("home", passage["homeAuthorized"])
    a = {row["job"]["seed"]: row for row in outward}
    b = {row["job"]["seed"] - 2000: row for row in home}
    if (
        not set(b) <= set(a) <= set(SEEDS)
        or len(a) != len(outward)
        or len(b) != len(home)
    ):
        raise ValueError("Unmatched outbound or return")
    rows = []
    for seed in SEEDS:
        okay = (
            seed in b
            and sea.trade.safe(sea.row(a[seed]))
            and sea.trade.safe(sea.row(b[seed]))
        )
        rows.append(
            dict(
                seed=seed,
                home=okay,
                netWh=sum(t[seed]["metrics"]["used_wh"] for t in (a, b) if seed in t),
                valid=a[seed]["metrics"]["integrated"]["valid"] if okay else 0,
            )
        )
    if (
        sum(r["valid"] for r in rows) != passage["valid"]
        or abs(sum(r["netWh"] for r in rows) - passage["netWh"]) > 1e-8
    ):
        raise ValueError("Return accounting changed")
    return dict(passage=passage, telemetry=count(outward), paired=rows)


def steering(base, name):
    """Select economy, damped or adaptive control. Retain the survey state machine."""
    b = deepcopy(base)
    if (
        b["policy"] != "economy"
        or b["low_power_control"] != "adaptive"
        or not b["survey"]["mission"]
    ):
        raise ValueError("Unexpected mission pilot")
    if name == "economy":
        b.pop("low_power_control")
    elif name in ("damped", "adaptive"):
        b["low_power_control"] = name
    else:
        raise ValueError("Unknown policy")
    return b


def reef(inputs, binary, record, m):
    """Replay the smaller guarded kit without admitting a leg."""
    q, p, maps = inputs
    q = load.load(q, reef=True)
    params, selection = storm.fit(m)
    p = load.bind(
        p
        | dict(
            spanM=selection["spanM"],
            storm=storm.trial(params, "radiusM")
            | dict(verticalM=selection["verticalM"]),
        ),
        reef=True,
    )
    j = rotating.bind(sea.course(q, maps, "upwind"), reef=True, record=record)
    opt = ("reef", dict(spanM=p["spanM"]), "longer")
    jobs = [sea.trade.apply(sea.arm(j, p, "full", "selective", i), opt) for i in SEEDS]
    if any(x.get("leg") for x in jobs):
        raise ValueError("Shoulder guard")
    rows = sim.loop.execute(binary, q[1] | dict(workers=4, jobs=jobs))
    if [x["job"]["seed"] for x in rows] != SEEDS:
        raise ValueError("Unpaired reef runs")
    sim.loop.write(WORK / "reef.json", rows)
    return dict(
        credit=False,
        selection=selection,
        profile=p,
        telemetry=count(rows),
        result=sea.trade.summary([sea.row(x) for x in rows]),
    )


@execution_session()
def run():
    """Use the frozen installed analysis as baseline under identical source checks."""
    WORK.mkdir(parents=True, exist_ok=True)
    reference = rotating.shop.S1 / "Installed-Checks.json"
    datum = json.loads(reference.read_bytes())
    sim.validate(datum["sources"])
    engine = sim.loop.build()
    if (
        datum["binary"] != sim.hull_study.digest(sim.loop.CRATE / engine)
        or datum["seeds"] != SEEDS
    ):
        raise ValueError("Re-run installed comparison on the same native binary")
    record = rotating.checked()
    inputs = sea.inputs()
    source = sim.fingerprints(Path(__file__), Path(storm.__file__), reference)
    q, prof, maps = inputs
    q = load.load(q)
    batch = q[1] | dict(workers=4)
    trial = load.bind(prof | datum["installed"]["conditions"])
    if trial["installed"] != datum["installed"]["installed"]:
        raise ValueError("Installed configuration changed")
    base = rotating.bind(sea.course(q, maps, "upwind"), record=record)
    result = dict(
        accepted=False,
        runtime=datum["runtime"],
        seeds=SEEDS,
        binary=datum["binary"],
        sources=source,
        controls="Selective science survey held across all steering modes. Same gear and return release.",
        arms={},
    )
    for name, tag in (("reference", "reference"), ("adaptive", "installed")):
        result["arms"][name] = audited(installed.WORK, tag, datum[tag]["passage"])
    for name, pilot in (
        ("economy", "economy"),
        ("damped", "damped"),
        ("early", "adaptive"),
    ):
        b = steering(base, pilot)
        tuned = trial
        if name == "early":
            tuned = sea.trade.apply(dict(sea=deepcopy(trial)), ("early", {}, "early"))[
                "sea"
            ]
        option = (name, dict(spanM=trial["spanM"]), "longer")
        pass_result = sea.passage(
            WORK, engine, batch, tuned, {"upwind": b}, option, SEEDS
        )
        result["arms"][name] = audited(WORK, name, pass_result)
        sim.loop.write(WORK / "progress.json", result)
    result["early"] = dict(gustMps=tuned["gustMps"], gustTrimRad=tuned["gustTrimRad"])
    result["diagnostic"] = reef(inputs, engine, record, sim.science.science_model())
    result["commands"] = compare_commands(engine)
    sim.validate(source | datum["sources"])
    rotating.checked()
    OUT.write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n",
        encoding="utf8",
        newline="\n",
    )


def compare_commands(binary):
    """Check the actual selectors, not just the trial names, against emitted commands."""
    reference = installed.WORK / "gated-installed"
    jobs = {}
    hashes = {}
    for mode in ("adaptive", "economy", "damped", "early"):
        folder = reference if mode == "adaptive" else WORK / ("gated-" + mode)
        payload = json.loads((folder / "out-batch.json").read_bytes())
        rows = json.loads((folder / "out-results.json").read_bytes())
        expected = (
            None if mode == "economy" else ("adaptive" if mode == "early" else mode)
        )
        for j, r in zip(payload["jobs"], rows, strict=True):
            if any(
                x.get("low_power_control") != expected or not x["survey"]["mission"]
                for x in (j, r["job"])
            ):
                raise ValueError("Incorrect steering selection")
        jobs[mode] = payload
        hashes[mode] = {
            str(r["job"]["seed"]): r["metrics"]["effects"]["command_hash"] for r in rows
        }
    batch = jobs["adaptive"]
    if not batch["jobs"]:
        return dict(hashes=hashes, trace=None)
    job = batch["jobs"][0]
    result = sim.loop.execute(binary, batch | dict(jobs=[job | dict(trace=True)]))[0]
    if (
        result["metrics"]["effects"]["command_hash"]
        != hashes["adaptive"][str(job["seed"])]
    ):
        raise ValueError("Trace changed control")
    frames = result["trace"]["frames"]
    scans = [x for x in result["trace"]["received"] if x["channel"] == 4]
    valid = [x for x in scans if x["valid"] == 1]
    occupied = [x for x in valid if x["count"]]
    return dict(
        hashes=hashes,
        trace=dict(
            seed=job["seed"],
            frames=len(frames),
            scans=len(scans),
            validScans=len(valid),
            withContacts=len(occupied),
            dampedFrames=sum(f["activity"]["damped"] for f in frames),
            bypass=result["metrics"]["effects"]["bypass"],
            grants=result["metrics"]["effects"]["grants"],
        ),
    )


if __name__ == "__main__":
    run()
