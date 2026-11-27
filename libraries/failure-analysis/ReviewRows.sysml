library package FailureAnalysisViews {
    private import DocumentQueries::*;
    private import ScalarValues::*;
    calc def ReviewRows :> Query {
        in reviewName : String;
        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = reviewName)),
            type = "FailureAnalysis::ReviewRow"), columns = (
            Column(name = "ID", path = "identifier"),
            Column(name = "Function / scope", path = "intendedFunction"),
            Column(name = "Cause", path = "causeText"),
            Column(name = "Failure", path = "failureModeText"),
            Column(name = "Action needed", path = "recommendedAction")))
    }
}
