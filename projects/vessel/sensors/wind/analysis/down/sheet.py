"""Draw the optional compass below the inherited wind circuit in KiCad 10."""

from wind_circuit import DEST, PROJECT, DNP
from layout import wind_sheet as s


def compass():
    """Show the polled QMC interface with local bypass, reservoir and pull-ups."""
    s.section(
        13, 425, 151, 65, "MAG    /    Optional compass    •    All five parts DNP"
    )
    s.block(
        "U9",
        92,
        459,
        [2, 0, 0, 1, 16, 3, 4, 5, 6, 7],
        [12, 13, 14, 15, 8, 0, 10, 0, 9, 11],
        10,
        4,
        wired=(2, 1, 16, 10, 9, 11),
    )
    s.wire((32, 437), (46, 437), (58, 437), (69, 437), (69, 441), (79, 441))
    s.dot(46, 437)
    s.rail(46, 437, "V33")
    for x, y, ref, net in [(32, 453, "R90", "MAG_SCL"), (46, 457, "R91", "MAG_SDA")]:
        s.vertical(ref, x, 442)
        s.wire((x, 437), (x, 439))
        s.wire((x, 445), (x, y))
        s.wire((18, y), (x, y), (79, y))
        s.label(18, y, net)
        s.dot(x, y)
    s.vertical("C93", 58, 442)
    s.wire((58, 437), (58, 439))
    s.dot(58, 437)
    s.rail(58, 445)
    s.wire((105, 465), (120, 465), (120, 469))
    s.label(108, 465, "MAG_CAP")
    s.vertical("C94", 120, 472)
    s.wire((105, 473), (111, 473), (111, 477))
    s.wire((105, 477), (111, 477), (120, 477), (120, 475))
    s.dot(111, 477)
    s.rail(111, 477)
    s.probe(49, 31, 473)
    s.text(18, 481, "Reserved IRQ   /   U9 uses polling.")
    s.section(167, 425, 287, 54, "Rev F    /    Population and firmware")
    for j, line in enumerate(
        [
            "Build wind only. Leave U9, C93, C94, R90 and R91 empty. No paste on these pads.",
            "PB10 and PB11 use software I2C. Keep both pins and PB12 analog with pulls off on the unpopulated board.",
            "If fitted, use open-drain signalling at 100 kHz. Poll address 0x2C outside transmit and capture windows.",
            "TP49 exposes PB12 for a future interrupt. The QMC5883P has no interrupt output.",
            "Verify magnetic bias after final assembly. Compare idle, transmit and loaded cable conditions.",
        ]
    ):
        s.text(173, 441 + 9 * j, line, 1.55)


if __name__ == "__main__":
    compass()
    s.main()
    path = DEST / (PROJECT + ".kicad_sch")
    data = (
        path.read_text(encoding="utf8")
        .replace("600 580)", "600 655)")
        .replace("REV E", "REV F")
        .replace('(rev "E")', '(rev "F")')
    )
    for ref in DNP:
        token = f'(dnp no)(uuid "{s.uid(ref)}")'
        assert data.count(token) == 1
        data = data.replace(token, token.replace("dnp no", "dnp yes"))
    path.write_text(data, encoding="utf8")
