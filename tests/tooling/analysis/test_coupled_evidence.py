"""External solver orchestration for constrained and diagnostic replay attempts."""


def test_replay_enforces_energy_before_using_a_diagnostic(monkeypatch):
    """Exercise constrained-first SciPy dispatch and retained diagnostic observations."""
    from tools.boat_analysis.optimization import replay

    calls = []

    def solve(*args, **kwargs):
        calls.append(kwargs["require_energy"])
        return {"screenFeasible": True, "equilibrated": True}

    monkeypatch.setattr(replay, "solve_state", solve)
    result = replay.operating_case(None, None, 5, True, 1, [1, 2, 3, 4, 5, 6], 35)
    assert calls == [True] and result["energyConstraintsEnforced"]
    calls.clear()

    def failed(*args, **kwargs):
        calls.append(kwargs["require_energy"])
        return {
            "screenFeasible": not kwargs["require_energy"],
            "equilibrated": True,
            "state": [5, 1, 1, 1, 2, 3, 4, 5, 6],
            "message": "diagnostic",
            "outputs": {
                "cycleMargin": -0.8,
                "reserveMarginScaled": -0.7,
                "peakMargin": -0.2,
            },
        }

    monkeypatch.setattr(replay, "solve_state", failed)
    result = replay.operating_case(None, None, 5, True, 1, [1, 2, 3, 4, 5, 6], 35)
    assert calls == [True, False] and not result["energyConstraintsEnforced"]
    assert result["energyConstrainedAttempt"]["minimumEnergyMargin"] == -0.2
