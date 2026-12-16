"""Draw the editable W1 schematic and project symbol library using a 50 mil grid.

Each local label is attached to a pin or wire. The custom sheet keeps all channel
isolation links visible beside their terminals. KiCad exports the netlist used
for verification, independent of the board writer.
"""

from wind_circuit import DEST, PROJECT, design, uid, SECOND, alternate

parts, _, _ = design()
instances = []
symbols = {}
placed = set()
pins_seen = set()


def xy(x, y):
    """Format grid units as a KiCad millimetre pair."""
    return f"{x * 1.27:.4f} {y * 1.27:.4f}"


second = False
remap = {v: k for k, v in SECOND.items()}


def absolute(x, y):
    """Place the second receiver below the first on the same grid."""
    return xy(x, y + (126 if second else 0))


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
        f'(text "{s}"(exclude_from_sim no)(at {absolute(x, y)} 0){fx(size, "left")}(uuid "{guid()}"))'
    )


def label(x, y, s, left=False):
    """Name the connected wire or pin at this coordinate."""
    if second:
        s = alternate(s)
    instances.append(
        f'(label "{s}"(at {absolute(x, y)} {180 if left else 0}){fx(1.08, "right bottom" if left else "left bottom")}(uuid "{guid()}"))'
    )


def wire(*pts):
    """Join adjacent vertices while skipping zero-length sections."""
    for a, b in zip(pts, pts[1:]):
        if a != b:
            instances.append(
                f'(wire(pts(xy {absolute(*a)})(xy {absolute(*b)}))(stroke(width 0)(type default))(uuid "{guid()}"))'
            )


def dot(x, y):
    """Mark a branch connection on the active sheet."""
    instances.append(
        f'(junction(at {absolute(x, y)})(diameter 0)(color 0 0 0 0)(uuid "{guid()}"))'
    )


def section(x, y, w, h, title):
    """Outline one functional group and add its heading."""
    instances.append(
        f'(rectangle(start {absolute(x, y)})(end {absolute(x + w, y + h)})(stroke(width 0.25)(type default)(color 90 126 139 1))(fill(type none))(uuid "{guid()}"))'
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
    if second:
        r = remap[r]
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
    s = f'(symbol(lib_id "Wind:{name}")(at {absolute(x, y)} 0)(unit {unit})(in_bom {bom})(on_board yes)(dnp no)(uuid "{uid(key)}")'
    if second:
        y += 126
    s += prop("Reference", r, x + tx, y + ty) + prop(
        "Value",
        q.value,
        x + tx,
        y + ty + 1.8,
        r.startswith("TP") or (r in ("U3", "U9") and unit > 1),
    )
    s += prop("Footprint", "Wind:" + q.footprint, x, y, True)
    instances.append(
        s
        + links
        + f'(instances(project "{PROJECT}"(path "/{uid("")}"(reference "{r}")(unit {unit})))))'
    )
    placed.add(r)


def block(r, x, y, left, right, w=9, dy=3, h=None, wired=()):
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
            if i in wired:
                continue
            if n == "-":
                instances.append(f'(no_connect(at {absolute(a, b)})(uuid "{guid()}"))')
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
    first = 2 if r in ("R19", "R20", "C22") else 1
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


def probe(i, x, y, inline=False):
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
    if inline:
        return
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


def vertical(r, x, y):
    """Place a bypass capacitor or bias resistor with pin 1 at the top."""
    if r.startswith("C"):
        body = art((-1.25, -0.5), (1.25, -0.5)) + art((-1.25, 0.5), (1.25, 0.5))
        length = 2.5
    else:
        body = art((-0.7, -1.6), (0.7, -1.6), (0.7, 1.6), (-0.7, 1.6), (-0.7, -1.6))
        length = 1.4
    draw(r, x, y, {1: (0, -3, 270, length), 2: (0, 3, 90, length)}, body, 5, -1, True)


def shunt(r, x, y, net="GND"):
    """Run a vertical branch down from an existing rail."""
    vertical(r, x, y + 6)
    wire((x, y), (x, y + 3))
    wire((x, y + 9), (x, y + 12))
    label(x, y + 12, net)


def channels():
    """Keep the two floating terminals together, between drive and sense."""
    for j, ch in enumerate("ACBD"):
        y = 49 + j * 65
        section(
            13,
            y - 30,
            151,
            63,
            f"0{j + 1}    /    Port {ch}     •     Address {j:02b}     /     Floating pair",
        )
        block(f"J{j + 2}", 57, y, [], [1, 2], 6, 6, wired=(1, 2))
        for t in range(2):
            k = 2 * j + t
            yy = y - 13 + 26 * t
            passive(f"R{30 + k}", 36, yy, "L")
            passive(f"R{40 + k}", 86, yy, "")
            wire((39, yy), (72, yy), (83, yy))
            wire((66, y - 3 + 6 * t), (72, y - 3 + 6 * t), (72, yy))
            dot(72, yy)
            label(47, yy, ch + ("_P" if not t else "_M"))
            wire((89, yy), (99, yy), (114, yy), (132, yy))
            probe(21 + k, 99, yy - 4, True)
            wire((99, yy - 4), (99, yy))
            dot(99, yy)
            label(102, yy, ch + ("_A" if not t else "_B"))
            shunt(f"R{50 + k}", 114, yy, "VB")
            dot(114, yy)
            block(f"D{k + 1}", 141, yy, [3], [2, 1], 6, 6, wired=(3,))
        probe(30 + j, 141, y + 24)
        text(
            22,
            y + 25,
            "Open both 330R arms to isolate TX or both 1k taps to isolate RX.",
            1.4,
        )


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
    for j, r in enumerate(("C6", "C7", "C8")):
        x = 240 + j * 19
        shunt(r, x, 35)
        if j:
            wire((x - 19, 35), (x, 35))
    label(240, 35, "V33", True)
    dot(259, 35)
    passive("R7", 243, 56, "L")
    wire((246, 56), (260, 56), (279, 56))
    label(250, 56, "VDDA")
    dot(260, 56)
    shunt("C10", 260, 56)
    shunt("C11", 279, 56)
    flag("VDDA", 239, 68)
    for j, (r, n) in enumerate([("R6", "BOOT"), ("C9", "NRST"), ("R8", "SEL")]):
        x = 240 + 19 * j
        label(x, 77, n)
        shunt(r, x, 77)
    for j, i in enumerate((34, 35, 36, 37, 38, 17)):
        probe(i, 233 + j % 3 * 23, 100 + j // 3 * 11)
    text(172, 109, "PA8 / PA7     TIM1 CH1 / CH1N")
    text(172, 114, "PB3    marker     /     PA0 and PA1    dual ADC")
    text(172, 119, "PB0     analog enable     /     PA6 and PB6    RX enables")
    section(
        309,
        19,
        145,
        104,
        "06    /    Regulated 5 V input   •   lift one link per measurement",
    )
    block("J1", 321, 40, [], [1, 2, 3, 4], 6, 4, wired=(1, 3, 4))
    passive("R1", 354, 34, "")
    passive("R2", 396, 34, "")
    wire((330, 34), (341, 34), (351, 34))
    label(332, 34, "VIN")
    wire((357, 34), (367, 34), (378, 34), (393, 34))
    label(358, 34, "V5")
    wire((399, 34), (408, 34), (422, 34), (435, 34))
    label(400, 34, "VM")
    for i, x in enumerate((341, 367, 408), 1):
        probe(i, x, 30, True)
        wire((x, 30), (x, 34))
        dot(x, 34)
    shunt("C3", 435, 34)
    for x, n in ((378, "V5"), (422, "VM")):
        flag(n, x, 30)
        wire((x, 30), (x, 34))
        dot(x, 34)
    passive("R4", 366, 48, "L")
    wire((330, 42), (379, 42), (379, 48), (369, 48))
    label(332, 42, "UART_TX")
    passive("R5", 355, 54, "R")
    wire((330, 46), (339, 46), (339, 54), (352, 54))
    label(341, 54, "UART_RX")
    probe(7, 402, 50)
    probe(8, 426, 50)
    block("U4", 343, 73, [1, 3, 2], [5, 4], 8, 4, wired=(1, 3, 5))
    wire((332, 69), (328, 69), (319, 69))
    wire((332, 73), (328, 73), (328, 69))
    dot(328, 69)
    label(319, 69, "V5")
    shunt("C1", 319, 69)
    wire((354, 71), (359, 71), (368, 71), (377, 71))
    label(355, 71, "V33")
    shunt("C2", 368, 71)
    dot(368, 71)
    passive("R3", 380, 71, "")
    wire((383, 71), (386, 71), (388, 71), (395, 71), (405, 71))
    label(389, 71, "AIN")
    flag("AIN", 395, 64)
    wire((395, 64), (395, 71))
    dot(395, 71)
    shunt("C4", 388, 71)
    dot(388, 71)
    for i, x in [(4, 359), (5, 386)]:
        probe(i, x, 66, True)
        wire((x, 66), (x, 71))
    dot(359, 71)
    dot(386, 71)
    block("U5", 416, 75, [1, 3, 2], [6, 5, 4], 8, 4, wired=(1, 3, 5, 6))
    wire((405, 75), (399, 75), (399, 87))
    label(399, 83, "AFE_EN")
    shunt("R9", 399, 87)
    wire((427, 75), (431, 75), (431, 71))
    wire((427, 71), (431, 71), (439, 71))
    dot(431, 71)
    label(432, 71, "AV33")
    shunt("C5", 439, 71)
    probe(6, 439, 65, True)
    wire((439, 65), (439, 71))
    dot(439, 71)
    text(
        315,
        94,
        "R1   Whole head      /      R2   Bridge VM      /      R3   Both receivers",
    )
    text(315, 105, "J1.3 to host RX   /   J1.4 from host TX   /   3.3 V logic only")
    text(
        315,
        112,
        "Open one link with power off. Measure its voltage drop differentially.",
    )
    text(315, 118, "Do not feed the board from SWD or UART.")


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
        "RX 2    /    PA1    /    Disable SEL2 before removing analog power"
        if second
        else "RX 1    /    PA0    /    Disable SEL before removing analog power",
    )
    block(
        "U2",
        194,
        161,
        [1, 16, 2, 3, 14, 15],
        [4, 13, 5, 12, 6, 11, 7, 10, 8, 9],
        8,
        4,
        wired=(8, 9),
    )
    wire((205, 175), (215, 175), (215, 168), (223, 168), (243, 168))
    wire((205, 179), (214, 179), (214, 180), (220, 180), (225, 180), (243, 180))
    label(227, 168, "MUX_A")
    label(228, 180, "MUX_B")
    for i, x, y in [(9, 223, 168), (10, 225, 180)]:
        probe(i, x, y - 4, True)
        wire((x, y - 4), (x, y))
        dot(x, y)
    shunt("R12", 205, 190, "VB")
    shunt("R13", 220, 190, "VB")
    label(205, 190, "MUX_A")
    label(220, 190, "MUX_B")
    wire((220, 180), (220, 190))
    dot(220, 180)
    shunt("C14", 180, 190)
    label(180, 190, "V5")
    probe(11, 193, 201)
    if not second:
        vertical("R10", 184, 218)
        label(184, 215, "V5")
        wire((184, 221), (184, 225), (201, 225), (216, 225))
        dot(184, 225)
        label(187, 225, "VB")
        shunt("R11", 184, 225)
        shunt("C15", 201, 225)
        dot(201, 225)
        probe(20, 216, 225, True)
    else:
        text(176, 219, "VB comes from the shared bias divider in RX 1.")
        text(176, 226, "Swap addresses with RX 1 to estimate channel skew.")
    amplifier(1, 304, 171)
    for j, (y, n) in enumerate([(168, "MUX_A"), (174, "MUX_B")]):
        # The lower branch is offset to keep both capacitor legends clear.
        level = 168 + j * 12
        passive("C" + str(17 + j), 246, level, "")
        passive("R" + str(14 + j), 266, level, "")
        wire((249, level), (263, level))
        label(252, level, "CA" if not j else "CB")
        wire((269, level), (284, level), (285, level), (285, y), (295, y))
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
    wire((285, 180), (285, 189), (285, 199))
    dot(285, 180)
    for r, y in [("R17", 189), ("C20", 199)]:
        passive(r, 300, y, "")
        wire((285, y), (297, y))
        wire((303, y), (313, y))
    wire((313, 189), (313, 199))
    dot(285, 189)
    label(313, 199, "REF")
    probe(12, 330, 166, True)
    wire((330, 166), (330, 171))
    dot(330, 171)
    for j in range(2):
        block("D" + str(j + 9), 252, 198 + 17 * j, [3], [2, 1], 6, 4)
    amplifier(2, 387, 168)
    passive("C21", 346, 171, "")
    wire((330, 171), (343, 171))
    wire((349, 171), (355, 171), (378, 171))
    label(356, 171, "AC2")
    wire((378, 165), (366, 165), (366, 155), (366, 145))
    label(366, 165, "FB2")
    for j, r in enumerate(["R20", "C22"]):
        y = 155 - 10 * j
        passive(r, 387, y, "")
        wire((366, y), (384, y))
        wire((390, y), (404, y))
    wire((404, 145), (404, 155), (404, 168))
    wire((397, 168), (404, 168), (412, 168), (414, 168))
    label(414, 168, "G2")
    dot(366, 155)
    dot(404, 155)
    dot(404, 168)
    shunt("R18", 355, 171, "REF")
    dot(355, 171)
    wire((366, 145), (366, 139), (352, 139))
    passive("R19", 349, 139, "")
    wire((346, 139), (340, 139))
    label(340, 139, "REF", True)
    dot(366, 145)
    vertical("R21", 292, 215)
    label(292, 212, "AV33")
    wire((292, 218), (292, 221), (308, 221), (322, 221))
    dot(292, 221)
    dot(308, 221)
    shunt("R22", 292, 221)
    shunt("C23", 308, 221)
    probe(13, 412, 163, True)
    wire((412, 163), (412, 168))
    wire((414, 168), (420, 168), (420, 195), (366, 195), (366, 221), (381, 221))
    dot(412, 168)
    probe(16, 430, 183)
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
    probe(14, 354, 213, True)
    wire((354, 213), (354, 218))
    passive("R23", 426, 218, "")
    wire((413, 218), (423, 218))
    wire((429, 218), (436, 218), (444, 218))
    label(436, 218, "ADC")
    shunt("C24", 436, 218)
    dot(436, 218)
    probe(15, 444, 214, True)
    wire((444, 214), (444, 218))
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
    wire((239, 235), (233, 235), (233, 244), (241, 244))
    wire((249, 235), (255, 235), (255, 244), (247, 244))
    label(233, 235, "AV33", True)
    label(255, 235, "GND")
    passive("C16", 244, 244, "")
    text(313, 234, "C   /   Midrail follower", 1.5)
    text(375, 234, "D   /   ADC driver", 1.5)
    text(
        313,
        241,
        "Input clamps limit transients. Confirm excursions with the rail off and during startup.",
    )


def main():
    """Write the sheet only after checking that every electrical pin occurs once."""
    text(
        14, 13, "BLUE DOG     /     W1 WIND      +      MASTHEAD ULTRASONIC SENSOR", 2.8
    )
    text(320, 13, "REV B      /      BENCH PROTOTYPE      /      15 DEC 2026", 1.75)
    channels()
    controller()
    global second
    receiver()
    second = True
    receiver()
    second = False
    section(13, 281, 151, 93, "TX    /    Shared bridge and selector")
    block("U6", 65, 316, [1, 8, 7, 6, 5, 4, 9], [2, 3], 8, 4, wired=(2, 3, 5, 6))
    block(
        "U7",
        118,
        316,
        [1, 16, 8, 9, 2, 3, 14, 15],
        [4, 13, 5, 12, 6, 11, 7, 10],
        8,
        4,
        wired=(8, 9),
    )
    for i, x, y in [(47, 84, 314), (48, 95, 318)]:
        wire((76, y), (x, y), (x + 7, y), (x + 7, y - 4), (107, y - 4))
        probe(i, x, y - 4, True)
        wire((x, y - 4), (x, y))
        dot(x, y)
        label(77, y, "TXP" if i == 47 else "TXM")
    for j in range(2):
        yy = 316 + 10 * j
        passive(f"R{24 + j}", 31, yy, "L")
        wire((34, yy), (43, yy), (48, yy), (48, 316 + 4 * j), (54, 316 + 4 * j))
        label(35, yy, "DRIVE_A" if not j else "DRIVE_B")
        probe(18 + j, 43, yy - 4, True)
        wire((43, yy - 4), (43, yy))
        dot(43, yy)
    for j, r in enumerate("C30 C31 C32 R60 R61 R62 R63 R64".split()):
        x = 24 + j * 17
        label(x, 348, parts[r].nets[0])
        shunt(r, x, 348)
    section(
        13, 378, 441, 43, "Bench sequence    /    Keep both piezo terminals floating"
    )
    for j, line in enumerate(
        [
            "A sends to C and D.   C sends to A and B.   B sends to D and C.   D sends to B and A.      Swap both receive assignments for a second frame.",
            "Disable TEN, SEL and SEL2 before changing addresses. Establish analog bias, select both neighbors, then enable the shared bridge.",
            "Compare PWM with RUN low, driven dummy loads, mounted elements without reflector, then 25 and 29 mm gaps. Capture both channels through the burst.",
            "R1 measures the whole head. R2 measures bridge VM only. R3 includes both amplifiers. Square piezo lands are P.",
        ]
    ):
        text(18, 391 + j * 9, line, 1.65)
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
    s = f'(kicad_sch(version 20260306)(generator "eeschema")(uuid "{uid("")}")(paper "User" 600 580)(title_block(title "W1 Wind   /   Masthead ultrasonic sensor")(rev "B")(date "2026-12-15")(company "SV Blue Dog    |    Bench prototype"))'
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
