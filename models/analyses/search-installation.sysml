package BlueDogAnalysisSearchInstallation {
    private import ScalarValues::*;
    part def Context {
        attribute identifier : String;
        ref part fit : BlueDogConfigurationEquipment::EquipmentFit [0..1];
        attribute fixedEquipmentKg : Real;
        attribute electronicsW : Real;
    }
    part reference : Context {
        attribute :>> identifier = "Reference sizing assumptions; no selected installation";
        attribute :>> fixedEquipmentKg = BlueDogConfigurations::assumptions.fixedEquipmentKg;
        attribute :>> electronicsW = BlueDogConfigurations::assumptions.electronicsW;
    }
    part ic01 : Context {
        attribute :>> identifier = BlueDogConfigurationIC01::design.configurationId;
        ref part :>> fit = BlueDogConfigurationEquipment::fullFit;
        attribute :>> fixedEquipmentKg = BlueDogConfigurationIC01::integration.fixedEquipmentKg;
        attribute :>> electronicsW = BlueDogConfigurationIC01::integration.electronicsW;
    }
    part nr01 : Context {
        attribute :>> identifier = BlueDogConfigurationNR01::design.configurationId;
        ref part :>> fit = BlueDogConfigurationEquipment::noRecoveryFit;
        attribute :>> fixedEquipmentKg = BlueDogConfigurationNR01::fixedEquipmentKg;
        attribute :>> electronicsW = BlueDogConfigurationNR01::electronicsW;
    }
    analysis def Gate {
        subject context : Context;
        in attribute allocationStudy : Boolean default = false;
        in attribute numericalScreensPass : Boolean default = false;
        in attribute actualFixedEquipmentKg : Real default = context.fixedEquipmentKg;
        in attribute actualElectronicsW : Real default = context.electronicsW;
        out attribute configurationId : String = context.identifier;
        out attribute suppliedFixedEquipmentKg : Real = actualFixedEquipmentKg;
        out attribute suppliedElectronicsW : Real = actualElectronicsW;
        out attribute allocationStudyRequested : Boolean = allocationStudy;
        out attribute inputsMatch : Boolean =
            NumericalFunctions::abs(actualFixedEquipmentKg-context.fixedEquipmentKg) <= 1e-10*NumericalFunctions::max(1,context.fixedEquipmentKg)
            and NumericalFunctions::abs(actualElectronicsW-context.electronicsW) <= 1e-10*NumericalFunctions::max(1,context.electronicsW);
        out attribute installationIdentified : Boolean = SequenceFunctions::size(context.fit) == 1;
        out attribute installationComplete : Boolean = installationIdentified
            and context.fit->ControlFunctions::forAll { in f : BlueDogConfigurationEquipment::EquipmentFit; f.installationComplete };
        out attribute installationClosed : Boolean = installationIdentified
            and context.fit->ControlFunctions::forAll { in f : BlueDogConfigurationEquipment::EquipmentFit; f.installationClosed };
        out attribute componentStatuses : String [*] ordered nonunique = context.fit.fixedItems.status;
        out attribute admitted : Boolean = inputsMatch and (allocationStudy or installationClosed);
        out attribute installationScreenPassed : Boolean = inputsMatch and installationClosed and numericalScreensPass;
        out attribute resultScope : String = "Fixed-equipment budget and supplied numerical screens only; geometry-specific installation fit and whole-vessel physical qualification remain separate";
        out attribute status : String = if not inputsMatch ? "configuration mismatch"
            else if not installationIdentified ? "installation unidentified"
            else if not installationComplete ? "installation incomplete"
            else if not installationClosed ? "installation outside allocation"
            else if not numericalScreensPass ? "numerical screens not passed" else "fixed-equipment and numerical screens passed";
        objective searchAdmission { require constraint { admitted } }
        doc /* Discrete preflight, not a constant inequality for SciPy to repair.
         * Explicit allocation studies may proceed with open equipment, but cannot
         * earn installationScreenPassed. The relative 1e-10 comparison tolerates
         * float transport only; it is not mass or power design margin. This binds
         * fixed equipment and sailing electronics, not every resource or geometry.
         * A proposed numerical solution never edits the named source configuration. */
    }
    analysis Reference : Gate { subject = reference; }
    analysis IC01 : Gate { subject = ic01; }
    analysis NR01 : Gate { subject = nr01; }
    dependency closure from Gate to BlueDogAnalysisInstallationClosure::FitClosure;
}
