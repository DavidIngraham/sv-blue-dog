"""SC-01 modular keel geometry, retained CAD and workshop service boundaries."""

import json
from pathlib import Path

import numpy as np
import pytest

from projects.vessel.assembly.analysis import keel as trade
from tools.boat_analysis.geometry import keel
from tools.boat_analysis.model.runtime import scalar_calculation
from tools.boat_analysis.science import science_model


@pytest.fixture(scope="module")
def study():
    """Load the H1 configuration once and read the retained design comparison."""
    folder = Path("projects/vessel/assembly/cad/K1")
    data = json.loads((folder / "comparison.json").read_text())
    return (*keel.inputs(), folder, data)


def test_transfer_requires_every_check():
    """Both pairs must be locked even with all three compartments dry."""
    model = science_model()

    def ready(flags):
        return scalar_calculation(
            model, "BlueDogKeels::ReadyAfterTransfer", arguments=flags
        )

    assert ready([True] * 10)
    for i in range(10):
        assert not ready([k != i for k in range(10)])
    assert not ready([True, True, True, False, True, True, False, True, True, False])
    assert ready([True] * 10)


def test_shoe_and_joint_geometry(study):
    """Check transfer datums and reject bad bores, skin loss and blocked release."""
    p, c, r, d, _, _, data = study
    assert d == data["dimensionsMmAndSI"]
    assert data["coreKg"] == pytest.approx(p["ballastKg"], abs=0.005)
    assert keel.core(p, r, d)["sideStockMm"] > 7
    assert len(keel.joints(d, r)) == 4
    for change in (dict(shoeZ=-430), dict(coreChordRatio=1.1)):
        with pytest.raises(ValueError):
            keel.core(p, r, d | change)
    for change in (
        dict(pin=d["bore"]),
        dict(gap=0),
        dict(shoeFore=200),
        dict(splitTravel=d["rootEngagement"]),
        dict(shoeZ=-185),
        dict(probeLength=170),
    ):
        with pytest.raises(ValueError):
            keel.joints(d | change, r)
    a, b = [keel.design(p, c, r, d, name).ops for name in ("K1", "K2")]

    def shared(ops):
        return [op for op in ops if "shoe" in op["params"].get("name", "").lower()]

    assert shared(a) and shared(a) == shared(b)
    assert a != b


def test_retained_parts_and_mass(study):
    """Protect the retained package and count the shared 8 kg exactly once."""
    p, c, r, d, source, folder, data = study
    assert source["runtime"] == data["provenance"]["runtime"]
    for case, record in data["cad"].items():
        assert record["clashes"] == 0
        for ext in (".sc", ".step"):
            path = folder / (case + ext)
            assert trade.digest(path) == data["sha256"][path.name]
    assert "C1-closure" not in data["cad"]["K1-C1"]["groups"]
    installed = data["cad"]["K1-C1"]
    assert installed["bodies"] == len(installed["mm3"]) == 95
    for z in (-11, 21, 74, 103):
        assert installed["mm3"][f"Mast film {z}"] == pytest.approx(
            0.1 * installed["mm3"][f"Mast facing {z}"]
        )
    assert "Dry tray lift clearance" in installed["reserves"]
    assert set(installed["reserves"]).isdisjoint(installed["mm3"])
    assert {
        "Mast port shear cheek",
        "Mast aft crosshead 0",
        "Mast fore crosshead 1",
        "Mast keel foot",
        "Gland to skin doubler",
        "Forepeak seal port",
        "Steering seal starboard",
        "Lab dry trunk",
        "Dense insert",
    } <= installed["mm3"].keys()
    assert not any("rail" in s.lower() for s in installed["mm3"])
    for case in ("K0", "K1"):
        row = trade.load_case(p, c, r, d, case, data["cad"])
        assert row["installedKg"] == pytest.approx(data[case]["installedKg"])
        np.testing.assert_allclose(row["cgM"], data[case]["cgM"])
        assert data[case]["float"]["mainFlood"]["minGzMm"] > 0
    assert data["K0"]["installedKg"] == pytest.approx(r["massKg"])
    assert data["K1"]["deltaKg"] > d["netTargetKg"]
    assert (
        data["K1"]["float"]["bladeLost"]["excessL"]
        < 0
        < data["K1"]["float"]["shoeLost"]["excessL"]
    )
    assert (
        data["K1"]["float"]["mainFlood"]["moment90Nm"]
        < data["K0"]["float"]["mainFlood"]["moment90Nm"]
    )
