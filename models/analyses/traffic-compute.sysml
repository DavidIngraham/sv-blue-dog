package BlueDogAnalysisTrafficCompute {
    private import ScalarValues::*;
    private alias c for BlueDogConfigurationTrafficCompute::context;
    private alias e for BlueDogConfigurationOperatingEnvironment::Inputs;
    private alias ic for BlueDogConfigurationIC01::integration;
    doc /* Native conditional resource/workload trade. Energy and withdrawal reuse
     * production mission calculations. No satisfaction claim for traffic safety,
     * marine perception, full-vessel endurance, installed fit or qualification. */
    calc def PrimaryBusW {
        in computeRailW : Real;
        in onCameraInferenceW : Real;
        return : Real = (c.cameraCount*(c.cameraStreamingW+c.cameraEncodingW+onCameraInferenceW)
            +computeRailW+c.hubW+c.aisW)/c.conversionEfficiency;
    }
    calc def StorageDifferenceWh {
        in alternativeBusW : Real;
        in referenceBusW : Real;
        in hours : Real;
        return : Real = BlueDogMissionEnergy::IntervalEnergyWh(
            BlueDogMissionEnergy::BatteryLoadW(alternativeBusW,e.discharge_efficiency)
            -BlueDogMissionEnergy::BatteryLoadW(referenceBusW,e.discharge_efficiency),hours*3600);
    }
    calc def NameplateEquivalentWh {
        in storageWh : Real;
        return : Real = storageWh/(e.usable_fraction*e.initial_fraction);
    }
    analysis Resources {
        doc /* One output entry per centralComputeRailW. Differential energy is
         * alternative minus reference; positive means more demand. All retained
         * loads, reserve, harvest and boat motion are held equal. Battery mass
         * and volume are energy-equivalent sensitivities, not a resized boat.
         * Removing battery changes stability, trim and reserve capability. */
        assert constraint validInputs {
            c.cameraCount > 0 and c.conversionEfficiency > 0 and c.conversionEfficiency <= 1
            and e.discharge_efficiency > 0 and e.usable_fraction > 0 and e.initial_fraction > 0
        }
        out attribute configuration : String = c.configuration;
        out attribute computeRailW : Real [6] ordered = c.centralComputeRailW;
        out attribute distributedPrimaryW : Real = PrimaryBusW(c.distributedHostW,c.cameraInferenceW);
        out attribute centralPrimaryW : Real [6] ordered = c.centralComputeRailW->ControlFunctions::collect {
            in watts : Real; PrimaryBusW(watts,0) };
        out attribute baselineElectronicsW : Real = ic.electronicsW;
        out attribute alternativeElectronicsW : Real [6] ordered = centralPrimaryW->ControlFunctions::collect {
            in watts : Real; BlueDogConfigurations::assumptions.electronicsW+watts };
        out attribute incrementExcessW : Real [6] ordered = centralPrimaryW->ControlFunctions::collect {
            in watts : Real; watts-ic.additionalBusW };
        out attribute storageDelta24hVsIC01Wh : Real [6] ordered = centralPrimaryW->ControlFunctions::collect {
            in watts : Real; StorageDifferenceWh(watts,ic.additionalBusW,24) };
        out attribute nameplateDelta24hVsIC01Wh : Real [6] ordered = storageDelta24hVsIC01Wh->ControlFunctions::collect {
            in wh : Real; NameplateEquivalentWh(wh) };
        out attribute massDelta24hVsIC01Kg : Real [6] ordered = nameplateDelta24hVsIC01Wh->ControlFunctions::collect {
            in wh : Real; wh/ic.batteryWhKg };
        out attribute changeVsDistributedW : Real [6] ordered = centralPrimaryW->ControlFunctions::collect {
            in watts : Real; watts-distributedPrimaryW };
        out attribute centralBreakEvenRailW : Real = c.distributedHostW+c.cameraCount*c.cameraInferenceW;
        out attribute computeCeilingWithinIncrementW : Real = ic.additionalBusW*c.conversionEfficiency
            -c.cameraCount*(c.cameraStreamingW+c.cameraEncodingW)-c.hubW-c.aisW;
        out attribute primaryBusSavingW : Real = PrimaryBusW(c.referenceComputeRailW,0)-PrimaryBusW(c.targetComputeRailW,0);
        out attribute exposureHours : Real [3] ordered = c.exposureHours;
        out attribute storageSavingWh : Real [3] ordered = c.exposureHours->ControlFunctions::collect {
            in hours : Real; StorageDifferenceWh(PrimaryBusW(c.referenceComputeRailW,0),PrimaryBusW(c.targetComputeRailW,0),hours) };
        out attribute nameplateSavingWh : Real [3] ordered = storageSavingWh->ControlFunctions::collect {
            in wh : Real; NameplateEquivalentWh(wh) };
        out attribute batteryMassEquivalentKg : Real [3] ordered = nameplateSavingWh->ControlFunctions::collect {
            in wh : Real; wh/ic.batteryWhKg };
        out attribute batteryVolumeEquivalentL : Real [3] ordered = nameplateSavingWh->ControlFunctions::collect {
            in wh : Real; 1000*wh/BlueDogAnalysisSizing::Credibility::passagePolicy.batteryInstalledWhM3 };
        out attribute existingBatteryWh : Real = BlueDogConfigurationIC01::design.battery_Wh;
        out attribute installedEvidenceAccepted : Boolean = false;
    }
    analysis Workload {
        doc /* Arithmetic capacity screen only: vendor inference results exclude
         * full acquisition/transport/track/fusion pipeline and have different
         * hosts/runtimes. Workload ratios are not measured processor utilization.
         * One non-overlapping tiled look is not necessarily one usable observation. */
        assert constraint validInputs { c.tilesAcross > 0 and c.tilesDown > 0 and c.cameraCount > 0 }
        out attribute lookRatesHz : Real [2] ordered = c.frameRatesHz;
        out attribute resizedInferencesPerSecond : Real [2] ordered = c.frameRatesHz->ControlFunctions::collect {
            in hz : Real; c.cameraCount*hz };
        out attribute tiledInferencesPerSecond : Real [2] ordered = c.frameRatesHz->ControlFunctions::collect {
            in hz : Real; c.cameraCount*c.tilesAcross*c.tilesDown*hz };
        out attribute qualcommInferenceOnlySecondsPerTiledLook : Real = c.cameraCount*c.tilesAcross*c.tilesDown*
            BlueDogConfigurationTrafficCompute::qualcomm.referenceInferenceMs/1000;
        out attribute hailoInferenceOnlySecondsPerTiledLook : Real = c.cameraCount*c.tilesAcross*c.tilesDown/
            BlueDogConfigurationTrafficCompute::hailo.referenceBatchOneFps;
        out attribute qualcommTiledDemandRatio : Real [2] ordered = c.frameRatesHz->ControlFunctions::collect {
            in hz : Real; hz*qualcommInferenceOnlySecondsPerTiledLook };
        out attribute hailoTiledDemandRatio : Real [2] ordered = c.frameRatesHz->ControlFunctions::collect {
            in hz : Real; hz*hailoInferenceOnlySecondsPerTiledLook };
        out attribute currentClassAllocationsAccepted : Boolean = BlueDogAnalysisClassDetection::policy.currentAllocationsAccepted;
    }
    dependency perception from Workload to BlueDogAnalysisClassDetection::Assessment;
    dependency energy from Resources to BlueDogRequirements::lowEnergyRecovery;
    dependency mass from Resources to BlueDogRequirementsHandling::liftMass;
}
