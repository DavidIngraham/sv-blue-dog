"""Protect the historical PV1 comparison and installed PV2 energy path."""

from copy import deepcopy
import json
from hashlib import sha256
import pytest
from projects.vessel.assembly.analysis import integrated as sim, pv1, pv2, deck_cells


def test_historical_pv1():
    """Keep the original eight-section fit available under its recorded dimensions."""
    record = json.loads((pv1.CAD / "comparison.json").read_bytes())
    a = record["design"]
    boxes = [op["params"] for op in pv1.commands(a)]
    assert len(boxes) == a["parallelStrings"] == 8
    assert sum(b["width"] * b["length"] for b in boxes) == pytest.approx(
        a["deckM2"] * 1e6
    )
    for name, h in record["sha256"].items():
        assert sha256((pv1.CAD / name).read_bytes()).hexdigest() == h


@pytest.mark.integration
def test_installed_deck():
    """Retain the load through night and complete shade, and reject mismatched CAD."""
    model = sim.science.science_model()
    a = pv2.design(model)
    with pytest.raises(ValueError, match="Regenerate PV2"):
        sim.cad_check("PV2", a | dict(thicknessM=0), "design", "sha256", [])
    _, _, cut, _ = deck_cells.design()
    boxes = [
        op["params"] for op in pv2.commands(a, cut) if op["command"] == "solid.box"
    ]
    carriers = [b for b in boxes if b["name"].endswith(" carrier")]
    strips = [b for b in boxes if " cut " in b["name"]]
    assert len(carriers) == a["parallelStrings"] == 12
    assert len(strips) == a["parallelStrings"] * a["cellsInSeries"] == 144
    assert all(
        b["width"] == pytest.approx(cut.narrowWidthM * 1000)
        and b["length"] == pytest.approx(cut.lengthM * 1000)
        for b in strips
    )
    assert sum(b["width"] * b["length"] for b in carriers) == pytest.approx(
        a["deckM2"] * 1e6
    )
    q = sim.candidate(array=a)
    day = sim.scene(q, "clear", 4201)
    day["scenario"]["seconds"] = 20
    night = deepcopy(day)
    night["integrated"]["irradiance"] = 0
    fault = deepcopy(day)
    fault["integrated"]["events"] = [dict(fault="Shadow", start=0, end=20000)]
    jobs = [day, night, fault]
    result = sim.loop.execute(sim.loop.build(), q[1] | dict(jobs=jobs))
    daylight, dark, shade = [r["metrics"] for r in result]
    for row in result:
        sim.verify_energy(row["metrics"])
    assert daylight["integrated"]["solar_wh"] > 0
    assert dark["integrated"]["solar_wh"] == shade["integrated"]["solar_wh"] == 0
    assert daylight["used_wh"] < dark["used_wh"]
