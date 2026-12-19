"""Discount apparent motor savings on lost visits in a sealed water-log comparison.

Read the saved observation records only. No Rust simulation, model preparation
or parameter changes are made. Print a machine-readable audit on stdout.
"""

import argparse
import hashlib
import json
from pathlib import Path


def read_verified(folder, manifest, name):
    """Check the study's LF-normalized SHA-256 before decoding the JSON."""
    data = (folder / name).read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(data).hexdigest() != manifest["artifacts"][name]:
        raise ValueError(f"Modified water-log artifact {name}")
    return json.loads(data)


def retained(rows, profile):
    """Charge all losses and credit savings only for paired successful opportunities."""
    baseline = {
        (r["index"], r["ms"], r["variant"]): r for r in rows if r["method"] == "unaided"
    }
    methods = {r["method"] for r in rows}
    if not baseline or len(rows) != len(methods) * len(baseline):
        raise ValueError("Expected one observation per method and epoch")
    table = {}
    for method in ("paddle", "vector"):
        seen = set()
        for item in rows:
            if item["method"] != method:
                continue
            identity = item["index"], item["ms"], item["variant"]
            if identity in seen or identity not in baseline:
                raise ValueError("Unpaired epoch")
            seen.add(identity)
            a, b = baseline[identity]["decisions"], item["decisions"]
            if a.keys() != b.keys():
                raise ValueError("Unmatched navigation eligibility")
            for speed in profile["sailingMps"]:
                for fallback in ("assist", "sail"):
                    scenario = f"{item['variant']}/{method}/{speed}/{fallback}"
                    cell = table.setdefault(
                        scenario,
                        dict(planned=0, retained=0, lost=0, gained=0, saved_wh=0.0),
                    )
                    for sign in (-1, 1):
                        cell["planned"] += 1
                        k = f"{speed}/{sign}/{fallback}"
                        if not a:
                            continue
                        old, new = a[k], b[k]
                        matched = old["window"] and new["window"]
                        cell["retained"] += int(matched)
                        cell["lost"] += int(old["window"] > new["window"])
                        cell["gained"] += int(old["window"] < new["window"])
                        diff = old["motor_wh"] - new["motor_wh"]
                        cell["saved_wh"] += diff if matched else min(0.0, diff)
        if seen != baseline.keys():
            raise ValueError("Missing paired epochs")
    for scenario, cell in table.items():
        watts = (
            profile["paddlePowerW"]
            if scenario.split("/")[1] == "paddle"
            else profile["vectorPowerW"]
        )
        daily = cell["saved_wh"] * 86400 / profile["revisitS"] / cell["planned"]
        cell.update(
            saved_wh_day=daily,
            max_log_watts=daily / 24 if daily > 0 else None,
            max_hours=daily / watts if daily > 0 else None,
            net_wh={f"{h}h": daily - h * watts for h in profile["hoursOn"]},
        )
    return table


def audit(folder):
    """Preserve provenance for the secondary calculation without editing the primary study."""
    data = (folder / "provenance.json").read_bytes()
    manifest = json.loads(data)
    observations = read_verified(folder, manifest, "observations.json")
    summary = read_verified(folder, manifest, "summary.json")
    results = retained(observations, manifest["settings"])
    for scenario, cell in results.items():
        variant, method, speed, fallback = scenario.split("/")
        raw = summary["visits"][variant][method][f"{speed}/{fallback}"]
        if (
            any(cell[k] != raw[k] for k in ("lost", "gained", "planned"))
            or cell["retained"] + cell["gained"] != raw["delivered"]
            or cell["saved_wh"] / cell["planned"]
            > raw["saved_wh_per_opportunity"] + 1e-9
        ):
            raise ValueError(f"Inconsistent paired evidence for {scenario}")
    return dict(
        parent=hashlib.sha256(data).hexdigest(),
        driver=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        scenarios=results,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.folder), allow_nan=False))
