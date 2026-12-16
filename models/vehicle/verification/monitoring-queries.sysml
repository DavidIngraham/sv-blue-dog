package BlueDogMonitoringQueries {
    private import DocumentQueries::*;
    calc def Modalities :> Query {
        WhereType(source = WhereType(source = OwnedElements(source = Named(qualifiedName = "BlueDogMonitoringConfiguration")), type = "PartUsage", exact = true), type = "BlueDogMonitoringConfiguration::Modality")
    }
    calc def CapabilityRegister :> Query {
        Project(source = Modalities(), columns = (
            Column(name = "label", path = "label"),
            Column(name = "sail", path = "sail"),
            Column(name = "motor", path = "motor"),
            Column(name = "moored", path = "moored")))
    }
    calc def Comparison :> Query {
        Project(source = Modalities(), columns = (
            Column(name = "Concept", path = "label"),
            Column(name = "Capability limits", path = "limitation"),
            Column(name = "Next evidence", path = "nextEvidence")))
    }
}
