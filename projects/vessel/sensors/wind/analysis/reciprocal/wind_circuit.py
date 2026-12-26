"""W1 Wind C pin contracts and front-side placements, in mm from NW of profile.

The KiCad builder and independent netlist audit consume this design. A dash is
an explicit no-connect. Order is physical pin number including exposed pads.
"""

from dataclasses import dataclass
from pathlib import Path
import csv
import json
import hashlib
import uuid

DEST = Path("projects/vessel/sensors/wind/cad/W1C")
WORK = Path("build/analysis/ultrasonic-wind-c")
PROJECT = "W1C_Wind"


def uid(key):
    """Use common, stable identifiers for schematic and PCB instances."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, PROJECT + "/" + key))


@dataclass
class Part:
    """The local footprint, pin contract, placement and bench role of one item."""

    ref: str
    value: str
    land: str
    nets: list
    pins: list
    types: list
    x: float
    y: float
    angle: float
    role: str

    @property
    def footprint(self):
        """Return the project-local library footprint name."""
        return self.land.split(":")[-1]


def design():
    """Build the ordered electrical definition from the native W1 study export."""
    study = json.loads((WORK / "study.json").read_text())
    for p, digest in study["sourceHashes"].items():
        if (
            hashlib.sha256(Path(p).read_text(encoding="utf-8").encode()).hexdigest()
            != digest
        ):
            raise ValueError("Stale model projection: " + p)
    timing = study["outputs"]["BlueDogAnalysisUltrasonicWindW1C::Timing"]
    assert timing["pcbDiameterM"] == 0.06, (
        "Revisit placement and circular routing boundary"
    )
    _, mcu, driver, mux, amp, ldo, gate, *_ = study["outputs"][
        "BlueDogAnalysisUltrasonicWindW1C::Cost"
    ]["partNumbers"]
    parts = {}

    def add(r, v, land, n, x, y, a=0, pins="", types="", role=""):
        assert r not in parts
        nets = n.split()
        names = pins.split() if pins else ["~"] * len(nets)
        kinds = (
            [
                dict(
                    i="input",
                    o="output",
                    b="bidirectional",
                    p="passive",
                    s="power_in",
                    v="power_out",
                    t="tri_state",
                )[c]
                for c in types.replace(" ", "")
            ]
            if types
            else ["passive"] * len(nets)
        )
        assert len(nets) == len(names) == len(kinds), (r, nets, names, kinds)
        parts[r] = Part(r, v, land, nets, names, kinds, x, y, a, role)

    def sm(r, v, n, x, y, a=0, size="0603", role=""):
        if size == "0402":
            size = "0603"
        prefix = "Resistor" if r[0] == "R" else "Capacitor"
        metric = {"0402": "1005", "0603": "1608", "0805": "2012"}[size]
        add(r, v, f"{prefix}_SMD:{r[0]}_{size}_{metric}Metric", n, x, y, a, role=role)

    def tp(i, n, x, y, role):
        add(f"TP{i}", n, "Probe", n, x, y, role=role)

    with (Path(__file__).with_name("pins.csv")).open() as pin_file:
        rows = list(csv.DictReader(pin_file))
    assert [int(row["LQFP48"]) for row in rows] == list(range(1, 49))
    rename = dict(
        NC="-",
        TIM1_CH1N="PWMB",
        TIM1_CH1="PWMA",
        USART1_TX="TXD",
        USART1_RX="RXD",
        PGA1_IN="G1",
        PGA2_IN="G12",
        DAC_REF="REF",
        PGA1_BIAS="REF",
        PGA2_BIAS="REF",
    )
    signals = [row["C1"] for row in rows]
    add(
        "U1",
        mcu,
        "Package_QFP:LQFP-48_7x7mm_P0.5mm",
        " ".join(rename.get(n, n) for n in signals),
        41,
        18,
        0,
        " ".join(row["ST pin"] for row in rows),
        "sobb oobo ioio ioob bbss sbss bbbi booi ooss bibo oooo ioss",
        "Dual ADC and internal PGAs, DAC reference, timer, UART, SWD",
    )
    add(
        "U2",
        mux,
        "Package_SO:TSSOP-16_4.4x5mm_P0.65mm",
        "A0 SEL - A_A C_A B_A D_A MUX_A MUX_B D_B B_B C_B A_B V5 GND A1",
        21.3,
        17,
        0,
        "A0 EN NC S1A S2A S3A S4A DA DB S4B S3B S2B S1B VDD GND A1",
        "iip pppp pp pppp ssi",
        "Two-pole selector, EN high",
    )
    add(
        "U3",
        amp,
        "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
        "G1 MINUS PLUS GND PLUS2 MINUS2 G12 AV33",
        25,
        35,
        0,
        "OUT1 IN1- IN1+ V- IN2+ IN2- OUT2 V+",
        "oiisiios",
        "Dual differential first stage",
    )
    add(
        "U4",
        ldo,
        "Package_TO_SOT_SMD:SOT-23-5",
        "V5 GND V5 - V33",
        32.8,
        36.5,
        0,
        "IN GND EN NC OUT",
        "ssipv",
        "Logic LDO",
    )
    add(
        "U5",
        gate,
        "Package_TO_SOT_SMD:SOT-363_SC-70-6",
        "AIN GND AFE_EN - AV33 AV33",
        32.8,
        29.6,
        0,
        "IN GND ON NC QOD OUT",
        "ssippv",
        "Switched analog supply, QOD tied to OUT",
    )
    add(
        "J1",
        "PIGTAIL",
        "Harness",
        "VIN GND UART_TX UART_RX",
        37.8,
        40,
        0,
        "5V GND TX RX",
        "vvpo",
        "To dry harness, logic at 3.3 V",
    )
    for i, (n, x, y) in enumerate(
        [("VIN V5", 34.4, 43.5), ("V5 VM", 14, 41), ("V33 AIN", 32.7, 26.0)], 1
    ):
        sm(
            "R" + str(i),
            "0R",
            n,
            x,
            y,
            180 if i < 3 else 0,
            "0805",
            ["Whole head", "Bridge VM only", "AFE incl. switch"][i - 1],
        )
    for i, (v, n, x, y, a) in enumerate(
        [
            ("100R", "TXD UART_TX", 38.2, 37.1, 0),
            ("1k", "UART_RX RXD", 38.2, 35.5, 180),
            ("100k", "BOOT GND", 33.75, 13.7, 0),
            ("0R", "V33 VDDA", 25.4, 22.9, 0),
            ("100k", "SEL GND", 16, 13.8, 0),
            ("100k", "AFE_EN GND", 30.7, 31.1, 90),
            ("1M", "V5 VB", 18.5, 11.8, 0),
            ("1M", "VB GND", 21.8, 11.8, 0),
            ("47k", "MUX_A VB", 16.7, 21.5, 0),
            ("47k", "MUX_B VB", 25.8, 21.4, 0),
            ("10k", "CA MINUS", 14.2, 24.7, 0),
            ("10k", "CB PLUS", 14.2, 26.4, 0),
            ("100k", "MINUS G1", 17.1, 28.5, 90),
            ("100k", "PLUS REF", 16.8, 31.5, 90),
            ("47R", "PWMA DRIVE_A", 38.9, 21.5, 0),
            ("47R", "PWMB DRIVE_B", 36.3, 23.4, 0),
        ],
        4,
    ):
        sm(
            "R" + str(i if i < 18 else i + 6),
            v,
            n,
            x,
            y,
            a,
            "0402" if i in [6, 7, 8, 9, 12, 13, 16, 17, 19, 24, 25] else "0603",
            "0.1% matched ratios" if 14 <= i <= 17 else "",
        )
    for i, (v, n, x, y, a, size) in enumerate(
        [
            ("4u7", "V5", 29.9, 36.9, 90, 6),
            ("4u7", "V33", 35.6, 36.3, 90, 6),
            ("10u", "VM", 14, 39, 0, 8),
            ("1u", "AIN", 30.1, 28.9, -90, 4),
            ("1u", "AV33", 35.3, 29.4, -90, 4),
            ("100n", "V33", 30.9, 14, 90, 4),
            ("100n", "V33", 37.8, 20.15, 0, 4),
            ("4u7", "V33", 40.3, 15.9, 90, 6),
            ("100n", "NRST", 36.7, 12.8, 0, 4),
            ("10n", "VDDA", 28.0, 20, 0, 4),
            ("1u", "VDDA", 28.0, 21.3, 0, 4),
            ("10p", "XI", 26.7, 15.4, 180, 4),
            ("10p", "XO", 26.7, 18.3, 180, 4),
            ("100n", "V5", 25.9, 16.8, 90, 4),
            ("100n", "VB", 21, 21.2, 0, 4),
            ("100n", "AV33", 17, 32.8, 90, 4),
            ("1n", "MUX_A CA", 16.6, 23.2, 0, 6),
            ("1n", "MUX_B CB", 20, 23.2, 0, 6),
            ("22p", "MINUS G1", 15.9, 28.5, 90, 4),
            ("22p", "PLUS REF", 15.6, 31.5, 90, 4),
        ],
        1,
    ):
        sm(
            "C" + str(i),
            v,
            n if " " in n else n + " GND",
            x,
            y,
            a,
            {4: "0402", 6: "0603", 8: "0805"}[size],
        )
    for i, (n, x, y) in enumerate([("MINUS", 13, 21.8), ("PLUS", 11.9, 28.6)], 9):
        add(
            "D" + str(i),
            "BAS70-04",
            "Package_TO_SOT_SMD:SOT-23",
            "GND AV33 " + n,
            x,
            y,
            0,
            "A1 K2 K1_A2",
            role="Amplifier rail clamp",
        )

    for index, ch in enumerate("ACBD"):
        rot = (1, 2, 3, 0)[index]

        def loc(x, y, a=0):
            for _ in range(rot):
                x, y = 50 - y, x
            return x + 5, y + 5, a - 90 * rot

        add(
            "J" + str(index + 2),
            ch + " PIEZO",
            "Pair",
            f"{ch}_P {ch}_M",
            *loc(-2.0, 25),
            "P M",
            role="Isolated flying leads, P is square",
        )
        for j, (suffix, tag, side) in enumerate([("P", "A", -1), ("M", "B", 1)]):
            k = 2 * index + j
            sm(
                f"R{30 + k}",
                "%gR" % timing["driveResistanceOhm"],
                f"{ch}_{j + 1} {ch}_{suffix}",
                *loc(1.5, 25 + side * 0.85, 180),
                role="Lift both to isolate TX selector",
            )
            sm(
                f"R{40 + k}",
                "1k",
                f"{ch}_{suffix} {ch}_{tag}",
                *loc(-0.4, 25 + side * 4.5, 0),
                role="Lift both to isolate receive tap",
            )
            sm(
                f"R{50 + k}",
                "100k",
                f"{ch}_{tag} VB",
                *loc(5.2, 25 + side * 8.0, 0),
                "0402",
                "Common bias",
            )
            add(
                f"D{1 + k}",
                "BAS70-04",
                "Package_TO_SOT_SMD:SOT-23",
                f"GND V5 {ch}_{tag}",
                *loc(4.2, 25 + side * 5.2),
                "A1 K2 K1_A2",
                role=ch + " mux rail clamp",
            )
            tp(
                21 + k,
                ch + "_" + tag,
                *loc(1.3, 25 + side * 7.2)[:2],
                ch + " protected " + tag,
            )
        tp(30 + index, "GND", *loc(4.5, 27.3)[:2], ch + " return")

    for i, (n, x, y, role) in enumerate(
        [
            ("VIN", 36.8, 43.1, "R1 source"),
            ("V5", 31.8, 44.3, "R1 load / R2 source"),
            ("VM", 14.9, 43, "R2 load"),
            ("V33", 30.1, 26.6, "R3 source / SWD VTref"),
            ("AIN", 35.3, 26.6, "R3 load"),
            ("AV33", 35.8, 31.6, "Gated analog"),
            ("GND", 12.5, 43, "Power return"),
            ("GND", 32.7, 32.4, "Analog return"),
            ("MUX_A", 18.4, 20.9, "Selected P"),
            ("MUX_B", 23.75, 20.9, "Selected M"),
            ("GND", 21.8, 23.5, "Mux return"),
            ("G1", 18, 25.4, "Difference output"),
            ("G1", 33, 19, "PGA input"),
            ("REF", 32, 21, "DAC reference"),
            ("PGA1_TEST", 33, 17, "External mode only"),
            ("GND", 26.6, 24.3, "ADC return"),
            ("MARK", 36.9, 24.5, "PA0 shot marker"),
            ("DRIVE_A", 35.6, 21.9, "PWM bus A"),
            ("DRIVE_B", 36.9, 26.4, "PWM bus B"),
            ("VB", 15, 19.3, "Floating piezo bias"),
        ],
        1,
    ):
        tp(i, n, x, y, role)
    for i, n in enumerate(["GND", "SWCLK", "SWDIO", "NRST", "V33"]):
        tp(34 + i, n, 31.9 + i * 2.2, 10.2, "SWD " + n)
    # Reuse the first filter network for a physically independent second chain.
    from dataclasses import replace

    for r in ["C12", "C13"]:
        del parts[r]

    add(
        "U6",
        driver,
        "Package_SON:Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm",
        "VM TXP TXM GND DRIVE_B DRIVE_A RUN V33 GND",
        21,
        11,
        180,
        "VM OUT1 OUT2 GND IN2 IN1 nSLEEP VCC EP",
        "sttsiiiss",
        "Shared bridge",
    )
    parts["U7"] = replace(
        parts["U2"],
        ref="U7",
        x=29,
        y=15,
        nets="T0 TEN - A_1 C_1 B_1 D_1 TXP TXM D_2 B_2 C_2 A_2 V5 GND T1".split(),
        role="Shared drive selector",
    )
    for i, (n, x, y) in enumerate([("VM", 20, 9), ("V33", 23, 10), ("V5", 33, 15)], 30):
        sm(f"C{i}", "100n", n + " GND", x, y, size="0402")
    for i, n in enumerate(["RUN", "TEN", "SEL2", "DRIVE_A", "DRIVE_B"], 60):
        sm(f"R{i}", "47k", n + " GND", 24 + (i - 60) * 2.6, 20, size="0402")
    for i, n in enumerate(["TXP", "TXM"], 47):
        tp(i, n, 24, 12 + (i - 47) * 2, "Shared differential drive")
    for r2, r in SECOND.items():
        if r in ("U3", "C16"):
            continue
        q = parts[r]
        dx, dy = (
            (20, 9)
            if r in ("U2", "C14", "R12", "R13", "TP9", "TP10", "TP11")
            else (16, 7)
        )
        parts[r2] = replace(
            q,
            ref=r2,
            nets=[alternate(n) for n in q.nets],
            x=q.x + dx,
            y=q.y + dy,
            value=alternate(q.value) if r.startswith("TP") else q.value,
        )
    sm("C90", "100n", "V33 GND", 38, 10, 180)
    sm("C91", "100n", "VDDA GND", 40, 26)
    sm("C92", "1u", "VDDA GND", 40, 28)
    for name, (members, x, y, angle, mpn) in ARRAYS.items():
        resistors = [parts.pop(r) for r in members]
        assert len({q.value for q in resistors}) == 1
        nets = [q.nets[0] for q in resistors] + [q.nets[1] for q in reversed(resistors)]
        add(
            name,
            resistors[0].value,
            "Resistor_SMD:R_Array_Convex_4x0603",
            " ".join(nets),
            x,
            y,
            angle,
            role="YC164-FR-07" + mpn + "L",
        )
    positions = {
        "J1": (47.8, 45.8),
        "J4": (30, 57.05),
        "U2": (16, 23),
        "U8": (40, 34),
        "U4": (43, 42),
        "U5": (35, 40),
        "C1": (40, 42),
        "C2": (46, 42),
        "C3": (18, 10),
        "C4": (32, 40),
        "C5": (38, 40),
        "C6": (44, 26),
        "C7": (49, 15),
        "C8": (37, 8),
        "C9": (33, 18),
        "C10": (42, 26),
        "C11": (42, 28),
        "C14": (21, 21),
        "C15": (21, 24),
        "C16": (28, 31),
        "C74": (45, 32),
        "R1": (43, 48),
        "R2": (15, 12),
        "R3": (35, 43),
        "R4": (49, 39),
        "R5": (49, 41),
        "R6": (40, 9),
        "R7": (44, 28),
        "R8": (12, 18),
        "R9": (33, 42),
        "R10": (23, 22),
        "R11": (23, 24),
        "R24": (50, 19),
        "R25": (37, 26),
        "D9": (17, 34),
        "D10": (17, 38),
        "D11": (34, 33),
        "D12": (34, 37),
        "R14": (19, 34),
        "R15": (19, 37),
        "R16": (21, 32),
        "R17": (21, 39),
        "C17": (15, 29),
        "C18": (19, 29),
        "C19": (21, 30),
        "C20": (21, 41),
        "R74": (31, 34),
        "R75": (31, 37),
        "R76": (30, 32),
        "R77": (30, 39),
        "C77": (35, 29),
        "C78": (38, 38),
        "C79": (30, 30),
        "C80": (30, 41),
        "TP1": (46, 49),
        "TP2": (40, 49),
        "TP3": (14, 14),
        "TP4": (34, 46),
        "TP5": (36, 46),
        "TP6": (38, 43),
        "TP7": (47, 43),
        "TP8": (33, 38),
        "TP12": (23, 32),
        "TP17": (34, 15),
        "TP18": (25, 9),
        "TP19": (25, 11),
        "TP42": (27, 28),
        "TP43": (50, 22),
        "TP44": (38, 29),
        "TP45": (36, 28),
        "TP46": (49, 24),
    }
    for r, (x, y) in positions.items():
        parts[r].x, parts[r].y = x, y
    return parts, timing, study


ARRAYS = {
    "RN12": (["R12", "R13", "R72", "R73"], 26, 26, 0, "47K"),
    **{
        f"RN{i}": ([f"R{j}" for j in range(i, i + 4)], x, y, a, mpn)
        for i, x, y, a, mpn in [
            (30, 33, 7, 0, "470R"),
            (34, 17, 45, 180, "470R"),
            (40, 52, 23, 180, "1K"),
            (44, 13, 45, 0, "1K"),
            (50, 49, 28, 0, "100K"),
            (54, 9, 41, 180, "100K"),
        ]
    },
}


SECOND = {"U8": "U2", "U3": "U3", "D11": "D9", "D12": "D10"}
for prefix, indices in [
    ("R", range(12, 18)),
    ("C", [14, *range(17, 21)]),
    ("TP", range(9, 17)),
]:
    SECOND.update(
        {
            prefix + str(i + (30 if prefix == "TP" else 60)): prefix + str(i)
            for i in indices
        }
    )


def alternate(n):
    """Rename local analog nodes while sharing the port taps, bias and rails."""
    if n in "MUX_A MUX_B CA CB MINUS PLUS G1 SEL".split():
        return n + "2"
    return {"PGA1_TEST": "PGA2_TEST", "A0": "B0", "A1": "B1"}.get(n, n)
