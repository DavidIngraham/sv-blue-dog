"""Known feasibility problems check fixed-length elimination and failure reporting."""

from types import SimpleNamespace
import numpy as np
import pytest
from tools.boat_analysis.optimization.continuation import solve_stage


class Toy:
    """Two-variable linear solver fixture with a separately imposed capacity."""

    lo = np.zeros(2)
    span = np.ones(2) * 2
    model = SimpleNamespace(c={"designNames": ["length", "width"]})
    constraint_names = ["width capacity"]

    def __init__(self, capacity=1):
        self.capacity = capacity

    def evaluate(self, z):
        """Return equality and nonnegative capacity residual arrays."""
        return {"eq": np.array([z[1] - z[0]]), "ineq": np.array([self.capacity - z[1]])}

    def residual(self, z):
        """Stack equality error and violated capacity for least squares."""
        r = self.evaluate(z)
        return np.r_[r["eq"], np.minimum(r["ineq"], 0)]

    def residual_jacobian(self, z):
        """Differentiate the active residual branches in variable order."""
        return np.array([[-1.0, 1.0], [0.0, -1.0 if z[1] > self.capacity else 0.0]])

    def jacobians(self, z):
        """Return independent equality and inequality Jacobians."""
        return np.array([[-1.0, 1.0]]), np.array([[0.0, -1.0]])

    def feasible(self, z):
        """Classify the toy solver iterate within its numerical tolerance."""
        r = self.evaluate(z)
        return abs(r["eq"][0]) < 1e-4 and r["ineq"][0] > -1e-4


def test_length_is_fixed_while_other_variable_finds_equilibrium():
    """Fix one coordinate while SciPy converges the remaining free coordinate."""
    r = solve_stage(Toy(), np.array([0.9, 0.9]), 1.2, budget=20)
    assert r["feasible"]
    assert r["design"]["length"] == 1.2
    assert r["design"]["width"] == pytest.approx(1.2, abs=2e-4)
    assert "feasible iterate" in r["history"][0]["message"]


def test_incompatible_capacity_is_not_reported_as_feasible():
    """Reject a solved fixed-length problem that violates the toy capacity."""
    r = solve_stage(Toy(0.3), np.array([0.9, 0.9]), 1.2, budget=20)
    assert not r["feasible"]
    assert r["design"]["length"] == 1.2
    assert r["minimumMargin"] < 0


def test_length_outside_model_bounds_rejected():
    """Reject a fixed coordinate outside the numerical search interval."""
    with pytest.raises(ValueError):
        solve_stage(Toy(), np.array([0.9, 0.9]), 3)


def test_archived_campaign_and_model_projection_agree():
    """Verify immutable source integrity and original projection serialization."""
    from tools.boat_analysis.evidence.continuation import model_source
    from tools.boat_analysis.evidence.records import ROOT, verify_run_sources
    from tools.boat_analysis.evidence.projection import read_projection

    directory = ROOT / "evidence/runs/2026-10-12-continuation"
    assert verify_run_sources(directory) > 0
    assert read_projection("sizing-continuation") == model_source(directory)


def test_finite_passage_projection_preserves_interrupted_status_and_lineage():
    """Verify source lineage and projection bytes; native cases own stage verdicts."""
    from tools.boat_analysis.evidence.continuation import model_source
    from tools.boat_analysis.evidence.records import ROOT, verify_run_sources
    from tools.boat_analysis.evidence.projection import read_projection

    directory = ROOT / "evidence/runs/2026-10-12-finite-passage"
    assert verify_run_sources(directory) > 0
    assert read_projection("finite-passage-sizing") == model_source(
        directory, "BlueDogEvidenceFinitePassageSizing"
    )
