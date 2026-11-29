"""Trade selection must preserve alternatives and reject incomplete evidence."""

from tools.boat_analysis.optimization.frontier import nondominated
import pytest


def test_frontier_preserves_mass_speed_trade_and_rejects_dominated():
    """Keep tradeoffs while excluding dominated, failed and incomplete numerical rows."""
    rows = [
        dict(id="light", feasible=True, mass=10.0, hours=30.0),
        dict(id="fast", feasible=True, mass=15.0, hours=20.0),
        dict(id="dominated", feasible=True, mass=16.0, hours=31.0),
        dict(id="failed", feasible=False, mass=1.0, hours=1.0),
        dict(id="missing", feasible=True, mass=1.0),
        dict(id="invalid", feasible=True, mass=float("nan"), hours=1.0),
    ]
    assert {r["id"] for r in nondominated(rows, ("mass", "hours"))} == {"light", "fast"}


def test_equal_metrics_do_not_silently_discard_different_concepts():
    """Retain distinct concepts tied in every numerical objective."""
    rows = [dict(id=n, feasible=True, mass=10.0, hours=20.0) for n in ("a", "b")]
    assert len(nondominated(rows, ("mass", "hours"))) == 2


@pytest.mark.parametrize("installation_pass", [True, False])
def test_feasible_iterates_survive_infeasible_termination_and_seed_next_objective(
    monkeypatch,
    installation_pass,
):
    """Preserve numerical progress while filtering the installed frontier separately."""
    import numpy as np
    from types import SimpleNamespace
    from tools.boat_analysis.optimization import frontier

    class Problem:
        lo = np.zeros(1)
        resolution = 1
        model = SimpleNamespace(c={"designNames": ["length_m"]})

        def __init__(self, **kwargs):
            pass

        def initial(self):
            return np.array([0.5])

        def admit_search(self):
            return None

        def installation_assessment(self, numerical_pass=False):
            return {"installationScreenPassed": installation_pass and numerical_pass}

        def feasible(self, z):
            return z[0] <= 0.7

        def jacobians(self, z):
            return np.zeros((1, 1)), -np.ones((1, 1))

        def evaluate(self, z):
            return dict(
                mass={"totalMass": 10 + z[0]},
                westerlyRoute=[0, 0, 0, 0, 0, 20 - z[0]],
                envelope={"sweptLengthM": z[0]},
                eq=np.zeros(1),
                ineq=np.array([0.7 - z[0]]),
                design=z,
            )

    starts = []

    def limited_solve(fun, start, **kwargs):
        starts.append(start.copy())
        kwargs["callback"](np.array([0.3 if len(starts) == 1 else 0.6]))
        return SimpleNamespace(
            x=np.array([0.9]), success=False, message="Iteration limit", nit=2
        )

    monkeypatch.setattr(frontier, "minimize", limited_solve)
    monkeypatch.setattr(frontier, "require_installation", lambda **kwargs: None)
    report = frontier.solve([1.2], [], budget=2, problem_factory=Problem)
    assert [r["z"][0] for r in report["candidates"]] == [0.3, 0.6]
    assert all(r["feasible"] and not r["solverConverged"] for r in report["candidates"])
    assert starts[1][0] == 0.3
    assert len(report["allocationFrontier"]) == 2
    assert len(report["frontier"]) == (2 if installation_pass else 0)
    assert not report["qualified"]
