"""Mechanical provenance, shaft loading and safety limits for the S1 fit article."""

import csv
import json
import math
import numpy as np
import pytest

from projects.vessel.actuation.servo.analysis import drive_margin as limits, rotating, steering
from projects.vessel.assembly.analysis import drives
from projects.vessel.assembly.analysis.rudder import digest

CAD = rotating.OUT.parent


def recorded_hash(path):
    """Bind the unchanged experiment to the verified, relocated input bytes."""
    from pathlib import Path
    root = drives.ROOT
    bindings = json.loads((root / "evidence/relocation.json").read_bytes())["inputs"]
    item = bindings[Path(path).relative_to(root).as_posix()]
    assert digest(path) == item["relocated"]
    return item["original"]



@pytest.mark.integration
def test_drawings_still_match_native_installation(tmp_path, monkeypatch):
    """Check actual design quantities when an unrelated model field changes."""
    monkeypatch.setattr(drives, "WORK", tmp_path)
    current = drives.resolve()
    generation = rotating.generation()
    assert current == generation["inputs"]
    assert generation["runtime"] == drives.shop.sim.science.REVISION
    for name, expected in generation["sourcesCAD"].items():
        assert digest(drives.ROOT / name) == expected


def test_stock_and_purchase_links():
    """Each installed drawing has a physical trial, mass ledger and duty limits."""
    record = rotating.generation()
    assert not record["accepted"]
    with (CAD / "BOM.csv").open(encoding="utf8", newline="") as stream:
        parts = list(csv.DictReader(stream))
    assert len(parts) == len(set(row["id"] for row in parts))
    assert all(
        row["open"] and row["part"] and int(row["quantity"]) > 0 and row["maker"]
        for row in parts
    )
    gear = {r["part"]: r["quantity"] for r in parts}
    assert gear["REV-41-1603"] == "3" and gear["FIT1034"] == "2"
    for name, axis in record["axes"].items():
        assert axis["bodies"] > 70 and not axis["clashes"] and not axis["notChecked"]
        assert math.isclose(sum(axis["subtotalsG"].values()), axis["massG"])
        assert "S1-03 Output magnet" in axis["rotating"]
        for suffix, expected in axis["files"].items():
            assert digest(rotating.shop.target(name).with_suffix(suffix)) == expected


def test_mesh_inertia_and_copy():
    """Cubic tetrahedron first quadrant J/m = 1/5. Do not mutate a control."""
    mesh = np.array(
        [
            [[0, 0, 0], [0, 1, 0], [1, 0, 0]],
            [[0, 0, 0], [1, 0, 0], [0, 0, 1]],
            [[0, 0, 0], [0, 0, 1], [0, 1, 0]],
            [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
        ]
    )
    j, v = rotating.polar(mesh, 0, 1000)
    assert j == pytest.approx(2e-7)
    assert v == pytest.approx(1 / 6)
    with pytest.raises(ValueError):
        rotating.polar(mesh, 0, 0)
    data = rotating.checked()
    fields = data["output"]
    assert fields["Rig960"]["wing"] > fields["Rig720"]["wing"] > 0
    assert fields["Rig960"]["helm"] == fields["Rig720"]["helm"]
    x, y = data["ratios"]
    job = {
        "integrated": {"wingRatio": x, "helmRatio": y},
        "worm": {"planetary": {"brakeNm": 0}, "ratio": x},
        "helm_drive": {"planetary": {"brakeNm": 0}, "ratio": y},
    }
    actual = rotating.bind(job, record=data)
    assert actual["worm"]["wingInertiaKgM2"] == fields["Rig960"]["wing"]
    assert "wingInertiaKgM2" not in job["worm"]
    job["integrated"]["helmRatio"] = 60
    with pytest.raises(ValueError):
        rotating.bind(job, record=data)


def test_electrical_limit_and_clipping():
    """The first exhausted margin wins. No permission from a voltage-only pass."""
    data = json.loads((CAD / "Drive-Checks.json").read_bytes())
    h = data["provenance"]["profile"]
    m = dict(
        planetary=dict(startFactor=0.94),
        ratio=180,
        pregearEfficiency=0.8,
        ratingNm=2.25,
        motorDragNm=0.0016,
        motorViscousNmPerRadS=0.0000105,
        frictionNm=0.02,
        sealNm=0.05,
    )

    def torque(speed=1.45, temp=25, bus=15.96, drag=1):
        return limits.authority(h, m, speed, temp, bus, drag_factor=drag)["netNm"]

    assert torque(bus=9.5) == torque(temp=60) == torque(temp=-1) == 0
    assert torque(speed=0) > torque(speed=0, temp=55) > 0
    assert torque(drag=2) < torque() < torque(drag=0) < m["ratingNm"]
    assert torque(speed=2.0) == 0
    with pytest.raises(ValueError):
        torque(speed=float("nan"))
    with pytest.raises(ValueError):
        limits.authority(h, m | {"planetary": None}, 1, 25, 15)
    for name in ("proposed-helm", "proposed-wing"):
        r = data["steady"][name]
        assert not r["atChallenge"]["fullBusOK"]
        assert data["duties"][name]["jam"]["tripped"]
        assert abs(data["duties"][name]["off"]["endAngleRad"]) > 1.5


def test_guarded_helm_and_support():
    """A tripped helm hold cannot be counted as a successful low-power state."""
    data = json.loads((CAD / "Drive-Checks.json").read_bytes())
    run = data["duties"]["proposed-helm"]
    assert not run["light"]["tripped"] and run["hold"]["tripped"]
    case = data["gear"]["Rig960"]["survival lower"]
    assert case["upperN"] > case["lowerN"] > 1000
    assert 1 < case["contactRatio"] < 2
    assert data["rudder"]["upperReactionN"] > 0


@pytest.mark.integration
def test_current_structural_cases_still_support_the_retained_gear_comparison(
    native_model,
):
    """Recompute every gear case without changing the prior duty records."""
    control = json.loads((CAD / "Drive-Checks.json").read_bytes())
    mechanical = CAD / "Mechanical-Checks.json"
    assert control["script"] == recorded_hash(limits.__file__)
    assert control["inputDigests"]["mechanical"] == recorded_hash(mechanical)
    dimensions = json.loads(mechanical.read_bytes())["inputs"]
    policy = {
        "brittleRatio": native_model.eval(
            "BlueDogScienceHull::structuralScreen.brittleRatio"
        )
    }
    frame = json.loads((limits.assembly.OUT / "structural.json").read_bytes())
    expected = control["gear"]
    assert set(frame["rigs"]) == set(expected)
    for kit, cases in frame["rigs"].items():
        selected = {name: c for name, c in cases.items() if name.endswith("lower")}
        assert selected and set(selected) == set(expected[kit])
        for condition, case in selected.items():
            current = limits.gear(dimensions, case, policy)
            retained = expected[kit][condition]
            assert current.keys() == retained.keys()
            for field, value in current.items():
                # Last-bit differences in platform math must not obscure a
                # new load case, a changed support dimension or a new ratio.
                assert value == pytest.approx(retained[field], rel=1e-12, abs=1e-12), (
                    kit,
                    condition,
                    field,
                )


def test_controller_override_only_changes_steering():
    """Isolate selectors without relaxing protection, survey or return settings."""
    base = dict(
        policy="economy",
        low_power_control="adaptive",
        survey={"mission": True},
        worm={"protected": True},
        leg={"must_return": True},
    )
    for name in ("adaptive", "economy", "damped"):
        trial = steering.steering(base, name)
        assert trial.get("low_power_control") == (None if name == "economy" else name)
        trial["low_power_control"] = "adaptive"
        assert trial == base
        trial["survey"]["mission"] = False
        assert base["survey"]["mission"]
        with pytest.raises(ValueError):
            steering.steering(trial, name)
    with pytest.raises(ValueError):
        steering.steering(base, "unknown")


def test_sample_count_rejects_double_credit():
    """Reject overlapping vetoes or valid counts without the survey dwell."""
    m = dict(
        attempts=5,
        first_rejection=dict(disabled=1, tilt=1, vertical=0, cross=1, along=0, deck=0),
        eligible=2,
        survey=dict(settled=1),
        integrated=dict(valid=1, valid_cells=1, drive_wh=1.0),
        time_ms=1000,
        tacks=0,
        reserve_margin_wh=3.0,
        used_wh=2.0,
        worm_health=dict(reason="none"),
    )
    assert steering.count([dict(metrics=m)])["valid"] == 1
    with pytest.raises(ValueError):
        steering.count([dict(metrics=m | dict(attempts=4))])
    with pytest.raises(ValueError):
        steering.count([dict(metrics=m | dict(survey=dict(settled=0)))])


def test_loaded_comparisons_bind_the_same_checked_drawings():
    """Detect a changed installation, stale matched job or authorized storm replay."""
    drawings = json.loads((CAD / "Installed-Checks.json").read_bytes())
    report = json.loads((CAD / "Steering-Checks.json").read_bytes())
    folder = drives.ROOT / "projects/vessel/assembly/candidates/reference/cad"
    ledger = recorded_hash(folder / "Checks.json")
    assembly = json.loads((folder / "Assembly-index.json").read_bytes())
    for path, record in rotating.checked()["inputs"].items():
        if path.endswith(".sc"):
            assert record == assembly["sha256"][path]
    assert not drawings["accepted"] and not report["accepted"]
    assert drawings["binary"] == report["binary"]
    assert drawings["seeds"] == report["seeds"]
    assert drawings["reference"]["installed"] is None
    installed = drawings["installed"]["installed"]
    assert installed == drawings["feather"]["installed"]
    assert installed["ledgerSha256"] == ledger
    assert installed["identity"] == "SC-01-PV2-960"
    diagnostic = report["diagnostic"]
    assert diagnostic["profile"]["installed"]["ledgerSha256"] == ledger
    assert diagnostic["profile"]["installed"]["identity"] == "SC-01-PV2-720"
    assert diagnostic["profile"]["storm"]["radiusM"] > 0
    assert not diagnostic["credit"] and "passage" not in diagnostic
    for arm in report["arms"].values():
        rows = arm["paired"]
        assert [x["seed"] for x in rows] == drawings["seeds"]
        assert sum(x["home"] for x in rows) == arm["passage"]["returned"]
        assert sum(x["valid"] for x in rows) == arm["passage"]["valid"]
        assert sum(x["netWh"] for x in rows) == pytest.approx(arm["passage"]["netWh"])
