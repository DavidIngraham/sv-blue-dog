package BlueDogAnalysisConfigurationMass {
    private import ScalarValues::*;
    private alias metrics for BlueDogEvidenceAccountingGeometry;
    doc /* Current native mass rollup using externally integrated shape metrics.
     * Geometry applicability is checked before a register may claim this estimate.
     * Mass/material/equipment equations remain live; this is not an archived
     * total copied into a current budget or a weighed-article result. */
    analysis def Estimate {
        subject candidate : MarineDesign::Design;
        in attribute fixedEquipmentKg : Real;
        ref part equipmentFit : BlueDogConfigurationEquipment::EquipmentFit;
        out attribute fixedEquipmentInstallationClosed : Boolean = equipmentFit.installationClosed;
        out attribute massBasis : String = "Selected fixed equipment and pack estimates with conditional hull/rig/actuator mass; not a weighed article";
        attribute design : Real [29] ordered nonunique = MarineDesign::DesignVector(candidate);
        attribute parameters : Real [41] ordered nonunique = (1..41)->ControlFunctions::collect {
            in i : Integer; if i == 23 ? fixedEquipmentKg else if i == 13 ? BlueDogConfigurationInstalledStorage::main.specificEnergyWhKg else BlueDogAnalysisSizing::Inputs.parameterValues#(i) };
        out attribute geometryApplicable : Boolean =
            (1..16)->ControlFunctions::forAll { in i : Integer; design#(i) == metrics::design#(i) }
            and design#(29) == metrics::design#(29)
            and parameters#(34) == metrics::ballastDensityKgM3;
        assert constraint geometryIdentity { geometryApplicable }
        out attribute properties : Real [21] ordered nonunique = MechanicsMassCalculations::MassProperties(
            design,parameters,BlueDogAnalysisSizing::Inputs.materialValues,metrics::geometry);
        out attribute totalMassKg : Real = properties#(1);
        out attribute pvMassKg : Real = properties#(7);
        out attribute pvAreaMargin : Real = MechanicsStructuresCalculations::PhotovoltaicAreaMargin(
            candidate.panel_m2,BlueDogConfigurations::assumptions.panelCoverage*metrics::deckAreaM2);
        out attribute inputChecks : Real [4] ordered nonunique = MechanicsMassCalculations::InputChecks(design,parameters);
        objective usableEstimate {
            require constraint { geometryApplicable and inputChecks->ControlFunctions::forAll { in v : Real; v == 1 } and pvAreaMargin >= 0 }
        }
    }
    analysis IC01 : Estimate {
        ref part :>> equipmentFit = BlueDogConfigurationEquipment::fullFit;
        subject = BlueDogConfigurationIC01::design;
        in attribute :>> fixedEquipmentKg = BlueDogConfigurationIC01::integration.fixedEquipmentKg;
    }
    analysis IC03 : Estimate {
        ref part :>> equipmentFit = BlueDogConfigurationEquipment::fullFit;
        subject = BlueDogConfigurationIC03::design;
        in attribute :>> fixedEquipmentKg = BlueDogConfigurationIC03::fixedEquipmentKg;
    }
    analysis NR01 : Estimate {
        ref part :>> equipmentFit = BlueDogConfigurationEquipment::noRecoveryFit;
        subject = BlueDogConfigurationNR01::design;
        in attribute :>> fixedEquipmentKg = BlueDogConfigurationNR01::fixedEquipmentKg;
    }
    dependency handling from Estimate to BlueDogRequirementsHandling::liftMass;
    dependency nativeMass from Estimate to BlueDogAnalysisSizing::MassProperties;
}
