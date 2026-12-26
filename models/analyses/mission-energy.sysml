package BlueDogMissionEnergy {
    private import ScalarValues::*;
    private import SI::*;
    doc /* Executable energy accounting for virtual mission configurations. Uses the shared typed library equation and preserves separately declared conceptual-vessel and configured-candidate conventions. External software supplies time intervals, environmental observations, numerical motion and serializable state; this model owns deterministic energy and reserve arithmetic.*/
    calc def CandidateRateW {
        doc /* Configured candidate: harvesting and demand meet on the bus before charge/discharge efficiency, the charging cap and battery self-discharge. Inputs are watts and dimensionless factors.*/
        in loadW : Real;
        in solarW : Real;
        in solarFraction : Real;
        in harvestPermitted : Boolean;
        in chargeEfficiency : Real;
        in dischargeEfficiency : Real;
        in chargeLimitW : Real;
        in selfLossW : Real;
        return : Real = MarineEnergy::StoragePowerRate(MarineEnergy::NetBusPower(MarineEnergy::HarvestPower(harvestPermitted,solarW*solarFraction*1 [W],1),loadW*1 [W]),chargeEfficiency,dischargeEfficiency,chargeLimitW*1 [W],selfLossW*1 [W])/(1 [W]);
    }
    calc def BatteryLoadW {
        in loadW : Real;
        in dischargeEfficiency : Real;
        return : Real = -MarineEnergy::StoragePowerRate(-loadW*1 [W],1,dischargeEfficiency,0 [W],0 [W])/(1 [W]);
    }
    calc def ConceptualRateW {
        doc /* Preserve the conceptual vessel's separate harvest/discharge paths. The legacy energy-vector slot named chargeEfficiency at this interface is conceptualVessel.solarEfficiency here. No charging cap or self-discharge is declared by that legacy configuration; this is not the configured candidate convention.*/
        in loadW : Real;
        in solarW : Real;
        in solarFraction : Real;
        in harvestPermitted : Boolean;
        in chargeEfficiency : Real;
        in dischargeEfficiency : Real;
        return : Real = MarineEnergy::HarvestPower(harvestPermitted,solarW*solarFraction*1 [W],chargeEfficiency)/(1 [W])-BatteryLoadW(loadW,dischargeEfficiency);
    }
    calc def IntervalEnergyWh {
        in powerW : Real;
        in intervalS : Real;
        return : Real = powerW*intervalS/3600;
    }
    calc def MainStepWh {
        in storedWh : Real;
        in rateW : Real;
        in intervalS : Real;
        in capacityWh : Real;
        return : Real = NumericalFunctions::min(capacityWh,storedWh+IntervalEnergyWh(rateW,intervalS));
    }
    calc def WithdrawalWh {
        in storedWh : Real;
        in powerW : Real;
        in intervalS : Real;
        return : Real = NumericalFunctions::max(0,storedWh-IntervalEnergyWh(powerW,intervalS));
    }
}
