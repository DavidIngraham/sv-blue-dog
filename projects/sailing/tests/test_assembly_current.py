"""Rejection cases for the equipment-specific W105 demonstration."""

from copy import deepcopy
import json
import math

import pytest

from projects.sailing.analysis import assembly_current as trial


def test_only_resolved_loads_allow_roundoff():
    """Preserve trim choices, missing branches and signed geometry across platforms."""
    old = json.loads(trial.loop.UPWIND_WING.read_text())["option"]
    live = deepcopy(old)
    trim = live["points"][6]["limited"]
    trim["driveN"] = math.nextafter(trim["driveN"], 0.0)
    assert trial.same_option(live, old)
    for name, value in (
        ("driveN", trim["driveN"] + 1e-12),
        ("shaftNm", math.nan),
        ("incidenceDeg", math.nextafter(trim["incidenceDeg"], math.inf)),
        ("edge", "invalid"),
    ):
        changed = deepcopy(live)
        changed["points"][6]["limited"][name] = value
        assert not trial.same_option(changed, old)
    live["points"][6]["free"] = None
    assert not trial.same_option(live, old)
    live = deepcopy(old)
    live["rig"]["mast"] = math.nextafter(live["rig"]["mast"], 0.0)
    assert not trial.same_option(live, old)


def test_original_selection_is_pinned_and_extra_config_changes_are_rejected():
    """No other rig, navigation envelope or motion policy fits the identified change."""
    old = json.loads(trial.loop.UPWIND_WING.read_text())
    assert old.pop("signature") == trial.SIGNED == trial.wing.signature(old)
    c = old["config"] | trial.CONFIG
    for override in (
        dict(mass=c["mass"] + 0.001),
        dict(cg=[0, 0, 0]),
        dict(reserve=c["reserve"] - 1),
        dict(controlMs=50),
        dict(other=True),
    ):
        with pytest.raises(ValueError, match="configuration"):
            trial.current_option(c | override, old, None, None)


def test_unknown_source_or_changed_policy_not_covered():
    """A source edit or arbitrary worm input cannot be waived by keeping the same hull."""
    with pytest.raises(ValueError, match="source revision"):
        trial.sources({}, {"models/vehicle.sysml": "changed"})
    with pytest.raises(ValueError, match="power fields"):
        trial.reviewed_job(dict(power=trial.PREVIOUS_POWER, policy="predictive"))
    with pytest.raises(ValueError, match="policy"):
        trial.reviewed_job(dict(power=trial.CURRENT_POWER, policy="predictive"))
