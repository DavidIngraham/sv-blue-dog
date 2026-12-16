"""Generate a hatch-facing E1 installation study from the retained enclosure template."""

from pathlib import Path
import json, math, subprocess
from .harness import work, out, p, left, base


def build(e2=False):
    """Create the assembly in mm. The outer shield turns away from the viewer."""
    template = Path(__file__).with_name("harness_shell.json")
    commands = json.loads(template.read_text())

    dest = out.parents[1] / "E2" if e2 else out
    folder = work.parent / "E2" if e2 else work
    pcb_name = "E2_PCB" if e2 else "E1_PCB"
    source = dest / "E2.step" if e2 else out.parents[1] / "E1/E1.step"
    down = 2.5 if e2 else 0

    def add(command, **params):
        commands.append(dict(command=command, params=params))

    def paint(name, col):
        add("appearance.assign", bodies=[name], color=col)

    def rod(name, x, y, z, d, h, col, axis=(0, 1, 0), cut=False):
        add(
            "solid.cylinder",
            name=name,
            body_name=name,
            base=[x, y, z],
            axis=axis,
            diameter=d,
            height=h,
            **(
                dict(operation="cut", targets=["Shell"])
                if cut
                else dict(operation="new")
            ),
        )
        if not cut:
            paint(name, col)

    def sweep(name, pts, d, col):
        add("sketch.create3d", name=name + "Path")
        add("sketch.spline3d", points=pts)
        add("sketch.constraint.fix", entities=["w1"], fixed=True)
        add("sketch.finish")
        add(
            "solid.pipe",
            name=name + "Sweep",
            body_name=name,
            path_sketch=name + "Path",
            path=["w1"],
            diameter=d,
            operation="new",
        )
        paint(name, col)

    x = 48 + left
    u = 48 + p["harness_from_left_mm"]
    for cmd in commands:
        q = cmd["params"]
        if q.get("name") in ["Flange", "HoleShell", "HoleFlange", "Bulkhead"]:
            q.get("base", q.get("center"))[0] = x
    if e2:
        mounts = {
            "Boss55": (74.8, -73.5),
            "Boss57": (74.8, -124),
            "Boss59": (122, -91.5),
            "Boss61": (122, -124),
        }
        for cmd in commands:
            q = cmd["params"]
            if q.get("name") in mounts:
                q["base"] = [*mounts[q["name"]], -7]
            if q.get("name") == "RFElbow":
                q["base"][1] -= down
        for i, (name, (mx, my)) in enumerate(mounts.items(), 1):
            add(
                "solid.cylinder",
                name=f"Thread{i}",
                body_name=f"Thread{i}",
                base=[mx, my, -5.8],
                axis=[0, 0, 1],
                diameter=3,
                height=6,
                operation="cut",
                targets=[name],
            )
            rod(f"Screw{i}", mx, my, -4.49, 2.98, 6, "#687580", [0, 0, 1])
            rod(f"Head{i}", mx, my, 1.51, 5.5, 2.9, "#9aa9b7", [0, 0, 1])
            add(
                "solid.cylinder",
                name=f"Drive{i}",
                body_name=f"Drive{i}",
                base=[mx, my, 2.95],
                axis=[0, 0, 1],
                diameter=2.5,
                height=2,
                operation="cut",
                targets=[f"Head{i}"],
            )
    gold = "#c6994d"
    bronze = "#d18442"
    rod("Ferrule", 76, -60.44 - down, 20, 6, 13, gold, [1, 0, 0])
    path = [
        [
            89 + 15 * math.sin(i * math.pi / 48),
            -75.44 - down + 15 * math.cos(i * math.pi / 48),
            20,
        ]
        for i in range(24)
    ]
    path += [
        [
            82 + 22 * math.cos(i * math.pi / 80),
            -75.44 - down - 22 * math.sin(i * math.pi / 80),
            20,
        ]
        for i in range(80)
    ]
    path += [[60, -75.44 - down + (26 + down) * i / 26, 20] for i in range(27)]
    sweep("ServiceLoop", path, 2.5, "#9f4c22")
    rod("DirectPlug", x, -33.44, 20, 9, 8.44, gold)
    rod("Carrier", x, -25, 20, 9, 6, "#e2e6ea")
    rod("Stem", x, -19, 20, 1, 69, bronze)
    r = base["radius"]
    a = base["start"] - 40
    b = a + base["span"]
    rod("Entry", x, a, 20, 1, r, bronze, [1, 0, 0])
    path = [
        [
            x + r * math.cos(i * math.pi / 16),
            a + (b - a) * i / 320,
            20 + r * math.sin(i * math.pi / 16),
        ]
        for i in range(321)
    ]
    sweep("Coil", path, 1, bronze)
    rod("Exit", x, b, 20, 1, r, bronze, [1, 0, 0])
    rod("Tip", x, b, 20, 1, 114 - b, bronze)
    rod("HarnessPort", u, -44, 20, 5, 6, None, cut=True)
    rod("Bond", u, -40, 20, 9, 5, gold)
    rod("Bundle", u, -35, 20, 4, p["rise_mm"] - 5, "#11778b")
    rod("Tail", u, p["rise_mm"] - 40, 20, 4, p["tail_mm"], "#11778b", [0, 0, -1])
    for stem in ["Left", "Open"]:
        if stem == "Open":
            commands = [
                cmd
                for cmd in commands
                if not cmd["params"].get("name", "").startswith(("Hatch", "Clearance"))
                and "Hatch" not in cmd["params"].get("bodies", [])
            ]
        subprocess.run(
            [
                "solidcraft-cli",
                "run",
                "-",
                "--quiet",
                "--in",
                source,
                "--save",
                dest / (stem + ".sc"),
                "--out",
                dest / (stem + ".step"),
                "--json-out",
                folder / (stem + ".json"),
            ],
            input=json.dumps(dict(commands=commands)),
            text=True,
            check=True,
        )

        bodies = json.loads((folder / (stem + ".json")).read_text())["bodies"]
        loop = next(b for b in bodies if b["name"] == "ServiceLoop")
        pcb = bodies[next(i for i, b in enumerate(bodies) if b["name"] == pcb_name) :]
        assert loop["bbox"]["min"][2] > max(b["bbox"]["max"][2] for b in pcb)
        for view in ["top", "iso"] if stem == "Left" else ["top"]:
            subprocess.run(
                [
                    "solidcraft-cli",
                    "snapshot",
                    "--in",
                    dest / (stem + ".sc"),
                    "--out",
                    dest
                    / (
                        ("Front" if stem == "Left" else "Open") + ".png"
                        if view == "top"
                        else "Iso.png"
                    ),
                    "--view",
                    view,
                    "--width",
                    "1150",
                    "--height",
                    "1250",
                    "--no-grid",
                    "--no-axes",
                ],
                check=True,
            )


if __name__ == "__main__":
    import sys

    build("--e2" in sys.argv)
