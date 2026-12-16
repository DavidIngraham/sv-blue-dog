"""Attribute changes in drive demand to the W105 estimator selections.

Build the original V2 observation schedule, vary only the three selector
fields and rerun a reserved comparison after the historical experiment.
No previous result supplies live design values. An optional old result set
can independently confirm reproduction of the original paired outcomes.
"""

import argparse
from collections import Counter
import math
from pathlib import Path
from statistics import median
from time import monotonic

from sysml_python import execution_session

from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis import sailing_navigation as nav
from tools.boat_analysis import wing_feedback as wing
from tools.boat_analysis.evidence.records import digest, validate
from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import analysis_values

from . import avoidance_challenge as traffic
from . import estimation_trial as original
from . import mems_navigation as navigation

ARCHIVE = "6f4ac27c5b5f0154cf2e5f9191948c650c90b306fbe75f8f3879a1dc130128e9"
DECISIONS = (
    "unfiltered",
    "unavailable",
    "disturbance",
    "settling",
    "bypass",
    "turn",
    "steady",
)
MODES = ("sail", "tack", "jibe", "avoid", "boundary", "disabled")


def selectors(profile):
    """Resolve the ordered experimental arms from BlueDogEstimatorEffects."""
    names = profile["arms"]
    modes = {family: profile[family] for family in nav.ESTIMATORS}
    if any(
        len(values) != len(names) or set(values) - set(nav.ESTIMATORS[family])
        for family, values in modes.items()
    ):
        raise ValueError("Inconsistent estimator configuration")
    arms = {name: {k: v[i] for k, v in modes.items()} for i, name in enumerate(names)}
    if len(arms) != len(names) or len(
        {tuple(m.values()) for m in arms.values()}
    ) != len(arms):
        raise ValueError("Ambiguous estimator arms")
    return arms


def schedule(profile, workers, phase, small):
    """Preserve paired routes, signed mass/polars, policy, timing and faults."""
    first = profile[phase + "First"]
    draws = dict(zip(wing.BLOCKS, profile[phase + "Draws"], strict=True))
    if small:
        first += 2000
        draws = dict.fromkeys(draws, 1)
    binding, batch, old = original.schedule(workers, draws, first)
    if (
        binding["candidate"]["candidateId"] != profile["candidateId"]
        or batch["config"]["controlMs"] != profile["controlMs"]
    ):
        raise ValueError("Expected the bound W105 installation")
    arms = selectors(profile)
    selected = (
        list(arms)[:6]
        if phase == "historical"
        else ["reference", "combined", "guarded", "candidate"]
    )
    jobs, index = [], []
    for pair in old:
        if pair["block"] == "diagnostic":
            continue
        template = batch["jobs"][pair["reference"]]
        if template | dict(estimation_trial=True) != batch["jobs"][pair["candidate"]]:
            raise ValueError("Original schedule differs between assignments")
        names = list(selected)
        if phase == "historical" and pair["seed"] == first + 100 * wing.BLOCKS.index(
            pair["block"]
        ):
            names.append("monitor")
        ids = {}
        for name in names:
            ids[name] = len(jobs)
            jobs.append(template | dict(estimators=arms[name]))
        index.append(
            pair
            | dict(
                arms=ids,
                heading=template["scenario"]["heading"],
                stress=template["section"]["stress"],
            )
        )
    return binding, batch | dict(jobs=jobs), index


def _physical(metrics):
    """Exclude observer diagnostics only. Keep all plant, sample and power data."""
    exclude = {
        "heave",
        "heave_rmse_m",
        "forecast",
        "current",
        "contact_estimation",
        "actor_clearance_m",
        "contact_support",
        "effects",
        "duties",
    }
    return {k: v for k, v in metrics.items() if k not in exclude}


def _verify(rows, batch, index):
    """Reject incomplete control accounting, power bins or changed diagnostic trajectories."""
    wing._check_rows(rows, batch)
    unchanged = Counter()
    for r in rows:
        m = r["metrics"]
        e = m["effects"]
        d = m["duties"]
        ticks = r["host"]["ticks"]
        if (
            sum(e[k] for k in DECISIONS) != e["grants"]
            or ticks != e["grants"]
            or max(e["wing_hold"], e["helm_hold"]) > e["steady"]
            or not e["longest_avoid"] <= e["avoid"] <= e["enabled"] <= ticks
        ):
            raise ValueError("Missing control grants")
        for key, value in (
            ("elapsed_s", m["time_ms"] / 1000),
            ("wing_wh", m["power"]["wh"]["wing"]),
            ("rudder_wh", m["power"]["wh"]["rudder"]),
        ):
            values = [d[mode][key] for mode in MODES]
            if any(x < 0 for x in values) or not math.isclose(
                sum(values), value, rel_tol=1e-9, abs_tol=1e-9
            ):
                raise ValueError("Per-mode energy or time does not reconcile")
    for p in index:
        ids = p["arms"]
        for name, ref in (
            ("monitor", "reference"),
            ("current", "reference"),
            ("retained", "tracking"),
            ("candidate", "guarded"),
        ):
            if name not in ids:
                continue
            a, b = (rows[ids[k]]["metrics"] for k in (name, ref))
            if (
                _physical(a) != _physical(b)
                or a["effects"] != b["effects"]
                or a["duties"] != b["duties"]
            ):
                raise ValueError(
                    f"Diagnostic change affected commands or outcome in {p}, {name}"
                )
            unchanged[name] += 1
    return dict(unchanged)


def _archive(path, rows, index):
    """Check the recorded original arms after new runs, never use old coefficients."""
    manifest = traffic.read(path / "provenance.json", ARCHIVE)
    old = traffic.read(path / "results.json", manifest["artifacts"]["results.json"])
    matched = Counter()
    differences = []
    for p in index:
        for arm, prior in (("reference", "reference"), ("combined", "candidate")):
            i = p["arms"][arm]
            a, b = rows[i], old[p[prior]]
            expected = {k: v for k, v in b["job"].items() if k != "estimation_trial"}
            if expected != {k: v for k, v in a["job"].items() if k != "estimators"}:
                raise ValueError(f"Inputs differ from archived job {p[prior]}")
            if _physical(a["metrics"]) == _physical(b["metrics"]):
                matched[arm] += 1
            else:
                differences.append(i)
    return dict(
        manifest=ARCHIVE,
        build=manifest["build"],
        matched=dict(matched),
        changedJobs=differences,
    )


def _power(d):
    """Sum energy before normalizing by elapsed time including inactive intervals."""
    elapsed = math.fsum(m["elapsed_s"] for m in d)
    wing_wh = math.fsum(m["wing_wh"] for m in d)
    helm_wh = math.fsum(m["rudder_wh"] for m in d)
    return dict(
        seconds=elapsed,
        wingWh=wing_wh,
        rudderWh=helm_wh,
        meanW=(wing_wh + helm_wh) * 3600 / elapsed if elapsed else None,
    )


def _draw_deltas(matched, pairs, rows):
    """Retain seed-level contrasts without treating mirrors as independent."""

    def group_power(metrics):
        energy = math.fsum(
            m["power"]["wh"][k] for m in metrics for k in ("wing", "rudder")
        )
        return energy * 3600000 / sum(m["time_ms"] for m in metrics)

    grouped = {}
    for match, pair in zip(matched, pairs, strict=True):
        seed = rows[pair["candidate"]]["job"]["seed"]
        grouped.setdefault(seed, []).append(match)
    result = {}
    for seed, data in grouped.items():
        a, b = zip(*data, strict=True)
        result[str(seed)] = group_power(a) - group_power(b)
    return result


def _score(rows, index, name):
    """Compare one arm only on its exact matched route subset."""
    pairs = [
        dict(reference=p["arms"]["reference"], candidate=p["arms"][name])
        for p in index
        if name in p["arms"]
    ]
    a = [rows[p["candidate"]] for p in pairs]
    b = [rows[p["reference"]] for p in pairs]
    summary = wing._measure(a, b, pairs)
    m = [r["metrics"] for r in a]
    matched = [(r, s["metrics"]) for r, s in zip(m, b, strict=True)]
    counts = original._counts(
        [r["effects"] for r in m],
        (
            *DECISIONS,
            "grants",
            "enabled",
            "wing_hold",
            "helm_hold",
            "avoid",
            "wing_changes",
            "helm_changes",
        ),
    )
    for key in ("wing_command_rad", "helm_command_rad"):
        counts[key] = math.fsum(r["effects"][key] for r in m)
    elapsed = summary["elapsedS"]
    up = summary["upwindElapsedS"]
    duty = {mode: _power([r["duties"][mode] for r in m]) for mode in MODES}
    summary.update(
        draws=len({r["job"]["seed"] for r in a}),
        drivesW=(summary["wingWh"] + summary["rudderWh"]) * 3600 / elapsed,
        wingW=summary["wingWh"] * 3600 / elapsed,
        rudderW=summary["rudderWh"] * 3600 / elapsed,
        upwindW=(summary["upwindWingWh"] + summary["upwindRudderWh"]) * 3600 / up
        if up
        else None,
        duties=duty,
        active=_power(
            [r["duties"][mode] for r in m for mode in MODES if mode != "disabled"]
        ),
        drawDeltaW=_draw_deltas(matched, pairs, rows),
        effects=counts,
        changedCommandStreams=sum(
            x["effects"]["command_hash"] != y["effects"]["command_hash"]
            for x, y in matched
        ),
        wingRad=math.fsum(r["power"]["wing_rad"] for r in m),
        rudderRad=math.fsum(r["power"]["rudder_rad"] for r in m),
        collisions=sum(r["collision"] for r in m),
        near=sum(r["near"] for r in m),
        longerGaps=sum(x["longest_gap_ms"] > y["longest_gap_ms"] for x, y in matched),
        worseClearance=sum(
            x["min_clearance_m"] < y["min_clearance_m"]
            for x, y in matched
            if None not in (x["min_clearance_m"], y["min_clearance_m"])
        ),
        lostLocations=sum(map(len, summary["lostCellIDs"].values())),
        gainedLocations=sum(
            len(set(x["eligible_cells"]) - set(y["eligible_cells"])) for x, y in matched
        ),
        lostRetrieval=[
            p["candidate"]
            for p, (x, y) in zip(pairs, matched, strict=True)
            if x["retrieval_requests"] < y["retrieval_requests"]
        ],
        fewerSamples=sum(x["eligible"] < y["eligible"] for x, y in matched),
        heave=navigation.pool(a, "heave", ("rmse_m",)),
        navigation=navigation.pool(
            a, "navigation", ("position_rmse_m", "velocity_rmse_mps", "yaw_rmse_rad")
        ),
        contacts=original.contacts(a),
        hostMeanUs=sum(r["host"]["ticks"] * r["host"]["mean_ns"] for r in a)
        / counts["grants"]
        / 1000,
        medianPairedWh=median(x["used_wh"] - y["used_wh"] for x, y in matched),
    )
    if "forecast" in m[0]:
        summary["forecast"] = original.forecast(a)
    if "current" in m[0]:
        summary["drift"] = original.drift(a)
    return summary


def _group(rows, index):
    """Form arm totals plus a descriptive two-factor residual in mean watts."""
    arms = {
        name: _score(rows, index, name)
        for name in index[0]["arms"]
        if name != "monitor"
    }
    out = dict(arms=arms)
    if "wave" in arms:
        power = {k: x["drivesW"] for k, x in arms.items()}
        out["attributionW"] = dict(
            wave=power["wave"] - power["reference"],
            tracking=power["tracking"] - power["reference"],
            current=power["current"] - power["reference"],
            interaction=power["combined"]
            - power["wave"]
            - power["tracking"]
            + power["reference"],
        )
    return out


def _summarize(rows, index):
    out = {"all": _group(rows, index)}
    for block in wing.BLOCKS:
        pairs = [p for p in index if p["block"] == block]
        out[block] = _group(rows, pairs)
        out[block]["cases"] = {
            case: _group(rows, [p for p in pairs if p["case"] == case])
            for case in sorted({p["case"] for p in pairs})
        }
        out[block]["brackets"] = {
            name: _group(rows, [p for p in pairs if p["stress"] == flag])
            for name, flag in (("nominal", False), ("adverse", True))
        }
    monitor = [p for p in index if "monitor" in p["arms"]]
    if monitor:
        out["monitorOnly"] = {
            name: _score(rows, monitor, name) for name in ("reference", "monitor")
        }
    return out


def _repeat(batch, rows, index):
    """Compare every arm on one route per case across worker counts."""
    seen = set()
    ids = []
    for p in index:
        key = (p["block"], p["case"])
        if key not in seen:
            seen.add(key)
            ids.extend(p["arms"].values())
    workers = 1 if batch["workers"] != 1 else 2
    repeat = loop.execute(
        loop.build(),
        batch | dict(workers=workers, jobs=[batch["jobs"][i] for i in ids]),
    )
    for i, r in zip(ids, repeat, strict=True):
        if any(r[k] != rows[i][k] for k in ("job", "metrics", "trace")):
            raise ValueError(f"Repeat diverged on job {i}")
    return dict(workers=workers, matched=ids)


@execution_session()
def run(out, workers, phase, against=None, small=False):
    """Record fresh replayable jobs, diagnostic equivalence and paired outcomes."""
    if against and (phase != "historical" or small):
        raise ValueError("Only the full historical schedule can check prior output")
    sources = wing._sources() | {
        Path(p).resolve().relative_to(loop.ROOT).as_posix(): digest(p)
        for p in (__file__, nav.__file__, original.__file__, navigation.__file__)
    }
    profile = analysis_values(nav.EFFECTS)
    binding, batch, index = schedule(profile, workers, phase, small)
    profiles = {
        key: analysis_values(name)
        for key, name in (nav.TRIAL | dict(confidence_profile=nav.CONFIDENCE)).items()
    }
    start = monotonic()
    rows, build = wing._fresh(out, batch, index)
    runtime = monotonic() - start
    unchanged = _verify(rows, batch, index)
    archive = _archive(against, rows, index) if against else None
    repeat = _repeat(batch, rows, index)
    summary = _summarize(rows, index)
    loop.write(out / "summary.json", summary)
    validate(sources)
    loop.write(
        out / "provenance.json",
        dict(
            configuration=[
                wing.CANDIDATE,
                nav.EFFECTS,
                nav.MEMS,
                nav.FILTER,
                nav.HEAVE,
                *nav.TRIAL.values(),
                nav.CONFIDENCE,
            ],
            binding=binding,
            profile=profile,
            profiles=profiles,
            sources=sources,
            runtime=REVISION,
            build=build,
            phase=phase,
            small=small,
            seconds=runtime,
            repeat=repeat,
            archive=archive,
            identicalDiagnostics=unchanged,
            artifacts={p.name: traffic.sha(p) for p in out.iterdir() if p.is_file()},
        ),
    )
    print(
        out.resolve(),
        len(rows),
        "jobs",
        round(runtime, 1),
        "seconds",
        len(repeat["matched"]),
        "exact repeats",
        unchanged,
        flush=True,
    )
    for block in ("all", *wing.BLOCKS):
        for name, s in summary[block]["arms"].items():
            print(
                block,
                name,
                s["n"],
                "drive W",
                round(s["drivesW"], 4),
                "finished",
                s["terminal"].get("finish", 0),
                "lost locations",
                s["lostLocations"],
                "collisions/near",
                s["collisions"],
                s["near"],
                "new hazards",
                len(s["newHazards"]),
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", dest="out", type=Path, required=True)
    parser.add_argument("--phase", choices=("historical", "reserved"), required=True)
    parser.add_argument(
        "--against", type=Path, help="pinned previous joint study directory"
    )
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--small", action="store_true", help="development seeds only")
    run(**vars(parser.parse_args()))
