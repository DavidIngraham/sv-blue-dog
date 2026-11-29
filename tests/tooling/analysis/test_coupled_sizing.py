"""Independent geometry oracles and native material-accounting checks."""

from tools.boat_analysis.evidence.records import baseline_record as input_record

import itertools, json
import numpy as np
import pytest
from tools.boat_analysis.geometry.vessel import (
    metrics,
    section_properties,
    build_geometry,
)
from tools.boat_analysis.geometry.hydro import convex_tetrahedra


def test_box_metrics_are_independent_of_tetrahedral_internal_faces():
    points = np.array(list(itertools.product([-1, 1], [-2, 2], [-3, 3])), dtype=float)
    result = metrics(convex_tetrahedra(points))
    np.testing.assert_allclose(result, [88, 0, 0, 0, 48, 0, 0, 0], atol=1e-12)
    shifted = metrics(convex_tetrahedra(points) + [2, 3, 4])
    np.testing.assert_allclose(shifted, [88, 2, 3, 4, 48, 2, 3, 4], atol=1e-12)


def test_square_skin_section_matches_closed_form_and_rotation():
    square = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]], dtype=float)
    expected = [16 / 3, 16 / (3 * np.sqrt(2)), 4, 8]
    np.testing.assert_allclose(section_properties(square), expected, rtol=1e-12)
    a = 0.4
    rotation = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    np.testing.assert_allclose(
        section_properties(square @ rotation + [10, -2]), expected, rtol=1e-12
    )


def reference():
    r = input_record("coupled-mass-reference.json")
    return {
        "designNames": list(r["design"]),
        "referenceDesign": list(r["design"].values()),
    }, r["design"]


def test_shape_scaling_and_degenerate_foil_tip_cells():
    _, d = reference()
    g, v, _ = build_geometry(d)
    assert all(np.isfinite(a).all() for a in v.values())
    d["wing_thickness_scale"] *= 1.2
    g2, v2, _ = build_geometry(d)
    assert v2["wing"][4] == pytest.approx(v["wing"][4] * 1.2, rel=1e-10)
    for name in ["hull", "keel", "rudder"]:
        np.testing.assert_array_equal(v2[name], v[name])
    for name in g:
        scaled = metrics(g[name] * 2)
        assert scaled[0] == pytest.approx(v[name][0] * 4)
        assert scaled[4] == pytest.approx(v[name][4] * 8)
        np.testing.assert_allclose(scaled[1:4], v[name][1:4] * 2, atol=1e-10)


def test_compiled_mass_matches_native_cases(native_model):
    """Compare compiled transport with native inputs/results for every mass case."""
    from tests.native_regressions import discover_fixtures
    from tools.boat_analysis.generated import mass
    from tools.boat_analysis.model.runtime import analysis_outputs, numerical_value

    cases = [
        row.element.id
        for row in discover_fixtures(native_model)
        if row.element.id.startswith("BlueDogRegressionMassBookkeeping::")
    ]
    assert cases
    for identity in cases:
        values = numerical_value(analysis_outputs(native_model, identity))
        result = mass(
            design=values["design"],
            parameters=values["parameters"],
            materials=values["material"],
            geometry=values["geometry"],
        )
        np.testing.assert_allclose(
            result.as_array(),
            values["actual"],
            rtol=1e-11,
            atol=1e-12,
            err_msg=identity,
        )


def test_polar_nodes_provenance_and_no_extrapolation():
    from tools.boat_analysis.aerodynamics.polar import WingPolar

    polar = WingPolar()
    data = json.loads(polar.path.read_text())
    for row in data["cases"]:
        if row["camberScale"] == 0:
            continue
        for i, a in enumerate(row["values"]["Alpha"]):
            sign = np.array([-1, 1, -1]) if row["reverseChord"] else np.ones(3)
            np.testing.assert_allclose(
                polar.evaluate(
                    row["aspect"],
                    row["camberScale"],
                    -a if row["reverseChord"] else a,
                    reverse_flow=row["reverseChord"],
                ),
                np.array([row["values"][k][i] for k in ["CLtot", "CDi", "CMytot"]])
                * sign,
                atol=1e-12,
            )
    for point in [(1, 1, 0), (4, 2, 0), (4, 1, 17), (4, np.nan, 0)]:
        with pytest.raises(ValueError):
            polar.evaluate(*point)
