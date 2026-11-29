"""Execute configuration-owned mass/energy objectives without duplicate ledgers.

These bounded studies test conditional accounting. They do not qualify hardware,
prove a new sailing solution or replace the independent appendage objectives.
"""

import pytest


@pytest.mark.parametrize(
    "name",
    [
        "BlueDogAnalysisConfigurationMass::IC01",
        "BlueDogAnalysisConfigurationMass::IC03",
        "BlueDogAnalysisConfigurationMass::NR01",
        "BlueDogAnalysisConfigurationEnergy::IC01",
        "BlueDogAnalysisConfigurationEnergy::IC03Sun",
        "BlueDogAnalysisConfigurationEnergy::IC03NoHarvest",
        "BlueDogAnalysisConfigurationEnergy::IC01AllLights",
        "BlueDogAnalysisConfigurationEnergy::NR01",
        "BlueDogAnalysisConfigurationEnergy::EfficientTarget",
        "BlueDogAnalysisEquipmentAccounting::RecoveryExemption",
        "BlueDogAnalysisAvionicsPower::CurrentNight",
        "BlueDogAnalysisAvionicsPower::CurrentDay",
        "BlueDogAnalysisAvionicsPower::TargetNight",
        "BlueDogAnalysisAvionicsPower::TargetDay",
        "BlueDogAnalysisAvionicsPower::BusyNight",
    ],
)
def test_native_configuration_accounting(name, native_model):
    """Require the declared native objectives and retain native failure details."""
    result = native_model.run_analysis(name)
    assert result.satisfied, [v.explain() for v in result.verdicts]
