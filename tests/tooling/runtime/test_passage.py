"""SC-01 transit is a bidirectional deployment cost, with no passage score."""

import json

import pytest

from tools.boat_analysis.model.runtime import scalar_calculation
from tools.boat_analysis.science import (
    MANIFEST,
    passage_cases,
    science_files,
    science_model,
)


def test_reversible_passage_and_missed_slot():
    """Arrival, access energy and returning safely are different decisions."""
    model = science_model()
    cases = passage_cases(model)
    out, back = cases["upstream"], cases["downstream"]
    assert out["outHours"] == pytest.approx(back["returnHours"])
    assert out["travelWh"] == pytest.approx(back["travelWh"])
    assert out["firstSlotReachable"] and back["fits"]
    assert cases["assisted"]["outHours"] < out["outHours"]
    assert cases["assisted"]["travelWh"] > out["travelWh"]
    assert cases["late"]["fits"] and not cases["late"]["firstSlotReachable"]
    assert cases["depleted"]["slackWh"] < 0 and not cases["depleted"]["fits"]
    blocked = cases["blockedReturn"]
    assert blocked["outHours"] > 0 and not blocked["fits"]
    assert blocked["returnHours"] is blocked["slackWh"] is blocked["travelWh"] is None
    assert "Sail upstream first" in model.render_document(
        "BlueDogSciencePassage::Comparison"
    )


def test_boundaries():
    """No nominal success at zero headway, missing return or exact exhaustion."""
    model = science_model()

    def evaluate(calc, *args):
        return scalar_calculation(
            model, "BlueDogSciencePassage::" + calc, arguments=list(args)
        )

    for x, y in [(1, 0), (1, -0.1), (-1, 1)]:
        assert evaluate("LegHours", x, y) == -1
    assert evaluate("LegHours", 3600, 1) == 1
    assert evaluate("Fits", 1, 1, 100, 99)
    for args in [(1, 1, 100, 100), (-1, 1, 100, 1), (1, -1, 100, 1), (1, 1, 100, -1)]:
        assert not evaluate("Fits", *args)


def test_isolated_manifest(tmp_path):
    """A path escape, repeated source or archive entry cannot expand SC-01."""
    paths = json.loads(MANIFEST.read_text(encoding="utf8"))
    target = tmp_path / "bad.json"
    for extra in [
        "archive/gorge/ic01.sysml",
        "science/../archive/gorge/mission.sysml",
        paths[0],
        "../README.md",
        "science/missing.sysml",
    ]:
        target.write_text(json.dumps(paths + [extra]))
        with pytest.raises(ValueError):
            science_files(target)
    target.write_text(json.dumps(paths[:-1]))
    with pytest.raises(ValueError, match="Unregistered"):
        science_files(target)
