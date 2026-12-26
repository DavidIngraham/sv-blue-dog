"""Export verified H1 survey summaries to one CSV, including paired time-step checks."""

import argparse
import csv
import hashlib
import json
from pathlib import Path


def export(folder, output):
    """Read an intact full trial and compare refinement on exactly the same draws."""
    manifest = json.loads((folder / "provenance.json").read_text())

    def read(name):
        path = folder / name
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != manifest["artifacts"][name]:
            raise ValueError(f"Changed result {name}")
        return json.loads(raw)

    rows = []
    for name in (
        "coupled-pass",
        "swell-pass",
        "swell-fault",
        "swell-fine",
        "swell-holdout",
    ):
        for route, pilots in read(name + "-summary.json").items():
            for pilot, a in pilots.items():
                rows.append(
                    dict(
                        block=name,
                        course=route,
                        pilot=pilot,
                        **{k: v for k, v in a.items() if not isinstance(v, dict)},
                        finishes=a["terminal"].get("finish", 0),
                        perCompleteWh=a["wh"] / a["settledFull"]
                        if a["settledFull"]
                        else None,
                    )
                )

    def index(name):
        records = {}
        for r in read(name + "-results.json"):
            j = r["job"]
            label = (
                (
                    "approach"
                    if j["survey"].get("approach")
                    else "passage"
                    if j["survey"].get("beatEaseRad")
                    else "selective"
                    if j["survey"]["keepRunTrim"]
                    else "survey"
                    if j["survey"]["mission"]
                    else "heel"
                )
                if "survey" in j
                else j.get("low_power_control", "economy")
                if "flow" in j["section"]
                else "original"
            )
            key = (j["scenario"]["name"], j["seed"], label)
            if key in records:
                raise ValueError("Duplicate draw")
            records[key] = r["metrics"]
        return records

    panels = {
        block: index(block)
        for block in ("swell-pass", "coupled-pass", "swell-fine", "swell-holdout")
    }
    for row in rows:
        if row["block"] not in panels:
            continue
        matched = [
            m
            for (course, _, pilot), m in panels[row["block"]].items()
            if pilot == row["pilot"] and row["course"] in ("all", course)
        ]
        counts = [sum(i in m["survey"]["cells"] for m in matched) for i in range(6)]
        if len(matched) != row["n"] or sum(counts) != row["settledCells"]:
            raise ValueError("Incomplete section history")
        row.update({f"visits{i + 1}": v for i, v in enumerate(counts)})

    def pair_returns(block, home_block):
        base = panels[block]
        home = index(home_block)
        releases = read(home_block + "-admission.json")
        departures = read(block + "-admission.json")
        for release in releases:
            key = (release["course"], release["seed"], release["pilot"])
            prior = base[key[0], key[1] - 2000, key[2]]
            inputs = release["inputs"]
            if (
                prior["terminal"] != "finish"
                or (key in home) != release["permitted"]
                or abs(prior["reserve_margin_wh"] + inputs["reserve"] - inputs["start"])
                > 1e-7
                or inputs["now"] != prior["time_ms"]
            ):
                raise ValueError("Return does not follow the outward charge and clock")
        decisions = read("swell-fault-admission.json")
        for row in rows:
            if row["block"] == "swell-fault" and row["course"] == "all":
                row["deniedReserve"] = sum(
                    not d["permitted"]
                    and d["course"] == "reserve"
                    and d["pilot"] == row["pilot"]
                    for d in decisions
                )
                row["reserveChallenges"] = sum(
                    d["course"] == "reserve" and d["pilot"] == row["pilot"]
                    for d in decisions
                )
            if row["block"] != block:
                continue
            row["scheduled"] = sum(
                d["pilot"] == row["pilot"] and row["course"] in ("all", d["course"])
                for d in departures
            )
            row["deniedOut"] = row["scheduled"] - row["n"]
            paired = [
                (m, home.get((course, seed + 2000, pilot)))
                for (course, seed, pilot), m in base.items()
                if pilot == row["pilot"] and row["course"] in ("all", course)
            ]
            if len(paired) != row["n"]:
                raise ValueError("Missing outward leg")
            denied = sum(
                not d["permitted"]
                and d["pilot"] == row["pilot"]
                and row["course"] in ("all", d["course"])
                for d in releases
            )
            attempted = [r for _, r in paired if r is not None]
            if len(attempted) + denied != row["finishes"]:
                raise ValueError("Unmatched home leg")
            returned = [
                m
                for m, r in paired
                if r is not None
                and r["terminal"] == "finish"
                and r["reserve_margin_wh"] >= 0
            ]
            full = sum(len(m["survey"]["cells"]) == m["total_cells"] for m in returned)
            total = row["wh"] + sum(r["used_wh"] for r in attempted)
            row.update(
                tackAssists=sum(m.get("tack_assists", 0) for m, _ in paired),
                homeAssists=sum(r.get("tack_assists", 0) for r in attempted),
                turnFailures=sum(r["fault"] == "Turn" for r in attempted),
                deniedHome=denied,
                homeAttempts=len(attempted),
                returned=len(returned),
                completeReturned=full,
                combinedWh=total,
                perCompleteReturnedWh=total / full if full else None,
                minHomeMarginWh=min(
                    (r["reserve_margin_wh"] for r in attempted), default=None
                ),
            )

    if "planning.json" in manifest["artifacts"]:
        pair_returns("swell-pass", "swell-home")
    if "holdout-home-results.json" in manifest["artifacts"]:
        pair_returns("swell-holdout", "holdout-home")
        challenge = read("adverse-admission.json")
        for row in rows:
            if (
                row["block"] == "swell-pass"
                and row["pilot"] == "approach"
                and row["course"] == "all"
            ):
                row["adverseStarts"] = len(challenge)
                row["adverseDenied"] = sum(
                    not m["permitted"] and not m["inputs"]["finite"] for m in challenge
                )
    base = panels["swell-pass"]
    fine = panels["swell-fine"]
    for pilot in sorted({k[-1] for k in fine}):
        keys = [k for k in fine if k[-1] == pilot]
        for group in (base, fine):
            runs = [group[k] for k in keys]
            drive = sum(m[a]["busWh"] for m in runs for a in ("worm", "helm_drive"))
            print(
                pilot,
                len(runs),
                round(drive * 3.6e9 / sum(m["time_ms"] for m in runs), 2),
                "mW",
                sum(len(m["survey"]["cells"]) for m in runs),
                "sections",
            )
    with output.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=list(dict.fromkeys(k for row in rows for k in row))
        )
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    export(args.folder, args.output)
