package BlueDogAnalysisEquipmentAccounting {
    private import ScalarValues::*;
    private alias equipment for BlueDogConfigurationEquipment;
    analysis RecoveryExemption {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::UseIntent {
            category = "Equipment accounting";
            intendedUse = "Expose retained and recovery-only selected engineering estimates for IC-01 and the team-kayak recovery candidate.";
            domain = "Current named equipment scopes; unchanged common fixed-equipment location.";
            excludedUses = "No measured mass, thrust, installed CG, casualty capability or sailing feasibility.";
            evidenceNeeded = "Complete selected installations, measured masses/locations and mode loads; resolve independent observations and inverted propulsion.";
        }
        out attribute retainedServicesKg : Real = equipment::retained.navigation.sizingMassKg+equipment::retained.telemetry.sizingMassKg+equipment::retained.signals.sizingMassKg+equipment::retained.housekeeping.sizingMassKg+equipment::retained.records.sizingMassKg;
        out attribute primaryPackageKg : Real = equipment::primary.sizingMassKg;
        out attribute recoveryPropulsionKg : Real = equipment::recoveryPropulsion.motorAndPropeller.sizingMassKg+equipment::recoveryPropulsion.driveElectronics.sizingMassKg+equipment::recoveryPropulsion.installation.sizingMassKg;
        out attribute recoveryAvionicsKg : Real = equipment::recoveryAvionics.controller.sizingMassKg+equipment::recoveryAvionics.navigation.sizingMassKg+equipment::recoveryAvionics.observation.sizingMassKg+equipment::recoveryAvionics.installation.sizingMassKg;
        out attribute recoveryBatteryKg : Real = equipment::recoveryStorage.sizingMassKg;
        out attribute fullFixedEquipmentKg : Real = equipment::fixedEquipmentKg;
        out attribute recoveryExemptFixedEquipmentKg : Real = equipment::noPoweredRecoveryFixedEquipmentKg;
        out attribute omittedInstalledAllocationKg : Real = fullFixedEquipmentKg-recoveryExemptFixedEquipmentKg;
        out attribute sailingElectronicsW : Real = equipment::electronicsW;
        out attribute installedCoverageAccepted : Boolean = equipment::installedCoverageAccepted;
        out attribute recoveryOnlyKgInExemptFit : Real = equipment::noRecoveryFit.recoveryOnlyKg;
        out attribute recoveryBatteryWhInExemptFit : Real = BlueDogConfigurationNR01::recoveryBatteryWh;
        out attribute recoveryStandbyWInExemptFit : Real = BlueDogConfigurationNR01::recoveryStandbyW;
        out attribute poweredRecoveryReserveWhInExemptFit : Real = BlueDogConfigurationNR01::poweredRecoveryReserveWh;
        objective excludesRecoveryEquipment {
            require constraint { recoveryOnlyKgInExemptFit == 0 and not equipment::sailingAttachments.recoveryOnly
                and recoveryBatteryWhInExemptFit == 0 and recoveryStandbyWInExemptFit == 0 and poweredRecoveryReserveWhInExemptFit == 0 }
        }
        doc /* The objective checks exclusion of recovery-only equipment in the
         * named fit. It does not establish vessel feasibility or physical fit. */
    }
}
