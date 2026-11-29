package BlueDogAnalysisMeasurementAccounting {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Measurement replacement accounting against the explicitly historical candidate allocation. Ingestion never selects or qualifies installed hardware.*/
    comment intendedScope /* Installed-stack ingestion provides descriptive statistics and a historical fixed-passage screen against the retained 440 Wh candidate. It does not establish current design capacity, detection capability, hardware selection or physical qualification. Replacing an allocation requires an identified scope; no independent component split is established.*/
    attribute baselineElectronicsW : Real = BlueDogAnalysisCandidateEnergy::electronics.averageBusW;
    attribute physicalQualification : Boolean = false;
    attribute hardwareSelected : Boolean = false;
    attribute resizingStatus : String = "requires coupled mass, packaging, peak and passage replay; fixed-passage capacity is not a feasible resized design";
    attribute screenConfiguration : String = "BlueDogAnalysisCandidateEnergy::Reconciliation";
    calc def ReplacementAllowed {
        in attribute replacedW : Real;
        return result : Boolean = replacedW >= 0 and replacedW <= baselineElectronicsW;
    }
    calc def ScopeDeclared {
        in attribute replacedW : Real;
        in attribute scopePresent : Boolean;
        return result : Boolean = replacedW == 0 or scopePresent;
    }
    calc def MissFraction {
        in attribute missedFrames : Integer;
        in attribute targetPresentFrames : Integer;
        return result : Real = 1.0 * missedFrames / targetPresentFrames;
    }
}
