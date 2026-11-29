package BlueDogAnalysisConfigurationEnergy {
    private import ScalarValues::*;
    private import SI::*;
    private alias environment for BlueDogConfigurationOperatingEnvironment::Inputs;
    doc /* Explicit 55-hour accounting comparison, not a new passage prediction.
     * Two 18-hour dark / 6-hour illuminated periods, followed by 7 dark hours.
     * The 0.35 W continuous actuator allowance rounds the previous replay's
     * maximum average actuator contribution upward. It is a study input, not
     * proof of operating demand or installed peak capability. Full route/weather,
     * shadow, battery temperature and control chronology remain unqualified.
     * Daylight lamp-off intervals assume adequate visibility independently of
     * harvest; IC01AllLights removes that credit. This is not a lighting waiver. */
    part profile {
        attribute hours : Real [5] ordered nonunique = (18,6,18,6,7);
        attribute sunFractions : Real [5] ordered nonunique = (0,1,0,1,0);
        attribute lightsRequired : Boolean [5] ordered nonunique = (true,false,true,false,true);
        attribute actuatorBusW : Real = 0.35;
        attribute basis : String = "evidence/runs/2026-11-29-avoidance-budget/battery1450.json";
        attribute valid : Boolean = SequenceFunctions::size(hours) > 0 and
            SequenceFunctions::size(hours) == SequenceFunctions::size(sunFractions) and
            SequenceFunctions::size(hours) == SequenceFunctions::size(lightsRequired) and
            hours->ControlFunctions::forAll { in h : Real; h > 0 } and
            sunFractions->ControlFunctions::forAll { in f : Real; f >= 0 and f <= 1 };
    }
    part def Case {
        ref part design : MarineDesign::Design;
        ref part condition : BlueDogConfigurationEnergyPolicy::HarvestCondition;
        attribute identifier : String;
        attribute electronicsW : Real;
        attribute daytimeElectronicsW : Real default = electronicsW;
        attribute loadW : Real = electronicsW+profile.actuatorBusW;
        attribute harvestW : Real = MarineEnergy::PhotovoltaicBusPowerW(design.panel_m2,
            environment.peak_irradiance_W_m2,environment.panel_efficiency,
            environment.harvest_efficiency,condition.resourceFactor);
        attribute capacityWh : Real = design.battery_Wh*environment.usable_fraction;
        attribute initialWh : Real = capacityWh*environment.initial_fraction;
        attribute reserveWh : Real default = BlueDogConfigurationEnergyPolicy::currentMainReserveWh;
    }
    part noSolar : Case {
        ref part :>> design = BlueDogConfigurationIC01::design;
        ref part :>> condition = BlueDogConfigurationEnergyPolicy::noHarvest;
        attribute :>> identifier = "IC-01 / ZERO-HARVEST / 55h";
        attribute :>> electronicsW = BlueDogConfigurationIC01::integration.electronicsW;
        attribute :>> daytimeElectronicsW = BlueDogAnalysisAvionicsPower::CurrentDay.averageBusW;
    }
    part solar : Case {
        ref part :>> design = BlueDogConfigurationIC03::design;
        ref part :>> condition = BlueDogConfigurationEnergyPolicy::illustrativeSun;
        attribute :>> identifier = "IC-03 / ILLUSTRATIVE-SUN / 55h";
        attribute :>> electronicsW = BlueDogConfigurationIC03::electronicsW;
        attribute :>> daytimeElectronicsW = BlueDogAnalysisAvionicsPower::CurrentDay.averageBusW+BlueDogConfigurationIC03::solarSupport.busW;
    }
    part solarOvercast : Case {
        ref part :>> design = BlueDogConfigurationIC03::design;
        ref part :>> condition = BlueDogConfigurationEnergyPolicy::noHarvest;
        attribute :>> identifier = "IC-03 / ZERO-HARVEST / 55h";
        attribute :>> electronicsW = BlueDogConfigurationIC03::electronicsW;
        attribute :>> daytimeElectronicsW = BlueDogAnalysisAvionicsPower::CurrentDay.averageBusW+BlueDogConfigurationIC03::solarSupport.busW;
    }
    part allLights : Case {
        ref part :>> design = BlueDogConfigurationIC01::design;
        ref part :>> condition = BlueDogConfigurationEnergyPolicy::noHarvest;
        attribute :>> identifier = "IC-01 / ALL-LIGHTS / 55h";
        attribute :>> electronicsW = BlueDogConfigurationIC01::integration.electronicsW;
    }
    part nonRecovery : Case {
        ref part :>> design = BlueDogConfigurationNR01::design;
        ref part :>> condition = BlueDogConfigurationEnergyPolicy::noHarvest;
        attribute :>> identifier = "NR-01 / ZERO-HARVEST / 55h";
        attribute :>> electronicsW = BlueDogConfigurationNR01::electronicsW;
        attribute :>> daytimeElectronicsW = BlueDogAnalysisAvionicsPower::CurrentDay.averageBusW;
        attribute :>> reserveWh = BlueDogConfigurationNR01::safetyHold.reserveWh;
    }
    part fog : Case {
        ref part :>> design = BlueDogConfigurationNR01::design;
        ref part :>> condition = BlueDogConfigurationEnergyPolicy::noHarvest;
        attribute :>> identifier = "NR-01 / ALL-LIGHTS-RESTRICTED-VISIBILITY / 55h";
        attribute :>> electronicsW = BlueDogConfigurationAvoidanceBudget::singleNode.busW+
            BlueDogConfigurationServicePower::restrictedVisibility.averagePower/(1 [W])+
            BlueDogConfigurationWindEquipment::challenge.busPowerW;
        attribute :>> reserveWh = BlueDogConfigurationNR01::safetyHold.reserveWh;
    }
    part efficientTarget : Case {
        ref part :>> design = BlueDogConfigurationNR01::design;
        ref part :>> condition = BlueDogConfigurationEnergyPolicy::noHarvest;
        attribute :>> identifier = "NR-01 geometry/storage / UNPROVEN-POWER-TARGET / 55h";
        attribute :>> electronicsW = BlueDogAnalysisAvionicsPower::TargetNight.averageBusW;
        attribute :>> daytimeElectronicsW = BlueDogAnalysisAvionicsPower::TargetDay.averageBusW;
        attribute :>> reserveWh = BlueDogConfigurationNR01::safetyHold.reserveWh;
        doc /* Conservative current-primary safety hold retained. No smaller
         * battery or accepted target pipeline follows from this energy case. */
    }
    calc def StoredAt {
        in study : Case;
        in index : Integer;
        return : Real = if index == 0 ? study.initialWh else
            BlueDogMissionEnergy::MainStepWh(StoredAt(study,index-1),
                BlueDogMissionEnergy::CandidateRateW(
                    if profile.lightsRequired#(index) ? study.loadW else study.daytimeElectronicsW+profile.actuatorBusW,study.harvestW,
                    profile.sunFractions#(index),true,environment.charge_efficiency,
                    environment.discharge_efficiency,environment.charge_C_rate*study.design.battery_Wh,
                    environment.self_discharge_W),profile.hours#(index)*3600,study.capacityWh);
    }
    calc def MinimumStoredAt {
        in study : Case;
        in index : Integer;
        return : Real = if index == 0 ? study.initialWh else
            NumericalFunctions::min(StoredAt(study,index),MinimumStoredAt(study,index-1));
    }
    analysis def EnergyHistory {
        subject study : Case;
        assert constraint validProfile { profile.valid and study.design.battery_Wh > 0 and study.design.panel_m2 >= 0 }
        out attribute identifier : String = study.identifier;
        out attribute harvestBusW : Real = study.harvestW;
        out attribute loadBusW : Real = study.loadW;
        out attribute exposureHours : Real = NumericalFunctions::sum(profile.hours);
        out attribute intervalLoadBusW : Real [*] ordered nonunique = (1..SequenceFunctions::size(profile.hours))->ControlFunctions::collect {
            in i : Integer; if profile.lightsRequired#(i) ? study.loadW else study.daytimeElectronicsW+profile.actuatorBusW };
        out attribute averageLoadBusW : Real = NumericalFunctions::sum((1..SequenceFunctions::size(profile.hours))->ControlFunctions::collect {
            in i : Integer; EnergyActuationCalculations::DailyEnergy(intervalLoadBusW#(i),profile.hours#(i)) })/exposureHours;
        out attribute energyWh : Real [*] ordered nonunique = (0..SequenceFunctions::size(profile.hours))->ControlFunctions::collect {
            in i : Integer; StoredAt(study,i) };
        out attribute reserveWh : Real = study.reserveWh;
        out attribute minimumHeadroomWh : Real = MinimumStoredAt(study,SequenceFunctions::size(profile.hours))-reserveWh;
        out attribute reserveProtected : Boolean = BlueDogRequirementsEnergy::SustainedReserveProtectionCriterion(
            energyWh->ControlFunctions::collect { in e : Real; e*3600 [J] },reserveWh*3600 [J]);
        out attribute evidenceAccepted : Boolean = study.condition.evidenceAccepted;
        objective conditionalReserve {
            require constraint { study.condition.valid and reserveProtected }
        }
    }
    analysis IC01 : EnergyHistory { subject = noSolar; }
    analysis IC03Sun : EnergyHistory { subject = solar; }
    analysis IC03NoHarvest : EnergyHistory { subject = solarOvercast; }
    analysis IC01AllLights : EnergyHistory { subject = allLights; }
    analysis NR01 : EnergyHistory { subject = nonRecovery; }
    analysis NR01RestrictedVisibility : EnergyHistory { subject = fog; }
    analysis EfficientTarget : EnergyHistory { subject = efficientTarget; }
    dependency reserveRequirement from EnergyHistory to BlueDogRequirementsEnergy::sustainedReserveProtection;
    dependency evidenceRequirement from EnergyHistory to BlueDogRequirementsEnergy::energyEvidenceReadiness;
}
