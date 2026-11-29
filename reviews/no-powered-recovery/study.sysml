package BlueDogReviewNoPoweredRecovery {
    private import ScalarValues::*;
    private import SI::*;
    private alias base for BlueDogConfigurationIC01::integration;
    private alias candidate for BlueDogConfigurationNR01;
    private alias operating for BlueDogConfigurationOperatingEnvironment::Inputs;
    doc /* Counterfactual design study, not a waiver on IC-01 or an accepted Gorge
     * entry. Omit autonomous powered shore recovery and its dedicated battery.
     * Retain primary sensing/avoidance, sailing, passive righting and essential
     * signaling/observation energy. External retrieval would need a new mission
     * concept. Recovery-only hardware is omitted using named planning allocations;
     * no supplier mass, installed fit or physical capability is established. */
    part assumptions {
        attribute identifier : String = "NR-01 team-kayak recovery";
        attribute removedHardwareKg : Real = BlueDogConfigurationEquipment::recoveryHardwareKg;
        attribute retainedEssentialReserveWh : Real = candidate::safetyHold.reserveWh;
        attribute removedReserveWh : Real = BlueDogConfigurationEnergyPolicy::mainContingency.reserveWh-retainedEssentialReserveWh;
        attribute removedBatteryKg : Real = BlueDogConfigurationInstalledStorage::recovery.massKg;
        attribute initialBatteryWh : Real = candidate::design.battery_Wh;
        attribute fixedEquipmentKg : Real = candidate::fixedEquipmentKg;
        attribute physicallyQualified : Boolean = false;
    }
    analysis Inputs {
        out attribute identifier : String = assumptions.identifier;
        out attribute designNames : String [29] ordered nonunique = BlueDogAnalysisSizing::Inputs.designNames;
        out attribute initialDesign : Real [29] ordered nonunique = MarineDesign::DesignVector(candidate::design);
        out attribute parameters : Real [41] ordered nonunique = (1..41)->ControlFunctions::collect {
            in i : Integer; if i == 11 ? candidate::electronicsW else if i == 13 ? candidate::batteryWhKg else if i == 23 ? assumptions.fixedEquipmentKg
            else BlueDogAnalysisSizing::Inputs.parameterValues#(i) };
        attribute upper : Real [29] ordered nonunique = MarineDesign::DesignVector(BlueDogConfigurations::upperBracket);
        out attribute designUpper : Real [29] ordered nonunique = (1..29)->ControlFunctions::collect {
            in i : Integer; if i == 17 ? NumericalFunctions::max(upper#(i),BlueDogConfigurationIC01::design.battery_Wh)
            else upper#(i) };
        out attribute environment : Real [24] ordered nonunique = (1..24)->ControlFunctions::collect {
            in i : Integer; if i == 23 ? assumptions.retainedEssentialReserveWh else operating.parameterValues#(i) };
        out attribute retainedReserveWh : Real = assumptions.retainedEssentialReserveWh;
        out attribute removedBatteryKg : Real = assumptions.removedBatteryKg;
        out attribute removedReserveWh : Real = assumptions.removedReserveWh;
        out attribute removedHardwareKg : Real = assumptions.removedHardwareKg;
        out attribute mainBatteryReductionKg : Real = (BlueDogConfigurationIC01::design.battery_Wh-
            assumptions.initialBatteryWh)/base.batteryWhKg;
        out attribute sameGeometryAllocationReductionKg : Real = removedHardwareKg+removedBatteryKg+mainBatteryReductionKg;
    }
    dependency excludedPoweredCapability from assumptions to BlueDogRequirements::recoveryPropulsion;
    dependency excludedRouteReserve from assumptions to BlueDogRequirements::recoveryEnergy;
    dependency retainedRighting from assumptions to BlueDogRequirementsEnvironment::selfRighting;
}
