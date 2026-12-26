"""Compare beam angles, clearances and whole-lot spending before PCB layout."""

from pathlib import Path
import math
import csv
import json

ROOT = Path("projects/vessel/sensors/wind/cad/basis/W1E")
WORK = Path("build/analysis/ultrasonic-wind-e")


def screen():
    """Use native SI outputs. Return the candidate inputs and the list of funding cases."""
    data = json.loads((WORK / "study.json").read_text())
    t = data["outputs"]["BlueDogAnalysisUltrasonicWindW1E::Screen"]
    prior = data["outputs"]["BlueDogAnalysisUltrasonicWindW1C::Timing"]

    def mm(k):
        return t[k] * 1000

    half = mm("separationM") / 2
    tol = mm("toleranceM")
    narrow = t["narrowFullWidthDeg"] / 2
    results = []
    for gap in [23, 25, 27, mm("gapM"), mm("gapM") + mm("gapStepM")]:
        angle = math.degrees(math.atan(half / gap))
        stressed = math.degrees(math.atan((half + tol / 2) / (gap - tol)))
        results.append(
            [
                gap,
                angle,
                stressed,
                narrow - stressed,
                half - mm("tubeDiameterM") / 2 - tol,
                gap * math.tan(math.radians(t["nominalFullWidthDeg"] / 2)),
                math.sqrt(
                    1000
                    * t["soundSpeedMps"]
                    / t["carrierHz"]
                    * math.hypot(gap, half)
                    / 2
                ),
            ]
        )
    ROOT.mkdir(parents=True, exist_ok=True)
    with (ROOT / "Geometry.csv").open("w", newline="") as stream:
        csv.writer(stream).writerows(
            [
                [
                    "Gap mm",
                    "Ray deg",
                    "Ray with chord +1 and gap -1 deg",
                    "Narrow angle reserve deg",
                    "Usable post corridor radius mm",
                    "Typical cone radius at reflector mm",
                    "First Fresnel radius transverse mm",
                ],
                *results,
            ]
        )
    assert results[-2][3] > 0 and mm("postMarginM") > 0 and mm("edgeMarginM") > 0
    assert mm("tubeDiameterM") / 2 + tol + results[-2][5] > half
    assert mm("mountingCircleM") + mm("canDiameterM") + 2 * mm("seatRadialM") < mm(
        "headDiameterM"
    )
    assert prior["postRadiusM"] + t["postAllowanceM"] + t["toleranceM"] > half / 1000
    print("Nominal and stressed", results[-2])
    print(
        "Sensitivity relative to C/D",
        t["sensitivitySPerMps"] / prior["nearZeroSensitivitySecondsPerMps"],
    )
    return t


def costs(t, boards, label):
    """Charge the full minimum order even where some sealed elements stay unused."""
    shared = sum(
        json.loads((WORK / "study.json").read_text())["outputs"][
            "BlueDogAnalysisUltrasonicWindW1C::Cost"
        ]["lineUsd"][-3:]
    )
    rows = []
    for n, pcb in boards.items():
        for source, count, price, rate in [
            (
                t["element"],
                max(t["minimumBuy"], 4 * n),
                t["listingUsd"],
                t["elementImportScenario"],
            ),
            (
                t["alternative"],
                4 * n,
                t["distributor20Usd"] if n == 5 else t["distributor40Usd"],
                t["distributorImportScenario"],
            ),
        ]:
            can = price * count * (1 + rate) / n
            duty = pcb * t["pcbImportFraction"]
            before = pcb + duty + can + shared + t["freightScenarioUsd"] / n
            total = before * (1 + t["contingencyFraction"])
            maxpcb = (
                t["partsLimitUsd"] / (1 + t["contingencyFraction"])
                - shared
                - t["freightScenarioUsd"] / n
                - can
            ) / (1 + t["pcbImportFraction"])
            rows.append(
                [
                    source,
                    n,
                    count,
                    price,
                    rate,
                    can,
                    pcb,
                    duty,
                    shared,
                    t["freightScenarioUsd"] / n,
                    before,
                    total,
                    maxpcb,
                ]
            )
            print(source, n, round(total, 2), round(maxpcb, 2))
    with (ROOT / (label + ".csv")).open("w", newline="") as stream:
        csv.writer(stream).writerows(
            [
                [
                    "Source",
                    "Heads",
                    "Elements bought",
                    "USD per element",
                    "Element import scenario",
                    "Elements landed before freight each head",
                    "PCB assembled",
                    "PCB import",
                    "Other hardware",
                    "Freight",
                    "Before reserve",
                    "With reserve",
                    "PCB ceiling before duty",
                ],
                *rows,
            ]
        )
    return rows


if __name__ == "__main__":
    t = screen()
    with Path("projects/vessel/sensors/wind/cad/basis/W1D/Cost-comparison.csv").open() as stream:
        boards = {
            int(q["Qty"]): float(q["Board USD each"])
            for q in csv.DictReader(stream)
            if q["Board"] == "W1D" and int(q["Qty"]) in (5, 10)
        }
    cases = costs(t, boards, "Before-layout")
    assert any(row[-2] < t["partsLimitUsd"] for row in cases)
