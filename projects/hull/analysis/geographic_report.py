"""Audit matched geographic jobs and aggregate consequences without filtering failures."""

import argparse
import csv
from collections import Counter
import json
from pathlib import Path
from statistics import mean


def summarize(folder):
    """Verify a full cross product and return per-case and per-pilot energy and outcomes."""

    def read(name):
        return json.loads((folder / (name + ".json")).read_text())

    inputs = read("inputs")
    pilots = inputs["pilots"]
    expected = {
        (pilot, seed, guard)
        for pilot in pilots
        for seed in inputs["seeds"]
        for guard in [False, True]
    }

    def aggregate(rows):
        finished = [r for r in rows if r["success"]]
        useful = sum(r["valid"] for r in finished)
        net = sum(r["wh"] for r in rows)
        return dict(
            n=len(rows),
            safe_finish=len(finished),
            exposures=sum(not r["safe"] for r in rows),
            below_clearance=sum(r["belowClearance"] for r in rows),
            ground=sum(r["geo"]["truth"]["ground"] for r in rows),
            weeds=sum(r["geo"]["truth"]["vegetation"] for r in rows),
            collisions=sum(r["collision"] for r in rows),
            faults=Counter(r["fault"] for r in rows),
            valid_on_safe_finishes=useful,
            net_Wh_per_attempt=net / len(rows),
            gross_Wh_per_attempt=mean(r["grossWh"] for r in rows),
            wing_Wh_per_attempt=mean(r["wingWh"] for r in rows),
            net_Wh_per_useful=net / useful if useful else None,
            max_host_grant_us=max(r["host"]["max_ns"] for r in rows) / 1000,
        )

    def compare(rows):
        return {
            key: aggregate([r for r in rows if r["enabled"] == enabled])
            for key, enabled in [("legacy", False), ("guarded", True)]
        }

    all_rows = []
    cases = {}
    for name, chart in inputs["maps"].items():
        fixture = read(name)
        rows = fixture["rows"]
        actual = {(r["pilot"], r["seed"], r["enabled"]) for r in rows}
        if (
            actual != expected
            or len(rows) != len(expected)
            or any(r["geo"]["checksum"] != chart["checksum"] for r in rows)
        ):
            raise ValueError("incomplete pairing or wrong chart in " + name)
        cases[name] = dict(
            geographic_release=fixture["admission"]["permitted"], **compare(rows)
        )
        all_rows.extend(rows)
    return dict(
        configuration=inputs["configuration"],
        binary=inputs["binary"],
        runtime=inputs["runtime"],
        overall=compare(all_rows),
        cases=cases,
        pilots={p: compare([r for r in all_rows if r["pilot"] == p]) for p in pilots},
    )


def export(folder, result):
    """Flatten the audited attempts for plotting. Keep identifiers and interrupted attempts."""
    with (folder / "attempts.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = None
        for name, case in result["cases"].items():
            for attempt in json.loads((folder / (name + ".json")).read_text())["rows"]:
                geo = attempt["geo"]
                record = dict(
                    scenario=name, geographic_screen=case["geographic_release"]
                )
                record.update(
                    {k: v for k, v in attempt.items() if k not in ("geo", "host")}
                )
                record.update(geo["truth"])
                record.update(
                    {
                        k: geo[k]
                        for k in (
                            "checksum",
                            "online",
                            "stage_m",
                            "outward_wh",
                            "return_wh",
                            "reason",
                            "vetoes",
                            "plans",
                            "rejected",
                        )
                    }
                )
                record.update(attempt["host"])
                if writer is None:
                    writer = csv.DictWriter(stream, fieldnames=list(record))
                    writer.writeheader()
                writer.writerow(record)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    result = summarize(folder)
    (folder / "comparison.json").write_text(
        json.dumps(result, allow_nan=False, indent=2) + "\n"
    )
    export(folder, result)
    print(result["overall"])
