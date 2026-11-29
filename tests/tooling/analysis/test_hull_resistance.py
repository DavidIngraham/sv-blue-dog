"""Independent regression arithmetic, similarity scaling and coverage checks."""

import numpy as np
import pytest


@pytest.fixture
def kernel():
    from tools.boat_analysis.model.resistance import evaluate

    return evaluate


def test_upright_hull_features_for_rectangular_prism():
    from itertools import product
    from tools.boat_analysis.geometry.hydro import convex_tetrahedra
    from tools.boat_analysis.geometry.hull import upright_hull_features

    box = convex_tetrahedra(
        np.array(list(product([-2.0, 2.0], [-1.0, 1.0], [-1.0, 1.0])))
    )
    h = upright_hull_features(box, 0.0)
    np.testing.assert_allclose(h, [4, 2, 1, 8, 8, 2, 2, 1, 1], atol=1e-10)
    shifted = upright_hull_features(box + [7, 3, 5], 5.0)
    np.testing.assert_allclose(shifted, h, atol=1e-10)
    with pytest.raises(ValueError, match="Waterline"):
        upright_hull_features(box, 2.0)


def test_fullness_changes_prismatic_coefficient_without_changing_midship():
    from tools.boat_analysis.geometry.hull import (
        tapered_hull_geometry,
        upright_hull_features,
    )
    from tools.boat_analysis.geometry.hydro import hull_geometry
    from tools.boat_analysis.geometry.vessel import metrics

    original = hull_geometry(2, 0.6, 0.1, 0.15, resolution=24)
    a = tapered_hull_geometry(2, 0.6, 0.1, 0.15, 1.0, resolution=24)
    b = tapered_hull_geometry(2, 0.6, 0.1, 0.15, 2.0, resolution=24)
    np.testing.assert_allclose(metrics(a), metrics(original), rtol=1e-10, atol=1e-10)
    fa = upright_hull_features(a, 0.0)
    fb = upright_hull_features(b, 0.0)
    assert fa[7] == pytest.approx(2 / 3, abs=0.003)
    assert fb[7] == pytest.approx(8 / 15, abs=0.003)
    assert fa[8] == pytest.approx(fb[8], abs=1e-10)
    assert metrics(b)[4] < metrics(a)[4]


def test_deck_area_follows_fullness_geometry():
    from tools.boat_analysis.geometry.hull import deck_area, tapered_hull_geometry

    a = deck_area(tapered_hull_geometry(2, 0.6, 0.1, 0.15, 1.0, resolution=32))
    b = deck_area(tapered_hull_geometry(2, 0.6, 0.1, 0.15, 2.0, resolution=32))
    assert a == pytest.approx(np.pi / 4 * 2 * 0.6, rel=0.001)
    assert b == pytest.approx(2 / 3 * 2 * 0.6, rel=0.001)
    assert b < a


def test_compiled_resistance_matches_fresh_native_calculation(kernel, native_model):
    """Compare the compiled adapter with the current native equation, using shared inputs."""
    from tools.boat_analysis.model.runtime import analysis_values, numerical_value

    fixture = analysis_values("BlueDogRegressionResistanceReferences::Inputs")
    for speed in fixture["speeds"]:
        arguments = [fixture["hull"], speed, fixture["density"], fixture["gravity"]]
        expected = numerical_value(
            native_model.calc(
                "MarineResistanceCalculations::Evaluate", arguments=arguments
            ).value
        )
        actual = kernel(*arguments, require_domain=False)
        np.testing.assert_allclose(
            list(actual.values()), expected, rtol=1e-11, atol=1e-12
        )


def test_malformed_hull_input_is_rejected(kernel):
    """Reject a truncated numerical record at the adapter boundary."""
    from tools.boat_analysis.model.runtime import analysis_values

    fixture = analysis_values("BlueDogRegressionResistanceReferences::Inputs")
    with pytest.raises(ValueError, match="expected"):
        kernel(fixture["hull"][:-1], fixture["speeds"][0])
