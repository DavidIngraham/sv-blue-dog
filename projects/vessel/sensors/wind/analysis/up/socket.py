"""W1G one-piece ASA reflector. Acoustic plane is Z = 29 mm."""

import json
import subprocess
import numpy as np
import trimesh
from .dfm import DEST, TMP, variant, cli

OUT = DEST / "Ribs"
WORK = TMP / "ribs"


def changes():
    """Return stock head features with a vented reflector socket for a 91.5 mm blank."""
    ops = variant()
    for op in ops.copy():
        p = op["params"]
        if p.get("name") == "Headed reflector post":
            p.update(body_name="Glass rod", name="Glass rod", height=91.5)
        if p.get("name") == "Captive head":
            ops.remove(op)
        if p.get("name") == "Flared hub":
            p.update(height=8.0, top_diameter=7.4)
        if p.get("name") == "Post bond":
            p.update(height=10.2)
    for label, z, h, d, end in [
        ("Vent taper", 38.2, 1.6, 4.2, 1.2),
        ("Bleed", 39.8, 1.5, 1.2, None),
    ]:
        p = dict(
            name=label,
            base=[0, 0, z],
            axis="Z",
            diameter=d,
            height=h,
            operation="cut",
            targets=["Rain reflector"],
        )
        if end:
            p["top_diameter"] = end
        ops.insert(
            -1, dict(command="solid.cone" if end else "solid.cylinder", params=p)
        )
    return ops


def main():
    """Export the changed head and the stand-alone reflector with a section preview."""
    OUT.mkdir(exist_ok=True)
    WORK.mkdir(exist_ok=True, parents=True)
    src = WORK / "socket.json"
    src.write_text(json.dumps(dict(commands=changes())))
    sc = WORK / "socket.sc"
    result = cli("run", src, "--save", sc, "--results")[-1]
    assert not any(
        result[k]
        for k in ("count", "unchecked", "budget_exceeded", "pairs_not_checked")
    )
    print(result["pairs_candidate"], flush=True)
    (WORK / "socket-check.json").write_text(
        json.dumps(
            {k: result[k] for k in ("count", "pairs_candidate", "pairs_not_checked")}
        )
    )
    bodies = cli("run", sc)["bodies"]
    for label, keep in [
        (
            "Upper",
            [
                "Rain reflector",
                "Glass rod",
                "Drain deck",
                "W1G PCB",
                "Parts envelope",
                "Wing spar end",
                "Spar insert",
                "Insulating seat",
                *[
                    b["name"]
                    for b in bodies
                    if "Manorshi" in b["name"] or "flexible seal" in b["name"]
                ],
            ],
        ),
        ("Mirror", ["Rain reflector"]),
    ]:
        src.write_text(
            json.dumps(
                dict(
                    commands=[
                        dict(
                            command="solid.remove",
                            params=dict(
                                bodies=[
                                    b["name"] for b in bodies if b["name"] not in keep
                                ]
                            ),
                        )
                    ]
                )
            )
        )
        cli(
            "run",
            src,
            "--in",
            sc,
            "--out",
            OUT / (label + ".step"),
            "--save",
            OUT / (label + ".sc"),
        )
    path = WORK / "mirror.json"
    subprocess.run(
        [
            "solidcraft-cli",
            "export-snapshot",
            sc,
            "--body",
            "Rain reflector",
            "--out",
            path,
            "--tolerance",
            "0.012",
        ],
        check=True,
    )
    (b,) = json.loads(path.read_text())["bodies"]
    mesh = trimesh.Trimesh(
        b["positions"], np.vstack([f["triangles"] for f in b["faces"]])
    )
    assert mesh.is_volume and mesh.body_count == 1
    mesh.apply_translation(-mesh.bounds[0])
    mesh.export(WORK / "Mirror.stl")
    cli(
        "snapshot",
        sc,
        "--out",
        OUT / "Socket.png",
        "--camera",
        json.dumps(
            dict(target=[0, 0, 32], yaw=np.pi, pitch=0.005, distance=88, fov=0.38)
        ),
        "--width",
        "1080",
        "--height",
        "480",
        "--no-grid",
        "--no-axes",
        "--body",
        "Glass rod:color=#d29e4e",
        "--body",
        "Rain reflector:color=#267483",
        "--section",
        "y=0.01",
    )


if __name__ == "__main__":
    main()
