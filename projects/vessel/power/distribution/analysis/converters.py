"""Screen H1 converter candidates against the Rev C cost roll-up and 14-day duty.

Run from the repository root with python -m projects.vessel.power.distribution.analysis.converters.
Prices are USD per part at a five-board buy. Idle cases are sensitivities,
not measured rail efficiency, mission loads or changes to the baseline.
"""

import csv
import hashlib
import json
from pathlib import Path
from projects.vessel.assembly.analysis import solar

ROOT = Path(__file__).resolve().parents[5]
CAD = Path(__file__).resolve().parent / "rev-c"
OUT = ROOT / "build/analysis/pd1/converter-screen.json"


def costs():
    """Replace only the converter basket. Retain Rev C manual labour and board costs."""
    with (CAD / "Assembly-cost.csv").open() as f:
        old = {
            (r["Assembly"], r["Cost per usable board"]): float(r["USD"])
            for r in csv.DictReader(f)
            if r["Scenario"] == "Base"
        }
    prices = {"TPS62932DRLR pair": 2 * 0.976, "REC15E-2412SZ": 27.118}
    drives = {"Direct 4S": 0, "LTC3119EFE#PBF": 23.77, "TPS552892RYQR": 7.21}
    scenarios = {}
    for name, price in drives.items():
        for case, support, feeders, joints in [
            ("lean", 10, 10, 90),
            ("base", 16, 16, 120),
            ("high", 26, 24, 160),
        ]:
            if name == "Direct 4S":
                support, feeders, joints = {
                    "lean": (5, 6, 44),
                    "base": (8, 10, 60),
                    "high": (13, 16, 84),
                }[case]
            protection = (
                {"lean": 2, "base": 6, "high": 15}[case] if name == "Direct 4S" else 0
            )
            basket = sum(prices.values()) + price + support
            burden = (
                feeders * 1.53 / 5
                + joints * 0.0016
                + (0.82 if price else 0)
                + protection
                + 0.06 * (basket - prices["REC15E-2412SZ"])
            )
            scenarios[name + " " + case] = dict(
                basket=basket,
                extraIncludingProtection=burden,
                assembled={
                    mode: round(
                        old[mode, "TOTAL"] - old[mode, "Converters"] + basket + burden,
                        2,
                    )
                    for mode in ("8S4P", "12S8P")
                },
            )
    return scenarios


def main():
    """Evaluate pinned H1 inputs and record model, price and calculation fingerprints."""
    _, d, record = solar.inputs()
    m = solar.science_model()
    pack = {
        k: float(m.eval("BlueDogScience::trialPack." + k))
        for k in ("series", "cellV", "lowVoltage", "highVoltage")
    }
    v = pack["series"] * pack["cellV"]
    hours = 24 * d.days
    lab = d.windowsPerDay * d.secondsPerWindow * d.days / 3600
    assert (
        9 <= pack["lowVoltage"] < 12 < v < pack["highVoltage"] <= 18 and 0 < lab < hours
    )
    for file in (Path(__file__), CAD / "Population.csv", CAD / "Assembly-cost.csv"):
        record["files"][file.name] = hashlib.sha256(file.read_bytes()).hexdigest()
    with (CAD / "Population.csv").open() as f:
        values = {r["Ref"]: r["Value"].split()[0] for r in csv.DictReader(f)}
    assert [values[k] for k in ("R2", "R3", "R500", "R501", "D50")] == [
        "267k",
        "10k",
        "47k",
        "4k7",
        "10V",
    ]
    # Independent cases, no switching loss attributed to an active load twice.
    assert (values["R520"], values["R521"]) == ("47k", "4k7") and "D52" not in values
    samples = {
        "direct drive converter only": 0,
        "Rev C service pair on": 2000,
        "new service pair off IC only": 4,
        "new service pair enabled nonswitching IC only": 24,
        "Rev C drive enabled unloaded": 12000,
        "ADI drive published idle proxy": 35,
        "TI drive nonswitching proxy": 760,
        "R2 + R3": 1e6 * v / 277000,
        "Q52 direct unclamped": 1e6 * v / 51700,
        "Q50 enabled ideal clamp": 1e6 * max(v / 51700, (v - 10) / 4700),
    }
    with (CAD / "S1-BOM.csv").open(encoding="utf-8-sig") as f:
        s1 = {
            ref: row[0] for row in list(csv.reader(f))[1:] for ref in row[1].split(",")
        }
    assert [s1[r] for r in ("R8", "R9", "D1", "U2", "U3")] == [
        "100k",
        "18k",
        "SMBJ16A",
        "DRV8313PWPR",
        "TPS560430XDBVR",
    ]
    record["files"]["S1-BOM"] = hashlib.sha256(
        (CAD / "S1-BOM.csv").read_bytes()
    ).hexdigest()
    screen = dict(
        direct=dict(
            adcVMmaxV=pack["highVoltage"] * 18 / 118,
            s1IdleProxy_mW=[
                3.318 * 0.613 / 0.75 + vin * 0.08
                for vin in (12, v, pack["highVoltage"])
            ],
            voltageRatioTo12AtFullPack=pack["highVoltage"] / 12,
            gateDriveBothWhAtNominal=(
                samples["Q52 direct unclamped"] + samples["Q50 enabled ideal clamp"]
            )
            * v
            * hours
            / 1e6,
        ),
        pack=pack,
        nominalV=v,
        hours=hours,
        labHours=lab,
        labPackW=d.payloadW,
        WhPerContinuousMilliamp=v * hours / 1000,
        idle={k: dict(uA=i, Wh=i * v * hours / 1e6) for k, i in samples.items()},
        labLeftOnIdleWhProxy=(hours - lab) * v * 0.007,
        driveInputAat30W90pct=30 / (pack["lowVoltage"] * 0.90),
        labInputAat15W85pct=15 / (pack["lowVoltage"] * 0.85),
        candidates=costs(),
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(dict(screen=screen, provenance=record), indent=2))
    print(json.dumps(screen, indent=2))


if __name__ == "__main__":
    main()
