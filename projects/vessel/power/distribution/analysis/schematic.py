"""Generate traceable PD1 circuits on a 1.27 mm grid. Drawing coordinates use 100 mil units."""

from collections import defaultdict
from heapq import heappop, heappush
from circuit import OUT, parts, sheets, uid, csv, json


def mm(x):
    """Convert diagram units to millimetres."""
    return round(x * 2.54, 4)


def xy(q):
    """Format grid coordinates for KiCad."""
    return f"{mm(q[0])} {mm(q[1])}"


def effect(s=1.12, j=""):
    """Set drawing typography."""
    return f"(effects(font(size {s} {s})){j})"


def text(t, x, y, s=1.6):
    """Place a left-aligned annotation."""
    return f'(text "{t}" (exclude_from_sim no)(at {xy((x, y))} 0){effect(s, "(justify left)")} (uuid "{uid((t, x, y))}"))'


def prop(n, v, x, y, hide=False, left=False):
    """Place a symbol field."""
    style = "(hide yes)" if hide else "(justify left)" if left else ""
    return f'(property "{n}" "{v}"(at {xy((x, y))} 0){effect(1.16, style)})'


def page(name, title, body, paper="A2"):
    """Wrap an editable drawing."""
    return f'(kicad_sch(version 20231120)(generator "eeschema")(uuid "{uid(name)}")(paper "{paper}")(title_block(title "PD1   /   {title}")(rev "D")(company "SV BLUE DOG     |     SC-01     /     ENGINEERING PROTOTYPE")) {body})'


def shape(path):
    """Draw strokes inside a symbol."""
    return (
        "(polyline(pts"
        + "".join(f"(xy {xy(q)})" for q in path)
        + ")(stroke(width 0.254)(type default))(fill(type none)))"
    )


def wire(a, b):
    """Emit one span between junctions or corners."""
    return f'(wire(pts(xy {xy(a)})(xy {xy(b)}))(stroke(width 0.18)(type default))(uuid "{uid((pg, a, b))}"))'


def add(a, b):
    """Add coordinate pairs."""
    return a[0] + b[0], a[1] + b[1]


dirs = [(1, 0), (0, 1), (-1, 0), (0, -1)]
power = {"GND", "AON_3V3", "BANK"}
ports = {}
for i, j, names in [
    (1, 2, "PV_IN CHG_ALLOW"),
    (2, 4, "CH_SCL CH_SDA CH_INT ST1 ST2 PV_OK CHG_REQ PACK_PERMIT"),
    (
        3,
        4,
        "RESET_N BUS_OK KICK HOST_EN HEART HOST_OK LOCAL_RUN RAIL_OK OWNER_OK MOTION_OK PS1_OK ARM DRIVE_EN",
    ),
    (4, 5, "NAV_EN RADIO_EN ESC_EN HOST5 NAV3 ESC HOST_EN"),
    (4, 6, "LAB_EN LOGIC_EN AXIS_4S VM DRIVE_EN"),
]:
    for n in names.split():
        ports.setdefault(n, []).extend(k for k in (i, j) if k not in ports.get(n, []))

ports.update(BANK=[2, 3, 5, 6], AON_3V3=[2, 3, 4])


def interface_direction(n, i):
    """Report interface direction as seen from the child sheet."""
    if n == "AON_3V3":
        return "output" if i == 3 else "input"
    if n in ("CH_SCL", "CH_SDA", "BANK"):
        return "bidirectional"
    source = {
        1: "PV_IN",
        2: "CHG_ALLOW CH_INT ST1 ST2 PV_OK",
        3: "BUS_OK RESET_N HOST_OK HEART LOCAL_RUN RAIL_OK OWNER_OK MOTION_OK DRIVE_EN",
        4: "KICK ARM PS1_OK HOST_EN ESC_EN LAB_EN LOGIC_EN NAV_EN RADIO_EN CHG_REQ PACK_PERMIT",
        5: "HOST5 NAV3 ESC",
        6: "AXIS_4S VM",
    }
    return "output" if n in source[i].split() else "input"


def block(title, x, y):
    """Start a connected circuit. Named interfaces may cross circuit boundaries."""
    global group
    group = title
    objects.append(text(title, x, y, 1.85))
    box(x, y, x + len(title) * 0.42, y)


def box(x, y, u, v):
    """Reserve symbol and field space."""
    blocked.update(
        (i, j) for i in range(int(x), int(u) + 1) for j in range(int(y), int(v) + 1)
    )


def place(r, x, y, left="", right="", top="", bottom="", w=5, vertical=False, unit=1):
    """Place one symbol unit. Space-separated pin groups use commas for physically common pads."""
    p = parts[r]
    small = r[0] in "RCLDF"
    name = "P_" + r
    if small:
        left, right, top, bottom = (
            ("", "", "1", "2") if vertical else ("1", "2", "", "")
        )
        w = h = 1
        sign = shape([(-1, -0.39), (1, -0.39), (1, 0.39), (-1, 0.39), (-1, -0.39)])
        if r[0] == "F":
            sign += shape([(-1, 0), (1, 0)])
        if r[0] == "L":
            sign = shape(
                [
                    (-1, 0),
                    (-0.75, 0.5),
                    (-0.5, 0),
                    (-0.25, 0.5),
                    (0, 0),
                    (0.25, 0.5),
                    (0.5, 0),
                    (0.75, 0.5),
                    (1, 0),
                ]
            )
        if r[0] == "D":
            sign = (
                shape([(-1, 0), (1, 0)])
                + shape([(-0.52, -0.6), (-0.52, 0.6)])
                + shape([(-0.52, 0), (0.52, 0.6), (0.52, -0.6), (-0.52, 0)])
            )
        if r[0] == "C":
            sign = "".join(
                shape([(s, 0), (0.25 * s, 0)])
                + shape([(0.25 * s, 0.7), (0.25 * s, -0.7)])
                for s in (-1, 1)
            )
        if vertical:
            import re

            sign = re.sub(
                r"\(xy ([-.\d]+) ([-.\d]+)\)",
                lambda m: f"(xy {m[2]} {-float(m[1])})",
                sign,
            )
    else:
        h = max(2, len(left.split()), len(right.split()))
        sign = f"(rectangle(start {xy((-w, h))})(end {xy((w, -h))})(stroke(width .254)(type default))(fill(type background)))"
    if r[0] == "Q" and len(p["nets"]) == 3:
        # Drain above source, with the gate on the command side.
        side = 1 if left == "1" else -1
        sign = shape([(-w * side, 0), (-0.7 * side, 0)]) + shape(
            [(-0.7 * side, 1), (-0.7 * side, -1)]
        )
        sign += shape(
            [(w * side, 0), (2 * side, 0), (2 * side, 1.2), (0, 1.2), (0, 1)]
        ) + shape([(0, -1), (0, -2)])
        for a in (-0.85, 0, 0.85):
            sign += shape([(0, a - 0.29), (0, a + 0.29)])
        sign += shape([(0, 0), (side, 0), (side, -1.35), (0, -1.35)]) + shape(
            [(0.2 * side, 0), (0.7 * side, 0.23), (0.7 * side, -0.23), (0.2 * side, 0)]
        )
        for a, t in [(-side, "G"), (side, "D")]:
            sign += f'(text "{t}" (at {xy((a * 3, 0.66))} 0){effect(0.93)})'
        sign += f'(text "S" (at {xy((-side, -1.65))} 0){effect(0.93)})'
    if r[0] == "Q" and len(p["nets"]) == 8:
        # Rotated MOSFET channel, gate below. Arrow points from P to N.
        source = 1 if right.startswith("1") else -1
        arrow = source * (1 if p["val"] == "AO4407A" else -1)
        sign = shape([(-5, 0), (-1.4, 0), (-1.4, -0.65)]) + shape(
            [(5, 0), (1.4, 0), (1.4, -0.65)]
        )
        for a in (-1.4, 0, 1.4):
            sign += shape([(a - 0.5, -0.65), (a + 0.5, -0.65)])
        sign += shape([(-1.85, -1.08), (1.85, -1.08)]) + shape([(0, -2), (0, -1.08)])
        sign += shape([(source * 1.4, 0), (source * 1.4, 0.72), (0, 0.72), (0, -0.65)])
        dy = 0.3 if p["val"] == "AO4407A" else -0.3
        sign += shape(
            [(-0.26, 0.04 - dy), (0, 0.04 + dy), (0.26, 0.04 - dy), (-0.26, 0.04 - dy)]
        )
        sign += shape([(-1.4, 0), (-1.4, 1.4), (1.4, 1.4), (1.4, 0)])
        sign += shape(
            [
                (-arrow * 0.37, 1.07),
                (arrow * 0.37, 1.4),
                (-arrow * 0.37, 1.73),
                (-arrow * 0.37, 1.07),
            ]
        ) + shape([(arrow * 0.37, 1.03), (arrow * 0.37, 1.77)])
        for side, t in [(source, "S 1-3"), (-source, "D 5-8")]:
            sign += f'(text "{t}" (at {xy((side * 3.4, 0.66))} 0){effect(0.93)})'
    head = (
        f'(symbol "PD1:{name}" (pin_names(offset .65) {"(hide yes)" if small or r[0] == "J" or r[0] == "Q" else ""}) {"(pin_numbers(hide yes))" if small else ""}(exclude_from_sim no)(in_bom yes)(on_board yes)'
        + prop("Reference", r[0], 0, h + 2)
        + prop("Value", p["val"], 0, h + 1)
        + prop("Footprint", p["fp"], 0, 0, True)
    )
    body = pins = ""
    for d, s in enumerate((right, bottom, left, top)):
        for j, token in enumerate(s.split()):
            offset = 2 * j - len(s.split()) + 1
            if token == "_":
                continue
            dx, dy = dirs[d]
            a = (w + 1) * dx + offset * abs(dy)
            b = (h + 1) * dy + offset * abs(dx)
            pt = (x + a, y + b)
            nums = list(map(int, token.split(",")))
            assert len({p["nets"][k - 1] for k in nums}) == 1, (r, token)
            for z, k in enumerate(nums):
                net = p["nets"][k - 1]
                pin = p["names"][k - 1]
                assert (r, k) not in seen, (r, k)
                seen.add((r, k))
                typ = (
                    "power_out"
                    if (r, k) in {("J1", 1), ("J1", 3), ("L1", 2)}
                    else "passive"
                )
                if r[0] == "U" and net != "-":
                    if pin in "Y Q HIDRV1 HIDRV2 LODRV1 LODRV2 SO GATE".split():
                        typ = "output"
                    if pin in "WDO# RESET# INT# PG#".split():
                        typ = "open_collector"
                    if pin in "CLK CLR# PRE# CTL WDI MR# TS A B D CE#".split():
                        typ = "input"
                    if pin in ["SDA", "SCL"] or (r == "U30" and pin.startswith("P")):
                        typ = "bidirectional"
                if r[0] == "Q" and len(p["nets"]) == 8 and k == 4:
                    pin = "G"
                if len(nums) > 1 and not z:
                    pin += "/" + "/".join(map(str, nums[1:]))
                body += f'(pin {typ} line(at {xy((a, -b))} {(180 - 90 * d) % 360})(length 2.54) {"hide" if z else ""}(name "{pin}" {effect(0.97)})(number "{k}" {effect(0.93)}))'
                pins += f'(pin "{k}"(uuid "{uid((r, k - 1))}"))'
            if net == "-":
                objects.append(f'(no_connect(at {xy(pt)})(uuid "{uid((r, k, "nc"))}"))')
            else:
                section = group
                if (
                    net == "GND"
                    and idx == 1
                    and x < 220
                    and y < 110
                    and r not in ("J10", "J11")
                ):
                    section += str((y - 10) // 24)
                if net == "GND" and idx == 2:
                    section += str(x // 47) + str(y // 60)
                if net == "GND" and idx == 4 and y < 105:
                    section += str(x // 55) + str(y // 38)
                points[section, net].append((pt, d))
            reserved.add(pt)
    defs.setdefault(r, [head, []])[1].append(f'(symbol "{name}_{unit}_1" {sign}{body})')
    u = uid(r if unit == 1 else r + str(unit))
    fields = f'(symbol(lib_id "PD1:{name}")(at {xy((x, y))} 0)(unit {unit})(exclude_from_sim no)(in_bom yes)(on_board yes)(dnp {"yes" if p["dnp"] else "no"})(uuid "{u}")'
    if small:
        box(x, y, x, y)
        if vertical:
            fields += prop("Reference", r, x + 0.85, y - 0.56, left=True) + prop(
                "Value", p["val"], x + 0.85, y + 0.56, left=True
            )
            box(x + 1, y - 1, x + 1 + max(len(r), len(p["val"])) * 0.32, y + 1)
        else:
            fields += prop("Reference", r, x, y - 1) + prop("Value", p["val"], x, y + 1)
            box(x - 1, y - 1, x + 1, y + 1)
    else:
        box(x - w, y - h, x + w, y + h)
        if top:
            fields += prop("Reference", r, x - w, y - h - 2, left=True) + prop(
                "Value", p["val"], x - w, y - h - 1, left=True
            )
            box(x - w, y - h - 2, x - w + len(p["val"]) * 0.32, y - h - 1)
        else:
            fields += prop("Reference", r, x, y - h - 2) + prop(
                "Value", p["val"], x, y - h - 1
            )
            box(x - 2, y - h - 2, x + 2, y - h - 1)
    objects.append(
        fields
        + prop("Footprint", p["fp"], x, y, True)
        + pins
        + f'(instances(project "PD1"(path "/{uid("root")}/{uid(pg)}"(reference "{r}")(unit {unit})))))'
    )


def v(r, x, y):
    """Place a shunt or series element vertically."""
    place(r, x, y, vertical=True)


def fet(i, x, y, reverse=False):
    """Group power MOSFET pads by terminal and expose the gate underneath."""
    a, b = "1,2,3", "5,6,7,8"
    place(f"Q{i}", x, y, b if reverse else a, a if reverse else b, bottom="4", w=5)


def occupy(path, net):
    """Record unit wire edges, keeping unrelated crossings independent."""
    for a, b in zip(path, path[1:]):
        graph[net][a].add(b)
        graph[net][b].add(a)
        used[a].add(net)
        used[b].add(net)


def link(start, tree, net):
    """Join the closest local branch using straight runs and sparse crossings."""
    mx, my = min(tree, key=lambda p: abs(p[0] - start[0]) + abs(p[1] - start[1]))
    q = [(0, 0, start, -1)]
    prev = {(start, -1): None}
    dist = {(start, -1): 0}
    while q:
        _, cost, a, d = heappop(q)
        if dist[a, d] != cost:
            continue
        if a in tree and len(used[a]) <= 1 and len(graph[net].get(a, ())) < 3:
            path = []
            key = (a, d)
            while key:
                path.append(key[0])
                key = prev[key]
            occupy(path, net)
            return path
        for j, delta in enumerate(dirs):
            b = add(a, delta)
            if (
                b in blocked
                or b in reserved
                or not (5 <= b[0] <= 228 and 8 <= b[1] <= 151)
            ):
                continue
            if used.get(a, set()) - {net} and d != j:
                continue
            if b in used and used[b] - {net}:
                if len(used[b]) > 1:
                    continue
                other = next(iter(used[b]))
                nn = graph[other][b]
                if len(nn) != 2 or a in nn or add(b, delta) in nn:
                    continue
            nc = (
                cost
                + 1
                + 6 * (d >= 0 and d != j)
                + 9 * bool(used.get(b, set()) - {net})
            )
            if nc < dist.get((b, j), 1e9):
                dist[b, j] = nc
                prev[b, j] = (a, d)
                heappush(q, (nc + abs(b[0] - mx) + abs(b[1] - my), nc, b, j))
    raise ValueError((pg, net, start, tree))


def tag(net, tree, kind):
    """Attach one named interface to the local wired tree."""
    best = None
    for a in sorted(tree):
        if len(used[a]) > 1 or len(graph[net][a]) >= 3:
            continue
        for j in [0, 2, 3, 1]:
            path = [a]
            dx, dy = dirs[j]
            for i in range(0, 10):
                b = (a[0] + dx * i, a[1] + dy * i)
                if i:
                    if b in blocked or b in reserved or b in used:
                        break
                    path.append(b)
                if not i and (
                    len(graph[net][a]) != 1
                    or add(a, dirs[(j + 2) % 4]) not in graph[net][a]
                ):
                    continue
                size = (
                    1
                    if net in power and kind != "hierarchical_label"
                    else int(0.36 * len(net) + 2)
                )
                cells = {
                    (b[0] + dx * t + abs(dy) * s, b[1] + dy * t + abs(dx) * s)
                    for t in range(1, size + 1)
                    for s in (-0.5, 0, 0.5)
                }
                cells = {(int(x), int(y)) for x, y in cells}
                if net in power and kind != "hierarchical_label":
                    direction = 1 if net == "GND" else -1
                    cells |= {
                        (b[0] + k, b[1] + 2 * direction) for k in range(-1, 2)
                    } | {(b[0], b[1] + direction)}
                    if j % 2 == 1 and dy != direction:
                        continue
                if any(
                    q in used
                    or q in blocked
                    or q in reserved
                    or not (4 <= q[0] <= 229 and 7 <= q[1] <= 154)
                    for q in cells
                ):
                    continue
                score = (
                    i * 3
                    + ((1 - j % 2) * 3 if net in power else (j % 2) * 6)
                    + len(graph[net][a])
                )
                if best is None or score < best[0]:
                    best = score, path[:], j, cells
                break
    if not best:
        assert net not in power, (pg, net, tree)
        b = max(
            sorted(tree),
            key=lambda q: sum(
                (q[0] + i, q[1]) in tree and len(used[q[0] + i, q[1]]) == 1
                for i in range(7)
            ),
        )
        print("inline", net, b)
        best = 0, [b], 0, set()
    _, path, j, cells = best
    occupy(path, net)
    blocked.update(cells)
    b = path[-1]
    reserved.add(b)
    if net in power:
        if kind == "hierarchical_label":
            just = "left" if j in (0, 3) else "right"
            objects.append(
                f'(hierarchical_label "{net}" (shape {interface_direction(net, idx)})(at {xy(b)} {(-90 * j) % 360}){effect(1.04, "(justify " + just + ")")}(uuid "{uid((pg, net, b))}"))'
            )
        else:
            power_symbol(net, b)
    else:
        just = "left" if j in (0, 3) else "right"
        objects.append(
            f'({kind} "{net}" (shape {interface_direction(net, idx) if kind == "hierarchical_label" else "bidirectional"})(at {xy(b)} {(-90 * j) % 360}){effect(1.04, "(justify " + just + ")")}(uuid "{uid((pg, net, b))}"))'
        )


def power_symbol(n, b):
    """Emit native global supply or return symbols on the end of a rail."""
    sign = (
        shape([(-0.52, -0.48), (0.52, -0.48)])
        + shape([(-0.3, -0.7), (0.3, -0.7)])
        + shape([(-0.1, -0.92), (0.1, -0.92)])
        + shape([(0, 0), (0, -0.48)])
        if n == "GND"
        else shape([(0, 0), (0, 1), (-0.4, 0.5), (0, 1), (0.4, 0.5)])
    )
    name = "Rail_" + n
    dy = -1.6 if n == "GND" else 1.65
    head = (
        f'(symbol "PD1:{name}" (power)(pin_names(offset 0))(exclude_from_sim no)(in_bom yes)(on_board yes)'
        + prop("Reference", "#PWR", 0, 0, True)
        + prop("Value", n, 0, dy)
    )
    defs[name] = [
        head,
        [
            f'(symbol "{name}_0_1" {sign})(symbol "{name}_1_1"(pin power_in line(at 0 0 90)(length 0) hide(name "{n}" {effect()})(number "1" {effect()})))'
        ],
    ]
    r = f"#PWR{len(powerids) + 1:04}"
    powerids.add(r)
    objects.append(
        f'(symbol(lib_id "PD1:{name}")(at {xy(b)} 0)(unit 1)(exclude_from_sim no)(in_bom yes)(on_board yes)(dnp no)(uuid "{uid(r)}")'
        + prop("Reference", r, *b, True)
        + prop("Value", n, b[0], b[1] - dy)
        + f'(pin "1"(uuid "{uid(r + "pin")}"))(instances(project "PD1"(path "/{uid("root")}/{uid(pg)}"(reference "{r}")(unit 1)))))'
    )


def connect():
    """Wire each functional block and split only at genuine branch points."""
    trees = {}
    for key, ends in points.items():
        trees[key] = []
        for a, d in ends:
            b = add(a, dirs[d])
            assert b not in blocked and b not in reserved and not used[b] - {key[1]}, (
                key,
                a,
                b,
            )
            occupy([a, b], key[1])
            trees[key].append(b)
    for (_, net), ends in trees.items():
        if net in power and len(ends) == 1:
            x, y = ends[0]
            d = 1 if net == "GND" else -1
            reserved.update([(x, y + d), (x, y + 2 * d)])

    def spread(t):
        return sum(max(v) - min(v) for v in zip(*trees[t]))

    for key in sorted(trees, key=spread):
        ends = trees[key]
        tree = {ends.pop(0)}
        net = key[1]
        while ends:
            b = min(
                ends, key=lambda q: min(abs(q[0] - u) + abs(q[1] - v) for u, v in tree)
            )
            ends.remove(b)
            if b not in tree:
                tree.update(link(b, tree, net))
        trees[key] = tree
    reserved.difference_update(
        [
            (x, y + d)
            for (g, n), pts in points.items()
            if n in power and len(pts) == 1
            for x, y in trees[g, n]
            for d in ((1, 2) if n == "GND" else (-1, -2))
        ]
    )
    done = set()
    for key in sorted(trees, key=lambda k: len(trees[k])):
        n = key[1]
        hier = n in ports and idx in ports[n] and n not in done
        tag(n, trees[key], "hierarchical_label" if hier else "global_label")
        done.add(n)
    for n, edges in graph.items():
        stops = {
            a
            for a, nn in edges.items()
            if len(nn) != 2
            or len({b[0] for b in nn}) == 2
            and len({b[1] for b in nn}) == 2
            or a in reserved
        }
        for a in sorted(stops):
            if len(edges[a]) > 2:
                objects.append(
                    f'(junction(at {xy(a)})(diameter 0.96)(color 0 93 55 1)(uuid "{uid((pg, a))}"))'
                )
            for b in edges[a]:
                prev = a
                while b not in stops:
                    prev, b = b, next(iter(edges[b] - {prev}))
                if a < b:
                    objects.append(wire(a, b))


def solar():
    """Two banks of four zones followed by one service disconnect."""
    for side in range(2):
        x = 8 + side * 111
        block(["PORT    /    J10", "STARBOARD    /    J11"][side], x, 11)
        place("J" + str(10 + side), x + 3, 58, "", "1 3 4 5 7 8", bottom="2 6", w=2)
        for j in range(4):
            i = side * 4 + j
            y = 19 + 24 * j
            objects.append(text("PS"[side] + str(j + 1), x + 13, y - 3))
            v("D" + str(100 + i), x + 20, y + 5)
            if j % 2:
                v("R" + str(110 + i), x + 12, y - 8)
                v("R" + str(120 + i), x + 12, y + 6)
            place("F" + str(100 + i), x + 29, y)
            v("C" + str(100 + i), x + 37, y + 5)
            v("R" + str(100 + i), x + 46, y + 5)
            fet(100 + i, x + 75, y, True)
            place("U" + str(100 + i), x + 61, y + 8, "1 3", "5 6 4", bottom="2")
    block("COMBINED ARRAY    /    J12 opens the combined source only", 8, 112)
    place("J12", 16, 125, "1 2", "3 4", w=3)
    fet(12, 43, 125, True)
    fet(13, 98, 125)
    v("R132", 59, 132)
    v("D110", 74, 132)
    place("R133", 88, 139)
    place("Q14", 110, 139, "3", "1", bottom="2")
    v("R134", 124, 144)
    objects.extend(
        [
            text("8S4P     /     FOUR PAIRED STRINGS", 147, 120, 2),
            text(
                "Fit PAIR and even channels. Omit odd F, U, Q, R and C taps.", 147, 125
            ),
            text("12S8P     /     EIGHT INDEPENDENT STRINGS", 147, 133, 2),
            text("Fit SOLO and all eight fuses. Omit PAIR.", 147, 138),
        ]
    )


def charger():
    """Keep both shunt taps and bridge halves on one sheet."""
    block(
        "POWER BRIDGE    /    Input shunt, two half bridges, output shunt and battery fuse",
        8,
        10,
    )
    place("R200", 34, 19)
    for i, x in enumerate([46, 55, 169, 178, 64, 160]):
        v(f"C{200 + i}", x, 26)
    fet(20, 79, 19, True)
    fet(22, 145, 19)
    fet(21, 86, 35, True)
    fet(23, 138, 35)
    place("L20", 112, 19)
    place("R201", 190, 19)
    place("F20", 210, 19)
    for i, x in enumerate([26, 37, 198, 187]):
        v(f"R{202 + i}", x, 43)
    for i, x in enumerate([31, 191]):
        place(f"C{206 + i}", x, 57)
    v("C208", 20, 61)
    v("C209", 203, 61)
    place("C213", 86, 49)
    place("C214", 138, 49)
    place(
        "U20",
        112,
        76,
        "27 28 26 25 30 29 32,33 34 35 36 9 10 31",
        "19 18 20 21 14 13 12 11 8 7 15 16",
        "23 24",
        "17,22,37 1 2 3 4 5 6",
        w=11,
    )
    for i, x, y in [(210, 61, 82), (211, 103, 51), (212, 119, 51)]:
        v(f"C{i}", x, y)
    for i, x, y in [
        (210, 77, 94),
        (211, 48, 74),
        (212, 48, 90),
        (213, 86, 94),
        (214, 95, 94),
        (215, 151, 73),
        (216, 151, 85),
        (217, 168, 76),
        (218, 168, 91),
        (219, 191, 77),
        (220, 191, 92),
    ]:
        v(f"R{i}", x, y)
    place("J20", 209, 85, "1 2", w=3)
    place("Q24", 178, 101, "3", "1", bottom="2")
    for i in range(6):
        v(f"R{230 + i}", 76 + i * 13, 118)
    block("PACK AND CONTROLLER PERMISSION", 9, 116)
    place("U21", 39, 132, "1 2", "4", "5", "3")
    v("R236", 15, 139)
    v("R237", 25, 139)
    v("C215", 53, 130)
    objects.extend(
        [
            text("SHUNT POLARITY", 155, 121, 2),
            text("R200    ACP to ACN     /     PV toward bridge", 155, 127),
            text("R201    SRP to SRN     /     bridge toward BANK", 155, 132),
            text("J20    10 k NTC     /     verify temperature window", 155, 137),
        ]
    )


def interlock():
    """Regulator, two watchdogs and the reset-dominant latch."""
    block("ALWAYS ON    /    3.3 V", 8, 11)
    place("U1", 32, 27, "2 3 4 5", "9 10 8 7", bottom="1,6,11", w=7)
    v("C1", 15, 30)
    place("L1", 51, 24)
    v("C2", 63, 31)
    block("BUS THRESHOLD    /    reset", 81, 11)
    place("U2", 111, 30, "5 3", "1 4", "6", "2")
    for r, x, y in [
        ("C3", 100, 20),
        ("R1", 96, 32),
        ("R2", 84, 23),
        ("R3", 84, 37),
        ("R4", 125, 23),
    ]:
        v(r, x, y)
    block("SCAN WATCHDOG", 144, 11)
    place("U3", 177, 30, "6 3 5", "7 8 2", "1", "4,9")
    v("C4", 164, 23)
    v("R5", 151, 36)
    block("HOST WATCHDOG    /    mask while host power is off", 9, 53)
    place("U7", 36, 69, "6 3 5", "7 8 2", "1", "4,9")
    place("U8", 72, 69, "1 2", "4", "5", "3")
    for r, x, y in [("C8", 23, 63), ("R14", 54, 62), ("R15", 13, 75), ("C9", 87, 68)]:
        v(r, x, y)
    block("EXTERNAL PERMITS    /    common return", 117, 53)
    place("J3", 138, 68, "", "1 2 3 4 5 6", w=3)
    objects.extend(
        [
            text("J3 pin 2 and J31 pin 4 share one heartbeat driver.", 163, 65),
            text("A hardware stop must also open J40 and J50.", 163, 71),
        ]
    )
    block("DRIVE INTERLOCK    /    loss of a permit asynchronously clears U6", 9, 91)
    place("U4", 85, 117, "1 2 4 5 9 10 12 13", "6 8 3 11", "14", "7")
    place("U5", 121, 117, "1 2", "4", "5", "3")
    place("U6", 167, 117, "6 1 2", "5 3", "8 7", "4", w=8)
    for i, x in enumerate((73, 109, 153)):
        v(f"C{i + 5}", x, 102)
    for i, x in enumerate([14, 24, 34, 44, 54, 64, 145, 189]):
        v(f"R{6 + i}", x, 135)


def cpu():
    """Split U30 into telemetry, control and supply units."""
    block("ANALOGUE MONITORS    /    150 k and 22 k dividers", 8, 11)
    for i in range(6):
        y = 21 + i * 15
        place(f"R{310 + i * 2}", 20, y)
        v(f"R{311 + i * 2}", 31, y + 5)
        v(f"C{320 + i}", 41, y + 5)
    place("U30", 65, 56, "8 9 10 11 14 15", "20 21 22 23 52 53 2 50 42 43", w=7)
    place("U31", 103, 50, "1 6 2 5", "3 7", "8", "4")
    v("R301", 83, 34)
    v("C312", 118, 48)
    place("J32", 121, 74, "1 2 3 4 5", w=3)
    for i, x in enumerate([83, 92, 113]):
        v(f"R{302 + i}", x, 61)
    place("J31", 100, 84, "1 2 4 3", w=3)
    block("PS1    /    permits, enable outputs and charge status", 133, 11)
    place(
        "U30",
        174,
        43,
        "7 16 17 35 36 39 40 41 44 45 51 46 49 60",
        "58 59 3 4 5 6 37 24 25 26 27 34 38 54 55 56 57 61",
        w=8,
        unit=2,
    )
    place("J30", 141, 63, "", "4 2 5 6", "1", "3", w=4)
    v("R300", 155, 75)
    v("C307", 137, 36)
    block("U30    /    core SMPS, supplies and local bypass", 9, 108)
    place(
        "U30",
        153,
        127,
        "1 13 19 29 33 48 64",
        "28 31 62",
        "",
        "12 18 30 32 47 63",
        w=9,
        unit=3,
    )
    for i in range(10):
        if i != 7:
            v("C" + str(300 + i), 15 + 12 * i, 128)
    place("L30", 178, 125)
    v("C310", 193, 133)
    v("C311", 206, 133)


def switch(i, x, y):
    """Repeat the fused high-side switching chain with a local gate pull-down."""
    place("F" + str(i), x, y)
    fet(i, x + 28, y)
    v(f"R{i}0", x + 10, y + 6)
    place(f"R{i}1", x + 22, y + 13)
    place("Q" + str(i + 40), x + 8, y + 17, "1", "3", bottom="2", w=4)
    v(f"R{i}2", x - 6, y + 20)
    if i in [41, 50, 51, 52]:
        v("D" + str(i), x + 19, y + 6)
    if i in [50, 51]:
        v("C" + str(i * 10), x + 39, y + 6)


def service():
    """Show the battery input, ESC stop and switched service rails."""
    block("PROTECTED 4S PACK", 9, 11)
    place("J1", 16, 26, "", "1 2 3 4", w=2)
    v("D40", 32, 26)
    v("C400", 45, 26)
    block("ESC    /    external stop loop", 80, 11)
    switch(41, 95, 20)
    place("J40", 157, 21, "1 2", "3 4", w=3)
    place("J41", 195, 21, "1 2 3 4", w=3)
    for i in range(2):
        y = 68 + 44 * i
        block(
            ["SHARED 5 V    /    2 A total", "NAVIGATION    /    3.3 V"][i], 9, y - 13
        )
        place(f"U{40 + i}", 32, y, "3 2 1", "6 5 8", bottom="4 7", w=6)
        v(f"C{420 + i}", 19, y + 5)
        v(f"C{428 + i}", 36, y + 11)
        v(f"C{426 + i}", 43, y - 5)
        place(f"L{40 + i}", 49, y)
        v(f"C{422 + i}", 59, y + 5)
        v(f"C{424 + i}", 66, y + 5)
        v(f"R{450 + 2 * i}", 50, y + 6)
        v(f"R{451 + 2 * i}", 50, y + 13)
        if i == 0:
            place("D42", 12, y + 4)
            place("D43", 12, y + 10)
            v("R454", 22, y + 14)
    for i, t in enumerate(
        ["HOST    /    5 V", "NAVIGATION    /    3.3 V", "MAST    /    5 V"]
    ):
        y = 55 + i * 33
        block(t, 76, y - 5)
        switch(42 + i, 108, y)
        v(f"C{410 + i}", 164, y + 6)
        place(f"J{42 + i}", 192, y + 1, "1 2", w=3)


def drive():
    """Actuator power, independent stop and floating lab module."""
    for i, t in enumerate(
        [
            "DIRECT 4S    /    S1 logic input",
            "LABORATORY    /    U51 isolated return",
        ]
    ):
        y = 23 + i * 96
        block(t, 9, y - 11)
        switch(50 + i, 24, y)
        if i:
            place("U51", 101, y + 1, "1 2 3", "6 4 5", w=7)
        v(f"C{530 + i}", 80, y + 6)
        if i:
            for j in (0, 1):
                v(f"C{536 + j}", 127 + 14 * j, y + 6)
        if i:
            place("F53", 160, y - 1)
            place("J53", 185, y, "1 2", w=3)
    block("MOTOR POWER    /    U6 drive latch and external stop", 9, 58)
    switch(52, 24, 69)
    place("J50", 91, 70, "1 2", "3 4", w=3)
    v("D59", 115, 76)
    v("C534", 126, 76)
    v("C535", 137, 76)
    place("J51", 150, 72, "1 3 2 4", w=3)
    place("J52", 181, 72, "1 3 2 4", w=3)


def parent():
    """Draw matched sheet ports and named interconnects on the root."""
    global pg
    pg = "root"
    root = (
        "(lib_symbols)"
        + text("BLUE DOG     /     PD1     +     PROTECTED POWER", 9, 10, 3.4)
        + text(
            "4S8P PACK     /     ONE TRACKER     /     EIGHT SOLAR ZONES", 9, 16, 1.75
        )
    )
    layout = [
        (9, 26, 40, 28),
        (62, 26, 43, 44),
        (9, 84, 43, 52),
        (124, 26, 42, 110),
        (187, 26, 38, 47),
        (187, 89, 38, 47),
    ]
    maps = defaultdict(list)
    for i, j, ns, y in [
        (1, 2, "PV_IN CHG_ALLOW", 37),
        (2, 4, "CH_SCL CH_SDA CH_INT ST1 ST2 PV_OK CHG_REQ PACK_PERMIT", 36),
        (
            3,
            4,
            "RESET_N BUS_OK KICK HEART HOST_OK LOCAL_RUN RAIL_OK OWNER_OK MOTION_OK PS1_OK ARM HOST_EN DRIVE_EN",
            92,
        ),
        (4, 5, "HOST_EN NAV_EN RADIO_EN ESC_EN HOST5 NAV3 ESC", 38),
        (4, 6, "DRIVE_EN LAB_EN LOGIC_EN AXIS_4S VM", 102),
    ]:
        for k, n in enumerate(ns.split()):
            a = (sum(layout[i - 1][::2]), y + k * 3)
            b = (layout[j - 1][0], a[1])
            if i == 4 and n in ("HOST_EN", "DRIVE_EN"):
                a = (a[0] + 3, a[1])
            else:
                maps[i].append((n, a, 0))
            maps[j].append((n, b, 180))
            root += wire(a, b)
            root += f'(global_label "{n}"(shape bidirectional)(at {xy(a)} 0){effect(1.08, "(justify left)")}(uuid "{uid((i, n))}"))'
    for i, n, a, angle in [
        (2, "BANK", (105, 65), 0),
        (5, "BANK", (187, 65), 180),
        (3, "BANK", (52, 133), 0),
        (6, "BANK", (187, 124), 180),
        (3, "AON_3V3", (52, 88), 0),
        (4, "AON_3V3", (124, 88), 180),
        (2, "AON_3V3", (62, 63), 180),
    ]:
        maps[i].append((n, a, angle))
        if i == 4:
            continue
        if n == "AON_3V3" and i == 3:
            root += wire(a, (124, 88))
            pos = a
        else:
            pos = (a[0] + (3 if angle == 0 else -2), a[1])
            root += wire(a, pos)
        root += f'(global_label "{n}"(shape bidirectional)(at {xy(pos)} {angle}){effect(1.1, "(justify " + ("left" if angle == 0 else "right") + ")")}(uuid "{uid((i, n))}"))'
    for i, (x, y, w, h) in enumerate(layout, 1):
        num, title, _ = sheets[i - 1]
        name = "P" + num
        root += (
            f'(sheet(at {xy((x, y))})(size {xy((w, h))})(stroke(width .35)(type default))(fill(color 0 0 0 0))(uuid "{uid(name)}")'
            + prop("Sheetname", num + "   " + title, x + w / 2, y - 2)
            + prop("Sheetfile", name + ".kicad_sch", x + w / 2, y + 2)
        )
        for n, a, angle in maps[i]:
            root += f'(pin "{n}" {interface_direction(n, i)}(at {xy(a)} {angle}){effect(1.08)}(uuid "{uid((i, n, "port", angle))}"))'
        root += f'(instances(project "PD1"(path "/{uid("root")}"(page "{i + 1}")))))'
        functions = [
            (
                "Deck inputs",
                "Four pairs or eight strings",
                "Reverse blocking and isolation",
            ),
            (
                "Battery charging",
                "Bridge and current sensing",
                "Temperature and permission",
            ),
            ("Drive protection", "Brownout and heartbeat", "Reset-dominant latch"),
            ("Supervisor", "PS1 controller and journal", "Telemetry and service"),
            ("Load distribution", "Pack and ESC isolation", "Switched 5 V and 3.3 V"),
            ("4S + isolated 12 V", "Drive interruption", "Floating laboratory output"),
        ]
        heading, first, second = functions[i - 1]
        baseline = [8, 24, 20, 53, 24, 28][i - 1]
        offset = [4, 10, 4, 11, 10, 10][i - 1]
        root += (
            text(heading, x + offset, y + baseline, 2.23)
            + text(first, x + offset, y + baseline + 4, 1.35)
            + text(second, x + offset, y + baseline + 7, 1.35)
        )
        root += text(
            [
                "J10 + J11   /   J12",
                "U20   /   F20",
                "U1 to U8   /   J3",
                "U30   /   U31",
                "J1   /   J40 to J44",
                "J50 to J53",
            ][i - 1],
            x + 10,
            y + h - 5,
            1.45,
        )
    root += (
        text("POWER DOMAINS", 61, 76, 2)
        + text("BANK    protected pack and charger output", 61, 80)
        + text("AON_3V3    local supervision", 61, 84)
        + text("GND    common return except J53", 61, 90)
    )
    root += text(
        "BENCH ONLY    /    Open the PV, pack and motion disconnects before changing straps.",
        9,
        147,
        1.65,
    )
    return page(
        "root", "Power distribution", root + '(sheet_instances(path "/"(page "1")))'
    )


def main():
    """Create the project and both assembly columns without changing physical pad numbers."""
    global \
        pg, \
        idx, \
        objects, \
        points, \
        graph, \
        used, \
        blocked, \
        reserved, \
        defs, \
        seen, \
        powerids
    library = {}
    seen = set()
    powerids = set()
    for idx, draw in enumerate([solar, charger, interlock, cpu, service, drive], 1):
        num, title, desc = sheets[idx - 1]
        pg = "P" + num
        objects = [text(num + "    /    " + title, 7, 7, 2.5), text(desc, 60, 7, 1.36)]
        points = defaultdict(list)
        graph = defaultdict(lambda: defaultdict(set))
        used = defaultdict(set)
        blocked, reserved = set(), set()
        defs = {}
        draw()
        connect()
        syms = ""
        for r, (header, units) in defs.items():
            sy = header + "".join(units) + ")"
            syms += sy
            library[r] = sy.replace('"PD1:', '"')
        print(pg, len(points), len(objects))
        (OUT / (pg + ".kicad_sch")).write_text(
            page(pg + "file", title, "(lib_symbols " + syms + ")" + "".join(objects))
        )
    expected = {(r, k + 1) for r, p in parts.items() for k in range(len(p["nets"]))}
    assert expected == seen, expected ^ seen
    (OUT / "PD1.kicad_sch").write_text(parent())
    library = library.values()
    (OUT / "PD1.kicad_sym").write_text(
        "(kicad_symbol_lib (version 20231120)(generator kicad_symbol_editor)"
        + "".join(library)
        + ")"
    )
    (OUT / "sym-lib-table").write_text(
        '(sym_lib_table (version 7) (lib (name "PD1")(type "KiCad")(uri "${KIPRJMOD}/PD1.kicad_sym")(options "")(descr "")))'
    )
    (OUT / "fp-lib-table").write_text(
        '(fp_lib_table (version 7) (lib (name "BlueDog")(type "KiCad")(uri "${KIPRJMOD}/../../../../../libraries/kicad/BlueDog.pretty")(options "")(descr "")))'
    )
    project = {
        "meta": {"filename": "PD1.kicad_pro", "version": 1},
        "board": {
            "design_settings": {
                "rules": {
                    "min_clearance": 0.15,
                    "min_track_width": 0.15,
                    "min_via_diameter": 0.5,
                    "min_through_hole_diameter": 0.2,
                    "min_hole_clearance": 0.2,
                    "min_hole_to_hole": 0.25,
                    "min_copper_edge_clearance": 0.4,
                }
            }
        },
        "net_settings": {
            "classes": [
                {
                    "name": "Default",
                    "clearance": 0.15,
                    "track_width": 0.2,
                    "via_diameter": 0.55,
                    "via_drill": 0.25,
                    "microvia_diameter": 0.3,
                    "microvia_drill": 0.1,
                }
            ],
            "meta": {"version": 3},
        },
    }
    (OUT / "PD1.kicad_pro").write_text(json.dumps(project, indent=2))
    with (OUT / "Population.csv").open("w", newline="") as f:
        out = csv.writer(f)
        out.writerow(
            [
                "Ref",
                "Value",
                "Footprint",
                "8S4P",
                "12S8P",
                "Block",
                "Connections by pin number",
            ]
        )
        for r, v in parts.items():
            out.writerow(
                [
                    r,
                    v["val"],
                    v["fp"],
                    "omit" if v["dnp"] else "fit",
                    "omit" if "PAIR" in v["val"] else "fit",
                    v["block"],
                    " ".join(v["nets"]),
                ]
            )


if __name__ == "__main__":
    main()
