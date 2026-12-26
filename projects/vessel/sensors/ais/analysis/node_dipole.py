"""Create two swept phosphor-bronze wires referenced to N1's KiCad STEP, in mm."""

import json, math, subprocess
from pathlib import Path

D = Path("projects/vessel/sensors/ais/cad/n1")
B = Path("build/analysis/ais/node")


def build():
    """Generate fixed 3D paths with tangent entry bends, helical loading and adjustable diameter."""
    B.mkdir(exist_ok=True, parents=True)
    subprocess.run(
        [
            "C:/Program Files/KiCad/10.0/bin/kicad-cli.exe",
            "pcb",
            "export",
            "step",
            "--force",
            "--include-pads",
            "--include-silkscreen",
            "--include-soldermask",
            "-o",
            B / "detailed.step",
            D / "Node_AIS.kicad_pcb",
        ],
        check=True,
    )
    subprocess.run(
        [
            "solidcraft-cli",
            "run",
            "--in",
            B / "detailed.step",
            "--quiet",
            "--json-out",
            B / "detail.json",
        ],
        check=True,
    )
    commands = []

    def add(command, **params):
        commands.append(dict(command=command, params=params))

    add("parameters.add", name="WireDiameter", expression="1 mm")
    add("material.create", name="C51000 O61", density_g_cm3=8.86, color="#d48a4e")
    for sign, name, x in [(1, "Upper", 108.79), (-1, "Lower", 103.71)]:

        def v(u, w, t):
            return [x + w, -82 + t, -9 + u] if sign == 1 else [x - u, -82 - t, -9 - w]

        s, c = math.sin, math.cos
        th = math.atan(2 * math.pi)
        h = 6 * (1 - c(th))

        def enter(t):
            return v(0, 6 * (1 - c(t)), 110 + 6 * (s(t) - s(th)))

        def leave(t):
            return v(0, 2 * h - 6 * (1 - c(t)), 135 + 6 * (s(th) - s(t)))

        def turn(t):
            return v(5 * (c(t) - 1), h + 5 * s(t), 110 + 5 * t / (2 * math.pi))

        def elbow(t):
            return [x, -82 + sign * 6 * (1 - c(t)), -3 - 6 * s(t)]

        path = [[x, -82, 2.35 - i * 5.35 / 7] for i in range(7)]
        path += [elbow(i * math.pi / 24) for i in range(12)]
        path += [v(0, 0, 6 + (104 - 6 * s(th)) * i / 80) for i in range(80)]
        path += [enter(i * th / 11) for i in range(11)]
        path += [turn(i * math.pi / 16) for i in range(160)]
        path += [leave(th - i * th / 11) for i in range(11)]
        path += [
            v(0, 2 * h, 135 + 6 * s(th) + (249 - 6 * s(th)) * i / 195)
            for i in range(196)
        ]
        add("sketch.create3d", name=name + "Path")
        add("sketch.spline3d", points=path)
        ids = ["w1"]
        add("sketch.constraint.fix", entities=ids, fixed=True)
        add("sketch.finish")
        add(
            "solid.pipe",
            name=name + "Arm",
            path_sketch=name + "Path",
            path=ids,
            diameter="WireDiameter",
            body_name=name,
            operation="new",
        )
        add("material.assign", bodies=[name], material="C51000 O61")
        add(
            "appearance.assign",
            bodies=[name],
            color="#d48a4e",
            pbr=dict(metallic=0.82, roughness=0.26, dielectric_ior=1.5),
        )
    # Preserve KiCad's closed-solid mechanical export separately from the display faces.
    script = json.dumps(dict(commands=commands))
    for stem in ["Arms", "N1-Dipole"]:
        src = [] if stem == "Arms" else ["--in", D / "Node_AIS.step"]
        dest = B if not src else D
        subprocess.run(
            [
                "solidcraft-cli",
                "run",
                "-",
                *src,
                "--quiet",
                "--save",
                B / (stem + ".sc"),
                "--out",
                dest / (stem + (".step" if src else ".stl")),
                "--json-out",
                B / (stem + ".json"),
            ],
            text=True,
            input=script,
            check=True,
        )
    base = json.loads((B / "detail.json").read_text())["bodies"]
    for family, color, metal in [
        ("pad", "#d5ac4f", 0.68),
        ("silkscreen", "#f9f8eb", 0),
        ("soldermask", "#174c42", 0.12),
    ]:
        ids = [a["name"] for a in base if a["name"].startswith("Node_AIS_" + family)]
        if ids:
            add(
                "appearance.assign",
                bodies=ids,
                color=color,
                pbr=dict(metallic=metal, roughness=0.36, dielectric_ior=1.5),
            )
    subprocess.run(
        [
            "solidcraft-cli",
            "run",
            "-",
            "--in",
            B / "detailed.step",
            "--quiet",
            "--save",
            D / "N1-Dipole.sc",
            "--out",
            D / "N1-Dipole.glb",
            "--json-out",
            B / "display.json",
        ],
        text=True,
        input=json.dumps(dict(commands=commands)),
        check=True,
    )
    result = json.loads((B / "display.json").read_text())["bodies"]
    arms = [a for a in result if a["name"] in ["Upper", "Lower"]]
    assert len(arms) == 2
    for a in arms:
        assert a["closed"] and abs(a["mass_g"] - 3.70) < 0.01
    assert (
        abs(
            max(a["bbox"]["max"][1] for a in arms)
            - min(a["bbox"]["min"][1] for a in arms)
            - 768
        )
        < 0.01
    )
    for name, target, yaw, pitch, distance, width, height in [
        ["SolidCraft", [112, -99, -1], 0.44, 1.09, 104, 1400, 1540],
        ["Return", [110, -97, -4], -0.79, -0.62, 102, 1400, 1540],
        ["Coil", [113.85, 40.5, -14], 1.02, 0.36, 86, 1400, 1540],
        ["BothCoils", [112, -82, -6], -1.5708, 1.37, 158, 3020, 905],
        ["FullSpan", [112, -82, -7], -1.570796, 1.502, 174, 4800, 600],
    ]:
        camera = json.dumps(
            dict(target=target, yaw=yaw, pitch=pitch, distance=distance, fov=0.57)
        )
        subprocess.run(
            [
                "solidcraft-cli",
                "snapshot",
                "--in",
                D / "N1-Dipole.sc",
                "--camera",
                camera,
                "--width",
                str(width),
                "--height",
                str(height),
                "--quality",
                "fine",
                "--no-grid",
                "--no-axes",
                "--out",
                D / (name + ".png"),
            ],
            check=True,
        )


if __name__ == "__main__":
    build()
