"""Regression boundaries for the unreleased shoulder and storm exposure profiles."""

from copy import deepcopy
from math import pi
import subprocess

import pytest

from projects.vessel.assembly.analysis import storm as s
from projects.vessel.assembly.analysis import storm_checks


def test_dry_fit_and_signed_righting():
    """The measured foam and the table passed to the solver are the same."""
    model = s.sim.science.science_model()
    fit = s.browser(model)
    assert set(fit["rig"]["fixed"]) == set(s.storm_cad.NAMES)
    index, _ = s.prototype.load_case(s.OUT)
    trial = fit["trial"]
    assert trial["radiusM"] < trial["verticalM"]
    volume = (
        pi
        * trial["radiusM"]
        * trial["verticalM"]
        * (trial["straightM"] + 4 * trial["radiusM"] / 3)
    )
    p = index["shoulders"]
    for key in fit["rig"]["fixed"][:2]:
        assert p["measurements"][key]["volumeM3"] == pytest.approx(volume, rel=1e-4)
    assert p["addedKg"] == pytest.approx(
        2 * volume * trial["foamDensity"] + trial["mountKg"]
    )
    assert p["measurements"]["Saddles"]["solids"] == 4
    assert not set(s.TRAINING) & set(s.CONFIRMATION)
    data = s.setup()
    options = s.screen_options()["720-narrow"]
    job = s.job(data, "clear", 4201, **options)
    assert job["sea"]["storm"] == fit["trial"]
    assert job["sea"]["spanM"] == fit["spanM"]
    assert not data["base"]["clear"].get("sea")
    curve = storm_checks.sweep(data, s.OUT, True, [165, 175, -175, -165], [0.0, 0.5])
    assert all(
        x["gzM"] * x["rollDeg"] > 0 for rows in curve["angles"].values() for x in rows
    )


@pytest.mark.integration
def test_passive_inversion_and_release_boundary():
    """Trip at launch, conserve floodwater and withhold actuator authority."""
    data = s.setup(workers=2)
    opt = s.screen_options()["720-narrow"] | dict(
        passive=True, start="Inverted", duration=12
    )
    jobs = [
        s.job(data, "clear", 4201, **opt, side=side, flood=ratio)
        for side, ratio in [(1.0, 0.0), (-1.0, 0.0), (-1.0, 0.5), (-1.0, 1.0)]
    ]
    binary = s.sim.loop.build()
    rows = s.sim.loop.execute(
        binary, data["batch"] | dict(jobs=jobs + [deepcopy(jobs[0])])
    )
    a, b, c, d, repeat = map(s.row, rows)
    for r in [a, b, c, d]:
        assert (
            r["fault"] == "Domain" and r["terminal"] == "knockdown" and r["knock"] == 0
        )
        assert r["valid"] == r["motionTicks"] == r["pumpWh"] == r["wh"] == 0
        assert r["stop"] is None and r["seconds"] == 12
    assert a == repeat
    assert a["waterKg"] == b["waterKg"] == 0
    assert d["waterKg"] == pytest.approx(2 * c["waterKg"]) and d["waterKg"] > 0
    assert a["recovery"] is not None and b["recovery"] is not None
    powered = deepcopy(jobs[0])
    powered["ingress"]["unpowered"] = False
    illegal = deepcopy(jobs[0])
    illegal["sea"]["storm"]["retained"][0] = -1.0
    for j in [powered, illegal]:
        with pytest.raises(subprocess.CalledProcessError):
            s.sim.loop.execute(binary, data["batch"] | dict(jobs=[j]))
