"""Draw the editable W1 schematic and project symbol library using a 50 mil grid.

Each local label is attached to a pin or wire. The custom sheet keeps all channel
isolation links visible beside their terminals. KiCad exports the netlist used
for verification, independent of the board writer.
"""

from wind_circuit import ARRAYS, DEST, PROJECT, design, uid, SECOND, alternate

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
remap["R8"] = "R62"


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
                f'(wire(pts(xy {absolute(*a)})(xy {absolute(*b)}))(stroke(width 0.19)(type default))(uuid "{guid()}"))'
            )


def dot(x, y):
    """Mark a branch connection on the active sheet."""
    instances.append(
        f'(junction(at {absolute(x, y)})(diameter 0.90)(color 0 0 0 0)(uuid "{guid()}"))'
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
    if second and r != "U1":
        r = remap[r]
    for package, (members, *_) in ARRAYS.items():
        if r in members:
            unit = members.index(r) + 1
            pins = {unit: pins[1], 9 - unit: pins[2]}
            r = package
            break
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
        r.startswith("TP") or (r in ("U1", "U3", "U6") and unit > 1),
    )
    s += prop("Footprint", "Wind:" + q.footprint, x, y, True)
    instances.append(
        s
        + links
        + f'(instances(project "{PROJECT}"(path "/{uid("")}"(reference "{r}")(unit {unit})))))'
    )
    placed.add(r)


def block(r, x, y, left, right, w=9, dy=3, h=None, wired=(), unit=1):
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
    draw(r, x, y, pins, body, 0, -h - 3.8, unit=unit)


def terminal_net(r, i):
    """Map a schematic resistor unit to its isolated pair of lands."""
    for name, (members, *_) in ARRAYS.items():
        if r in members:
            j = members.index(r)
            return parts[name].nets[7 - j if i else j]
    return parts[r].nets[i]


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
    first = 2 if r in ("R4", "C6", "C7", "C8", "C90") else 1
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
            label(x + 6 * side, y, terminal_net(r, i), side == -1)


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


def rail(x, y, name="GND"):
    """Use local power symbols to preserve the existing slash-prefixed nets."""
    ground = name == "GND"
    lib = "Rail_" + name
    ref = "#PWR" + str(len(instances))
    sign = 1 if ground else -1
    if lib not in symbols:
        shape = art((0, 0), (0, 2 * sign))
        if ground:
            shape += (
                art((-1.4, 2), (1.4, 2))
                + art((-0.9, 2.5), (0.9, 2.5))
                + art((-0.4, 3), (0.4, 3))
            )
        else:
            shape += art((-1, -1), (0, -2), (1, -1))
        symbols[lib] = (
            "(power local)(pin_numbers(hide yes))(pin_names(offset 0)(hide yes))(in_bom no)(on_board no)"
            + prop("Reference", "#PWR", 0, 0, True)
            + prop("Value", name, 0, -sign * 4.5)
            + f'(symbol "{lib}_1_1"{shape}(pin power_in line(at 0 0 {90 if ground else 270})(length 0)(name "{name}"{fx(1)})(number "1"{fx(1)})))'
        )
    yy = y + (126 if second else 0)
    instances.append(
        f'(symbol(lib_id "Wind:{lib}")(at {absolute(x, y)} 0)(unit 1)(in_bom no)(on_board no)(dnp no)(uuid "{guid()}")'
        + prop("Reference", ref, x, yy, True)
        + prop("Value", name, x, yy + sign * 4.5)
        + f'(pin "1"(uuid "{uid(ref)}"))(instances(project "{PROJECT}"(path "/{uid("")}"(reference "{ref}")(unit 1)))))'
    )


def branch(x, y, i):
    """Place an accessible probe directly above the tapped node."""
    probe(i, x, y - 4, True)
    wire((x, y - 4), (x, y))
    dot(x, y)


def chain(y, *xs):
    """Join the listed rail nodes and mark interior branches."""
    wire(*[(x, y) for x in xs])
    for x in xs[1:-1]:
        dot(x, y)


def clamp(r, x, y, supply, flip=False):
    """Stack both Schottky junctions between the protected rails."""
    side = 1 if flip else -1
    shape = art((0, -6), (0, 6)) + art((4 * side, 0), (0, 0))
    for t in (-3, 3):
        shape += art((-1.5, t + 1), (1.5, t + 1), (0, t - 1), (-1.5, t + 1)) + art(
            (-1.5, t), (-1.5, t - 1), (1.5, t - 1), (1.5, t - 2)
        )
    draw(
        r,
        x,
        y,
        {3: (6 * side, 0, 180 if flip else 0, 2), 2: (0, -8, 270, 2), 1: (0, 8, 90, 2)},
        shape,
        -7 * side,
        -1,
        True,
    )
    rail(x, y - 8, supply)
    rail(x, y + 8)


def shunt(r, x, y, net="GND"):
    """Run a vertical branch down from an existing rail."""
    vertical(r, x, y + 6)
    wire((x, y), (x, y + 3))
    wire((x, y + 9), (x, y + 12))
    if net == "GND":
        rail(x, y + 12)
    else:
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
            yy = y - 13 + 28 * t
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
            clamp(f"D{k + 1}", 138, yy, "V5")
        wire((138, y + 23), (148, y + 23))
        dot(138, y + 23)
        probe(30 + j, 148, y + 23, True)
        text(
            22,
            y + 27,
            "Lift both drive or sense arms with power off. Keep both terminals floating.",
            1.4,
        )


def controller():
    """Group processor, clock, debug signals, and supply links."""
    section(167, 19, 139, 104, "05    /    STM32   •   1 MS/s capture and burst timing")
    # Digital control and debug. Place the two ADC input units in the receiver paths.
    block(
        "U1",
        201,
        67,
        [38, 37, 8, 3, 4, 16, 17, 18, 22, 25, 26, 27, 29, 39, 7, 45, 0],
        [31, 32, 30, 15, 5, 6, 33, 34, 40, 41, 42, 43, 44, 46, 2],
        9,
        4,
        wired=(38, 37, 8, 7, 45),
    )
    for j, i in enumerate((35, 36, 17)):
        y = 35 + 4 * j
        wire((174, y), (189, y))
        label(180, y, parts["TP" + str(i)].nets[0])
        probe(i, 174, y, True)
    wire((189, 91), (174, 91), (174, 95))
    probe(37, 174, 91, True)
    label(180, 91, "NRST")
    shunt("C9", 174, 95)
    wire((189, 95), (186, 95), (186, 99))
    label(186, 99, "BOOT", True)
    shunt("R6", 186, 99)
    block(
        "U1",
        270,
        61,
        [1, 24, 36, 48, 0, 47, 35, 23, 19],
        [20, 21, 0, 0, 0, 0, 0, 0, 0],
        8,
        4,
        wired=(1, 24, 36, 48, 47, 35, 23, 19, 20, 21),
        unit=2,
    )
    # Four bypasses on each rail. Ground is shared at the bottom.
    for x, end, ground, caps in [
        (255, 259, 233, ("C6", "C7", "C90", "C8")),
        (285, 281, 302, ("C91", "C92", "C10", "C11")),
    ]:
        nodes = sorted(
            set(
                [35, 43, 45, 49, 53, 55, 57, 63, 73]
                if x == 255
                else [35, 43, 45, 49, 55, 63, 73]
            )
        )
        wire(*[(x, y) for y in nodes])
        for y in nodes[1:-1]:
            dot(x, y)
        for y in [45, 49, 53, 57] if x == 255 else [45, 49]:
            wire((x, y), (end, y))
        wire(*[(ground, y) for y in [43, 55, 63, 73, 85]])
        for j, r in enumerate(caps):
            y = [43, 55, 63, 73][j]
            mid = (x + ground) // 2
            passive(r, mid, y, "")
            wire((ground, y), (mid - 3 if ground < x else mid + 3, y))
            wire((mid + 3 if ground < x else mid - 3, y), (x, y))
            if j:
                dot(ground, y)

    passive("R7", 270, 35, "")
    wire((255, 35), (261, 35), (267, 35))
    branch(261, 35, 38)
    rail(255, 35, "V33")
    wire((273, 35), (280, 35), (285, 35))
    flag("VDDA", 280, 30)
    wire((280, 30), (280, 35))
    dot(280, 35)
    rail(285, 35, "VDDA")
    wire((257, 85), (257, 77), (257, 73), (257, 69), (257, 65))
    for y in (65, 69, 73, 77):
        wire((257, y), (259, y))
        if y != 65:
            dot(257, y)
    chain(85, 233, 257, 270, 294, 302)
    rail(270, 85)
    wire((294, 85), (294, 81))
    probe(34, 294, 81, True)
    text(
        232,
        100,
        "U1A   /   Control, SWD and UART      •      U1B   /   Supply and reference",
    )
    text(232, 107, "U1C and U1D   /   See the two analog paths below.")
    text(232, 114, "TP38 is a voltage sense point. Do not power the board here.")
    section(
        309,
        19,
        145,
        104,
        "06    /    Regulated 5 V input   •   lift one link per measurement",
    )
    block("J1", 321, 44, [], [1, 0, 3, 4, 0, 2], 6, 4, wired=(1, 2, 3, 4))
    wire((330, 54), (332, 54))
    rail(332, 54)
    passive("R1", 354, 34, "")
    passive("R2", 396, 34, "")
    wire((330, 34), (341, 34), (351, 34))
    label(332, 34, "VIN")
    wire((357, 34), (361, 34), (367, 34), (378, 34), (393, 34))
    rail(361, 34, "V5")
    dot(361, 34)
    wire((399, 34), (408, 34), (422, 34), (435, 34))

    for i, x in enumerate((341, 367, 408), 1):
        probe(i, x, 30, True)
        wire((x, 30), (x, 34))
        dot(x, 34)
    shunt("C3", 435, 34)
    wire((435, 46), (444, 46))
    dot(435, 46)
    probe(7, 444, 46, True)
    rail(435, 34, "VM")
    for x, n in ((378, "V5"), (422, "VM")):
        flag(n, x, 30)
        wire((x, 30), (x, 34))
        dot(x, 34)
    passive("R4", 355, 44, "")
    wire((358, 44), (363, 44))
    label(363, 44, "TXD")
    wire((330, 42), (346, 42), (346, 44), (352, 44))
    label(332, 42, "UART_TX")
    passive("R5", 355, 54, "R")
    wire((330, 46), (339, 46), (339, 54), (352, 54))
    label(341, 54, "UART_RX")

    block("U4", 343, 73, [1, 3, 2], [5, 4], 8, 4, wired=(1, 2, 3, 5))

    rail(319, 69, "V5")
    wire((332, 77), (330, 77), (330, 87))
    for x, y, r in [(319, 69, "C1"), (368, 71, "C2"), (388, 71, "C4"), (439, 71, "C5")]:
        vertical(r, x, 78)
        wire((x, y), (x, 75))
        wire((x, 81), (x, 87))
    chain(87, 319, 330, 343, 368)
    rail(343, 87)
    rail(368, 71, "V33")
    chain(87, 388, 396, 403, 417, 439)
    rail(417, 87)
    wire((403, 87), (403, 79), (405, 79))
    wire((439, 87), (446, 87))
    dot(439, 87)
    probe(8, 446, 87, True)
    rail(446, 71, "AV33")
    wire((439, 71), (446, 71))

    wire((332, 69), (328, 69), (319, 69))
    wire((332, 73), (328, 73), (328, 69))
    dot(328, 69)

    wire((354, 71), (359, 71), (368, 71), (377, 71))

    dot(368, 71)
    passive("R3", 380, 71, "")
    wire((383, 71), (386, 71), (388, 71), (395, 71), (405, 71))
    label(389, 71, "AIN")
    flag("AIN", 395, 64)
    wire((395, 64), (395, 71))
    dot(395, 71)
    dot(388, 71)
    for i, x in [(4, 359), (5, 386)]:
        probe(i, x, 66, True)
        wire((x, 66), (x, 71))
    dot(359, 71)
    dot(386, 71)
    block("U5", 416, 75, [1, 3, 2], [6, 5, 4], 8, 4, wired=(1, 2, 3, 5, 6))
    wire((405, 75), (396, 75), (396, 76))
    label(398, 75, "AFE_EN", True)
    vertical("R9", 396, 79)
    wire((396, 82), (396, 87))
    wire((427, 75), (431, 75), (431, 71))
    wire((427, 71), (431, 71), (435, 71), (439, 71))
    dot(431, 71)

    probe(6, 435, 64, True)
    wire((435, 64), (435, 71))
    dot(435, 71)
    dot(439, 71)
    text(
        315,
        98,
        "R1   Whole head      /      R2   Buffer VM      /      R3   Both receivers",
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
    out, minus, plus = [(1, 2, 3), (7, 6, 5)][unit - 1]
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
    """Place the selector and the differential input stage in signal order."""
    section(
        167,
        126,
        287,
        122,
        "RX 2    /    PB14    /    Disable SEL2 before removing analog power"
        if second
        else "RX 1    /    PA1    /    Disable SEL before removing analog power",
    )
    block(
        "U2",
        194,
        165,
        [4, 13, 5, 12, 6, 11, 7, 10, 1, 16, 3, 2],
        [14, 0, 0, 0, 0, 0, 0, 8, 9, 0, 0, 15],
        8,
        4,
        wired=(14, 15, 2, 8, 9),
    )
    wire((205, 143), (219, 143), (226, 143))
    rail(219, 143, "V5")
    dot(219, 143)
    shunt("C14", 226, 143)
    wire((205, 187), (209, 187), (209, 201), (213, 201))
    dot(209, 201)
    rail(209, 201)
    probe(11, 213, 201, True)
    wire((183, 187), (176, 187))
    label(176, 187, "SEL", True)
    shunt("R8", 176, 187)
    wire((205, 171), (215, 171), (215, 168), (223, 168), (235, 168), (243, 168))
    wire((205, 175), (216, 175), (216, 180), (220, 180), (225, 180), (243, 180))
    label(226, 168, "MUX_A")
    label(228, 180, "MUX_B")
    branch(223, 168, 9)
    branch(225, 180, 10)
    # A single bias rail serves both selector outputs.
    for x, r, top in [(235, "R12", 168), (220, "R13", 180)]:
        vertical(r, x, 190)
        wire((x, top), (x, 187))
        dot(x, top)
        wire((x, 193), (x, 198))
    wire((235, 198), (220, 198))
    label(225, 198, "VB")
    if not second:
        vertical("R10", 184, 218)
        rail(184, 215, "V5")
        wire((184, 221), (184, 225), (201, 225), (209, 225), (216, 225))
        wire((220, 198), (220, 208), (216, 208), (216, 225))
        dot(220, 198)
        branch(209, 225, 20)
        dot(184, 225)
        label(187, 225, "VB")
        vertical("R11", 184, 231)
        vertical("C15", 201, 231)
        for x in (184, 201):
            wire((x, 225), (x, 228))
            wire((x, 234), (x, 237))
        chain(237, 184, 193, 201)
        rail(193, 237)
        dot(201, 225)

    else:
        text(176, 219, "VB comes from the shared bias divider in RX 1.")
        text(176, 226, "Swap addresses with RX 1 to estimate channel skew.")
    amplifier(2 if second else 1, 304, 171)
    for j, (y, n) in enumerate([(168, "MUX_A"), (174, "MUX_B")]):
        # The lower branch is offset to keep both capacitor legends clear.
        level = 168 + j * 12
        passive("C" + str(17 + j), 246, level, "")
        passive("R" + str(14 + j), 266, level, "")
        wire((249, level), (263, level))
        label(252, level, "CA" if not j else "CB")
        wire((269, level), (278, level), (284, level), (285, level), (285, y), (295, y))
        label(270, level, "MINUS" if not j else "PLUS")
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
    for j, (yy, level) in enumerate(((146, 168), (218, 180))):
        clamp("D" + str(j + 9), 284 if j else 272, yy, "AV33", not j)
        wire((278, yy), (278, level))
        dot(278, level)
    wire((330, 171), (350, 171), (363, 171))
    branch(350, 171, 13)
    block(
        "U1",
        376,
        175,
        [0, 28, 13, 0, 0] if second else [0, 9, 11, 0, 12],
        [14 if second else 10],
        10,
        4,
        wired=(28, 13, 14) if second else (9, 11, 12, 10),
        unit=4 if second else 3,
    )

    wire((363, 175), (345, 175), (345, 199))
    wire((313, 199), (331, 199), (345, 199))
    dot(313, 199)
    branch(331, 199, 14)
    if not second:
        wire((363, 183), (355, 183), (355, 199), (345, 199))
        dot(345, 199)
        text(357, 191, "DAC1")
    wire((389, 175), (412, 175))
    label(391, 175, "PGA1_TEST")
    probe(15, 412, 175, True)
    wire((284, 226), (300, 226))
    dot(284, 226)
    probe(16, 300, 226, True)
    text(
        348,
        146,
        "U1D    /    OPAMP2 to ADC2 IN16"
        if second
        else "U1C    /    OPAMP1 to ADC1 IN13",
        2,
    )
    text(
        348,
        154,
        "PB14   /   VINP     •     PA5   /   VINM0"
        if second
        else "PA1   /   VINP     •     PA3   /   VINM0",
    )
    text(348, 207, "REF comes from DAC1 on PA4. Confirm settling before capture.")
    text(
        348,
        214,
        "PA6 test output requires external mode."
        if second
        else "PA2 test output requires external mode.",
    )
    text(348, 221, "Use paired DMA records in internal mode. Check clipping and skew.")
    if not second:
        draw(
            "U3",
            244,
            228,
            {8: (-5, -3, 0, 2), 4: (-5, 3, 0, 2)},
            art((-3, -5), (3, -5), (3, 5), (-3, 5), (-3, -5)),
            0,
            -9,
            False,
            3,
        )
        wire((239, 225), (233, 225), (224, 225))
        wire((239, 231), (233, 231), (233, 237), (224, 237))
        rail(233, 225, "AV33")
        dot(233, 225)
        dot(233, 237)
        rail(233, 237)
        vertical("C16", 224, 231)
        wire((224, 225), (224, 228))
        wire((224, 234), (224, 237))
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
    text(320, 13, "REV D      /      BENCH PROTOTYPE      /      16 DEC 2026", 1.75)
    channels()
    controller()
    global second
    receiver()
    second = True
    receiver()
    second = False
    section(13, 281, 151, 93, "TX    /    Shared buffer and selector")
    draw(
        "U6",
        65,
        328,
        {
            14: (0, -13, 270, 3),
            2: (-11, -6, 0, 3),
            5: (-11, 0, 0, 3),
            1: (-11, 5, 0, 3),
            4: (-11, 8, 0, 3),
            3: (11, -6, 180, 3),
            6: (11, 0, 180, 3),
            7: (0, 13, 90, 3),
        },
        art((-8, -10), (8, -10), (8, 10), (-8, 10), (-8, -10)),
        10,
        -21,
    )
    wire((65, 315), (65, 300), (52, 300))
    rail(65, 300, "VM")
    shunt("C30", 52, 300)
    rail(65, 341)
    wire((54, 336), (51, 336))
    dot(51, 336)
    block("U6", 80, 354, [9, 10, 12, 13], [8, 11], 6, 4, wired=(9, 10, 12, 13), unit=2)
    wire((68, 348), (68, 352), (68, 356), (68, 360), (68, 362))
    for y in (348, 352, 356, 360):
        wire((68, y), (71, y))
        if y != 348:
            dot(68, y)
    rail(68, 362)
    block(
        "U7",
        124,
        325,
        [14, 1, 16, 8, 9, 3, 2, 15],
        [4, 13, 5, 12, 6, 11, 7, 10],
        8,
        6,
        wired=(8, 9, 14, 15, 2),
    )
    wire((113, 304), (106, 304), (106, 298), (97, 298))
    rail(106, 298, "V5")
    dot(106, 298)
    shunt("C32", 97, 298)
    wire((113, 346), (110, 346), (110, 351))
    rail(110, 351)
    for j in range(2):
        y = 322 + 6 * j
        x = 93 + 4 * j
        passive(f"R{26 + j}", 87, y, "")
        wire((76, y), (84, y))
        label(77, y, "OUTP" if not j else "OUTM")
        wire((90, y), (x, y), (113, y))
        if j:
            wire((x, y), (x, 335), (x - 5, 335))
            dot(x, y)
            probe(48, x - 5, 335, True)
        else:
            branch(x, y, 47)
        label(101, y, "TXP" if not j else "TXM")
        yy = 322 + 10 * j
        passive(f"R{24 + j}", 27, yy, "L")
        xx = 37 + 9 * j
        wire((30, yy), (xx - 5, yy), (xx, yy), (48, yy), (48, y), (54, y))
        branch(xx, yy, 18 + j)
        label(39 if not j else 31, yy, "DRIVE_A" if not j else "DRIVE_B")
        dot(xx - 5, yy)
        if j:
            wire((41, yy), (41, 343))
            shunt("R64", 41, 343)
        else:
            wire((32, yy), (32, 297), (23, 297))
            shunt("R63", 23, 297)
    for x, y, end, r, n in [(51, 333, 54, "R60", "RUN"), (103, 340, 113, "R61", "TEN")]:
        if r == "R60":
            wire((end, y), (x, y), (x, 336), (x, 343))
        else:
            wire((end, y), (x, y), (x, 343))
        label(x, y, n, True)
        shunt(r, x, 343)
    text(75, 370, "RUN low disables the buffer. TEN low isolates the selector.")
    section(
        13, 378, 441, 43, "Bench sequence    /    Keep both piezo terminals floating"
    )
    for j, line in enumerate(
        [
            "A sends to C and D.   C sends to A and B.   B sends to D and C.   D sends to B and A.      Swap both receive assignments for a second frame.",
            "Disable TEN, SEL and SEL2 before changing addresses. Establish analog bias, select both neighbors, then enable the shared buffer.",
            "Compare PWM with RUN low, driven dummy loads, mounted elements without reflector, then 25 and 29 mm gaps. Capture both channels through the burst.",
            "R1 measures the whole head. R2 measures buffer VM only. R3 covers U3 and its switch only. Square piezo lands are P.",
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
    s = f'(kicad_sch(version 20260306)(generator "eeschema")(uuid "{uid("")}")(paper "User" 600 580)(title_block(title "W1 Wind   /   Masthead ultrasonic sensor")(rev "D")(date "2026-12-16")(company "SV Blue Dog    |    Bench prototype"))'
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
