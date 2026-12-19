"""Check the selected deck fit and the whole-boat energy path."""

from copy import deepcopy
import pytest
from projects.hull.analysis import integrated as sim, pv1


@pytest.mark.integration
def test_installed_deck():
    """Retain the load through night and complete shade, and reject mismatched CAD."""
    model = sim.science.science_model()
    a = pv1.design(model)
    with pytest.raises(ValueError, match="Regenerate PV1"):
        sim.cad_check("PV1", a | dict(thicknessM=0), "design", "sha256", [])
    boxes = [op["params"] for op in pv1.commands(a)]
    assert len(boxes) == a["parallelStrings"] == 8
    assert sum(b["width"] * b["length"] for b in boxes) == pytest.approx(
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
