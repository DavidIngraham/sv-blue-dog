"""Verify installed rigid tools and the saved W1G print set without rebuilding the parts."""

import json
from pathlib import Path
from copy import deepcopy
from itertools import product
import trimesh
from .dfm import DEST, TMP, variant, tooling, TOOLS
from .masthead import digest, cli, FIT, ENV, PCB, PADS
from .p1s import NAMES


def inspect(name, ops):
    """Check all candidate pairs in the given working position."""
    src = TMP / (name + ".json")
    src.write_text(json.dumps(dict(commands=ops)))
    result = cli("run", src, "--results")[-1]
    if any(
        result[k]
        for k in ("unchecked", "pairs_not_checked", "budget_exceeded", "count")
    ):
        raise ValueError(result)
    return {k: result[k] for k in ("count", "pairs_candidate", "pairs_not_checked")}


def main():
    """Keep inspected stock and tooling files tied to the actual slice records."""
    stock = variant()
    tools = tooling(stock)
    start = next(
        i for i, op in enumerate(tools) if op["params"].get("name") == TOOLS["Gauge"]
    )
    pins = tools[:start]
    for name, x, y, d, length in [
        ("Key", -27, 0, 3, 16),
        ("Index", 26, 6, 3, 16),
        ("Pilot", 0, 0, 4, 20),
    ]:
        pins.append(
            dict(
                command="solid.cylinder",
                params=dict(
                    name=name,
                    base=[x, y, 3 - length],
                    axis="Z",
                    diameter=d,
                    height=length,
                    operation="new",
                    body_name=name,
                ),
            )
        )
    report = {"pins": inspect("pins", pins + [stock[-1]])}
    wear = stock[:-1]
    for i, (x, y) in enumerate(product((-1, 1), repeat=2)):
        shoe, foot = deepcopy(tools[start : start + 2])
        label = "Shoe " + str(i + 1)
        r = 17 / 2**0.5
        shoe["params"].update(body_name=label, name=label, base=[r * x, r * y, -2.99])
        foot["params"].update(targets=[label], name=label + " seat", base=[0, 0, -3])
        wear.extend([shoe, foot])
    report["shoes"] = inspect("shoes", wear + [stock[-1]])
    paths = {p.name: p for p in (FIT, ENV, PCB)}
    for filename, h in json.loads((DEST / "Fit.json").read_text())["sha256"].items():
        assert digest(paths.get(filename, DEST / filename)) == h
    results = json.loads((DEST / "Slices.json").read_text())
    assert set(results) == set(NAMES)
    for name, record in results.items():
        mesh = TMP / (name + ".stl")
        assert digest(mesh) == record["mesh"]
        assert digest(DEST / (name + ".3mf")) == record["project"]
        assert record["source"] in {digest(p) for p in DEST.glob("*.sc")}
        m = trimesh.load_mesh(mesh)
        assert m.is_volume and m.body_count == 1
        assert not (
            (m.face_normals[:, 2] < -0.72) & (m.triangles_center[:, 2] > 0.03)
        ).any()
    report["sha256"] = {
        p.name: digest(p)
        for p in (
            DEST / "Fit.json",
            DEST / "Slices.json",
            PADS,
            *Path(__file__).parent.glob("*.py"),
        )
        if p.name
        not in ("board.py", "review.py", "smooth.py", "sections.py", "__init__.py")
    }
    report["runtime"] = json.loads(FIT.read_text())["runtime"]
    print(report["pins"], report["shoes"])
    (DEST / "Checks.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
