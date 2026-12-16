package BlueDogConfigurationAvoidanceBudget {
    private import ScalarValues::*;
    private import SI::*;
    private alias support for BlueDogConfigurationPerceptionArchitecture::loadStudy;
    doc /* IC-01 power-sizing hypothesis adopted 29 November 2026. One primary
     * perception companion hosts acquisition/ISP, detection, tracking, selective
     * classification. The AIS rail includes N1 input plus incremental vessel
     * STM32 serial processing and fusion. Baseline MCU collision assessment, guidance and
     * vessel control are allocated within shared housekeeping; fit is unproven.
     * Feasible execution is ASSUMED for this sizing study, not demonstrated.
     * Independent recovery remains separate. C6490/custom-carrier hardware is selected; execution is not demonstrated. */
    part def PrimaryBudget {
        attribute identifier : String;
        attribute computeRailW : Real default = BlueDogConfigurationSharedInstallation::primary.computeRailW;
        attribute cameraRailW : Real default = BlueDogConfigurationSharedInstallation::primary.cameraRailW;
        attribute computeSensitivityW : Real [3] ordered = (3,5,8);
        attribute cameraCount : Real = 4;
        ref part installationAccount : MarineEquipment::Allocation [0..1];
        attribute installedBudgetComplete : Boolean = SequenceFunctions::size(installationAccount) == 1
            and installationAccount->ControlFunctions::forAll { in a : MarineEquipment::Allocation; a.closed };
        attribute executionDemonstrated : Boolean = false;
        attribute hardwareMassEstablished : Boolean = SequenceFunctions::size(installationAccount.selected.estimatedMassKg) == 1;
        part load : MarineEnergy::ElectricalLoad {
            attribute :>> label = "Shared primary computer, cameras, AIS and attitude interface";
            attribute :>> activePower = (computeRailW+cameraCount*cameraRailW+
                BlueDogConfigurationSharedInstallation::primary.aisRailW+BlueDogConfigurationSharedInstallation::primary.interfaceRailW)*1 [W];
            attribute :>> idlePower = activePower;
            attribute :>> activeFraction = 1;
            attribute :>> conversionEfficiency = support.conversionEfficiency;
            attribute :>> uncertaintyFactor = 1;
        }
        attribute busW : Real = load.averagePower/(1 [W]);
        doc /* computeRailW covers the complete shared host/NPU/memory/storage/cooling rail,
         * including avoidance planning, not a second processor or NPU-only rating.
         * Selected camera/interface rails are engineering estimates from the shared assembly.
         * Service-power component/mode allocations plus wired wind are separate;
         * there is no second primary computer. The custom carrier has direct CSI banks and passive optical pods; added heater/cleaner hardware would require a revised selection and budget.
         * Selected assembly estimate replaces the old equipment allowance in sizing. */
    }
    part singleNode : PrimaryBudget {
        ref part :>> installationAccount = BlueDogConfigurationEquipment::primary;
        attribute :>> identifier = "IC-01 single-node avoidance";
    }
    part efficientTarget : PrimaryBudget {
        attribute :>> identifier = "Unproven efficient pipeline target";
        attribute :>> computeRailW = computeSensitivityW#(1);
        attribute :>> cameraRailW = support.cameraPowerSweepW#(1);
        doc /* 3 W whole compute and 0.5 W per camera are measurement targets,
         * not a supplier promise or adopted IC-01 demand. All four cameras remain
         * active at the declared capture schedule; no blind-sector sleep credit.
         * Inference scheduling does not imply proportional camera or host power. */
    }
    part highActivity : PrimaryBudget {
        attribute :>> identifier = "High-activity power sensitivity";
        attribute :>> computeRailW = computeSensitivityW#(3);
        attribute :>> cameraRailW = support.cameraPowerSweepW#(3);
    }
    part prior {
        attribute additionalBusW : Real = 8;
        doc /* Prior IC-01 allocation preserved in
         * evidence/runs/2026-11-29-avoidance-budget/ic01-before.sysml.
         * Used only as the before-change comparison, never the current budget. */
    }
    analysis Budget {
        out attribute primaryBusW : Real = singleNode.busW;
        out attribute electronicsW : Real = BlueDogConfigurationIC01::integration.electronicsW;
        out attribute priorElectronicsW : Real = BlueDogConfigurationSensingEquipment::budgetBasis.baseElectronicsW+
            BlueDogConfigurationWindEquipment::challenge.busPowerW+prior.additionalBusW;
        out attribute extraBusW : Real = primaryBusW-prior.additionalBusW;
        out attribute installedBudgetComplete : Boolean = singleNode.installedBudgetComplete;
        out attribute executionDemonstrated : Boolean = singleNode.executionDemonstrated;
        objective allocationAccounting {
            require constraint { singleNode.load.valid and singleNode.computeRailW > 0
                and singleNode.cameraCount > 0
                and BlueDogConfigurationIC01::integration.additionalBusW == primaryBusW }
        }
    }
    dependency controllerBudget from singleNode to BlueDogArchitecturePhysical::IC01Candidate::primaryPerception;
    dependency observationBudget from singleNode to BlueDogArchitecturePhysical::IC01Candidate::primaryObservation;
    dependency riskDeadline from singleNode to BlueDogRequirementsSafety::collisionAssessmentCadence;
    dependency commandDeadline from singleNode to BlueDogRequirementsSafety::avoidanceCommandDeadline;
}
