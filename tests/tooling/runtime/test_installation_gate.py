"""Verify native gate transport and refusal before expensive search starts."""

import importlib

import pytest

from tools.boat_analysis.model.runtime import numerical_value, scalar_outputs
from tools.boat_analysis.optimization.installation import (
    assess_installation,
    require_installation,
)


@pytest.mark.parametrize(
    "case", ["Missing", "Conditional", "Mismatched", "Complete", "NumericalFailure"]
)
def test_assessment_preserves_native_outputs(case, native_model):
    """Compare transport to native execution without a second acceptance rule."""
    name = "BlueDogRegressionSearchInstallation::" + case
    native = native_model.run_analysis(name)
    # Fixture cases bind their own inputs; use the ordinary configured gate
    # transport only with matching values, leaving engineering expectations native.
    from tools.boat_analysis.optimization import installation

    # Its public adapter always supplies two flags. Read their declared values
    # natively rather than prescribe a second fixture-input catalog.
    allocation = native_model.eval(name + ".allocationStudy")
    numerical = native_model.eval(name + ".numericalScreensPass")
    actual = installation.assess_installation(
        name, allocation_study=allocation, numerical_pass=numerical
    )
    expected = numerical_value(scalar_outputs(native_model, name, native.outputs))
    assert {key: actual[key] for key in expected} == expected
    assert actual["satisfied"] == native.satisfied
    assert actual["modelHash"] == native_model.hash


@pytest.mark.parametrize(
    "module,call",
    [
        ("tools.boat_analysis.optimization.search", lambda m: m.run(1)),
        ("tools.boat_analysis.optimization.continuation", lambda m: m.run(budget=1)),
        (
            "tools.boat_analysis.optimization.frontier",
            lambda m: m.solve([1], [], budget=1),
        ),
        ("reviews.no-powered-recovery.run", lambda m: m.main()),
    ],
)
def test_gate_blocks_before_geometry_or_solver(module, call, monkeypatch):
    """A native admission refusal must happen before constructing the coupled solver."""
    target = importlib.import_module(module)
    monkeypatch.setattr("sys.argv", [module])

    def deny(*args, **kwargs):
        return require_installation("BlueDogRegressionSearchInstallation::Missing")

    def unexpected(*args, **kwargs):
        pytest.fail("Coupled model construction occurred before admission")

    monkeypatch.setattr(target, "require_installation", deny)
    monkeypatch.setattr(target, "Problem", unexpected)
    with pytest.raises(ValueError, match="Search blocked"):
        call(target)


def test_allocation_flag_cannot_hide_changed_budget(native_model):
    """Exercise actual solver-value transport against a named, closed synthetic fit."""
    context = "BlueDogRegressionSearchInstallation::Complete"
    values = {
        "fixedEquipmentKg": float(
            native_model.eval(context + ".context.fixedEquipmentKg")
        ),
        "electronicsW": float(native_model.eval(context + ".context.electronicsW")),
    }
    values["electronicsW"] *= 2
    actual = assess_installation(context, allocation_study=True, parameters=values)
    native = native_model.run_analysis(
        context,
        named_arguments=dict(
            allocationStudy=True,
            numericalScreensPass=False,
            actualFixedEquipmentKg=values["fixedEquipmentKg"],
            actualElectronicsW=values["electronicsW"],
        ),
    )
    assert actual["satisfied"] == native.satisfied
    with pytest.raises(ValueError, match="Search blocked"):
        require_installation(context, allocation_study=True, parameters=values)
