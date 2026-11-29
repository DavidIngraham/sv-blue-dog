"""Compare compiled structural evaluation with native execution at optional PV.

The model owns values and constraints. Zero applied loads/waterline are adapter
probes, not a sailing or structural qualification case.
"""

import numpy as np
import pytest

from tools.boat_analysis.generated import structure
from tools.boat_analysis.model.runtime import analysis_values, numerical_value
from tools.boat_analysis.model.vessel import CoupledModel


@pytest.mark.parametrize("case", ["Inputs", "SolarInputs"])
def test_optional_pv_compiled_structure_matches_native(case, native_model):
    """Zero/positive PV must stay finite and preserve the native structural result."""
    inputs = analysis_values("BlueDogAnalysisIntegratedCandidate::" + case)
    model = CoupledModel()
    for key, value in zip(
        inputs["parameterNames"], inputs["parameterValues"], strict=True
    ):
        model.parameters[model.c["parameterNames"].index(key)] = value
    design = inputs["designValues"]
    _, mass, geometry, _ = model.configuration(design, 0, resolution=16)
    arguments = dict(
        design=design,
        parameters=model.parameters,
        mass=mass,
        geometry=geometry,
        loads=[0, 0, 0],
        waterline=0,
    )
    bound = structure.prepare_inputs(**arguments)
    actual = list(structure(**arguments).to_mapping().values())
    expected = numerical_value(
        native_model.calc(
            "MechanicsStructuresCalculations::DesignMargins",
            arguments=[
                np.asarray(bound[key]).reshape(-1).tolist() if key != "waterline" else 0
                for key in (
                    "design",
                    "parameters",
                    "mass",
                    "geometry",
                    "structure",
                    "loads",
                    "waterline",
                )
            ],
        ).value
    )
    assert np.isfinite(actual).all()
    assert actual == pytest.approx(expected, rel=1e-10, abs=1e-10)
