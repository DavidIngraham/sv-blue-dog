"""Energy adapter transport, missing outputs and native invocation isolation."""

import pytest

from tools.boat_analysis.mission import energy
from tools.boat_analysis.mission.native_tool import configured_scene
from tools.boat_analysis.model.runtime import action_outputs, numerical_value

pytestmark = pytest.mark.integration


def test_energy_inputs_bind_freshly_and_preserve_optional_bank(
    native_model, monkeypatch
):
    """Changing observations reaches the native action; absent banks stay absent."""
    scene = configured_scene(
        native_model, "BlueDogRegressionMissionEnergy::missingCoverageInputs"
    )
    inputs = scene.arguments[0]
    adapter = energy.EnergyAccounting(inputs)
    calls = []
    main_marker, recovery_marker = "main transport marker", "recovery transport marker"

    def invoke(model, name, *, inputs):
        calls.append((model, name, inputs.copy()))
        return dict(mainNextWh=main_marker, recoveryNextWh=recovery_marker)

    monkeypatch.setattr(energy, "action_outputs", invoke)
    stored, load, step = inputs["energy"][1], inputs["energy"][3], inputs["time"][0]
    assert adapter.advance(stored, load, 0, False, step, stored, load) == (
        main_marker,
        recovery_marker,
    )
    assert adapter.advance(
        stored, inputs["storage"]["maxChargeW"], 0, False, step, None, load
    ) == (main_marker, None)
    assert calls[0][0] is calls[1][0] is native_model
    assert calls[0][1] == calls[1][1] == energy.POLICY + "Advance"
    assert calls[0][2]["loadW"] == load
    assert calls[1][2]["loadW"] == inputs["storage"]["maxChargeW"]
    assert calls[0][2]["recoveryWh"] == stored
    assert calls[0][2]["independentBankPresent"] is True
    assert calls[1][2]["independentBankPresent"] is False
    assert calls[1][2]["recoveryWh"] == 0
    assert calls[0][2]["chargeLimitW"] == inputs["storage"]["maxChargeW"]
    assert calls[0][2]["selfLossW"] == inputs["storage"]["selfDischargeW"]


@pytest.mark.parametrize("field", ["mainNextWh", "recoveryNextWh"])
def test_missing_native_energy_outputs_fail(native_model, monkeypatch, field):
    """Missing native bank results cannot silently reuse the prior state."""
    inputs = configured_scene(
        native_model, "BlueDogRegressionMissionEnergy::missingCoverageInputs"
    ).arguments[0]
    adapter = energy.EnergyAccounting(inputs)
    values = dict(mainNextWh=inputs["energy"][1], recoveryNextWh=inputs["energy"][1])
    del values[field]
    monkeypatch.setattr(energy, "action_outputs", lambda *args, **kwargs: values)
    with pytest.raises(KeyError, match=field):
        adapter.advance(
            inputs["energy"][1],
            inputs["energy"][3],
            0,
            False,
            inputs["time"][0],
            inputs["energy"][1],
            0,
        )


def test_native_interval_scheduling_and_interleaving(native_model):
    """Fresh model-owned calls preserve results across schedules and interleaving."""
    action = energy.POLICY + "Advance"
    fields = [
        member.name
        for member in native_model.get(name=action).children()
        if member.metadata.get("direction") == "in"
    ]

    def arguments(case):
        bindings = {}
        for name in fields:
            [value] = numerical_value(
                native_model.eval(
                    "BlueDogRegressionEnergyAccounting::" + case + ".actual." + name
                )
            )
            bindings[name] = value
        return bindings

    first, second = arguments("candidateInterval"), arguments("conceptualInterval")
    declared = action_outputs(native_model, action, inputs=first, schedule="declared")
    interleaved = action_outputs(
        native_model, action, inputs=second, schedule="reverse"
    )
    repeated = action_outputs(native_model, action, inputs=first, schedule="reverse")
    assert declared == repeated
    assert interleaved == action_outputs(
        native_model, action, inputs=second, schedule="declared"
    )
    assert declared["candidateStorage"] == first["candidateStorage"]
    assert interleaved["candidateStorage"] == second["candidateStorage"]
