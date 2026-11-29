package BlueDogArchitectureSolar {
    private import BlueDogArchitecturePhysical::*;
    private import ScalarValues::*;
    doc /* IC-03 reuses the primary/recovery architecture and adds only the main
     * bank's PV charging path. No PV connection or energy transfer to recovery
     * is credited. Voltage, isolation, charge control and fault protection remain
     * interface obligations, not consequences of these proposed connections. */
    part def PhotovoltaicModule {
        attribute areaM2 : Real;
        port output : SupplyOutput;
    }
    part def ChargeInstallation {
        ref part budget = BlueDogConfigurationIC03::solarSupport;
        port panel : SupplyInput;
        port overhead : SupplyInput;
        port output : SupplyOutput;
    }
    part def SolarCandidate :> IC01Candidate {
        ref part :>> designBudget = BlueDogConfigurationIC03::design;
        part panel : PhotovoltaicModule {
            attribute :>> areaM2 = designBudget.panel_m2;
        }
        part charging : ChargeInstallation;
        flow panelToCharger from panel.output.electrical to charging.panel.electrical;
        flow chargerToMain from charging.output.electrical to mainBattery.charging.electrical;
        flow chargerOverhead from mainBattery.output.electrical to charging.overhead.electrical;
    }
    part ic03 : SolarCandidate;
    dependency energyStudy from ic03 to BlueDogAnalysisConfigurationEnergy::IC03Sun;
    dependency noSunStudy from ic03 to BlueDogAnalysisConfigurationEnergy::IC03NoHarvest;
    dependency massStudy from ic03 to BlueDogAnalysisConfigurationMass::IC03;
    dependency admission from ic03 to BlueDogRequirementsOperation::launchEnergyAdmission;
}
