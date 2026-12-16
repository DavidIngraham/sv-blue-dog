package BlueDogSimulationQueries {
    private import DocumentQueries::*;
    calc def Requirements :> Query {
        WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogSimulationRequirements")), type = "RequirementUsage", exact = true)
    }
    calc def Register :> Query {
        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogSimulationRequirements")), type = "RequirementDefinition", exact = true), columns = (
            Column(name = "ID", path = "shortName"), Column(name = "Requirement", path = "documentation"), Column(name = "Status", path = "workStatus.status")))
    }
    calc def coverage :> Query {
        metadata regression : BlueDogRegression::Case { purpose = "Simulation-system obligations have native verification objectives, independently of vessel requirement coverage."; }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        Project(source = Requirements(), columns = (
            Column(name = "Verification objective", cell = { in row : SysML::RequirementUsage; RelatedElements(source = row, relationshipKind = "verification", direction = "incoming", maxDepth = 1)->SequenceFunctions::size() != 0 })))
    }
}
