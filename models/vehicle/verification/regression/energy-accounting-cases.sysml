package BlueDogRegressionEnergyAccounting {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Input variants for native-versus-adapter comparisons. Expected results come from fresh native execution; no engineering acceptance is asserted.*/
    analysis candidateInterval {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant candidateInterval: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogMissionEnergy::Advance {
            in attribute candidateStorage :>> BlueDogMissionEnergy::Advance::candidateStorage = true;
            in attribute storedWh :>> BlueDogMissionEnergy::Advance::storedWh = 80;
            in attribute capacityWh :>> BlueDogMissionEnergy::Advance::capacityWh = 100;
            in attribute loadW :>> BlueDogMissionEnergy::Advance::loadW = 10;
            in attribute solarW :>> BlueDogMissionEnergy::Advance::solarW = 0;
            in attribute solarFraction :>> BlueDogMissionEnergy::Advance::solarFraction = 1;
            in attribute harvestPermitted :>> BlueDogMissionEnergy::Advance::harvestPermitted = true;
            in attribute chargeEfficiency :>> BlueDogMissionEnergy::Advance::chargeEfficiency = .8;
            in attribute dischargeEfficiency :>> BlueDogMissionEnergy::Advance::dischargeEfficiency = .5;
            in attribute chargeLimitW :>> BlueDogMissionEnergy::Advance::chargeLimitW = 5;
            in attribute selfLossW :>> BlueDogMissionEnergy::Advance::selfLossW = 1;
            in attribute intervalS :>> BlueDogMissionEnergy::Advance::intervalS = 10;
            in attribute independentBankPresent :>> BlueDogMissionEnergy::Advance::independentBankPresent = true;
            in attribute recoveryWh :>> BlueDogMissionEnergy::Advance::recoveryWh = 20;
            in attribute standbyW :>> BlueDogMissionEnergy::Advance::standbyW = .1;
        }
    }
    analysis conceptualInterval {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant conceptualInterval: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogMissionEnergy::Advance {
            in attribute candidateStorage :>> BlueDogMissionEnergy::Advance::candidateStorage = false;
            in attribute storedWh :>> BlueDogMissionEnergy::Advance::storedWh = 80;
            in attribute capacityWh :>> BlueDogMissionEnergy::Advance::capacityWh = 100;
            in attribute loadW :>> BlueDogMissionEnergy::Advance::loadW = 10;
            in attribute solarW :>> BlueDogMissionEnergy::Advance::solarW = 0;
            in attribute solarFraction :>> BlueDogMissionEnergy::Advance::solarFraction = 1;
            in attribute harvestPermitted :>> BlueDogMissionEnergy::Advance::harvestPermitted = true;
            in attribute chargeEfficiency :>> BlueDogMissionEnergy::Advance::chargeEfficiency = .8;
            in attribute dischargeEfficiency :>> BlueDogMissionEnergy::Advance::dischargeEfficiency = .5;
            in attribute chargeLimitW :>> BlueDogMissionEnergy::Advance::chargeLimitW = 5;
            in attribute selfLossW :>> BlueDogMissionEnergy::Advance::selfLossW = 1;
            in attribute intervalS :>> BlueDogMissionEnergy::Advance::intervalS = 10;
            in attribute independentBankPresent :>> BlueDogMissionEnergy::Advance::independentBankPresent = true;
            in attribute recoveryWh :>> BlueDogMissionEnergy::Advance::recoveryWh = 20;
            in attribute standbyW :>> BlueDogMissionEnergy::Advance::standbyW = .1;
        }
    }
}
