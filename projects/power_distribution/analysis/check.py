"""Check KiCad XML exports of PD1 and the standalone PS1. Run without -O."""

import csv
import sys
from circuit import TMP, OUT, ROOT

sys.path.insert(0, str(ROOT))
from libraries.kicad.netlist import read_netlist


def read(name):
    """Read one exported variant from the joint power and actuator trial."""
    return read_netlist(TMP / (name + ".xml"))


def population(mode, omitted):
    """Reject open, shorted, tapped or mixed straps on either side."""
    paired = mode == "8S4P"
    for i in range(1, 8, 2):
        assert (f"R{110 + i}" in omitted) != paired
        assert (f"R{120 + i}" in omitted) == paired
        assert (f"F{99 + i}" in omitted) == paired
        assert f"F{100 + i}" not in omitted
        for prefix in "UQCR":
            assert (f"{prefix}{99 + i}" in omitted) == paired
            assert f"{prefix}{100 + i}" not in omitted


def main():
    """Check pad mapping, PS1 subnet equality, charge controls and solar options."""
    assert __debug__
    pd, dnp = read("PD1")
    old, _ = read("PS1")
    with (OUT / "Population.csv").open() as f:
        rows = list(csv.DictReader(f))
    actual = {}
    for row in rows:
        for i, n in enumerate(row["Connections by pin number"].split(), 1):
            actual[row["Ref"], i] = n
    assert actual.keys() == pd.keys(), actual.keys() ^ pd.keys()
    for k, n in actual.items():
        assert n == pd[k] or (n == "-" and pd[k].startswith("unconnected")), (
            k,
            n,
            pd[k],
        )
    shared = {k for k in old if not k[0].startswith("J")}
    for k in shared:
        assert {p for p in shared if old[p] == old[k]} == {
            p for p in shared if pd[p] == pd[k]
        }, k
    print(len(rows), "parts,", len(pd), "pins,", len(shared), "shared PS1 pins")

    def expect(ref, names):
        for i, n in enumerate(names.split(), 1):
            if n != "-":
                assert pd[ref, i] == n, (ref, i)

    for j, s in enumerate("PS"):
        for i in range(4):
            tag = f"{s}{i + 1}"
            h = j * 4 + i
            neg = tag + "N" if i % 2 else "GND"
            assert (
                pd[f"J{10 + j}", 2 * i + 1] == tag + "P"
                and pd[f"J{10 + j}", 2 * i + 2] == neg
            )
            expect(f"D{100 + h}", f"{tag}P {neg}")
            expect(f"F{100 + h}", f"{tag}P {tag}F")
            expect(f"U{100 + h}", f"{tag}F GND GND - {tag}G PV_SUM")
            expect(f"Q{100 + h}", "PV_SUM " * 3 + tag + "G " + (tag + "F ") * 4)
            if i % 2:
                expect(f"R{110 + h}", f"{s}{i}P {neg}")
                expect(f"R{120 + h}", f"{neg} GND")
    for r, n in {
        "J12": "PV_SUM PV_SUM PV_LINK PV_LINK",
        "U21": "CHG_REQ PACK_PERMIT GND CHG_ALLOW AON_3V3",
        "Q14": "CHG_ALLOW GND PV_PULL",
        "Q24": "CHG_ALLOW GND CE_N",
        "F20": "BAT_CHG BANK",
        "J50": "VM_SW VM_SW VM VM",
        "J40": "ESC_SW ESC_SW ESC ESC",
        "J53": "LAB_F LAB_RTN",
        "U51": "LAB_IN GND - LAB_RTN - LAB12",
        "U40": "- EN5 BANK GND SW40 BST40 SS40 FB40",
        "U41": "- NAV_EN BANK GND SW41 BST41 SS41 FB41",
        "L40": "SW40 BUS5",
        "L41": "SW41 BUS3",
        "D42": "EN5 HOST_EN",
        "D43": "EN5 RADIO_EN",
        "R454": "EN5 GND",
        "D59": "VM GND",
        "D52": "S52 G52",
        "F52": "AXIS_4S S52",
        "F50": "BANK S50",
        "J51": "AXIS_4S GND VM GND",
        "J52": "AXIS_4S GND VM GND",
        "Q50": "S50 S50 S50 G50 AXIS_4S AXIS_4S AXIS_4S AXIS_4S",
        "Q52": "S52 S52 S52 G52 VM_SW VM_SW VM_SW VM_SW",
        "Q92": "DRIVE_EN GND PD52",
    }.items():
        expect(r, n)
    assert not any(r == "U50" for r, _ in pd)
    for i in range(2):
        bus = ["BUS5", "BUS3"][i]
        expect(f"C{426 + i}", f"BST{40 + i} SW{40 + i}")
        expect(f"C{428 + i}", f"SS{40 + i} GND")
        expect(f"R{450 + i * 2}", f"{bus} FB{40 + i}")
        expect(f"R{451 + i * 2}", f"FB{40 + i} GND")
    for mode in ["8S4P", "12S8P"]:
        omit = {r["Ref"] for r in rows if r[mode] == "omit"}
        population(mode, omit)
        assert omit == (dnp if mode == "8S4P" else read(mode)[1])
        for i in range(1, 8, 2):
            for r in (
                f"R{110 + i}",
                f"R{120 + i}",
                f"F{99 + i}",
                f"F{100 + i}",
                *(f"{pre}{num}" for pre in "UQCR" for num in [99 + i, 100 + i]),
            ):
                try:
                    population(mode, omit ^ {r})
                except AssertionError:
                    continue
                raise ValueError(r)
        print(
            mode, len(rows) - len(omit), "fitted, 48 wrong single placements rejected"
        )
    assert read("12S8P")[0] == pd


if __name__ == "__main__":
    main()
