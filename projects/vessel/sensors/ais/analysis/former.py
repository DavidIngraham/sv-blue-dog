"""Calculate an experimental C51000 forming fixture in mm, N, MPa and build it in SolidCraft."""

import json
import math
import subprocess
from pathlib import Path
import numpy as np
from scipy.optimize import brentq
from scipy.integrate import quad

D = Path("projects/vessel/sensors/ais/cad/wire")
E = 110000
a = 0.5
I = math.pi * a**4 / 4


def solve(sy, tangent):
    """Integrate the bilinear section, then solve for tool radius after elastic recovery."""

    def moment(k):
        def integrand(y):
            stress = min(E * k * y, sy + tangent * (k * y - sy / E))
            return 4 * stress * y * math.sqrt(a * a - y * y)

        return quad(integrand, 0, a, points=[min(a, sy / (E * k))])[0]

    def loaded(radius):
        return brentq(
            lambda k: k - moment(k) / (E * I) - 1 / radius, 1 / radius, 2 / radius
        )

    slope = 1 / (2 * math.pi)
    k = loaded(5 * (1 + slope**2))
    r = 1 / (k * (1 + slope**2))
    bend = loaded(6)
    assert abs(moment(0.0001) - E * I * 0.0001) < 1e-7
    assert 4 < r < 5 and 5 < 1 / bend < 6
    return dict(
        yield_MPa=sy,
        tangent_MPa=tangent,
        root_diameter=2 * r - 1,
        pitch=r,
        turns=25 / r,
        percent_strain=100 * a * k,
        moment_Nmm=moment(k),
        pin_diameter=2 / bend - 1,
        elbow_deg=math.degrees(math.atan(2 * math.pi)) * 6 * bend,
        entry_deg=90 * 6 * bend,
    )


def build(case):
    """Cut a shallow open groove and make a separate tangent bending station on one base."""
    commands = []

    def add(command, **params):
        commands.append(dict(command=command, params=params))

    for name, key in [
        ("RootDia", "root_diameter"),
        ("Lead", "pitch"),
        ("PinDia", "pin_diameter"),
    ]:
        add("parameters.add", name=name, expression=f"{case[key]:.6f} mm")
    add("parameters.add", name="Depth", expression="0.10 mm")
    add(
        "solid.box",
        name="Vise base",
        length=82,
        width=32,
        height=10,
        center=[0, 0, -5],
        operation="new",
        body_name="Base",
    )
    for x in [-35, 35]:
        for y in [-10, 10]:
            add(
                "solid.cylinder",
                base=[x, y, -11],
                height=12,
                diameter=4.5,
                operation="cut",
                targets=["Base"],
            )
    for x, diameter, body, height in [
        (-23, "RootDia+2*Depth", "Spindle", 34),
        (15, "PinDia", "Die", 6),
    ]:
        add(
            "solid.cylinder",
            base=[x, 0, -8],
            height=height + 8,
            diameter=diameter,
            operation="new",
            body_name=body,
        )
        add(
            "solid.cylinder",
            base=[x, 0, -8],
            height=9,
            diameter=diameter + "+0.05 mm",
            operation="cut",
            targets=["Base"],
        )
    add(
        "solid.coil",
        base=[-23, 0, 4],
        axis=[0, 0, 1],
        diameter="RootDia+1.16 mm",
        section="circular",
        section_size=1.16,
        turns=case["turns"],
        pitch="Lead",
        start_angle=0,
        operation="cut",
        targets=["Spindle"],
    )
    add(
        "solid.box",
        name="Fence",
        length=14,
        width=4,
        height=3,
        center=[3, "-PinDia/2-3.1 mm", 1.5],
        operation="join",
        targets=["Base"],
    )
    for angle in (case["elbow_deg"], case["entry_deg"]):
        t = math.radians(angle)
        for radius in np.arange(8, 15, 0.8):
            add(
                "solid.cylinder",
                base=[15 + radius * math.sin(t), -radius * math.cos(t), -0.3],
                height=0.6,
                diameter=0.5,
                operation="cut",
                targets=["Base"],
            )
    for bodies, color in [(["Base"], "#245064"), (["Die", "Spindle"], "#ce9a53")]:
        add(
            "appearance.assign",
            bodies=bodies,
            color=color,
            pbr=dict(metallic=0.66, roughness=0.32, dielectric_ior=1.5),
        )
    stem = D / "Former"
    subprocess.run(
        [
            "solidcraft-cli",
            "run",
            "-",
            "--save",
            str(stem) + ".sc",
            "--out",
            str(stem) + ".step",
            "--out",
            str(stem) + ".stl",
            "--quiet",
        ],
        input=json.dumps(dict(commands=commands)),
        text=True,
        check=True,
    )


if __name__ == "__main__":
    cases = [solve(130, 1600), solve(80, 800), solve(200, 2100)]
    print(cases, flush=True)
    (D / "springback.json").write_text(json.dumps(cases, indent=2))
    build(cases[0])
