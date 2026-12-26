"""Audit paired I1 scores and replay the borderline upwind trips at frame cadence."""

import argparse
import csv
import json
from pathlib import Path
from statistics import mean
from projects.vessel.assembly.analysis import matched
from tools.boat_analysis import sailing_loop as loop, hull_study
from tools.boat_analysis.evidence.records import validate


def review(root):
    """Write a per-arm comparison, upwind event windows and lab gate counts."""

    def read(name):
        return json.loads((root / (name + ".json")).read_text())

    source = read("provenance")
    validate(source["sources"])
    binary = loop.build()
    if hull_study.digest(loop.CRATE / binary) != source["binary"]:
        raise ValueError("Use the original release solver")
    summary = read("summary")
    table = []
    for name, stats in summary.items():
        case, arm = name.split("-", 1)
        trial = read(name)
        rows = trial["rows"]
        baseline = read(case + "-selective")
        if [r["seed"] for r in rows] != source["seeds"] or matched.aggregate(
            rows
        ) != stats:
            raise ValueError("Unpaired or changed scores " + name)
        if (
            arm != "no-traffic"
            and trial["template"]["scenario"] != baseline["template"]["scenario"]
        ):
            raise ValueError("Different scenario " + name)
        paired = [
            (x, y)
            for x, y in zip(rows, baseline["rows"], strict=True)
            if x["terminal"] == y["terminal"] == "finish"
        ]
        trips = [x["trip"] for x in rows if x["wing"]["reason"] == "stall"]
        table.append(
            dict(
                case=case,
                arm=arm,
                attempts=len(rows),
                finishes=sum(x["terminal"] == "finish" for x in rows),
                wing_stalls=len(trips),
                current_limited_at_trip=sum(x["currentLimited"] for x in trips),
                above_breakaway_at_trip=sum(
                    x["opposingNm"] > x["breakawayNm"] for x in trips
                ),
                voltage_limited_at_trip=sum(x["voltageLimited"] for x in trips),
                collisions=stats["collisions"],
                exclusions=stats["exclusions"],
                avg_seconds=stats["seconds"],
                avg_wh=stats["wh"],
                avg_drive_wh=stats.get("driveWh"),
                avg_lab_wh=stats.get("labWh"),
                avg_solar_wh=stats.get("solarWh"),
                avg_eligible=stats["eligible"],
                avg_valid=stats.get("valid"),
                paired_finishes=len(paired),
                avg_wh_difference_vs_selective=mean(
                    x["wh"] - y["wh"] for x, y in paired
                )
                if paired and arm != "H1"
                else None,
            )
        )

    def write(name, items):
        with (root / name).open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(items[0]))
            writer.writeheader()
            writer.writerows(items)

    write("comparison.csv", table)
    events = []

    def replay(key, records, trace):
        trial = read("upwind-" + key)
        jobs = [trial["template"] | dict(seed=r["seed"], trace=trace) for r in records]
        results = loop.execute(
            binary,
            dict(
                schema=1, workers=source["workers"], jobs=jobs, config=trial["config"]
            ),
        )
        if [matched.score(r) for r in results] != records:
            raise ValueError("Replay diverged")
        return results

    for i, r in enumerate(read("upwind-selective")["rows"]):
        x = r["trip"]
        if not x or (i and x["opposingNm"] > x["breakawayNm"]):
            continue
        row = replay("selective", [r], True)[0]
        t = r["wing"]["tripMs"]
        for frame in row["trace"]["frames"]:
            ms = frame["ns"] // 1000000
            if t - 700 <= ms <= t + 100:
                w = frame["worm"]
                events.append(
                    dict(
                        seed=r["seed"],
                        ms=ms,
                        trip_ms=t,
                        mode=frame["command"]["mode"],
                        angle_rad=w["angleRad"],
                        request_rad=w["requestedRad"],
                        opposing_nm=w["opposingNm"],
                        breakaway_nm=w["breakawayNm"],
                        iq_a=w["iqA"],
                        waiting_ms=w["noProgressMs"],
                    )
                )
    if events:
        write("trip-windows.csv", events)
    metrics = [
        r["metrics"]
        for r in replay("budget-low", read("upwind-budget-low")["rows"], False)
    ]
    gates = dict(
        attempts=sum(m["attempts"] for m in metrics),
        eligible=sum(m["eligible"] for m in metrics),
        settled=sum(m["survey"]["settled"] for m in metrics),
        valid=sum(m["integrated"]["valid"] for m in metrics),
    )
    print(gates)
    loop.write(
        root / "review.json",
        dict(
            gates=gates,
            driver=hull_study.digest(Path(__file__)),
            inputs={
                p.name: hull_study.digest(p)
                for p in root.glob("*.json")
                if p.name != "review.json"
            },
        ),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    review(parser.parse_args().root)
