"""Bound steady and breakaway S1 authority under simultaneous constraints.

Read a specific locked transmission screen. Do not grant motion from these
steady-state calculations or treat static bearing loads as allowable impacts.
The direct-current voltage limit uses the same peak-equivalent convention as
the S1 drawing profile. Brake heat and power-cut behavior remain separate
native traces.
"""

from pathlib import Path
import json
import math

from .cartridges import WORK, point
from projects.vessel.assembly.analysis import production as assembly
from projects.vessel.assembly.analysis.rudder import WORK as RUDDER, digest


def authority(h, m, speed, temp, volts, eta=None, drag_factor=1):
    """Return net positive output torque in Nm after the lowest electrical limit.

    Input speed in rad/s is the final shaft rate. Voltage is the available
    line peak after PWM duty and board limits. At zero speed the most loaded
    phase sees the peak continuously. Compare that RMS bound separately from
    the brief native breakaway pulse.
    """
    if (
        not m.get("planetary")
        or min(volts, speed, drag_factor) < 0
        or not all(math.isfinite(k) for k in (speed, temp, volts, drag_factor))
    ):
        raise ValueError("Invalid drive, temperature or load")
    ratio = m["ratio"]
    rotor = speed * ratio
    rpm = rotor * 30 / math.pi
    efficiency = m["pregearEfficiency"] if eta is None else eta
    if not 0 < efficiency <= 1:
        raise ValueError("Invalid stage efficiency")
    if speed == 0:
        efficiency *= m["planetary"]["startFactor"]
    ripple = h["rippleA"]
    rms = math.sqrt(max(0, (h["ratedA"] ** 2 - ripple**2) * (2 if speed else 1)))
    r = (
        h["phaseOhm"] * (1 + h["copperPerK"] * (temp - 25))
        + h["hotFetOhm"]
        + h["shuntOhm"]
    )
    emf = 2 * h["kt"] * rotor / 3
    x = h["polePairs"] * h["phaseH"] * rotor
    a = r * r + x * x
    disc = (r * emf) ** 2 - a * (emf**2 - (volts / h["lineFactor"]) ** 2)
    electric = max(0, (math.sqrt(max(0, disc)) - r * emf) / a)
    demand = point(h, m, 0, speed, temp, efficiency)
    limits = dict(
        voltage=electric,
        thermal=demand["commandLimitA"],
        phase=h["phaseLimitA"] - ripple,
        rms=rms,
        sample=h["sampleTripA"],
        governor=m["ratingNm"] / (ratio * efficiency * h["kt"]),
    )
    if rpm > h["speedRPM"]:
        limits["overspeed"] = 0
    limit = min(limits, key=limits.get)
    amps = max(0, limits[limit])
    reflected = (
        drag_factor
        * ratio
        * efficiency
        * (m["motorDragNm"] + m["motorViscousNmPerRadS"] * rotor)
    )
    net = (
        amps * ratio * efficiency * h["kt"]
        - reflected
        - m["frictionNm"]
        - m.get("sealNm", 0)
    )
    return dict(
        netNm=max(0, net), limit=limit, peakA=amps, reflectedNm=reflected, rpm=rpm
    )


def power(h, m):
    """Isolate motor losses, lower efficiency, low rail and warmer winding."""
    rate = m["loadedRateRadS"]
    result = {}
    for temp in (25, 50, 55, 60):
        for bus in ("low", "full"):
            result[f"{temp}-{bus}"] = [
                authority(h, m, k * rate, temp, h[bus + "EquivalentV"])
                for k in (0, 0.5, 1)
            ]
    # These values are interpolation-free lower bounds on a feasible
    # schedule grid. They are not necessarily contiguous at zero speed.
    challenge = 1 if m["ratingNm"] > 1 else 0.4
    for temp in (25, 55):
        for bus in ("low", "full"):
            rates = [rate * k / 200 for k in range(201)]
            cases = [
                v
                for v in rates
                if authority(h, m, v, temp, h[bus + "EquivalentV"])["netNm"]
                >= challenge
            ]
            result[f"{temp}-{bus}-schedule"] = {
                "loadNm": challenge,
                "maxRadS": max(cases, default=None),
                "start": 0 in cases,
            }
    result["lossFactor_0_1_2"] = [
        authority(h, m, rate, 25, h["fullEquivalentV"], drag_factor=f)["netNm"]
        for f in (0, 1, 2)
    ]
    result["etaFloor"] = [
        authority(h, m, k * rate, 25, h["fullEquivalentV"], eta=h["lowerEfficiency"])[
            "netNm"
        ]
        for k in (0, 0.5, 1)
    ]
    result["atChallenge"] = point(h, m, m["ratingNm"], rate, 25, m["pregearEfficiency"])
    return result


def gear(p, case, policy):
    """Scalar upper reaction adding gear normal adversarially at both supports."""
    a = math.radians(p["pressureDeg"])
    wheel, pinion = [
        p["moduleMm"] * p[key] / 2 for key in ("wheelTeeth", "pinionTeeth")
    ]
    lower = p["lowerBearingZ"] * 1000
    upper = p["upperBearingZ"] * 1000
    # Pitch plane at z=76 is midway through the face at z=72.
    ratio = (72 + p["faceMm"] / 2 - lower) / (upper - lower)
    t = abs(case["torqueNm"])
    ft = t * 1000 / wheel
    fn = ft / math.cos(a)
    if "driveMeshN" in case:
        if not math.isclose(fn, case["driveMeshN"], rel_tol=0.0001):
            raise ValueError("FE mesh load differs from gear profile")
        top, bottom = case["upperEnvelopeN"], case["lowerEnvelopeN"]
    else:
        top = abs(case["upperN"]) + fn * ratio
        bottom = abs(case["lowerN"]) + fn * (1 - ratio)
    path = sum(
        math.sqrt((r + p["moduleMm"]) ** 2 - (r * math.cos(a)) ** 2) - r * math.sin(a)
        for r in (pinion, wheel)
    )
    contact = path / (math.pi * p["moduleMm"] * math.cos(a))

    # Simplified constant-section cantilever and steel/aluminium Hertz line
    # contact. Neither covers misalignment, dynamic mesh or surface treatment.
    def stress(radius):
        base = radius * math.cos(a)
        root = max(base, radius - 1.25 * p["moduleMm"])
        alpha = math.acos(base / root)
        angle = (
            math.pi * p["moduleMm"] / (4 * radius)
            + math.tan(a)
            - a
            - math.tan(alpha)
            + alpha
        )
        width = 2 * root * math.sin(angle) - 0.05
        return 6 * ft * 2.25 * p["moduleMm"] / (p["faceMm"] * width**2)

    E = 1 / ((1 - 0.33**2) / 71000 + (1 - 0.3**2) / 210000)
    r = math.sin(a) / (1 / wheel + 1 / pinion)
    pressure = math.sqrt(fn * E / (math.pi * p["faceMm"] * r))
    return dict(
        torqueNm=t,
        ftN=ft,
        fnN=fn,
        upperN=top,
        lowerN=bottom,
        upperStaticRatio=9300 / top,
        lowerStaticRatio=3650 / bottom,
        contactRatio=contact,
        hertzMPa=pressure,
        rollerNm=t * pinion / wheel,
        rootStressMPa=[stress(r) for r in (pinion, wheel)],
        wheelJointRequiredMPa=policy["brittleRatio"]
        * t
        * 1000
        / (2 * math.pi * 20**2 * p["faceMm"]),
    )


def shaft(r):
    """Screen the shorter journal spacing under the same overhung pressure load."""
    s = r["inputs"]
    c = max(
        (row for row in r["support"] if row["boreMm"] == 0),
        key=lambda row: row["forceN"],
    )
    D = s["stockDiameterMm"]
    EI = 193000 * math.pi * D**4 / 64
    L = s["upperJournalMm"] - s["lowerJournalMm"]
    a = s["lowerJournalMm"] - s["bladeTop"] + s["span"] / 2

    def delta(x):
        return c["forceN"] * x * (2 * a * L + 3 * a * x - x * x) / (6 * EI)

    return c | dict(
        centerDeflectionMm=delta(a),
        wetLipDeflectionMm=delta(s["lowerJournalMm"] + 97.5),
        clampNormalRequiredN=c["torqueNm"] * 1000 / (0.1 * D / 2),
    )


def compile_report():
    """Capture raw provenance with concise gate, matched duty and support comparisons."""
    files = {
        name: WORK / (name + ".json")
        for name in (
            "provenance",
            "profiles",
            "summary",
            "duties",
            "proposed-Hatchery sets",
        )
    }
    files.update(
        rudder=RUDDER / "study.json",
        mechanical=assembly.S1 / "Mechanical-Checks.json",
        fe=assembly.OUT / "structural.json",
    )
    d = {k: json.loads(file.read_bytes()) for k, file in files.items()}
    m = d["mechanical"]["inputs"]
    for axis in ("wing", "helm"):
        if m[axis + "Ratio"] != d["profiles"]["proposed-" + axis]["worm"]["ratio"]:
            raise ValueError("Different assembly and motion study")
    names = ["control-wing", "proposed-wing", "proposed-helm", "direct68", "slower228"]
    h = d["provenance"]["profile"]
    points = {name: power(h, d["profiles"][name]["worm"]) for name in names}
    body = {
        key: {
            name: gear(m, case, d["rudder"]["config"])
            for name, case in rig.items()
            if name.endswith("lower")
        }
        for key, rig in d["fe"]["rigs"].items()
    }
    duties = {}
    for name, v in d["duties"].items():
        duties[name] = {
            k: {
                field: r[field]
                for field in (
                    "tripped",
                    "meanW",
                    "peakErrorRad",
                    "endAngleRad",
                    "peakA",
                    "peakC",
                    "peakLoadNm",
                    "shortS",
                )
            }
            for k, r in v["runs"].items()
        }
        duties[name]["governedBreakawayNm"] = v["dyno"]["governedBreakawayNm"]
    trips = [
        dict(seed=r["seed"], ms=r["wing"]["tripMs"], sample=r["trip"])
        for r in d["proposed-Hatchery sets"]
        if r["trip"]
    ]
    result = dict(
        provenance=d["provenance"],
        inputDigests={k: digest(p) for k, p in files.items()},
        script=digest(Path(__file__)),
        rateOrder=["static", "half", "full"],
        steady=points,
        duties=duties,
        gear=body,
        rudder=shaft(d["rudder"]),
        missions=d["summary"],
        trips=trips,
        modelLimits=[
            "Held mass comparison. No hydro or measured credit.",
            "LargerMotor drag/inertia and heat capacity proxy.",
            "Nominal contact and cantilever stress estimates only. No fatigue or impact rating.",
        ],
    )
    (assembly.S1 / "Drive-Checks.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n",
        encoding="utf8",
        newline="\n",
    )


if __name__ == "__main__":
    compile_report()
