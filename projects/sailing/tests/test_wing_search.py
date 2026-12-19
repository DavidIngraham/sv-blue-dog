"""Check the physical wing path from VSPAERO to native structure, motion and replay."""

import argparse
import json
from copy import deepcopy
import json
import math
import subprocess

import numpy as np
import pytest
from sysml_python import execution_session

from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis.geometry.vessel import wing_section
from tools.boat_analysis.model.runtime import analysis_values
from tools.boat_analysis.optimization import rig, section, wing, wing_grid

pytestmark = pytest.mark.integration
REVIEW = loop.ROOT / "projects/sailing/analysis"


def test_crescent_contract():
    """Prevent reintroducing offset shafts or an unmatched radius on either skin."""
    w = analysis_values(wing_grid.SEARCH)
    assert w["pivot"] == 0.5
    assert w["neutralRad"] == pytest.approx(math.pi / 2)
    for panel in wing_grid.plan()["panels"]:
        x, top, bottom = np.array(panel["points"]).T
        assert np.array_equal(top, top[::-1]) and np.array_equal(bottom, bottom[::-1])
        assert x + x[::-1] == pytest.approx(np.ones_like(x))
        assert (top[0], bottom[0]) == (0, 0)
        assert panel["edgeRadius"] in w["edgeRadii"]
    with pytest.raises(ValueError):
        wing_section(1, shift=0.4, edge_radius=0.01)


@pytest.fixture(scope="module")
def grid():
    """Load the measured software output from the identified local VSP run."""
    return json.loads((REVIEW / "crescent-polars.json").read_text())


def test_physical_grid_guard(grid):
    """Stale ordinates, missing reverse flows and invalid drag must fail closed."""
    plan = grid["plan"]
    wing_grid.validate(grid, plan)
    with pytest.raises(ValueError, match="Stale"):
        wing_grid.validate(grid, plan | dict(runtime="different"))
    with pytest.raises(ValueError, match="Incomplete"):
        wing_grid.validate(grid | dict(rows=grid["rows"][1:]), plan)
    with pytest.raises(ValueError, match="duplicate"):
        wing_grid.validate(grid | dict(rows=grid["rows"] + grid["rows"][:1]), plan)
    invalid = deepcopy(grid)
    invalid["rows"][0]["values"]["CDiw"][3] = -1
    with pytest.raises(ValueError, match="Invalid polar"):
        wing_grid.validate(invalid, plan)
    with pytest.raises(ValueError):
        wing_section(1, shift=1)


@pytest.fixture(scope="module")
def installed(grid):
    """Rerun one recorded full-size shape on the current native mechanism."""
    c = loop.configuration()
    w = analysis_values(wing_grid.SEARCH)
    policy = analysis_values(section.TRIAL)
    live = wing_grid.plan()
    k = next(
        i
        for i, p in enumerate(live["panels"])
        if p["scale"] == 0.5
        and p["edgeRadius"] == w["edgeRadii"][0]
        and p["thickness"] == 2
    )
    panel = live["panels"][k]
    assert grid["plan"]["panels"][k] == panel
    partial = dict(
        plan=dict(panels=[panel]),
        rows=[r | dict(index=0) for r in grid["rows"] if r["index"] == k],
    )
    # The archived binding includes the previous electronics budget. Rebuild
    # the same station from live mass properties and require identical geometry.
    station = json.loads((REVIEW / "rig-selection.json").read_text())
    layouts, _ = rig.layouts(
        c, analysis_values(rig.TRIAL), analysis_values(loop.MASS)["properties"]
    )
    layout = layouts[station["id"]]
    assert layout == station["rig"]
    with execution_session():
        rows, options, controls, _ = wing.scan(c, w, policy, layout, partial)
    assert not controls
    assert any("wingDeflectionMargin" in r["rejected"] for r in rows)
    i = wing.choose(rows, options, controls)[0]
    assert rows[i]["shaftGapM"] > 0 and not rows[i]["rejected"]
    return c, w, options[i], rows[i], panel


def test_geometry_mass_and_recovery(installed):
    """A shaft offset must move the whole wing, including submerged volume."""
    c, w, opt, row, panel = installed
    p = opt["profiles"][0]
    h = p["installation"]
    x, left, right = np.array(p["shape"]).T
    assert np.array_equal(
        np.array(panel["points"]), np.column_stack([x, -right, -left])
    )
    assert h["shaftY"] != 0
    assert h["pivot"] == 0.5
    with pytest.raises(ValueError, match="midchord"):
        wing.install(c, p, 0.62)
    broken = deepcopy(p)
    broken["shape"][1][1] += 0.001
    with pytest.raises(ValueError, match="mirrored"):
        wing.install(c, broken, 0.5)
    model = wing.vessel(w, h["edgeRadius"], h["shaftY"])
    with execution_session():
        bodies, mass, _, _ = model.configuration(opt["design"], 0, resolution=8)
        assert mass["totalMass"] == pytest.approx(h["mass"])
        assert [mass[k] for k in ("cgX", "cgY", "cgZ")] == pytest.approx(h["cg"])
        vertices = next(b for b in bodies if b.name == "wing").tetrahedra.reshape(-1, 3)
        chord = math.sqrt(c["sail"] / c["aspect"])
        assert np.min(vertices[:, 1]) == pytest.approx(
            (min(right) - h["shaftY"]) * chord
        )
        assert np.max(vertices[:, 1]) == pytest.approx(
            (max(left) - h["shaftY"]) * chord
        )
        probe = wing.recover(w | dict(trimsDeg=[0]), opt)
        assert len(probe["points"]) == 6
        assert probe["passed"] == all(
            q.get("stable") and q["restoringNm"] > 0 for q in probe["points"]
        )
    assert min(row["margins"].values()) >= 0
    assert min(row["adverse"].values()) >= 0


def test_replay_guard_and_installed_torque(installed, tmp_path):
    """Compare offline and Rust loads about a pivot off the chord on both tacks."""
    c, w, opt, _, _ = installed
    parser = argparse.ArgumentParser()
    loop.arguments(parser)
    saved = dict(schema=1, config=c, inputs=w, option=deepcopy(opt), sources={})
    saved["signature"] = wing.signature(saved)
    path = tmp_path / "wing.json"
    loop.write(path, saved)
    j = loop.jobs(parser.parse_args(["straight", "--wing", str(path)]), c)[0]
    assert wing.selected(path, c, True)["section"]["stress"]
    h = j["section"]["installation"]
    saved["option"]["rig"]["torqueNm"] += 0.2
    loop.write(path, saved)
    with pytest.raises(ValueError, match="modified"):
        wing.selected(path, c, False)
    tests = []
    expected = []
    for point in opt["points"]:
        if point["stress"] or point["speed"] != 5:
            continue
        a = math.radians(point["bearing"])
        trim = point["limited"]
        assert trim is not None
        expected.append(trim)
        s = j["scenario"] | dict(
            seconds=1,
            gust=0.0,
            wind=[-5 * math.cos(a), -5 * math.sin(a), 0.0],
            current=[0.0, 0.0, 0.0],
            launch_speed=0.0,
            launch_trim=math.remainder(trim["trimRad"], math.pi),
        )
        tests.append(j | dict(scenario=s))
    assert {p["edge"] for p in expected} == {"forward", "reverse"}
    binary = loop.build()
    batch = dict(schema=1, config=c, jobs=tests, workers=2)
    for r, p in zip(loop.execute(binary, batch), expected, strict=True):
        f = r["trace"]["frames"][0]
        assert f["p"][2] == pytest.approx(h["cg"][2])
        assert f["encoder"] == pytest.approx(p["encoderRad"], abs=1e-10)
        assert f["sail"] == pytest.approx(p["trimRad"], abs=1e-10)
        sail = f["forces_flu"]["sail"]
        fx, fy, _ = sail["force"]
        assert [fx, fy] == pytest.approx([p["driveN"], p["sideN"]])
        torque = (
            sail["moment"][2] - (j["rig"]["mast"] - h["cg"][0]) * fy - h["cg"][1] * fx
        )
        assert torque == pytest.approx(p["shaftNm"], abs=1e-10)
    bad = deepcopy(tests[0])
    bad["section"]["installation"]["rating"] += 1.0
    with pytest.raises(subprocess.CalledProcessError):
        loop.execute(binary, batch | dict(jobs=[bad]))
    off = deepcopy(tests[0])
    off["rig"]["pivot"] = off["section"]["installation"]["pivot"] = 0.62
    with pytest.raises(subprocess.CalledProcessError):
        loop.execute(binary, batch | dict(jobs=[off]))
    for a, b in zip(expected[::2], expected[1::2], strict=True):
        assert a["edge"] != b["edge"]
        assert a["driveN"] == pytest.approx(b["driveN"], abs=1e-5)
        assert a["sideN"] == pytest.approx(-b["sideN"], abs=1e-5)
        assert a["shaftNm"] == pytest.approx(-b["shaftNm"], abs=1e-5)


def test_closed_loop_edge_exchange_and_interlocks(installed):
    """Exercise the physical encoder and edge, including noisy turns and loss of control."""
    c, _, opt, _, _ = installed
    parser = argparse.ArgumentParser()
    loop.arguments(parser)
    args = parser.parse_args(
        ["codesign", "--count", "1", "--seed", "68239", "--step-ms", "10"]
    )
    jobs = [
        j | dict(trace=True)
        for j in section.trials(
            args,
            c,
            loop.spectrum(),
            opt["rig"],
            {0: opt["profiles"][:1]},
            held=False,
            seed_base=2**35,
        )
        if j["scenario"]["name"] in ("beat", "jibe", "stuck", "dropout")
    ]
    assert len(jobs) == 8
    results = loop.execute(loop.build(), dict(schema=1, config=c, jobs=jobs, workers=2))
    for row in results:
        case = row["job"]["scenario"]["name"]
        metrics = row["metrics"]
        frames = row["trace"]["frames"]
        for frame, previous in zip(frames[1:], frames):
            dt = (frame["ns"] - previous["ns"]) * 1e-9
            assert abs(frame["sail"] - previous["sail"]) <= c["sailRate"] * dt + 1e-9
            assert frame["sail"] == pytest.approx(frame["encoder"] + math.pi / 2)
            # The actuator receives the STM32 controller's single-precision limit.
            assert abs(frame["encoder"]) <= float(np.float32(1.57))
        if case == "beat":
            edge = metrics["edges"]
            assert metrics["tacks"] > 0 and edge["changes"] > 0
            assert edge["exchanged"] == edge["changes"]
            assert {f["forces_flu"]["section"]["reverse"] for f in frames} == {
                True,
                False,
            }
        elif case == "jibe":
            assert metrics["jibes"] > 0
        else:
            assert metrics["terminal"] == "await_team"
            assert metrics["fault"] == {"stuck": "Servo", "dropout": "Stale"}[case]
            assert metrics["retrieval_requests"] == 1
