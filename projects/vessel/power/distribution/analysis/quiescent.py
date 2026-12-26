"""Compare SC-01 electrical assumptions with KiCad and screen the S1 operating envelope."""

import csv
from hashlib import sha256
from itertools import product
import json
from math import isclose, sqrt, isfinite
from pathlib import Path
from xml.etree import ElementTree

from projects.vessel.assembly.analysis import solar

ROOT = Path(__file__).resolve().parents[5]
PD = ROOT / "projects/vessel/power/distribution/cad"
SERVO = ROOT / "projects/vessel/actuation/servo/cad/S1"
TMP = ROOT / "build/analysis/pd1"

PD_GROUPS = {
    "gate50Up": "R500",
    "gate50Down": "R501",
    "gate52Up": "R520",
    "gate52Down": "R521",
    "bankTop": "R2",
    "bankBottom": "R3",
    "adcTop": "R310 R316 R318 R320",
    "adcBottom": "R311 R317 R319 R321",
    "logicPull": "R502 R522",
    "drivePull": "R13",
    "clampV": "D50 D52",
    "sharedCapUF": "C534 C535",
}
S1_GROUPS = {
    "buckTop": "R1",
    "buckBottom": "R2",
    "vmTop": "R8",
    "uvTop": "R20",
    "brakeTop": "R33",
    "brakeBottom": "R34",
    "brakeFeedback": "R35",
    "gateUp": "R36",
    "gateDown": "R37",
    "dumpOhm": "R38 R39 R40 R41",
    "vmBottom": "R9",
    "uvBottom": "R21",
    "sense": "R14 R15 R16",
    "bias": "R17 R18 R19",
    "refTop": "R22",
    "refBottom": "R23",
    "shuntOhm": "R11 R12 R13",
    "localPull": "R24 R27 R29 R10",
    "localCapUF": "C20 C21",
}


def check_values(values, groups, h):
    """Reject missing references, wrong units and stale component values."""
    for key, refs in groups.items():
        for ref in refs.split():
            token = values[ref].split()[0]
            if key in ("brakeBottom", "brakeFeedback", "dumpOhm"):
                expected = {
                    "brakeBottom": "31k6",
                    "brakeFeedback": "3M9",
                    "dumpOhm": "180",
                }[key]
                if (
                    token != expected
                    or float(token.replace("M", ".").replace("k", "."))
                    * (1000 if "M" in token else 1)
                    != h[key]
                ):
                    raise ValueError((ref, token, key, h[key]))
                continue
            suffix = (
                "m" if key == "shuntOhm" else {"R": "k", "C": "u", "D": "V"}[ref[0]]
            )
            if not token.endswith(suffix) or not isclose(
                float(token[:-1]) / (1000 if suffix == "m" else 1), h[key]
            ):
                raise ValueError((ref, token, key, h[key]))


def check_export(path, parts, refs):
    """Require matching KiCad XML values in each assembly before publishing estimates."""
    native = {
        x.get("ref"): x.findtext("value")
        for x in ElementTree.parse(path).findall("components/comp")
    }
    for ref in refs:
        if parts[ref] != native[ref]:
            raise ValueError((path, ref, parts[ref], native[ref]))


def corners(h):
    """Enumerate independent resistor, offset and input bias endpoints at nominal V33.

    Four LMV339 inputs load the common reference. Bias signs are conservative.
    Return positive shunt trip in A and undervoltage in V. No thermal guarantee.
    """
    tol = h["resistorFraction"]
    values = []
    for signs in product((-1, 1), repeat=9):
        top, bot, rs, rb, shunt, vm, uv = [
            h[k] * (1 + s * tol)
            for k, s in zip(
                (
                    "refTop",
                    "refBottom",
                    "sense",
                    "bias",
                    "shuntOhm",
                    "uvTop",
                    "uvBottom",
                ),
                signs,
            )
        ]
        ref = h["v33"] * bot / (top + bot) + signs[7] * h["offsetTestV"]
        ib = signs[8] * h["biasTestUA"] / 1000
        ref += 4 * ib * top * bot / (top + bot)
        values.append(
            (
                ((ref + ib * rs * rb / (rs + rb)) * (rs + rb) - h["v33"] * rs)
                / (rb * shunt),
                (ref + ib * vm * uv / (vm + uv)) * (vm + uv) / uv,
            )
        )
    return [[min(group), max(group)] for group in zip(*values)]


def brake_screen(h, states, stop):
    """Bound ideal relay thresholds and integrate a delayed constant-power pulse.

    Charge the isolated motor link with both plate energies at their simultaneous
    shaft power. Switch a single resistor bank after each crossing. Integrate V²
    exactly between edges. No battery, other loads, D1, ESR, inductance, rotor
    energy or power-stage dynamics. Results beyond TVS onset show model failure.
    """
    limits = []
    for a, b, c, d, e in product((-1, 1), repeat=5):
        top = h["brakeTop"] * (1 + a * h["dividerTolerance"])
        bottom = h["brakeBottom"] * (1 + b * h["dividerTolerance"])
        fb = h["brakeFeedback"] * (1 + c * h["resistorFraction"])
        ref = (h["refHighV"] if d > 0 else h["refLowV"]) + d * h["referenceDriftV"]
        rise = ref * (1 + top / bottom + top / fb) + e * h["refBiasUA"] * top / 1000
        limits.append((rise, rise / (1 + top / fb)))
    (lo, hi), (off_low, off_high) = [(min(xs), max(xs)) for xs in zip(*limits)]
    power = stop["shaftW"]
    pulse = stop["plateMJ"] * 1e-3 / power
    full = states[-1]["volts"]
    r = h["bankOhm"] * (1 + h["resistorFraction"])

    def pulse_peak(cap, delay):
        from math import exp, log

        t = 0
        peak = x = full**2
        count = 0
        if power * r >= off_low**2 or hi <= off_low or full >= off_low:
            raise ValueError("No hysteretic discharge margin")
        while t < pulse:
            dt = min(pulse - t, max(0, (hi * hi - x) * cap / (2 * power)) + delay)
            x += 2 * power * dt / cap
            peak = max(peak, x)
            t += dt
            if t >= pulse:
                break
            count += 1
            dt = min(
                pulse - t,
                r * cap / 2 * log((x - power * r) / (off_low**2 - power * r)) + delay,
            )
            x = power * r + (x - power * r) * exp(-2 * dt / (r * cap))
            t += dt
        return dict(
            peakV=sqrt(peak),
            cycles=count,
            aboveComparison=sqrt(peak) >= h["standoffTestV"],
        )

    rows = []
    for nominal in (2 * h["localCapUF"], 4 * h["localCapUF"] + 2 * h["sharedCapUF"]):
        for fraction in (1, h["capFraction"]):
            cap = nominal * fraction * 1e-6
            for delay in (h["brakeTestUS"], 5 * h["brakeTestUS"]):
                rows.append(
                    dict(
                        nominalUF=nominal,
                        effectiveFraction=fraction,
                        delayUS=delay,
                        **pulse_peak(cap, delay * 1e-6),
                    )
                )
    return dict(
        riseV=[lo, hi],
        releaseV=[off_low, off_high],
        platePulseMs=pulse * 1000,
        delaySweep=rows,
    )


def main():
    """Evaluate native electronics states and export estimates with SC-01 provenance."""
    _, d, record = solar.inputs()
    model = solar.science_model()

    def read(part, keys):
        out = {
            k: float(model.eval("BlueDogScienceBudget::" + part + "." + k))
            for k in keys.split()
        }
        if not all(map(isfinite, out.values())):
            raise ValueError(part)
        return out

    h = read(
        "servoHardware",
        " ".join([*PD_GROUPS, *S1_GROUPS])
        + " v33 tripA uvV offsetV voltsPerA biasUA resistorFraction offsetTestV biasTestUA phaseLimitA commandA standbyGoalMW suppressorV servicesOffUA servicesIdleUA bankOhm riseV releaseV brakePeakW gateFraction brakeTestUS capFraction dividerTolerance refLowV refHighV refBiasUA referenceDriftV standoffTestV motorMaxV",
    )
    inputs = [
        PD / "Population.csv",
        SERVO / "JLC-BOM.csv",
        Path(__file__),
        TMP / "PD1.xml",
        TMP / "12S8P.xml",
        TMP / "S1.xml",
    ]
    with inputs[0].open() as f:
        parts = {r["Ref"]: r["Value"] for r in csv.DictReader(f)}
    with inputs[1].open() as f:
        local = {
            ref: v for v, refs, *_ in list(csv.reader(f))[1:] for ref in refs.split(",")
        }
    for items, groups, files, devices in (
        (
            parts,
            PD_GROUPS,
            inputs[3:5],
            {
                "U40": "TPS62932DRLR",
                "U41": "TPS62932DRLR",
                "U51": "REC15E-2412SZ",
                "D59": "SMBJ18A",
            },
        ),
        (
            local,
            S1_GROUPS,
            inputs[5:],
            {
                "U9": "ATL431LIBIDBZR",
                "Q1": "AO3401A",
                "U2": "DRV8313PWPR",
                "U3": "TPS560430XDBVR",
                "U4": "LMV339IPWR",
                "D1": "SMBJ18A",
            },
        ),
    ):
        check_values(items, groups, h)
        if (
            any(items[r].split()[0] != v for r, v in devices.items())
            or h["suppressorV"] != 18
        ):
            raise ValueError(devices)
        for path in files:
            check_export(path, items, " ".join(groups.values()).split() + list(devices))
    if "U50" in parts:
        raise ValueError("Unexpected upstream actuator converter")
    feedback = ["R450", "R451", "R452", "R453"]
    for path in inputs[3:5]:
        check_export(path, parts, feedback)

    def kohm(ref):
        return float(parts[ref].split()[0].replace("k", "."))

    out = [0.8 * (1 + kohm(a) / kohm(b)) for a, b in zip(feedback[::2], feedback[1::2])]
    if any(abs(v - goal) > 0.01 for v, goal in zip(out, (5, 3.3))):
        raise ValueError(out)
    for f in inputs:
        record["files"][str(f.relative_to(ROOT))] = sha256(f.read_bytes()).hexdigest()
    states = [
        read(
            part + "Feed",
            "volts brakeMA senseAndBrakeMA bankUA logicMA motorMA gateWh sleepMW standbyPairMW standbyWh enabledMW higherMW feedMW pairW remainingW localHeadroomMJ sharedHeadroomMJ",
        )
        for part in ("low", "nominal", "full")
    ]
    axes = {
        axis: read(
            axis,
            "ratio speed linePeakV challengeNm requestedA lowerEfficiencyA torqueNm reducedNm neededV2 plateMJ",
        )
        for axis in ("wingPoint", "slowWing", "referenceWing", "helmPoint")
    }
    for axis in axes.values():
        axis["neededV"] = sqrt(axis["neededV2"])
        axis["challengeWithinLimit"] = axis["requestedA"] <= h["commandA"]
        axis["lowerEfficiencyWithinLimit"] = axis["lowerEfficiencyA"] <= h["commandA"]
        axis["speedAtLowPack"] = (
            axis["neededV"] <= read("fitControl", "lowEquivalentV")["lowEquivalentV"]
        )
    trip, uv = corners(h)
    for key, expected in (
        ("driverW", states[1]["pairW"] / 2),
        ("highBiasW", (states[1]["feedMW"] + 2 * states[1]["higherMW"]) / 2000),
    ):
        if not isclose(
            float(model.eval("BlueDogScienceHull::steeringTrial." + key)), expected
        ):
            raise ValueError(key)
    stop = read(
        "stoppingScreen", "plateMJ totalUF deficitMJ idealWh shaftW captureCreditWh"
    )
    result = dict(
        days=d.days,
        buckNominalV=out,
        hardware=h,
        tripA=trip,
        uvV=uv,
        screen=states,
        axes=axes,
        stopping=stop,
        brake=brake_screen(h, states, stop),
        physicalEvidence=False,
    )
    print(json.dumps(result, indent=2))
    (TMP / "rev-d-idle.json").write_text(
        json.dumps(dict(result=result, provenance=record), indent=2)
    )


if __name__ == "__main__":
    main()
