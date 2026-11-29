package BlueDogMissionEnergyProbe {
    private import ScalarValues::*;
    private import SI::*;
    part specimen;
    analysis def StorageRateW {
        subject installation = BlueDogMissionEnergyProbe::specimen;
        in attribute loadW : Real;
        in attribute solarW : Real;
        in attribute solarFraction : Real;
        in attribute harvestPermitted : Boolean;
        in attribute chargeEfficiency : Real;
        in attribute dischargeEfficiency : Real;
        in attribute chargeLimitW : Real;
        in attribute selfLossW : Real;
        out attribute rateW : Real = MarineEnergy::StorageRate(observedInterval,storage)/(1 [W]);
        part demandBudget : MarineEnergy::LoadBudget {
            part observedLoad :>> MarineEnergy::LoadBudget::loads [1] {
                attribute label :>> MarineEnergy::ElectricalLoad::label = "Observed aggregate bus demand";
                attribute activePower :>> MarineEnergy::ElectricalLoad::activePower = loadW * 1 [W];
                attribute idlePower :>> MarineEnergy::ElectricalLoad::idlePower = loadW * 1 [W];
                attribute activeFraction :>> MarineEnergy::ElectricalLoad::activeFraction = 1;
                attribute conversionEfficiency :>> MarineEnergy::ElectricalLoad::conversionEfficiency = 1;
                attribute uncertaintyFactor :>> MarineEnergy::ElectricalLoad::uncertaintyFactor = 1;
            }
        }
        part observedInterval : MarineEnergy::Interval {
            ref budget :>> MarineEnergy::Interval::budget = demandBudget;
            attribute rawHarvestPower :>> MarineEnergy::Interval::rawHarvestPower = solarW * solarFraction * 1 [W];
            attribute harvestEnabled :>> MarineEnergy::Interval::harvestEnabled = harvestPermitted;
            attribute harvestEfficiency :>> MarineEnergy::Interval::harvestEfficiency = 1;
        }
        part storage : MarineEnergy::Battery {
            attribute chargeEfficiency :>> MarineEnergy::Battery::chargeEfficiency = StorageRateW::chargeEfficiency;
            attribute dischargeEfficiency :>> MarineEnergy::Battery::dischargeEfficiency = StorageRateW::dischargeEfficiency;
            attribute maxChargePower :>> MarineEnergy::Battery::maxChargePower = chargeLimitW * 1 [W];
            attribute selfDischargePower :>> MarineEnergy::Battery::selfDischargePower = selfLossW * 1 [W];
        }
    }
}
