package BlueDogAnalysisAnalysisCredibility {
    private import ScalarValues::*;
    metadata def UseIntent {
        attribute category : String;
        attribute intendedUse : String;
        attribute domain : String;
        attribute excludedUses : String;
        attribute evidenceNeeded : String;
    }
    metadata def Inputs :> UseIntent {
        attribute :>> category = "Inputs";
        attribute :>> intendedUse = "Export declared parameters or provisional sensitivity assumptions for an identified caller.";
        attribute :>> domain = "The owning configuration and consumer units/vector ordering; these cases export inputs, not predicted performance.";
        attribute :>> excludedUses = "No feasibility, measured uncertainty distribution or physical capability follows from exporting values.";
        attribute :>> evidenceNeeded = "Trace each value to its owner, external-data pedigree and consuming analysis; verify conversions.";
    }
}
