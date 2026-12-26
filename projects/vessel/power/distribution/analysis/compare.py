"""Compare Rev C and D using native board objects and KiCad XML, including DNP pads."""

from collections import defaultdict
from math import hypot
import hashlib
import pcbnew as k
from circuit import TMP, OUT
from check import read


def canonical(name):
    """Normalize only KiCad's automatic singleton names when splitting U30."""
    return name.replace("unconnected-(U30B-", "unconnected-(U30-")


def report(path):
    """Report routed mm excluding copper pours and via barrels, and check physical endpoints."""
    file = path / "PD1.kicad_pcb"
    b = k.LoadBoard(str(file))
    print(
        file.name,
        hashlib.sha256(file.read_bytes()).hexdigest(),
        b.GetCopperLayerCount(),
    )
    pins = {}
    pop = set()
    spec = {}
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        if ref.startswith(("H", "LOGO")):
            continue
        if fp.IsDNP():
            pop.add(ref)
        spec[ref] = (
            fp.GetValue(),
            str(fp.GetFPID().GetLibItemName()),
            fp.GetOrientationDegrees(),
            fp.GetLayer(),
        )
        for pad in fp.Pads():
            if pad.GetNumber():
                pins[ref, int(pad.GetNumber())] = canonical(pad.GetNetname())
    routes = defaultdict(float)
    via = defaultdict(list)
    for tr in b.GetTracks():
        if isinstance(tr, k.PCB_VIA):
            via[tr.GetNetname()].append(tuple(tr.GetPosition()))
        else:
            routes[tr.GetNetname()] += tr.GetLength() / 1e6
    print("vias", sum(map(len, via.values())), "mm", round(sum(routes.values()), 2))
    print(
        {
            n: round(routes[n], 2)
            for n in "GH_A GH_B GL_A GL_B SW_A SW_B PV_SNS IN_SNS OUT_SNS BAT_SNS".split()
        }
    )
    for cap, chip in [("C211", "U20"), ("C212", "U20"), ("C304", "U30"), ("C3", "U2")]:
        cp = b.FindFootprintByReference(cap)
        ic = b.FindFootprintByReference(chip)
        for pad in cp.Pads():
            net = pad.GetNetname()
            x, y = pad.GetPosition()
            end = (
                via[net]
                if net == "GND"
                else [
                    tuple(p.GetPosition()) for p in ic.Pads() if p.GetNetname() == net
                ]
            )
            print(
                cap,
                net,
                "nearest mm",
                round(min(hypot(x - u, y - v) for u, v in end) / 1e6, 2),
            )
    return pins, pop, spec


def main():
    """Compare both solar populations and enforce a bounded Rev D topology delta."""
    base = TMP / "revc"
    old, _, meta = report(base)
    assert len(old) == 915
    changed = {"U40", "U41", "U50", "U51", "C534", "C535"}
    added = {
        "D52",
        "D42",
        "D43",
        "R454",
        "L40",
        "L41",
        *(f"C{i}" for i in range(424, 430)),
        *(f"R{i}" for i in range(450, 454)),
    }
    for path, name in ((OUT, "PD1"), (TMP / "12S8P/projects/vessel/power/distribution/cad", "12S8P")):
        pins, excluded, spec = report(path)
        entries, dnp = read(name)
        assert {key: canonical(n) for key, n in entries.items()} == pins
        assert len(pins) == 951 and excluded == dnp == read("revc/" + name)[1]
        assert spec.keys() - meta.keys() == added
        assert meta.keys() - spec.keys() == {"U50"}
        for (ref, pad), net in old.items():
            if ref in changed:
                continue
            assert pins[ref, pad] == {
                "SERVO12": "AXIS_4S",
                "DRV_IN": "AXIS_4S",
                "ADC_12": "ADC_AXIS",
            }.get(net, net), (ref, pad, net)
        print(name, len(pins), "pins checked", len(excluded), "DNP")


if __name__ == "__main__":
    main()
