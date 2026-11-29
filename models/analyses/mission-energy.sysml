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
    calc def RecoveryReserveThreatened {
        in storedWh : Real;
        in reserveWh : Real;
        in standbyW : Real;
        in controlPeriodS : Real;
        return : Boolean = storedWh <= reserveWh+IntervalEnergyWh(standbyW,controlPeriodS);
    }
    calc def MainReserveThreatened {
        in storedWh : Real;
        in reserveWh : Real;
        in loadW : Real;
        in dischargeEfficiency : Real;
        in controlPeriodS : Real;
        in maneuverWh : Real;
        return : Boolean = storedWh <= reserveWh+IntervalEnergyWh(BatteryLoadW(loadW,dischargeEfficiency),controlPeriodS)+maneuverWh;
    }
    calc def EssentialPowerW {
        in cause : String;
        in independentActive : Boolean;
        in recoveryPlannerPresent : Boolean;
        in recoveryEssentialW : Real;
        in loadW : Real;
        in dischargeEfficiency : Real;
        return : Real = if cause == "power_loss" and not independentActive ? 0 else if recoveryPlannerPresent ? recoveryEssentialW else BatteryLoadW(loadW,dischargeEfficiency);
    }
    action def Advance {
        doc /* One piecewise-constant numerical interval, supplied by the external integrator. Main storage is capped at capacity but may report negative energy; independent recovery withdrawal floors at zero. recoveryNextWh is meaningful only when independentBankPresent; its absent-bank placeholder is zero. Powers are W, energy Wh and interval seconds. No physical battery validation, solar availability or reserve sufficiency is implied.*/
        in candidateStorage : Boolean;
        in storedWh : Real;
        in capacityWh : Real;
        in loadW : Real;
        in solarW : Real;
        in solarFraction : Real;
        in harvestPermitted : Boolean;
        in chargeEfficiency : Real;
        in dischargeEfficiency : Real;
        in chargeLimitW : Real;
        in selfLossW : Real;
        in intervalS : Real;
        in independentBankPresent : Boolean;
        in recoveryWh : Real;
        in standbyW : Real;
        out netRateW : Real;
        out mainNextWh : Real;
        out recoveryNextWh : Real;
        first start;
        then action account {
            assign netRateW := if candidateStorage ? CandidateRateW(loadW,solarW,solarFraction,harvestPermitted,chargeEfficiency,dischargeEfficiency,chargeLimitW,selfLossW) else ConceptualRateW(loadW,solarW,solarFraction,harvestPermitted,chargeEfficiency,dischargeEfficiency);
            then assign mainNextWh := MainStepWh(storedWh,netRateW,intervalS,capacityWh);
            then assign recoveryNextWh := if independentBankPresent ? WithdrawalWh(recoveryWh,standbyW,intervalS) else 0;
        }
        then done;
    }
    action accounting : BlueDogMissionEnergy::Advance;
    allocation energyAccounting allocate BlueDogMissionEnergy::accounting to BlueDogArchitectureLogical::vessel.energy;
    comment scope about BlueDogMissionEnergy::Advance, BlueDogRequirements::recoveryEnergy, BlueDogRequirementsEnergy::sustainedReserveProtection, BlueDogAnalysisEnergy::SustainedOperation /* The virtual mission uses current supplied bus demand, resource observations and independently configured bank allocation. Reserve trigger allowances preserve the existing control-interval and maneuver hypotheses; they do not demonstrate installed peak capability or accepted recovery energy. The typed sustained-operation study and the live candidate both call MarineEnergy::StoragePowerRate.*/
    calc def EventWithdrawalWh {
        in storedWh : Real;
        in withdrawalWh : Real;
        return : Real = storedWh-withdrawalWh;
    }
}
