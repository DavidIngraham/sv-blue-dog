"""H1 section, loading, CAD and native plant interface regression checks."""

import math
import shutil
import subprocess
import pytest
import numpy as np
from tools.boat_analysis.geometry import science_hull as h, hull_cad
from tools.boat_analysis.hull_study import tick_config
from tools.boat_analysis import sailing_loop as loop, sailing_navigation as navigation


@pytest.fixture(scope="module")
def parent():
    """One isolated SC-01 model load, including budget."""
    return h.baseline()[0]


def test_parent(parent):
    """Check mass closure, convergence and rigid-body moments."""
    r = h.evaluate(parent)
    assert r["screened"] and r["cgM"][0] == pytest.approx(r["cbM"][0])
    assert parent["labKg"] + parent["equipmentKg"] == pytest.approx(4.865)
    assert r["massKg"] == pytest.approx(
        4.865
        + parent["structureKg"]
        + parent["rigKg"]
        + parent["ballastKg"]
        + parent["skinKgM2"] * r["skinM2"]
    )
    assert r["draftM"] + r["freeboardM"] == pytest.approx(
        parent["deck"] + parent["depth"] + parent["span"]
    )
    z, a, b, w = np.array(r["stationsM"]).T
    assert (np.diff(b) > 0).all() and (np.diff(a) <= 0).all()
    assert np.rad2deg(np.arctan((b[5] - b[0]) / (z[5] - z[0]))) == pytest.approx(
        parent["sweepDeg"]
    )
    assert np.max(w) == pytest.approx(parent["beam"])
    fine = h.evaluate(parent, n=16)
    assert abs(fine["massKg"] - r["massKg"]) < 0.002
    assert abs(fine["draftM"] - r["draftM"]) < 1e-5
    lo, hi, area, x, _, _ = np.array(r["bands"]).T
    vol = area * (np.minimum(hi, 0) - np.minimum(lo, 0))
    assert vol.sum() * parent["waterDensity"] == pytest.approx(r["massKg"])
    assert vol @ x / vol.sum() == pytest.approx(r["cgM"][0])


def test_static_lever(parent):
    """Compare the C1 loading with the fixed-trim H1 CAD section at 49 degrees."""
    from projects.vessel.assembly.analysis.check import band_arm

    angle = math.radians(49)
    arm = band_arm(h.evaluate(parent), math.cos(angle), math.sin(angle))
    assert arm == pytest.approx(0.03736, abs=0.001)


def test_reject_bad_geometry(parent):
    """Reject reversed or invalid shapes and block infeasible installations."""
    for updates in [
        dict(sweepDeg=80),
        dict(beam=float("nan")),
        dict(ballastHeight=0.34),
        dict(ballastKg=100),
    ]:
        with pytest.raises(ValueError):
            h.evaluate(parent | updates)
    with pytest.raises(ValueError):
        h.variant(parent, (1, 1, 2))
    for updates in [
        dict(labWidth=0.14),
        dict(ballastKg=10),
        dict(machineryTravel=0.001),
    ]:
        p = parent | updates
        r = h.evaluate(p)
        assert not r["screened"]
        with pytest.raises(ValueError, match="negative"):
            tick_config(p, r, "0" * 64)


def test_grid(parent):
    """Ensure a complete factorial screen without modifying the parent."""
    grid = list(h.grid(parent))
    assert len(grid) == len({r["index"] for r in grid}) == 27
    assert any(not r["screened"] for r in grid)
    assert h.variant(parent, (0, 0, 0)) == parent
    assert (
        min(x["massKg"] for x in grid if x["screened"]) < h.evaluate(parent)["massKg"]
    )


@pytest.mark.skipif(not shutil.which("solidcraft-cli"), reason="needs SolidCraft")
def test_cad_roundtrip(parent, tmp_path):
    """Regenerate a non-default variant in the kernel and reopen both files."""
    p = h.variant(parent, (-1, -1, 1))
    check = hull_cad.build(p, tmp_path, h.evaluate(p))
    assert check["sketches"] == 13 and check["dof"] == 0


@pytest.mark.integration
def test_h1_full_tick(parent):
    """Still water must balance; swapped identity, stale displacement and broken weights must fail."""
    c = tick_config(parent, h.evaluate(parent), "1" * 64)
    scenario = loop.scenario("rest", c)
    scenario.update(wind=[0, 0, 0], current=[0, 0, 0], noise=0, seconds=2)
    scenario["jonswap"] = loop.sea_state(loop.spectrum())
    job = dict(
        scenario=scenario,
        seed=1,
        policy="line",
        step_ms=10,
        bins=16,
        lift=1.0,
        drag=1.0,
        trace=True,
        **navigation.navigation_inputs(),
    )
    exe = loop.build()

    def execute(cfg):
        return loop.execute(exe, dict(schema=1, workers=1, config=cfg, jobs=[job]))[0]

    frames = execute(c)["trace"]["frames"]
    assert frames
    for f in frames:
        assert math.hypot(*f["forces_flu"]["total"]["force"]) < 1e-8
        assert math.hypot(*f["forces_flu"]["total"]["moment"]) < 1e-8
    for update in [
        dict(identity="NR-01", team=True),
        dict(mass=c["mass"] + 1),
        dict(loft=None),
        dict(loft=c["loft"] | {"strips": c["loft"]["strips"][:-1]}),
    ]:
        with pytest.raises(subprocess.CalledProcessError):
            execute(c | update)
