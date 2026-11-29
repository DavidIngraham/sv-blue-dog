package BlueDogAnalysisAvionicsPower {
    private import ScalarValues::*;
    private import SI::*;
    analysis def PowerScreen {
        subject primary : BlueDogConfigurationAvoidanceBudget::PrimaryBudget;
        ref part services : BlueDogConfigurationServicePower::Services;
        out attribute primaryBusW : Real = primary.busW;
        out attribute serviceLabels : String [*] ordered nonunique = services.loads.label;
        out attribute serviceBusW : Real [*] ordered nonunique = services.loads->ControlFunctions::collect {
            in load : MarineEnergy::ElectricalLoad; load.averagePower/(1 [W]) };
        out attribute averageBusW : Real = primaryBusW+services.averagePower/(1 [W])+
            BlueDogConfigurationWindEquipment::challenge.busPowerW;
        attribute primaryPeakBusW : Real = if SequenceFunctions::size(primary.installationAccount.selected.estimatedPeakBusW) == 1
            ? primary.installationAccount.selected.estimatedPeakBusW else primary.load.peakPower/(1 [W]);
        out attribute allocatedCoincidentBusW : Real = primaryPeakBusW+
            BlueDogConfigurationSharedInstallation::navigation.estimatedPeakBusW+
            BlueDogConfigurationSharedInstallation::telemetry.estimatedPeakBusW+
            BlueDogConfigurationSharedInstallation::signals.estimatedPeakBusW+
            BlueDogConfigurationSharedInstallation::housekeeping.estimatedPeakBusW+
            BlueDogConfigurationSharedInstallation::records.estimatedPeakBusW+
            BlueDogConfigurationWindEquipment::challenge.busPowerW;
        out attribute installedBudgetComplete : Boolean = primary.installedBudgetComplete and services.installedBudgetComplete;
        out attribute executionDemonstrated : Boolean = primary.executionDemonstrated;
        out attribute referenceLampMassGapKg : Real = BlueDogConfigurationServicePower::evidence.referenceLampMassKg-
            BlueDogConfigurationEquipment::retained.signals.allocatedMassKg;
        objective validAllocationInputs { require constraint { primary.load.valid and services.valid } }
        doc /* An allocation-validity objective, not acceptance of power, coverage,
         * processor throughput or electrical peak ratings. Capture/ISP, memory,
         * logging and worst target density must be measured together. */
    }
    analysis CurrentNight : PowerScreen {
        subject = BlueDogConfigurationAvoidanceBudget::singleNode;
        ref part :>> services = BlueDogConfigurationServicePower::sizing;
    }
    analysis CurrentDay : PowerScreen {
        subject = BlueDogConfigurationAvoidanceBudget::singleNode;
        ref part :>> services = BlueDogConfigurationServicePower::daylight;
    }
    analysis TargetNight : PowerScreen {
        subject = BlueDogConfigurationAvoidanceBudget::efficientTarget;
        ref part :>> services = BlueDogConfigurationServicePower::sizing;
    }
    analysis TargetDay : PowerScreen {
        subject = BlueDogConfigurationAvoidanceBudget::efficientTarget;
        ref part :>> services = BlueDogConfigurationServicePower::daylight;
    }
    analysis BusyNight : PowerScreen {
        subject = BlueDogConfigurationAvoidanceBudget::highActivity;
        ref part :>> services = BlueDogConfigurationServicePower::radioBusy;
    }
    dependency capturePolicy from PowerScreen to BlueDogConfigurationPerceptionTiming::study;
    dependency detection from PowerScreen to BlueDogRequirementsSafety::trafficTracking;
}
