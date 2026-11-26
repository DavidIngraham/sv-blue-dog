package BlueDogAvoidanceDocuments {
    private import DocumentQueries::*;
    calc def functionalRows :> FailureAnalysisViews::ReviewRows {
        in :>> reviewName = "BlueDog::Analyses::Safety::AvoidanceFailures::functional";
    }
    part def functional :> Document {
        attribute redefines title = "";
        part rows : Table { calc rows : functionalRows; }
    }
}
