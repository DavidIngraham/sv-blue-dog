package BlueDogRegressionSearchInstallation {
    part component : BlueDogConfigurationEquipment::MassAllocation {
        attribute :>> allocatedMassKg = 1;
        attribute :>> averageBusLimitW = 2;
        attribute :>> peakBusLimitW = 3;
        attribute :>> budgetMode = "continuous";
        ref part :>> selected = BlueDogRegressionInstallationBudget::exact;
    }
    part fit : BlueDogConfigurationEquipment::EquipmentFit {
        ref part :>> fixedItems = component;
    }
    part known : BlueDogAnalysisSearchInstallation::Context {
        attribute :>> identifier = "Synthetic complete fixed-equipment fit";
        ref part :>> fit = BlueDogRegressionSearchInstallation::fit;
        attribute :>> fixedEquipmentKg = fit.fixedKg;
        attribute :>> electronicsW = component.averageBusLimitW;
    }
    part missing : BlueDogAnalysisSearchInstallation::Context {
        attribute :>> identifier = "Synthetic unbound installation";
        attribute :>> fixedEquipmentKg = known.fixedEquipmentKg;
        attribute :>> electronicsW = known.electronicsW;
    }
    analysis Missing : BlueDogAnalysisSearchInstallation::Gate {
        subject = missing;
        in attribute :>> numericalScreensPass = true;
        metadata intent : BlueDogRegression::IntendedUse;
    }
    analysis Conditional : BlueDogAnalysisSearchInstallation::Gate {
        subject = missing;
        in attribute :>> allocationStudy = true;
        in attribute :>> numericalScreensPass = true;
        metadata intent : BlueDogRegression::IntendedUse;
    }
    analysis Mismatched : BlueDogAnalysisSearchInstallation::Gate {
        subject = known;
        in attribute :>> allocationStudy = true;
        in attribute :>> actualFixedEquipmentKg = known.fixedEquipmentKg/2;
        in attribute :>> numericalScreensPass = true;
        metadata intent : BlueDogRegression::IntendedUse;
    }
    analysis Complete : BlueDogAnalysisSearchInstallation::Gate {
        subject = known;
        in attribute :>> numericalScreensPass = true;
        metadata intent : BlueDogRegression::IntendedUse;
    }
    analysis NumericalFailure : BlueDogAnalysisSearchInstallation::Gate {
        subject = known;
        in attribute :>> numericalScreensPass = false;
        metadata intent : BlueDogRegression::IntendedUse;
    }
    analysis AdmissionRules {
        objective admissionRules {
            require constraint missingCannotPass { not Missing.admitted and not Missing.installationScreenPassed }
            require constraint conditionalIsNotInstalled { Conditional.admitted and not Conditional.installationScreenPassed }
            require constraint mismatchCannotBeWaived { not Mismatched.admitted and not Mismatched.installationScreenPassed }
            require constraint closedFitCanProceed { Complete.admitted and Complete.installationScreenPassed }
            require constraint numericalFailureRemainsFailure { NumericalFailure.admitted and not NumericalFailure.installationScreenPassed }
        }
        metadata regression : BlueDogRegression::Case { purpose = "Search admission binds fixed-equipment inputs, rejects unknown installations by default and keeps explicit conditional studies separate from installation-screened results."; }
        metadata intent : BlueDogRegression::IntendedUse;
    }
}
