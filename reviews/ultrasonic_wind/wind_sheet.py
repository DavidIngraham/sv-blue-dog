"""Draw the editable W1 schematic and project symbol library using a 50 mil grid.

Each local label is attached to a pin or wire. The A2 sheet keeps all channel
isolation links visible beside their terminals. KiCad exports the netlist used
for verification, independent of the board writer.
"""

from wind_circuit import DEST, PROJECT, design, uid

parts, _, _ = design()
instances = []
symbols = {}
placed = set()
pins_seen = set()


def xy(x, y):
    """Format grid units as a KiCad millimetre pair."""
    return f"{x * 1.27:.4f} {y * 1.27:.4f}"


def guid():
    """Identify the next drawing item in sheet order."""
    return uid("sheet" + str(len(instances)))


def fx(sz=1.17, justify="", hidden=False):
    """Format an annotation style, optionally hiding the field."""
    return (
        f"(effects(font(size {sz} {sz}))"
        + (f"(justify {justify})" if justify else "")
        + ("(hide yes)" if hidden else "")
        + ")"
    )


def text(x, y, s, size=1.35):
    """Attach an engineering note to the active sheet."""
    instances.append(
        f'(text "{s}"(exclude_from_sim no)(at {xy(x, y)} 0){fx(size, "left")}(uuid "{guid()}"))'
    )


def label(x, y, s, left=False):
    """Name the connected wire or pin at this coordinate."""
    instances.append(
        f'(label "{s}"(at {xy(x, y)} {180 if left else 0}){fx(1.08, "right bottom" if left else "left bottom")}(uuid "{guid()}"))'
    )


def wire(*pts):
    """Join adjacent vertices while skipping zero-length sections."""
    for a, b in zip(pts, pts[1:]):
        if a != b:
            instances.append(
                f'(wire(pts(xy {xy(*a)})(xy {xy(*b)}))(stroke(width 0)(type default))(uuid "{guid()}"))'
            )


def dot(x, y):
    """Mark a branch connection on the active sheet."""
    instances.append(
        f'(junction(at {xy(x, y)})(diameter 0)(color 0 0 0 0)(uuid "{guid()}"))'
    )


def section(x, y, w, h, title):
    """Outline one functional group and add its heading."""
    instances.append(
        f'(rectangle(start {xy(x, y)})(end {xy(x + w, y + h)})(stroke(width 0.25)(type default)(color 90 126 139 1))(fill(type none))(uuid "{guid()}"))'
    )
    text(x + 3, y + 4, title, 1.95)


def art(*pts):
    """Draw component artwork in library-local axes."""
    path = "".join(f"(xy {xy(x, -y)})" for x, y in pts)
    return f"(polyline(pts{path})(stroke(width 0.22)(type default))(fill(type none)))"


def prop(k, v, x, y, hide=False):
    """Format a KiCad symbol or instance field."""
    return f'(property "{k}" "{v}"(at {xy(x, y)} 0){fx(1.14, hidden=hide)})'


def draw(r, x, y, pins, body, tx, ty, small=False, unit=1):
    """Create a symbol instance and the corresponding embedded library unit."""
    q = parts[r]
    name = "Amp" if r == "U3" else r
    key = r if unit == 1 else r + "_" + str(unit)
    primary = not r.startswith(("J", "TP"))
    bom = "yes" if primary else "no"
    ref = "".join(c for c in r if c.isalpha())
    inside = body
    links = ""
    for i, (a, b, angle, length) in pins.items():
        assert (r, i) not in pins_seen
        pins_seen.add((r, i))
        inside += f'(pin {q.types[i - 1]} line(at {xy(a, -b)} {angle})(length {length * 1.27:.4f})(name "{q.pins[i - 1]}"{fx(1.04)})(number "{i}"{fx(0.91)}))'
        links += f'(pin "{i}"(uuid "{uid(key + "pin" + str(i))}"))'
    if name not in symbols:
        s = f"(in_bom {bom})(on_board yes)(pin_names(offset 0.64)" + (
            "(hide yes))(pin_numbers(hide yes))" if small else ")"
        )
        s += prop("Reference", ref, 0, 4) + prop("Value", q.value, 0, 2)
        symbols[name] = s
    if name == "Amp":
        symbols[name] = symbols[name].replace("(pin_numbers(hide yes))", "")
    symbols[name] += f'(symbol "{name}_{unit}_1"{inside})'
    s = f'(symbol(lib_id "Wind:{name}")(at {xy(x, y)} 0)(unit {unit})(in_bom {bom})(on_board yes)(dnp no)(uuid "{uid(key)}")'
    s += prop("Reference", r, x + tx, y + ty) + prop(
        "Value",
        q.value,
        x + tx,
        y + ty + 1.8,
        r.startswith("TP") or (r == "U3" and unit > 1),
    )
    s += prop("Footprint", "Wind:" + q.footprint, x, y, True)
    instances.append(
        s
        + links
        + f'(instances(project "{PROJECT}"(path "/{uid("")}"(reference "{r}")(unit {unit})))))'
    )
    placed.add(r)


def block(r, x, y, left, right, w=9, dy=3, h=None):
    """Draw an IC with physical pin numbers and named, net-labelled wires."""
    m = max(len(left), len(right))
    if not h:
        h = (m - 1) * dy / 2 + 2
    pins = {}
    body = art((-w, -h), (w, -h), (w, h), (-w, h), (-w, -h))
    for side, seq in [(-1, left), (1, right)]:
        for j, i in enumerate(seq):
            if not i:
                continue
            offset = dy * (j - (len(seq) - 1) / 2)
            pins[i] = (side * (w + 3), offset, 0 if side == -1 else 180, 3)
            a, b = x + side * (w + 3), y + offset
            n = parts[r].nets[i - 1]
            if n == "-":
                instances.append(f'(no_connect(at {xy(a, b)})(uuid "{guid()}"))')
            else:
                wire((a, b), (a + side * 3, b))
                label(a + side * 3, b, n, side == -1)
    draw(r, x, y, pins, body, 0, -h - 3.8)


def passive(r, x, y, flags="LR"):
    """Horizontal passive, with optional left and right labelled stubs."""
    if r[0] == "C":
        body = art((-0.5, -1.25), (-0.5, 1.25)) + art((0.5, -1.25), (0.5, 1.25))
        length = 2.5
    elif r[0] == "Y":
        body = (
            art((-1.1, -1.4), (-1.1, 1.4))
            + art((1.1, -1.4), (1.1, 1.4))
            + art((-0.5, -1), (0.5, -1), (0.5, 1), (-0.5, 1), (-0.5, -1))
        )
        length = 1.9
    else:
        body = art((-1.6, -0.7), (1.6, -0.7), (1.6, 0.7), (-1.6, 0.7), (-1.6, -0.7))
        length = 1.4
    first = 2 if r in ("R20", "C22") else 1
    draw(
        r,
        x,
        y,
        {first: (-3, 0, 0, length), 3 - first: (3, 0, 180, length)},
        body,
        0,
        -4,
        True,
    )
    for side, flag, i in [(-1, "L", 0), (1, "R", 1)]:
        if flag in flags:
            wire((x + 3 * side, y), (x + 6 * side, y))
            label(x + 6 * side, y, parts[r].nets[i], side == -1)


def probe(i, x, y):
    """Draw a numbered access point with its signal label."""
    r = "TP" + str(i)
    draw(
        r,
        x,
        y,
        {1: (0, 0, 90, 0)},
        "(circle(center 0 0.635)(radius 0.635)(stroke(width 0.17)(type default))(fill(type outline)))",
        0,
        -2.4,
        True,
    )
    wire((x, y), (x + 2, y))
    label(x + 2, y, parts[r].nets[0])


def flag(n, x, y):
    """Declare the regulated source on the load side of passive links."""
    r = "#FLG0" + str(len(placed))
    from wind_circuit import Part

    parts[r] = Part(r, "PWR_FLAG", "", [n], ["pwr"], ["power_out"], 0, 0, 0, "")
    draw(
        r,
        x,
        y,
        {1: (0, 0, 90, 0)},
        art((0, 0), (-1, -1), (0, -2), (1, -1), (0, 0)),
        0,
        -5,
        True,
    )
    wire((x, y), (x + 3, y))
    label(x + 3, y, n)
    instances[-3] = (
        instances[-3]
        .replace("(on_board yes)", "(on_board no)")
        .replace("(in_bom yes)", "(in_bom no)")
        .replace('"Wind:"', '""')
    )
    symbols[r] = (
        symbols[r]
        .replace("(on_board yes)", "(on_board no)")
        .replace("(in_bom yes)", "(in_bom no)")
    )


def channels():
    """Draw the four reciprocal drive and protection networks."""
    for j, ch in enumerate("EWNS"):
        y = 49 + j * 65
        section(
            13,
            y - 30,
            151,
            63,
            f"0{j + 1}    /    {['East', 'West', 'North', 'South'][j]}     •     A1 A0 = {j:02b}     •     RUN_{ch} high to transmit",
        )
        block(f"U{6 + j}", 35, y, [1, 8, 7, 6, 5, 4, 9], [2, 3], 8, 4)
        for t in range(2):
            k = 2 * j + t
            yy = y - 10 + t * 21
            passive(f"R{30 + k}", 65, yy, "L")
            passive(f"R{40 + k}", 87, yy, "R")
            wire((68, yy), (84, yy))
            label(72, yy, ch + ("_P" if not t else "_M"))
            passive(f"R{50 + k}", 111, yy)
            block("D" + str(k + 1), 141, yy, [3], [2, 1], 6, 4)
            probe(21 + k, 104, yy + 7)
            passive(f"C{30 + k}", 34 + t * 30, y + 25)
        block("J" + str(2 + j), 77, y + 1, [], [1, 2], 6, 4)
        probe(30 + j, 131, y + 25)
        text(81, y + 26, "Remove both arms together.", 1.22)


def controller():
    """Group processor, clock, debug signals, and supply links."""
    section(167, 19, 139, 104, "05    /    STM32   •   1 MS/s capture and burst timing")
    block(
        "U1",
        198,
        67,
        [1, 17, 5, 32, 16, 33, 2, 3, 4, 31, 23, 24, 7, 8, 9, 6, 15],
        [18, 13, 19, 20, 21, 22, 10, 11, 12, 14, 25, 26, 27, 28, 29, 30],
        11,
        4,
    )
    for j, r in enumerate("Y1 C12 C13 C6 C7 C8 R6 C9 R7 C10 C11 R8".split()):
        passive(r, 245 + 38 * (j % 2), 36 + 11 * (j // 2))
    for j, i in enumerate([34, 35, 36, 37, 38, 17, 18, 19]):
        probe(i, 232 + j % 4 * 18, 100 + 10 * (j // 4))
    text(172, 109, "PA8 / PA7     TIM1 CH1 / CH1N")
    text(172, 114, "PB1     shot marker     •     PA0     ADC")
    text(172, 119, "PB0     analog enable     •     PA6     mux enable")
    text(232, 119, "Hold both PWM inputs low until the receiver is ready.")
    section(
        309,
        19,
        145,
        104,
        "06    /    Regulated 5 V input   •   lift one link per measurement",
    )
    block("J1", 321, 40, [], [1, 2, 3, 4], 6, 4)
    for j, r in enumerate(["R1", "R2", "R3"]):
        passive(r, 353 + 35 * j, 36)
        text(343 + 35 * j, 41, ["Head input", "Bridge VM", "Analog input"][j])
    for j, n in enumerate(["V5", "VM", "AIN", "VDDA"]):
        flag(n, 345 + 27 * j, 51)
    block("U4", 334, 70, [1, 3, 2], [5, 4], 8, 4)
    block("U5", 385, 70, [1, 3, 2], [6, 5, 4], 8, 4)
    passive("R4", 431, 64)
    passive("R5", 431, 74)
    for j, r in enumerate(["C1", "C2", "C3", "C4", "C5", "R9"]):
        passive(r, 323 + (j % 3) * 27, 86 + 10 * (j // 3))
    for j, i in enumerate(range(1, 9)):
        probe(i, 403 + 24 * (j % 2), 84 + 9 * (j // 2))
    text(314, 105, "J1.3 to host RX   /   J1.4 from host TX   /   3.3 V logic only")
    text(
        314, 111, "Use a floating shunt measurement. Open R1, R2 or R3 with power off."
    )
    text(314, 117, "Do not feed the board from SWD or UART.")


def amplifier(unit, x, y):
    """Draw one channel of U3 with the inverting input at the top."""
    out, minus, plus = [(1, 2, 3), (7, 6, 5), (8, 9, 10), (14, 13, 12)][unit - 1]
    body = art((-6, -7), (7, 0), (-6, 7), (-6, -7))
    body += art((-5, -3), (-3, -3)) + art((-5, 3), (-3, 3)) + art((-4, 2), (-4, 4))
    draw(
        "U3",
        x,
        y,
        {minus: (-9, -3, 0, 3), plus: (-9, 3, 0, 3), out: (10, 0, 180, 3)},
        body,
        0,
        -10,
        True,
        unit,
    )


def receiver():
    """Place the selector and the four op-amp units in signal order."""
    section(
        167,
        126,
        287,
        122,
        "07    /    Differential receive chain     •     select only a sleeping bridge     •     disable SEL before AFE_EN falls",
    )
    block(
        "U2", 191, 161, [1, 16, 2, 3, 14, 15], [4, 13, 5, 12, 6, 11, 7, 10, 8, 9], 8, 4
    )
    for j, r in enumerate(["C14", "R10", "R11", "C15", "R12", "R13"]):
        passive(r, 183 + 29 * (j % 2), 191 + 10 * (j // 2))
    for j, i in enumerate([9, 10, 11, 20]):
        probe(i, 177 + j % 2 * 28, 223 + 11 * (j // 2))
    amplifier(1, 304, 171)
    for j, (y, n) in enumerate([(168, "MUX_A"), (174, "MUX_B")]):
        # The lower branch is offset to keep both capacitor legends clear.
        level = 168 + j * 12
        passive("C" + str(17 + j), 246, level, "L")
        passive("R" + str(14 + j), 266, level, "")
        wire((249, level), (263, level))
        label(252, level, "CA" if not j else "CB")
        wire((269, level), (285, level), (285, y), (295, y))
        label(272, level, "MINUS" if not j else "PLUS")
    for y, r in [(145, "C19"), (155, "R16")]:
        passive(r, 302, y, "")
        wire((284, y), (299, y))
        wire((305, y), (320, y))
    wire((284, 145), (284, 155), (284, 168))
    wire((320, 145), (320, 155), (320, 171))
    wire((314, 171), (320, 171), (330, 171))
    for pos in [(284, 155), (320, 155), (284, 168), (320, 171)]:
        dot(*pos)
    label(322, 171, "G1")
    for j, r in enumerate(["R17", "C20"]):
        passive(r, 300, 190 + 10 * j)
    for j in range(2):
        block("D" + str(j + 9), 252, 198 + 17 * j, [3], [2, 1], 6, 4)
    amplifier(2, 387, 168)
    passive("C21", 346, 171, "")
    wire((330, 171), (343, 171))
    wire((349, 171), (378, 171))
    label(355, 171, "AC2")
    wire((378, 165), (366, 165), (366, 155), (366, 145))
    label(366, 165, "FB2")
    for j, r in enumerate(["R20", "C22"]):
        y = 155 - 10 * j
        passive(r, 387, y, "")
        wire((366, y), (384, y))
        wire((390, y), (404, y))
    wire((404, 145), (404, 155), (404, 168))
    wire((397, 168), (404, 168), (414, 168))
    label(414, 168, "G2")
    dot(366, 155)
    dot(404, 155)
    dot(404, 168)
    passive("R18", 348, 184)
    passive("R19", 377, 184)
    for j, i in enumerate([12, 13, 14, 15, 16]):
        probe(i, 422, 146 + j * 10)
    for j, r in enumerate(["R21", "R22", "C23"]):
        passive(r, 288, 216 + j * 11)
    for unit, x, node, output in [(3, 336, "HALF", "REF"), (4, 395, "G2", "BUF")]:
        y = 218
        amplifier(unit, x, y)
        wire(
            (x - 9, y - 3),
            (x - 14, y - 3),
            (x - 14, y - 14),
            (x + 14, y - 14),
            (x + 14, y),
        )
        wire((x + 10, y), (x + 14, y), (x + 18, y))
        dot(x + 14, y)
        label(x + 18 if unit == 3 else x + 15, y, output)
        wire((x - 9, y + 3), (x - 14, y + 3))
        label(x - 14, y + 3, node, True)
    passive("R23", 426, 218, "R")
    wire((413, 218), (423, 218))
    passive("C24", 426, 232)
    draw(
        "U3",
        244,
        235,
        {4: (-5, 0, 0, 2), 11: (5, 0, 180, 2)},
        art((-3, -2), (3, -2), (3, 2), (-3, 2), (-3, -2)),
        0,
        -5,
        False,
        5,
    )
    label(239, 235, "AV33", True)
    label(249, 235, "GND")
    passive("C16", 264, 235)
    text(313, 234, "C   /   Midrail follower", 1.5)
    text(375, 234, "D   /   ADC driver", 1.5)
    text(
        313,
        241,
        "D9 and D10 limit transients. Confirm excursions with the rail off and during startup.",
    )


def main():
    """Write the sheet only after checking that every electrical pin occurs once."""
    text(
        14, 13, "BLUE DOG     /     W1 WIND      +      MASTHEAD ULTRASONIC SENSOR", 2.8
    )
    text(320, 13, "REV A      /      BENCH PROTOTYPE      /      15 DEC 2026", 1.75)
    channels()
    controller()
    receiver()
    section(
        167, 251, 287, 40, "08    /    Bring-up     •     never ground a piezo lead"
    )
    passive("R24", 186, 268)
    passive("R25", 186, 280)
    for j, line in enumerate(
        [
            "Start with a 2.2 nF dummy in place of each piezo. Hold RUN low, enable the analog rail and inspect REF before asserting SEL.",
            "Record MARK, MUX_B minus MUX_A, G1, G2 and ADC. Compare PWM alone, a driven dummy, mounted heads without the reflector, then the full path.",
            "Remove the transmitting channel's two 1k taps to check mux coupling. Lift the receiver's two 330R resistors to check sleeping bridge loading.",
            "Use high impedance probes. Check for saturation around the predicted 175 us flight time. Integrate VIN times input current over whole one-second windows.",
        ]
    ):
        text(212, 263 + j * 7, line, 1.4)
    text(
        15,
        287,
        "A and B are probe names at the selector inputs. P and M are floating piezo terminals.",
        1.24,
    )
    text(
        15,
        294,
        "All ground contacts share the inner reference plane. Square J2–J5 lands are P.",
        1.24,
    )
    assert set(parts) == placed, set(parts) - placed
    assert len(pins_seen) == sum(len(q.nets) for q in parts.values())

    def library(prefix):
        return "\n".join(f'(symbol "{prefix}{n}"{s})' for n, s in symbols.items())

    (DEST / "Wind.kicad_sym").write_text(
        '(kicad_symbol_lib\n(version 20251024)(generator "kicad_symbol_editor")\n'
        + library("")
        + ")\n",
        encoding="utf-8",
    )
    s = f'(kicad_sch(version 20260306)(generator "eeschema")(uuid "{uid("")}")(paper "A2")(title_block(title "W1 Wind   /   Masthead ultrasonic sensor")(rev "A")(date "2026-12-15")(company "SV Blue Dog    |    Bench prototype"))'
    s += (
        "(lib_symbols\n"
        + library("Wind:")
        + ")\n"
        + "\n".join(instances)
        + '\n(sheet_instances(path "/"(page "1"))))\n'
    )
    (DEST / (PROJECT + ".kicad_sch")).write_text(s, encoding="utf-8")


if __name__ == "__main__":
    main()
