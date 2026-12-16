package BlueDogSimulationTradeQueries {
    private import DocumentQueries::*;
    calc def Criteria :> Query {
        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogAnalysisSimulatorTrade")), type = "BlueDogAnalysisSimulatorTrade::Criterion"), columns = (
            Column(name = "Criterion", path = "label"),
            Column(name = "Controls weight", path = "controlsWeight"),
            Column(name = "Perception weight", path = "perceptionWeight"),
            Column(name = "Measure", path = "measure")))
    }
    calc def Alternatives :> Query {
        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogAnalysisSimulatorTrade")), type = "BlueDogAnalysisSimulatorTrade::Candidate"), columns = (
            Column(name = "Alternative", path = "label"),
            Column(name = "Retains owner direction", path = "ownerDirectionCompatible"),
            Column(name = "Evidence", path = "supportingEvidence"),
            Column(name = "Uncertainty", path = "uncertainty")))
    }
    calc def Experiments :> Query {
        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogConfigurationSimulationStudy")), type = "BlueDogConfigurationSimulationStudy::Experiment"), columns = (
            Column(name = "Question", path = "question"),
            Column(name = "Configuration", path = "configuration"),
            Column(name = "Success criterion", path = "successCriterion"),
            Column(name = "Remaining uncertainty", path = "remainingUncertainty")))
    }
}
