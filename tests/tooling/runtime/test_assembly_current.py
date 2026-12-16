"""Rejection cases for the equipment-specific W105 demonstration."""

import json

import pytest

from reviews.sailing_loop import assembly_current as trial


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
