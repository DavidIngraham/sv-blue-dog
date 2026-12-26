"""Compare matched native H1 outcomes and test reserve admission independently."""

import argparse
import json
from pathlib import Path
from collections import Counter

from tools.boat_analysis.model.runtime import scalar_calculation
from tools.boat_analysis.science import science_model
from tools.boat_analysis import sailing_loop as loop, hull_study
from .steering import PILOTS, ROUTES, summarize


def compare(pairs):
    """Pair by route and draw, charging failed attempts and counting lost cells."""
    a, _ = zip(*pairs, strict=True)
    return dict(
        n=len(a),
        lessPack=sum(y["used_wh"] < x["used_wh"] for x, y in pairs),
        savedWh=sum(x["used_wh"] - y["used_wh"] for x, y in pairs),
        elapsedDeltaS=sum(y["time_ms"] - x["time_ms"] for x, y in pairs) / 1000,
        lostCells=sum(
            len(set(x["eligible_cells"]) - set(y["eligible_cells"])) for x, y in pairs
        ),
        gainedCells=sum(
            len(set(y["eligible_cells"]) - set(x["eligible_cells"])) for x, y in pairs
        ),
        terminalChanges=sum(x["terminal"] != y["terminal"] for x, y in pairs),
        maxPackDeltaWh=max(abs(x["used_wh"] - y["used_wh"]) for x, y in pairs),
        maxTimeDeltaS=max(abs(x["time_ms"] - y["time_ms"]) for x, y in pairs) / 1000,
    )


def audit(folder):
    """Read one intact run and report paired decisions without changing its files."""
    manifest = json.loads((folder / "provenance.json").read_text())
    for name, expected in manifest["artifacts"].items():
        if hull_study.digest(folder / name) != expected:
            raise ValueError("Changed artifact " + name)
    batch = json.loads((folder / "batch.json").read_text())
    rows = json.loads((folder / "results.json").read_text())
    drivers = sorted({j["h1_steering"]["driverW"] for j in batch["jobs"]})
    base = {}
    variants = {"fine": {}, "bias": {}}
    for j, row in zip(batch["jobs"], rows, strict=True):
        name = j["scenario"]["name"]
        pilot = j.get("low_power_control", "economy")
        key = (name, j["seed"], pilot)
        dest = (
            variants["fine"]
            if j["step_ms"] == 5
            else variants["bias"]
            if j["h1_steering"]["driverW"] != drivers[0]
            else base
        )
        if (
            key in dest
            or row["job"]["seed"] != j["seed"]
            or row["job"]["scenario"]["name"] != name
            or row["job"].get("low_power_control", "economy") != pilot
        ):
            raise ValueError("Missing or reordered pair")
        dest[key] = row["metrics"]
    report = {}
    for pilot in PILOTS:
        cases = [(n, s, p) for n, s, p in base if n in ROUTES and p == pilot]
        report[pilot] = {
            "paired": compare(
                [(base[n, s, "economy"], base[n, s, p]) for n, s, p in cases]
            )
        }
        for name, group in variants.items():
            pairs = [(base[k], group[k]) for k in cases if k in group]
            report[pilot][name] = compare(pairs)
            report[pilot][name]["baseW"] = summarize([a for a, b in pairs])["drivesW"]
            report[pilot][name]["variantW"] = summarize([b for a, b in pairs])[
                "drivesW"
            ]
        report[pilot]["challenges"] = dict(
            Counter(
                f"{n}/{m['terminal']}/{m['fault']}"
                for (n, s, p), m in base.items()
                if p == pilot and n not in ROUTES
            )
        )
    # Optimistic counterexample: ask for only one observed straight pass and
    # another equally expensive leg home, assuming all non-energy checks pass.
    model = science_model()
    reserve = batch["config"]["reserve"]
    for (name, seed, pilot), m in base.items():
        if name != "reserve":
            continue
        start = reserve + m["reserve_margin_wh"] + m["used_wh"]
        leg = base["straight", seed, pilot]["used_wh"]
        admit = scalar_calculation(
            model,
            "BlueDogScience::AdmitSortie",
            arguments=[True] * 6 + [start, leg, leg, reserve],
        )
        report[pilot].setdefault("admission", []).append(
            dict(
                seed=seed,
                marginWh=start - reserve,
                legWh=leg,
                permitted=admit,
                enabledS=m["dynamic_power"]["wing"]["enabled_s"],
                requestMs=m["request_ms"],
                remainingWh=m["reserve_margin_wh"],
            )
        )
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    loop.write(args.folder.with_suffix(".audit.json"), audit(args.folder))
