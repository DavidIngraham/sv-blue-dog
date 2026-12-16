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
    assert not report["improvedAllocationFrontier"]
    assert report["termination"]["improvedConverged"] == 0

    def unchanged(fun, start, **kwargs):
        return SimpleNamespace(x=start, success=True, message="Converged", nit=1)

    monkeypatch.setattr(frontier, "minimize", unchanged)
    report = frontier.solve([1.2], [], problem_factory=Problem)
    assert report["termination"] == dict(runs=2, unchanged=2, improvedConverged=0)
    assert all(
        r["retainedConverged"] and not r["optimizedAlternative"]
        for r in report["candidates"]
    )
    assert not report["improvedAllocationFrontier"]


def test_mast_starts_are_independent_and_bounded():
    """A supplied or warm seed must not erase the centre and two outlying starts."""
    import numpy as np
    from types import SimpleNamespace
    from tools.boat_analysis.optimization.frontier import independent_starts

    model = SimpleNamespace(lo=np.zeros(2), design_index={"mast_x_fraction": 1})
    seed = np.array([0.1, 0.3])
    starts = independent_starts(model, [seed], seed)
    assert [s[1] for s in starts] == [0.3, 0.25, 0.5, 0.75]
    starts[0][1] = 0.9
    assert seed[1] == 0.3
    with pytest.raises(ValueError, match="normalized"):
        independent_starts(model, [[1.1, 0.5]], None)


def test_frontier_gradients_share_the_polar_aware_evaluation_pass():
    """One model pass per dimension must suffice for both objectives and constraints."""
    import numpy as np
    from tools.boat_analysis.optimization.search import Problem

    model = Problem.__new__(Problem)
    model.derivatives = None
    model.breakpoints = {0: np.array([0.5])}
    calls = []

    def evaluate(z):
        calls.append(z.copy())
        a, b = z
        mass = 2 * a if a <= 0.5 else 1 + 5 * (a - 0.5)
        return dict(
            eq=np.array([a - b]),
            ineq=np.array([a + b]),
            mass=dict(totalMass=mass),
            westerlyRoute=[0, 0, 0, 0, 0, a - 3 * b],
        )

    model.evaluate = evaluate
    z = np.array([0.5 - 1e-6, 1.0])
    np.testing.assert_allclose(model.objective_gradient(z, "massKg"), [2, 0])
    np.testing.assert_allclose(
        model.objective_gradient(z, "conditionalPassageHours"), [1, -3]
    )
    np.testing.assert_allclose(model.jacobians(z)[0], [[1, -1]])
    assert len(calls) == 3 and max(t[0] for t in calls) < 0.5


@pytest.mark.integration
def test_current_capped_initialization():
    """Exercise the real native reference contract without a full multistart solve."""
    import numpy as np
    from tools.boat_analysis.optimization.frontier import independent_starts
    from tools.boat_analysis.optimization.search import Problem

    problem = Problem(overall_length_limit_m=1.2)
    problem.allocation_study = True
    problem.admit_search()
    starts = independent_starts(problem, [], None)
    assert len(starts) == 4
    physical = [problem.lo + z * problem.span for z in starts]
    assert all(p[problem.length_index] <= 1.2 + 1e-9 for p in physical)
    assert (
        min(p[problem.design_index["mast_x_fraction"]] for p in physical)
        < 0
        < max(p[problem.design_index["mast_x_fraction"]] for p in physical)
    )
    for z in starts:
        data = problem.evaluate(z)
        assert "invalidGeometry" not in data
        assert np.isfinite(data["eq"]).all() and np.isfinite(data["ineq"]).all()


def test_real_slsqp_distinguishes_two_improved_optima(monkeypatch):
    """Exercise both objective callbacks with SciPy and a known constrained trade."""
    import numpy as np
    from types import SimpleNamespace
    from tools.boat_analysis.optimization import frontier

    class Trade:
        resolution = 1
        model = SimpleNamespace(c={"designNames": ["length_m", "beam_m"]})
        lo = np.zeros(2)
        derivatives = None
        jacobians = frontier.Problem.jacobians
        objective_gradient = frontier.Problem.objective_gradient

        def __init__(self, **kwargs):
            pass

        def admit_search(self):
            pass

        def installation_assessment(self, numerical_pass):
            return {"installationScreenPassed": False}

        def feasible(self, z):
            return abs(z.sum() - 1) < 1e-6 and z[0] >= 0.1

        def evaluate(self, z):
            return dict(
                mass=dict(totalMass=10 + (z[0] - 0.25) ** 2),
                westerlyRoute=[0, 0, 0, 0, 0, 20 + (z[0] - 0.75) ** 2],
                eq=np.array([z.sum() - 1]),
                ineq=np.array([z[0] - 0.1]),
                design=z,
                envelope=dict(sweptLengthM=1.2),
            )

    monkeypatch.setattr(frontier, "require_installation", lambda **kwargs: None)
    report = frontier.solve(
        [1.2], [[0.5, 0.5]], problem_factory=Trade, allocation_study=True
    )
    assert report["termination"]["improvedConverged"] == 2
    assert not report["improvedInstalledFrontier"]
    assert [
        row["z"][0] for row in report["improvedAllocationFrontier"]
    ] == pytest.approx([0.25, 0.75], abs=1e-4)
