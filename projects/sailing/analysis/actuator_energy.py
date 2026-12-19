"""Reproduce the electrical and mission comparison on the selected NR-01 wing.

Run from the repository root. Write fresh artifacts in an empty output directory.
The analysis has access to the simulator's truth only after each run terminates.
"""

import argparse
from pathlib import Path

from . import predictive as paired
from .predictive import loop, traffic, upwind

SCREEN = "BlueDogActuatorEnergy::Screen"
FIRST = 2**37 + 1103771
RESERVED = 2**37 + 2403181
INDEPENDENT = 2**37 + 3859127
RESERVE_TEST = 2**37 + 5178359


def watts(ms, keys):
    """Time-weighted bus W over every run including partial missions."""
    return (
        3_600_000
        * sum(sum(m["power"]["wh"][key] for key in keys) for m in ms)
        / sum(m["time_ms"] for m in ms)
    )


def score(ids, rows, base):
    """Report electrical averages and exact per-job losses as well as totals."""
    s = paired.summarize(ids, rows, base)
    ms = [rows[i]["metrics"] for i in ids]
    ref = [base[i]["metrics"] for i in ids]
    duration = sum(m["time_ms"] for m in ms) / 1000
    s.update(
        watts={k: watts(ms, [k]) for k in ("wing", "rudder", "bus", "battery")},
        drivesW=watts(ms, ["wing", "rudder"]),
        elapsedS=duration,
        wingMovingFraction=sum(m["power"]["wing_moving_s"] for m in ms) / duration,
        wingRateLimitFraction=sum(m["power"]["at_limit_s"] for m in ms) / duration,
        peakBusW=max(m["power"]["peak_bus_w"] for m in ms),
        longerGaps=sum(
            m["longest_gap_ms"] > q["longest_gap_ms"]
            for m, q in zip(ms, ref, strict=True)
        ),
        lostCellIDs={
            str(i): sorted(set(q["eligible_cells"]) - set(m["eligible_cells"]))
            for i, m, q in zip(ids, ms, ref, strict=True)
            if set(q["eligible_cells"]) - set(m["eligible_cells"])
        },
        savedDriveWh=sum(
            a["power"]["wh"][k] - b["power"]["wh"][k]
            for a, b in zip(ref, ms, strict=True)
            for k in ("wing", "rudder")
        ),
    )
    return s


def assess(nav, traffic_scores, settings):
    """Keep each screen independent. No navigation credit for disabled drives."""
    all_cases = [nav["combined"], *traffic_scores]
    return dict(
        navigationPower=nav["combined"]["drivesW"] < settings["combinedBusW"],
        upwindPower=nav["beat"]["drivesW"] < settings["combinedBusW"],
        upwindCompletion=nav["beat"]["terminal"].get("finish", 0)
        >= settings["finishFraction"] * nav["beat"]["n"],
        locations=all(not s["lostCells"] for s in all_cases),
        traffic=all(not s["newHazards"] for s in all_cases),
    )


def cohorts(nav, dev):
    """Freeze templates, weather seeds, both tacks and both section brackets."""
    blocks = paired.groups(nav, dev)
    blocks["confirmation"] = [
        (k, j)
        for k, j in paired.draw(dev, paired.FINAL, 12)
        if k in ("crossing", "head_on", "intercept", "overtaken")
    ]
    blocks["validation"] = [
        (name, j | dict(seed=FIRST + i)) for i in range(16) for name, j in nav[:24]
    ]
    blocks["traffic"] = list(paired.draw(dev, FIRST + 100, 16))
    # Initial check of active command shaping on normal sensor transport.
    blocks["check"] = [
        (name, j | dict(seed=RESERVED + i)) for i in range(20) for name, j in nav[:24]
    ]
    latency = nav[0][1]["scenario"]["latency"]
    blocks["timely"] = [
        (name, j | dict(scenario=j["scenario"] | dict(latency=latency)))
        for name, j in paired.draw(dev, RESERVED + 100, 12)
        if name in ("crossing", "overtaken", "head_on", "drifting_debris", "intercept")
    ]
    # The first timely encounter study exposed slow returns after passing.
    # Keep its cases for regression. These next two sets use new weather draws.
    blocks["independent"] = [
        (name, j | dict(seed=INDEPENDENT + i))
        for i in range(20)
        for name, j in nav[:24]
    ]
    blocks["encounters"] = [
        (name, j | dict(scenario=j["scenario"] | dict(latency=latency)))
        for name, j in paired.draw(dev, INDEPENDENT + 100, 12)
        if name in ("crossing", "overtaken", "head_on", "drifting_debris", "intercept")
    ]
    # Reserve a final independent pair of blocks after the acquisition guard.
    for label, previous, offset in (
        ("ordinary", "independent", 0),
        ("passing", "encounters", 100),
    ):
        first = min(j["seed"] for _, j in blocks[previous])
        blocks[label] = [
            (name, j | dict(seed=RESERVE_TEST + offset + j["seed"] - first))
            for name, j in blocks[previous]
        ]
    # Use the original fault programs without taking credit for disabled motion.
    blocks["faults"] = []
    for n, j in nav[:24]:
        if n == "straight":
            for fault in ("Stuck", "Dropout", "ScanLoss", "Combined"):
                for seed in range(FIRST + 200, FIRST + 204):
                    blocks["faults"].append(
                        (
                            fault,
                            j
                            | dict(
                                seed=seed,
                                scenario=j["scenario"] | dict(fault=fault, onset=12.0),
                            ),
                        )
                    )
    return blocks


def run(folder, workers, reference=None):
    """Load current model once and compare one compiled binary on identical jobs."""
    folder.mkdir(exist_ok=False, parents=True)
    with upwind.execution_session():
        settings = upwind.analysis_values(SCREEN)
        wing = traffic.read(loop.UPWIND_WING)
        config = loop.configuration()
        if wing["config"] != config or wing["signature"] != upwind.wing.signature(
            {k: v for k, v in wing.items() if k != "signature"}
        ):
            raise ValueError("Current wing differs from recorded selection")
        upwind.validate(wing["sources"])
        nav, dev = paired.fixtures(config, wing)
    cases = cohorts(nav, dev)
    old = traffic.read(reference / "summary.json") if reference else None
    executable = loop.build()
    path = (loop.CRATE / executable).resolve()
    sources = upwind.source_hashes(
        [
            Path(__file__),
            Path(paired.__file__),
            Path(traffic.__file__),
            Path(loop.__file__),
            loop.UPWIND_WING,
            loop.CRATE / "Cargo.toml",
            loop.CRATE / "Cargo.lock",
            *sorted((loop.CRATE / "src").rglob("*.rs")),
        ]
    )
    report = dict(
        runtime=upwind.REVISION,
        binary=traffic.sha(path),
        sources=sources,
        settings=settings,
        validationFirst=FIRST,
        confirmationFirst=RESERVED,
        independentFirst=INDEPENDENT,
        reserveTestFirst=RESERVE_TEST,
        reusedReference=traffic.sha(reference / "summary.json") if reference else None,
        artifacts={},
        groups={},
        screens={},
    )

    def save(name, data):
        loop.write(folder / name, data)
        report["artifacts"][name] = traffic.sha(folder / name)

    def execute(label, jobs, n):
        batch = dict(config=config, workers=n, schema=1, jobs=jobs)
        if (
            old
            and label.endswith("-predictive")
            and label + "-batch.json" in old["artifacts"]
        ):
            key = label + "-batch.json"
            previous = traffic.read(reference / key, old["artifacts"][key])
            if previous != batch:
                raise ValueError("Reference jobs, configuration or scheduler changed")
            key = label + "-results.json"
            rows = traffic.read(reference / key, old["artifacts"][key])
        else:
            rows = loop.execute(executable, batch)
        if [r["job"] for r in rows] != jobs or traffic.sha(path) != report["binary"]:
            raise ValueError("Runner or job order changed")
        save(label + "-batch.json", batch)
        save(label + "-results.json", rows)
        return rows

    for tag in (
        "navigation",
        "validation",
        "check",
        "timely",
        "independent",
        "encounters",
        "ordinary",
        "passing",
        "faults",
        "development",
        "traffic",
        "confirmation",
        "fresh",
        "retained",
    ):
        block = cases[tag]
        jobs = [j for _, j in block]
        ids = {
            name: [i for i, (k, _) in enumerate(block) if k == name]
            for name in dict.fromkeys(k for k, _ in block)
        }
        save(tag + "-index.json", ids)
        ids["combined"] = list(range(len(jobs)))
        results = {}
        for policy in ("predictive", "economy"):
            rows = execute(
                tag + "-" + policy, [j | dict(policy=policy) for j in jobs], workers
            )
            if policy == "predictive":
                ref = rows
            results[policy] = {k: score(index, rows, ref) for k, index in ids.items()}
        report["groups"][tag] = results
        s = results["economy"]["combined"]
        print(
            tag,
            round(s["drivesW"], 4),
            s["lostCells"],
            s["hazards"],
            s["newHazards"],
            flush=True,
        )
        if tag == "validation":
            sub = [rows[i] for i in range(24)]
            original = [r["metrics"] for r in sub]
            repeat = execute("serial", [r["job"] for r in sub], 1)
            if original != [r["metrics"] for r in repeat]:
                raise ValueError("Scheduling changed results")
            fine = execute(
                "refined", [r["job"] | dict(step_ms=5) for r in sub], workers
            )
            report["repeat"] = len(repeat)
            report["refinement"] = score(range(24), fine, sub)
            report["refinement"]["terminalChanges"] = sum(
                a["terminal"] != b["metrics"]["terminal"]
                for a, b in zip(original, fine, strict=True)
            )
            report["refinement"]["eligibleChanges"] = sum(
                a["eligible"] != b["metrics"]["eligible"]
                for a, b in zip(original, fine, strict=True)
            )
        loop.write(folder / "summary.json", report)
    candidate = {k: v["economy"] for k, v in report["groups"].items()}
    for k, names in (
        ("navigation", ["development", "retained", "fresh", "confirmation"]),
        ("validation", ["traffic"]),
        ("check", ["timely"]),
        ("independent", ["encounters"]),
        ("ordinary", ["passing"]),
    ):
        scores = [candidate[name]["combined"] for name in names]
        report["screens"][k] = assess(candidate[k], scores, settings)
    for tag in ("timely", "encounters", "passing"):
        block = candidate[tag]
        report["screens"][tag] = assess(
            {"combined": block["combined"], "beat": block["intercept"]}, [], settings
        )
    report["screens"]["retrievalLosses"] = candidate["faults"]["combined"][
        "lostRequests"
    ]
    upwind.validate(sources)
    loop.write(folder / "summary.json", report)
    print(report["screens"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=loop.WORK / "energy-control")
    parser.add_argument(
        "--reference",
        type=Path,
        help="reuse the prior predictive records only on identical verified batches",
    )
    parser.add_argument("--workers", type=int, choices=range(1, 33), default=12)
    args = parser.parse_args()
    run(args.out, args.workers, args.reference)
