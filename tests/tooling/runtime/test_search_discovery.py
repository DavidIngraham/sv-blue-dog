"""Search layout and named numeric inputs follow native-export contracts."""

from dataclasses import fields
from types import SimpleNamespace

import numpy as np
import pytest

from tools.boat_analysis.generated import Design, OperatingState
from tools.boat_analysis.model import vessel
from tools.boat_analysis.optimization import search


def fake_model():
    design_names = [field.name for field in fields(Design)]
    state_names = [field.name for field in fields(OperatingState)][3:]
    contract = dict(
        maximumOverallLengthM=2.0,
        progressSearchReserve=0.005,
        challengeRequiresEastProgress=False,
        allSeasonRequiresEastProgress=True,
        windSpeeds=[3.0, 5.0],
        designLower=[0.1] * len(design_names),
        designUpper=[10.0] * len(design_names),
        stateLower=[0.1] * len(state_names),
        stateUpper=[80.0] * len(state_names),
        leewardHeading=[90.0, 150.0],
        coarseTrims=[0.0],
        coarseHeels=[-20.0, 20.0],
    )
    # The parameter order intentionally differs from the current model. Values
    # are attached to exported names rather than their old vector positions.
    values = dict(
        gravity=10.0, ballastDensity=8000.0, waterDensity=1000.0, panelCoverage=0.8
    )
    mass = dict(totalMass=10.0, cgX=0.0, cgY=0.0, cgZ=0.0)
    return SimpleNamespace(
        c=dict(designNames=design_names, parameterNames=list(values)),
        parameters=np.array(list(values.values())),
        operating_contract=contract,
        polar=SimpleNamespace(axes=tuple(np.array([1.0, 2.0]) for _ in range(3))),
        hydro=object(),
        configuration=lambda *args, **kwargs: ([], mass, [], []),
    )


def test_reordered_native_parameters_retain_density_and_gravity(monkeypatch):
    model = fake_model()
    monkeypatch.setattr(vessel, "CoupledModel", lambda: model)
    densities = []

    def equilibrium(*args, **kwargs):
        densities.append(kwargs["density"])
        return dict(righting_Nm=2.0)

    monkeypatch.setattr(search, "equilibrium", equilibrium)
    problem = search.Problem()
    result = problem.design_data(np.ones(problem.design_count))
    assert densities == [1000.0, 1000.0, 1000.0]
    np.testing.assert_array_equal(result[3], [-0.2, 0.2])


@pytest.mark.parametrize(
    "bound", ["designLower", "designUpper", "stateLower", "stateUpper"]
)
def test_search_rejects_bounds_without_a_native_field(monkeypatch, bound):
    model = fake_model()
    model.operating_contract[bound] = model.operating_contract[bound][:-1]
    monkeypatch.setattr(vessel, "CoupledModel", lambda: model)
    with pytest.raises(ValueError, match="bounds must match"):
        search.Problem()


def test_search_rejects_duplicate_native_parameter_names(monkeypatch):
    model = fake_model()
    model.c["parameterNames"][0] = model.c["parameterNames"][1]
    monkeypatch.setattr(vessel, "CoupledModel", lambda: model)
    with pytest.raises(ValueError, match="parameter names must be unique"):
        search.Problem()


def test_search_cannot_infer_an_empty_operating_coverage(monkeypatch):
    model = fake_model()
    model.operating_contract["windSpeeds"] = []
    monkeypatch.setattr(vessel, "CoupledModel", lambda: model)
    with pytest.raises(ValueError, match="at least one model wind speed"):
        search.Problem()
