"""Five-board USD planning model. Price every populated reference including through-hole completion."""

import csv
from collections import defaultdict
from circuit import OUT

DK = "https://www.digikey.com/en/products/detail/"
prices = {
    "TPS62932DRLR": (0.976, "texas-instruments/TPS62932DRLR/16186271"),
    "REC15E-2412SZ": (27.118, "recom-power/REC15E-2412SZ/9598229"),
    "STM32U575RIT6Q": (11.05, "stmicroelectronics/STM32U575RIT6Q/18085716"),
    "BQ25756ERRVR": (6.98, "texas-instruments/BQ25756ERRVR/22147138"),
    "FM25V02A": (8.75, "infineon-technologies/FM25V02A-GTR/5210536"),
    "TPS62177DQC": (2.01, "texas-instruments/TPS62177DQCT/3726994"),
    "TPS3431SDRB": (1.534, "texas-instruments/TPS3431SDRBR/9597847"),
    "TPS3808G01": (1.96, "texas-instruments/TPS3808G01DBVR/666712"),
    "AO4407A": (0.5778, "alpha-omega-semiconductor-inc/AO4407A/1855794"),
    "AOSP36326C": (0.507, "alpha-omega-semiconductor-inc/AOSP36326C/11567507"),
    "LTC4412": (3.947, "analog-devices-inc/LTC4412ES6-TRPBF/960173"),
}


def price(row, mode):
    """Return group, per-device USD and public catalogue link or explicit allowance."""
    r, v = row["Ref"], row["Value"]
    if v in prices:
        rate, link = prices[v]
        if v == "LTC4412" and mode == "12S8P":
            rate = 3.6384
        group = (
            "Converters"
            if r in {"U40", "U41", "U51"}
            else "Solar ORing"
            if v == "LTC4412"
            else "Switches"
            if r[0] == "Q"
            else "Control"
        )
        return group, rate, DK + link
    if r.startswith("J"):
        return "Headers", 0.95 if "Molex" in row["Footprint"] else 0.35, "Allowance"
    if r in ("R200", "R201"):
        return "Passives", 0.95, "Allowance"
    if r.startswith("L"):
        return (
            "Passives",
            {"L30": 0.45, "L1": 1.65, "L20": 4.5, "L40": 2.25, "L41": 2.25}[r],
            "Allowance",
        )
    if r.startswith("C"):
        return (
            "Passives",
            0.65
            if "1206" in row["Footprint"]
            else 0.13
            if "0805" in row["Footprint"]
            else 0.055,
            "Allowance",
        )
    if r.startswith("R"):
        return "Passives", 0.12 if "0.1%" in v else 0.025, "Allowance"
    if r.startswith("D"):
        return "Protection", 0.55 if "SMBJ" in v else 0.19, "Allowance"
    return {"F": ("Protection", 0.56), "Q": ("Switches", 0.095), "U": ("Control", 0.5)}[
        r[0]
    ] + ("Allowance",)


def main():
    """Write the audit trail and low/base/high scenarios. All totals divide a standalone lot by five."""
    with (OUT / "Population.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == len({r["Ref"] for r in rows}) == 286
    with (
        (OUT / "Parts-cost.csv").open("w", newline="") as f,
        (OUT / "Assembly-cost.csv").open("w", newline="") as g,
    ):
        parts = csv.writer(f)
        parts.writerow(
            ["Assembly", "Reference", "Value", "Stage", "Group", "USD each", "Basis"]
        )
        summary = csv.writer(g)
        summary.writerow(["Assembly", "Scenario", "Cost per usable board", "USD"])
        for mode, count in [("8S4P", 262), ("12S8P", 282)]:
            selected = [r for r in rows if r[mode] == "fit"]
            assert len(selected) == count
            codes = set()
            fixed = defaultdict(float)
            variable = defaultdict(float)
            smt = manual = 0
            for row in selected:
                group, rate, basis = price(row, mode)
                through = group == "Headers" or row["Ref"] == "U51"
                pins = len(row["Connections by pin number"].split())
                if through:
                    manual += pins
                else:
                    smt += pins
                    codes.add((row["Value"].split("  ")[0], row["Footprint"]))
                parts.writerow(
                    [
                        mode,
                        row["Ref"],
                        row["Value"],
                        "Local THT" if through else "SMT",
                        group,
                        rate,
                        basis,
                    ]
                )
                (variable if basis == "Allowance" else fixed)[group] += rate
            print(
                mode,
                len(codes),
                "feeders",
                smt,
                "SMT joints",
                manual,
                "manual pins",
                sum(fixed.values()),
                sum(variable.values()),
            )
            for scenario, cat, est, pcb, minutes, hour, loss in [
                ("Low", 0.90, 0.75, 7.02, 20, 30, 0.03),
                ("Base", 1, 1, 12, 30, 45, 0.06),
                ("High", 1.15, 1.5, 24, 50, 65, 0.12),
            ]:
                totals = {
                    k: fixed.get(k, 0) * cat + variable.get(k, 0) * est
                    for k in sorted(set(fixed) | set(variable))
                }
                totals["Procurement reserve"] = loss * (
                    sum(totals.values()) - prices["REC15E-2412SZ"][0] * cat
                )
                totals["Bare PCB"] = pcb
                totals["Setup, stencil, fixtures, review"] = (
                    25.56 + 8.21 + 16.42 + 0.45
                ) / 5
                totals["Feeder loading"] = len(codes) * 1.53 / 5
                totals["SMT, X-ray and packing"] = smt * 0.0016 + 4 * 0.82 + 0.503
                totals["Local THT and inspection"] = minutes * hour / 60
                total = sum(totals.values())
                for key, val in totals.items():
                    summary.writerow([mode, scenario, key, round(val, 4)])
                summary.writerow([mode, scenario, "TOTAL", round(total, 2)])
                print(scenario, round(total, 2), round(5 * total, 2))


if __name__ == "__main__":
    main()
