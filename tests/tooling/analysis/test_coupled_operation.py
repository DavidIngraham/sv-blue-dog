"""Independent force/moment, submerged-surface and drive-energy checks."""

import itertools
import numpy as np
import pytest
from tools.boat_analysis.model.runtime import ROOT
from tools.boat_analysis.model.vessel import skin_triangles, wet_area
from tools.boat_analysis.geometry.vessel import ballast_geometry, metrics
from tools.boat_analysis.geometry.hydro import convex_tetrahedra


def test_wetted_surface_excludes_waterplane_cap():
    box = convex_tetrahedra(
        np.array(list(itertools.product([-1, 1], repeat=3)), dtype=float)
    )
    triangles = skin_triangles(box)
    assert wet_area(triangles, -2) == 0
    assert wet_area(triangles, 0) == pytest.approx(12)
    assert wet_area(triangles, 2) == pytest.approx(24)
    assert wet_area(triangles + [0, 0, 8], 8) == pytest.approx(12)


def test_ballast_volume_and_nonoverlap():
    for volume in [0.0001, 0.001, 0.01]:
        body, center = ballast_geometry(volume, -0.7)
        assert metrics(body)[4] == pytest.approx(volume, rel=1e-12)
        np.testing.assert_allclose(metrics(body)[5:8], center, atol=1e-12)
        assert body[:, :, 2].max() == pytest.approx(-0.7, abs=1e-12)


@pytest.fixture
def native_case():
    from tools.boat_analysis.generated import operation
    from tools.boat_analysis.model.runtime import analysis_values

    values = analysis_values("BlueDogRegressionOperationReferences::Inputs")
    fields = ("design", "parameters", "operatingState", "aero", "mass", "hydro")
    return operation, [np.array(values[n], dtype=float) for n in fields], values


def test_compiled_operation_matches_interpreter(native_case):
    from tools.boat_analysis.evidence.records import input_record as current_record

    k, _, _ = native_case
    r = current_record("coupled-operation-audit.json")
    d, p, q, s, a, m, h = r["inputs"]
    args = [np.array(v, dtype=float) for v in [d, p, s, a, m, h]]
    np.testing.assert_array_equal(
        k.prepare_inputs(design=d, parameters=p, state=s, aero=a, mass=m, hydro=h)[
            "environment"
        ],
        q,
    )
    result = k(
        **dict(
            zip(
                ("design", "parameters", "state", "aero", "mass", "hydro"),
                args,
                strict=True,
            )
        )
    )
    for name, value in r["outputs"].items():
        assert result[name] == pytest.approx(value, abs=1e-10, rel=1e-11)


def test_coupled_geometry_mass_and_hydrostatics_share_wing_pose(native_case):
    from tools.boat_analysis.model.vessel import CoupledModel

    model = CoupledModel()
    x = model.c["referenceDesign"]
    b1, m1, g1, _ = model.configuration(x, 0)
    b2, m2, g2, _ = model.configuration(x, np.pi)
    assert m1["totalMass"] == pytest.approx(m2["totalMass"])
    assert m1["cgY"] == pytest.approx(-m2["cgY"])
    assert abs(m1["cgY"]) > 1e-4
    for bodies, m in [(b1, m1), (b2, m2)]:
        wing = next(b.tetrahedra for b in bodies if b.name == "wing")
        full = model.hydro.moments(wing, 10)
        np.testing.assert_allclose(full[1:] / full[0], metrics(wing)[5:8], atol=1e-10)


def test_generated_interfaces_use_native_numeric_sequences(native_case):
    import re

    for name in ["mass", "operation", "structure", "route"]:
        path = ROOT / "tools/boat_analysis/generated" / f"{name}.c"
        text = path.read_text()
        signature = re.search(r"int sysml_run\((.*?)\) \{", text, re.S)
        expected = "sysml_seq_real" if name == "route" else "sysml_seq_num"
        assert signature[1].endswith(expected + " *result")


def test_compiled_structure_matches_native_calculation(native_case, native_model):
    """Supply external geometry to native calculations and compare C transport."""
    from tests.native_regressions import discover_fixtures
    from tools.boat_analysis.generated import structure
    from tools.boat_analysis.model.runtime import numerical_value, scalar_outputs
    from tools.boat_analysis.model.vessel import CoupledModel

    model = CoupledModel()
    design = model.c["referenceDesign"]
    _, mass, geometry, _ = model.configuration(design, 0)
    inputs = dict(
        design=design,
        parameters=model.parameters.tolist(),
        mass=list(mass.values()),
        geometry=geometry.tolist(),
        structure=model.operating_contract["structure"],
    )
    cases = [
        row
        for row in discover_fixtures(native_model)
        if row.element.id.startswith("BlueDogRegressionStructuralSensitivity::")
    ]
    assert cases
    for case in cases:
        definition = native_model.get(name=case.element.id).type_facts.resolved_id
        result = native_model.run_analysis(
            definition,
            subject="BlueDogRegressionStructuralSensitivity::specimen",
            named_arguments=inputs,
        )
        values = numerical_value(
            scalar_outputs(native_model, definition, result.outputs)
        )
        compiled = structure(
            **inputs,
            loads=numerical_value(native_model.eval(definition + "::loads")),
            waterline=numerical_value(native_model.eval(definition + "::waterline")),
        )
        np.testing.assert_allclose(
            compiled.as_array(),
            values["nominal"],
            rtol=1e-11,
            atol=1e-12,
            err_msg=definition,
        )


def test_shared_search_jacobian_preserves_both_constraint_blocks():
    from tools.boat_analysis.optimization.search import Problem

    p = Problem.__new__(Problem)
    p.derivatives = None
    calls = []

    def constraints(z):
        calls.append(z.copy())
        return {
            "eq": np.array([2 * z[0] + 3 * z[1]]),
            "ineq": np.array([4 * z[0] - 5 * z[1], z[0] + z[1]]),
        }

    p.evaluate = constraints
    z = np.array([0.3, 1.0])
    eq, ineq = p.jacobians(z)
    np.testing.assert_allclose(eq, [[2, 3]], atol=1e-9)
    np.testing.assert_allclose(ineq, [[4, -5], [1, 1]], atol=1e-9)
    assert len(calls) == 3
    p.jacobians(z.copy())
    assert len(calls) == 3


def test_design_cache_preserves_state_dependent_results(native_case):
    from tools.boat_analysis.optimization.search import Problem

    p = Problem(4)
    z = p.initial()
    initial = p.evaluate(z)
    cached = p.design_cache
    assert (
        len(p.constraint_names) == len(initial["ineq"]) == len(set(p.constraint_names))
    )
    trial = z.copy()
    trial[29] += 0.001
    used = p.evaluate(trial)
    assert p.design_cache is cached
    p.last = None
    p.design_cache = None
    fresh = p.evaluate(trial)
    np.testing.assert_allclose(used["eq"], fresh["eq"], atol=1e-12)
    np.testing.assert_allclose(used["ineq"], fresh["ineq"], atol=1e-12)


def test_search_derivative_does_not_cross_a_polar_interpolation_breakpoint():
    from tools.boat_analysis.optimization.search import Problem

    p = Problem.__new__(Problem)
    p.derivatives = None
    p.breakpoints = {0: np.array([0.0, 0.5, 1.0])}

    def constraints(z):
        value = 2 * z[0] if z[0] < 0.5 else 1 + 5 * (z[0] - 0.5)
        return {"eq": np.array([value]), "ineq": np.array([value - 2, 3 - value])}

    p.evaluate = constraints
    for point, expected in [(0.5 - 1e-6, 2.0), (0.5 + 1e-6, 5.0), (0.5, 5.0)]:
        eq, ineq = p.jacobians(np.array([point]))
        np.testing.assert_allclose(eq, [[expected]], atol=1e-8)
        np.testing.assert_allclose(ineq, [[expected], [-expected]], atol=1e-8)
        np.testing.assert_allclose(
            p.residual_jacobian(np.array([point])),
            [[expected], [expected], [0]],
            atol=1e-8,
        )
