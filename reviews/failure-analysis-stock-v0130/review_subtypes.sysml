package Observatory {
    occurrence cause : FailureAnalysis::BasicEvent { attribute :>> description = "Common power loss"; }
    occurrence effect : FailureAnalysis::Event { attribute :>> description = "Both buses unavailable"; }
    part def LocalRow :> FailureAnalysis::ReviewRow {
        attribute :>> intendedFunction = "Supply power";
        ref occurrence :>> cause = Observatory::cause;
        ref occurrence :>> failureMode = effect;
        attribute :>> recommendedAction = "Inject a supply fault";
    }
    part review : FailureAnalysis::Review {
        part rowOne : LocalRow subsets modes { attribute :>> identifier = "P-01"; }
        part rowTwo : LocalRow subsets modes { attribute :>> identifier = "P-02"; }
        part unrelated;
    }
    calc def Rows :> FailureAnalysisViews::ReviewRows { in :>> reviewName = "Observatory::review"; }
}
