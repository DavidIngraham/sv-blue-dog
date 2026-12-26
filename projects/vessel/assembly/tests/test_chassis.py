"""C1 print bodies and reserved space belong to distinct mass accounts."""

import shutil

import pytest

from tools.boat_analysis.geometry import chassis, science_hull as h


@pytest.fixture(scope="module")
def current():
    """Use the active sail loading with the unfitted pump."""
    p, _ = h.baseline()
    return p, chassis.inputs(), h.evaluate(p)


def test_partitions_and_pump(current):
    """The pump and its vertical withdrawal column must clear both halves."""
    p, c, r = current
    _, space = chassis.layout(p, c, r)
    assert space["volumeL"] == pytest.approx(0.468)
    assert space["headroomMm"] == pytest.approx(19)
    assert r["futurePumpMassKg"] - r["massKg"] == pytest.approx(0.25)
    for changes in [
        dict(pumpHeight=0.095),
        dict(pumpX=-0.36),
        dict(pumpY=0.159),
        dict(pilotDepth=0.012),
        dict(capTop=-0.165),
        dict(capFinish=0.006),
        dict(jointGap=c["capLap"]),
        dict(sternX=0.3),
    ]:
        with pytest.raises(ValueError):
            chassis.layout(p, c | changes, r)
    cap = chassis.flotation(p, c, r)
    assert cap["endsIncludingSteeringL"] == pytest.approx(17.743, abs=0.002)
    assert cap["uncoveredL"] == pytest.approx(2.243, abs=0.002)
    assert cap["afterpeakL"] + cap["steeringL"] + cap["forepeakL"] == pytest.approx(
        cap["endsIncludingSteeringL"]
    )


def test_loading(current):
    """Reject double-counting and check that moving the steering mass affects trim."""
    p, c, r = current
    with pytest.raises(ValueError, match="Inconsistent"):
        h.evaluate(p | dict(structureKg=1.4))
    assert h.evaluate(p | dict(arm=p["arm"] - 0.05))["equipmentXM"] < r["equipmentXM"]
    for row in h.grid(p):
        q = h.variant(p, row["index"])
        _, room = chassis.layout(q, c, h.evaluate(q))
        assert room["sideMarginMm"] > 0


@pytest.mark.skipif(not shutil.which("solidcraft-cli"), reason="needs SolidCraft")
def test_printed_set(current, tmp_path):
    """Regenerate a narrower hull and independently reopen the exact printed set."""
    p, c, _ = current
    q = h.variant(p, (-1, -1, 1))
    r = h.evaluate(q)
    audit = chassis.build(q, c, r, tmp_path)
    assert len(audit["parts"]) == audit["stepBodies"] == 32
    assert audit["checkedBodies"] == 35 and not audit["collisions"]
    assert len(audit["inventory"]["closure"]) == 5
    assert audit["space"]["keelClosure"]["labGapMm"] == pytest.approx(5)
    assert all(max(b["extentMm"]) <= 1000 * c["printLimit"] for b in audit["parts"])
    assert all(v > 0 for v in audit["unmodeledAllowanceKg"].values())
    assert audit["modeledKg"] == pytest.approx(sum(b["massKg"] for b in audit["parts"]))
    assert all(
        b["name"]
        not in ("Pump reserve only", "Pump lift clearance", "Dry tray lift clearance")
        for b in audit["parts"]
    )
