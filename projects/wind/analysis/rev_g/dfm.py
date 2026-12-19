"""Make a stock-tube W1G trial, sensor cure tooling and bed-oriented meshes in mm."""

import json
import subprocess
import numpy as np
import trimesh
from .masthead import FIT, ENV, OUT, WORK, PCB, assembly, terminals, digest, cli

DEST = OUT / "DFM"
TMP = WORK / "dfm"
PARTS = {
    "Blend": "H1 transition",
    "Seat": "Insulating seat",
    "Deck": "Drain deck",
    "Reflector": "Rain reflector",
    "Plug": "Spar insert",
}
TOOLS = {
    "Nest": "Face nest",
    "Comb": "Lead comb",
    "Gauge": "Gap shoe",
    "Coupon": "Fit coupon",
}


def variant():
    """Apply stock dimensions to a copy of the configuration, retaining sensor datums."""
    fit = json.loads(FIT.read_text())
    env = json.loads(ENV.read_text())
    assert env["pcbSha256"] == digest(PCB)
    ops = assembly(fit, env, 56)
    changes = {
        "Wing spar end": (22, 22.2),
        "Tube bore": (19.5, 16.6),
        "Spar bond pocket": (22.4, 22.6),
        "Spar insert": (19.2, 16.3),
    }
    for op in ops:
        p = op["params"]
        name = p.get("name")
        if name in changes:
            old, new = changes.pop(name)
            assert p["diameter"] == old
            p["diameter"] = new
        if name == "Insulating seat":
            p["base"][2] += 0.2
            p["height"] -= 0.4
    assert not changes
    return ops


def tooling(ops):
    """Retain only wet-side parts and index the comb from actual front-view pads."""
    keep = ["Drain deck", *(c + " Manorshi" for c in "ACBD")]
    seq = [
        op
        for op in ops
        if op["params"].get("body_name") in keep
        or op["params"].get("targets", [""])[0] == "Drain deck"
    ]

    def cyl(name, z, top, d, xy=(0, 0), cut=None, end=None):
        p = dict(name=name, base=[*xy, z], axis="Z", height=top - z, diameter=d)
        if cut:
            p.update(operation="cut", targets=[cut])
        else:
            p.update(operation="new", body_name=name)
        if end:
            p["top_diameter"] = end
        seq.append(dict(command="solid.cone" if end else "solid.cylinder", params=p))

    nest, comb, shoe, coupon = TOOLS.values()
    cyl(nest, -8.4, 3, 64)
    cyl("Rim register", -9, -2.85, 48.4, cut=nest)
    cyl("Slope relief", -4, -0.6, 46, cut=nest)
    cyl("Boss relief", -1, 0.8, 17, cut=nest)
    cyl(comb, -10.8, -8.4, 64)
    for part in (nest, comb):
        for label, xy, d in [
            ("Centre", (0, 0), 4.1),
            ("Key", (-27, 0), 3.1),
            ("Index", (26, 6), 3.1),
            ("A mark", (0, 28), 4.8),
        ]:
            cyl(part + label, -12, 4, d, xy, part)
    for name, xy in terminals().items():
        if name.startswith("J1"):
            continue
        cyl(name, -11, -8, 1.6, xy, comb)
        if name.endswith(".1"):
            cyl(name + " polarity", -11, -10.25, 2.4, xy, comb)
    for c, xy in zip("ACBD", [(0, 15), (15, 0), (0, -15), (-15, 0)], strict=True):
        cyl(c + " face", -1, 0, 10.2, xy, nest)
    # One sample shoe at radius 17 on the diagonal. Print four, flat end down.
    cyl(shoe, -2.99, 29, 10, (-60, 0))
    cyl("Matched slope", -3, 0.2, 48, (-77, 0), cut=shoe, end=5)
    cyl(coupon, 0, 6, 40, (54, 0))
    for i, (x, y, d) in enumerate(
        [
            (-8, 0, 11.2),
            (7, 0, 10.2),
            (0, 12, 4.2),
            (-7, -12, 3.1),
            (0, -12, 2.2),
            (7, -12, 1.6),
        ]
    ):
        cyl("Test " + str(i), -1, 7, d, (54 + x, y), coupon)
    seq.append(dict(command="inspect.interference", params=dict(budget_s=30)))
    return seq


def make(name, ops, parts):
    """Verify native intersections and export independent printable meshes."""
    src = TMP / (name + ".json")
    src.write_text(json.dumps(dict(commands=ops)))
    sc = DEST / (name + ".sc")
    result = cli(
        "run", src, "--save", sc, "--out", sc.with_suffix(".step"), "--results"
    )[-1]
    print(name, result["count"], flush=True)
    if (
        result["count"]
        or result["pairs_not_checked"]
        or result["budget_exceeded"]
        or result["unchecked"]
    ):
        raise ValueError(result)
    bodies = cli("run", sc)["bodies"]
    assert all(b["closed"] for b in bodies)
    for short, label in parts.items():
        path = TMP / (short + ".json")
        subprocess.run(
            [
                "solidcraft-cli",
                "export-snapshot",
                sc,
                "--body",
                label,
                "--out",
                path,
                "--tolerance",
                "0.012",
            ],
            check=True,
        )
        (body,) = json.loads(path.read_text())["bodies"]
        mesh = trimesh.Trimesh(
            body["positions"], np.vstack([f["triangles"] for f in body["faces"]])
        )
        if short in ("Nest", "Comb", "Gauge"):
            mesh.apply_transform(
                trimesh.transformations.rotation_matrix(np.pi, [0, 1, 0])
            )
        mesh.apply_translation(-mesh.bounds[0])
        target = TMP / (short + ".stl")
        mesh.export(target)
        checked = trimesh.load_mesh(target)
        assert checked.is_volume and checked.body_count == 1, short
        actual = next(b["volume_mm3"] for b in bodies if b["name"] == label)
        np.testing.assert_allclose(checked.volume, actual, rtol=0.01)
        print(short, checked.extents, flush=True)
    return {k: result[k] for k in ("count", "pairs_candidate", "pairs_not_checked")}


def illustration(ops):
    """Separate the four levels of the face-down fixture for the shop guide."""
    steps = tooling(ops)[:-1]
    for i, op in enumerate(steps):
        p = op["params"]
        part = p.get("body_name") or p["targets"][0]
        if part in ("Gap shoe", "Fit coupon"):
            break
        p["base"][2] += {"Face nest": 26, "Drain deck": 6, "Lead comb": -29}.get(
            part, -12
        )
        p["base"][0] *= -1
        p["base"][2] = -p["base"][2] - p["height"]
        if "top_diameter" in p:
            p["diameter"], p["top_diameter"] = p["top_diameter"], p["diameter"]
    src = TMP / "stack.json"
    src.write_text(json.dumps(dict(commands=steps[:i])))
    sc = TMP / "stack.sc"
    cli("run", src, "--save", sc)
    cli(
        "snapshot",
        sc,
        "--out",
        DEST / "Fixture.png",
        "--camera",
        json.dumps(
            dict(target=[0, 0, 4], yaw=0.42, pitch=0.48, distance=154, fov=0.68)
        ),
        "--width",
        "970",
        "--height",
        "1040",
        "--no-grid",
        "--no-axes",
        "--body",
        "Lead comb:color=#e6a247",
        "--body",
        "Drain deck:color=#17857e",
        "--body",
        "Face nest:color=#31556b",
    )


def main():
    """Write both SolidCraft designs and validation results for this exact source."""
    TMP.mkdir(parents=True, exist_ok=True)
    DEST.mkdir(exist_ok=True)
    ops = variant()
    report = {"tooling": make("Tooling", tooling(ops), TOOLS)}
    report["stock"] = make(
        "Stock", ops, {k: v for k, v in PARTS.items() if k != "Blend"}
    )
    illustration(ops)
    for label, x in [("Tip", -170.1), ("Core", 80.1)]:
        cut = dict(
            command="solid.box",
            params=dict(
                name="Seam",
                center=[x, 0, -30],
                length=250,
                width=160,
                height=100,
                operation="intersect",
                targets=["H1 transition"],
            ),
        )
        partial = ops[
            : next(
                i
                for i, op in enumerate(ops)
                if op["params"].get("name") == "Wing spar end"
            )
        ]
        report[label] = make(label, partial + [cut, ops[-1]], {label: "H1 transition"})
    report["sha256"] = {
        p.name: digest(p)
        for p in (FIT, ENV, PCB, *DEST.glob("*.sc"), *DEST.glob("*.step"))
    }
    (DEST / "Fit.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
