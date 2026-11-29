package BlueDogAnalysisInstalledEquipment {
    private import ScalarValues::*;
    private import SI::*;
    private alias shared for BlueDogConfigurationSharedInstallation;
    private alias backup for BlueDogConfigurationRecoveryInstallation;
    private alias packs for BlueDogConfigurationInstalledStorage;
    private alias fit for BlueDogConfigurationEquipment;
    analysis Budgets {
        metadata regression : BlueDogRegression::Case { purpose = "Selected configuration resource rollups, recovery exclusion, electrical envelopes and independent recovery storage are internally consistent."; }
        out attribute componentIds : String [*] ordered nonunique = fit::fullFit.fixedItems.selected.identifier;
        out attribute componentMassKg : Real [*] ordered nonunique = fit::fullFit.fixedItems.selected.estimatedMassKg;
        out attribute nrFixedKg : Real = fit::noRecoveryFit.fixedKg;
        out attribute icFixedKg : Real = fit::fullFit.fixedKg;
        out attribute nrRecoveryOnlyKg : Real = fit::noRecoveryFit.recoveryOnlyKg;
        out attribute mainPackWh : Real = packs::main.nameplateWh;
        out attribute mainPackKg : Real = packs::main.massKg;
        out attribute recoveryPackWh : Real = packs::recovery.nameplateWh;
        out attribute recoveryPackKg : Real = packs::recovery.massKg;
        out attribute primaryProcessorCount : Real = shared::primary.processor.quantity;
        out attribute primaryCameraHeadsInstalled : Real = shared::primary.cameras.quantity;
        out attribute primaryCameraHeadsActive : Real = shared::primary.cameraCountActive;
        out attribute sailingNightBusW : Real = BlueDogAnalysisAvionicsPower::CurrentNight.averageBusW;
        out attribute sailingDayBusW : Real = BlueDogAnalysisAvionicsPower::CurrentDay.averageBusW;
        out attribute fixedEquipmentPeakBusW : Real = NumericalFunctions::sum(fit::noRecoveryFit.fixedItems.selected.estimatedPeakBusW);
        out attribute mainFixedEquipmentPeakMarginW : Real = packs::main.protectedBusPeakW-fixedEquipmentPeakBusW;
        out attribute recoveryMotorBusW : Real = backup::propulsion.activePairBusW;
        out attribute recoveryEssentialBusW : Real = backup::essentialBusW;
        out attribute recoveryPeakBusW : Real = backup::propulsion.pairPeakBusW+backup::essentialPeakBusW;
        out attribute recoveryPeakMarginW : Real = packs::recovery.protectedBusPeakW-recoveryPeakBusW;
        out attribute recoveryMotorWithdrawalW : Real = backup::motorWithdrawalW;
        out attribute recoveryEssentialWithdrawalW : Real = backup::essentialWithdrawalW;
        out attribute recoveryStandbyWithdrawalW : Real = backup::standbyWithdrawalW;
        out attribute recoveryPlanningFloorWh : Real = BlueDogRequirements::RecoveryReserveDemand(
            recoveryMotorWithdrawalW*1 [W],recoveryEssentialWithdrawalW*1 [W],
            BlueDogConfigurationEnergyPolicy::mainContingency.poweredSeconds*1 [s],
            BlueDogConfigurationEnergyPolicy::mainContingency.essentialSeconds*1 [s],
            BlueDogConfigurationIC01::integration.recoveryUncertainty)/(3600 [J]);
        out attribute recoveryAfterStandbyWh : Real = BlueDogConfigurationIC01::integration.recoveryDepartureWh-
            backup::standbyWithdrawalW*NumericalFunctions::sum(BlueDogAnalysisConfigurationEnergy::profile.hours);
        out attribute recoveryPlanningHeadroomWh : Real = recoveryAfterStandbyWh-recoveryPlanningFloorWh-
            BlueDogConfigurationIC01::integration.arrivalAllowanceWh;
        out attribute physicalQualification : Boolean = false;
        objective estimateAccounting {
            require constraint selectedFits { fit::fullFit.installationClosed and fit::noRecoveryFit.installationClosed }
            require constraint excludesRecovery { nrRecoveryOnlyKg == 0 }
            require constraint mainSupply { mainFixedEquipmentPeakMarginW >= 0 }
            require constraint recoverySupply { recoveryPeakMarginW >= 0 }
            require constraint recoveryEnergyScreen { recoveryPlanningHeadroomWh >= 0 }
        }
        doc /* Native engineering-estimate accounting, not a physical qualification.
         * Main peak scope excludes unselected sailing drives. Recovery uses the
         * existing half-hour motor/two-hour essentials comparison exposure, not
         * an accepted worst course route. Speeds remain hypotheses. Pack current
         * limits and software/hardware power caps require implementation/testing.
         * Fixed-equipment masses still share the existing CG placeholder; this
         * analysis does not certify buoyancy, capsize, optical sightlines or fit. */
    }
}
