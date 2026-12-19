"""Reconcile W1 receiver candidates with the Rev B BOM and check frequency sensitivity.

Run after snapshot. The candidate substitutions are review hypotheses. The linear
transfer starts at the mux differential output, excludes clipping and does not
estimate acoustic SNR. CSV files are for comparison, never pick-and-place.
"""

import csv
import cmath
import hashlib
import json
import math
from pathlib import Path
from .snapshot import CONFIG, CAD, OUTPUT, REVISION, binary_path, sha

HERE = Path(__file__).parent
MCUS = {"C1": "STM32G431CBT6", "C2": "STM32G474CBT6"}
ARRAYS = {
    "330R": ("330R", ["R30 R31 R32 R33", "R34 R35 R36 R37"]),
    "1K": ("1k", ["R40 R41 R42 R43", "R44 R45 R46 R47"]),
    "100K": ("100k", ["R50 R51 R52 R53", "R54 R55 R56 R57"]),
    "47K": ("47k", ["R12 R13 R72 R73"]),
}
# Common LQFP48 functions, in physical pin order. GPIO names checked against
# KiCad 10 STM32G431C and STM32G474C Tx symbol families.
PINS = """VBAT PC13 PC14 PC15 PF0 PF1 PG10 PA0 PA1 PA2 PA3 PA4 PA5 PA6 PA7 PB0
PB1 PB2 VSSA VREF+ VDDA PB10 VSS VDD PB11 PB12 PB13 PB14 PB15 PA8 PA9 PA10
PA11 PA12 VSS VDD PA13 PA14 PA15 PB3 PB4 PB5 PB6 PB7 PB8 PB9 VSS VDD""".split()
ROLES = """V33 AFE_EN NC NC T0 T1 NRST MARK PGA1_IN PGA1_TEST PGA1_BIAS DAC_REF PGA2_BIAS PGA2_TEST TIM1_CH1N NC
NC NC GND VDDA VDDA NC GND V33 NC NC NC PGA2_IN NC TIM1_CH1 USART1_TX USART1_RX
TEN RUN GND V33 SWDIO SWCLK NC A0 A1 SEL B0 B1 BOOT SEL2 GND V33""".split()
INTERNAL = {
    2: "NC",
    16: "OP3_PLUS",
    17: "OP3_OUT",
    18: "OP3_MINUS",
    22: "OP4_MINUS",
    26: "OP4_OUT",
    27: "OP4_PLUS",
}


def pin_table():
    """Check unique use of each signal and required analog endpoints."""
    rows = [
        (i, p, r, INTERNAL.get(i, r))
        for i, (p, r) in enumerate(zip(PINS, ROLES, strict=True), 1)
    ]
    assert len(rows) == 48
    for col in (2, 3):
        used = [
            row[col] for row in rows if row[col] not in ("V33", "GND", "VDDA", "NC")
        ]
        assert len(used) == len(set(used))
        pins = {row[col]: row[1] for row in rows}
        assert [
            pins[k] for k in "PGA1_IN PGA2_IN PGA1_BIAS PGA2_BIAS DAC_REF".split()
        ] == ["PA1", "PB14", "PA3", "PA5", "PA4"]
        assert (
            set(
                "T0 T1 TEN RUN A0 A1 SEL B0 B1 SEL2 SWCLK SWDIO MARK USART1_RX USART1_TX TIM1_CH1 TIM1_CH1N".split()
            )
            <= pins.keys()
        )
    return rows


def reconcile():
    """Map every assembled reference to one package per candidate or an explicit removal."""
    base = {}
    with (CAD / "W1-BOM.csv").open() as f:
        for row in csv.DictReader(f):
            if row["Refs"].startswith("J"):
                continue
            refs = row["Refs"].split()
            assert len(refs) == int(row["Qty"])
            for ref in refs:
                assert ref not in base
                base[ref] = row["Value or MPN"]
    assert len(base) == 122
    drop = set(
        "R18 R19 R20 R21 R22 R23 C21 C22 C23 C24 R78 R79 R80 R81 R82 R83 C81 C82 C83 C84 U9 C76".split()
    )
    internal = drop | set("U3 C16 U5 R9 C4 C5".split())
    assert internal <= base.keys()
    groups = {}
    for part, (value, strings) in ARRAYS.items():
        for group in strings:
            names = group.split()
            assert len(names) == len(set(names)) == 4 and all(
                base[n] == value and n not in groups and n not in internal
                for n in names
            )
            for name in names:
                groups[name] = "RN" + names[0][1:] + " YC164-FR-07" + part + "L"
    rows = []
    for ref, value in base.items():
        a = groups.get(ref, ref)
        if ref == "U1":
            a = "U1 " + MCUS["C1"]
        if ref == "U3":
            a = "U3 TLV9062IDR"
        b = "U1 " + MCUS["C2"] if ref == "U1" else a
        rows.append(
            [ref, value, "" if ref in drop else a, "" if ref in internal else b]
        )
    for ref, value in [
        ("C90", "100n VDD3"),
        ("C91", "100n VREF+"),
        ("C92", "1u VREF+"),
    ]:
        rows.append(["", value, ref, ref])
    return rows


def response(f, first_mhz, pga_mhz, gain, cap_scale=1.0):
    """Return complex V/V for matched RC branches and one-pole op-amps at f Hz."""
    s = 2j * math.pi * f
    z_in = 10000 + 1 / (s * 1e-9)
    z_fb = 100000 / (1 + s * 100000 * 22e-12 * cap_scale)
    ratio = z_fb / z_in
    stage = ratio / (1 + (1 + ratio) * s / (2 * math.pi * first_mhz * 1e6))
    return stage * gain / (1 + gain * s / (2 * math.pi * pga_mhz * 1e6))


def write(name, header, rows):
    """Emit review tables with stable ordering."""
    with (HERE / name).open("w", newline="", encoding="utf8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def main():
    """Refuse a stale native snapshot, then report inventory and timing screens."""
    data = json.loads((OUTPUT / "inputs.json").read_text())
    audit = json.loads((CAD / "Checks.json").read_text())
    assert data["configuration"] == CONFIG and data["revision"] == REVISION
    assert data["driver"] == sha(HERE / "snapshot.py") and data["runtime"] == sha(
        binary_path("sysml-grpc")
    )
    for name, digest in data["sources"].items():
        assert (
            hashlib.sha256(Path(name).read_text(encoding="utf8").encode()).hexdigest()
            == digest
        ), name
    assert audit["sha256"]["W1-BOM.csv"] == sha(CAD / "W1-BOM.csv")
    t = data["outputs"]["Timing"]
    f = t["carrierHz"]
    p = data["outputs"]["Power"]
    fs = p["bytesPerShot"] / 4 / p["recordS"]
    rows = reconcile()
    write(
        "placements.csv",
        ["Rev B ref", "Original value or added bypass", "C1 package", "C2 package"],
        rows,
    )
    write("pins.csv", ["LQFP48", "ST pin", "C1", "C2"], pin_table())
    result = {
        "config": CONFIG,
        "model": data["modelHash"],
        "runtime": REVISION,
        "binary": data["runtime"],
        "bom": sha(CAD / "W1-BOM.csv"),
        "driver": sha(__file__),
        "snapshot": data["driver"],
        "timing_scale_ns_at_0.1": t["nearZeroSensitivitySecondsPerMps"] * 1e8,
    }
    ac = []
    for col, k, first in [(2, "C1", 10), (3, "C2", 13)]:
        count = len({r[col] for r in rows if r[col]})
        assert count == (82 if col == 2 else 76)
        result[k] = count
        for gain in (4, 8, 16):
            nominal = response(f, first, 13, gain)
            for test, first_bw, pga_bw, scale in [
                ("nominal", first, 13, 1),
                ("PGA 7 MHz", first, 7, 1),
                ("feedback +5%", first, 13, 1.05),
                ("feedback -5%", first, 13, 0.95),
                ("stages slow", 7 if k == "C2" else first, 7, 1),
            ]:
                h = response(f, first_bw, pga_bw, gain, scale)
                alias = response(fs - f, first_bw, pga_bw, gain, scale)
                ac.append(
                    [
                        k,
                        gain,
                        test,
                        round(abs(h), 3),
                        round(-cmath.phase(h / nominal) * 1e9 / (2 * math.pi * f), 2),
                        round(20 * math.log10(abs(alias / h)), 2),
                    ]
                )
    write(
        "linear.csv",
        [
            "Option",
            "PGA V/V",
            "One channel perturbation",
            "40 kHz V/V",
            "Extra phase delay ns",
            "960 kHz relative dB",
        ],
        ac,
    )
    for n in ["linear.csv", "placements.csv", "pins.csv"]:
        result[n] = sha(HERE / n)
    (HERE / "check.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result)


if __name__ == "__main__":
    main()
