package BlueDogVerificationQueries {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    private import DocumentQueries::*;
    doc /* Native inventories and structural predicates for verification plans. Root bindings support complete project discovery. A method tag or declared result is not execution, physical evidence or an acceptance decision.*/
    calc def Definitions specializes DocumentQueries::Query {
        in attribute roots : String [1..*] ordered default = ("BlueDogVerificationRequirements", "BlueDogVerificationChallenge", "BlueDogVerificationPlanning", "BlueDogSimulationVerification", "BlueDogAnalysisEnergy", "BlueDogAnalysisReliability");
        WhereType(source = Descendants(source = Named(qualifiedName = roots)), type = "VerificationCaseDefinition", exact = true)
    }
    calc def Plans specializes DocumentQueries::Query {
        in attribute roots : String [1..*] ordered default = ("BlueDogVerificationRequirements", "BlueDogVerificationChallenge", "BlueDogVerificationPlanning", "BlueDogSimulationVerification", "BlueDogAnalysisEnergy", "BlueDogAnalysisReliability");
        Project(source = Definitions(roots = roots), columns = (Column(name = "Case", path = "name"), Column(name = "Planned methods", path = "VerificationCases::VerificationMethod::kind"), Column(name = "Objectives", cell = { in row : SysML::VerificationCaseDefinition; RelatedElements(source = row, relationshipKind = "verification", direction = "outgoing", maxDepth = 1) })))
    }
    calc def PlanChecks specializes DocumentQueries::Query {
        in attribute roots : String [1..*] ordered default = ("BlueDogVerificationRequirements", "BlueDogVerificationChallenge", "BlueDogVerificationPlanning", "BlueDogSimulationVerification", "BlueDogAnalysisEnergy", "BlueDogAnalysisReliability");
        Project(source = Definitions(roots = roots), columns = (
            Column(name = "Planned method", cell = { in row : SysML::VerificationCaseDefinition; WhereType(source = row.ownedElement, type = "VerificationCases::VerificationMethod")->SequenceFunctions::size() != 0 }),
            Column(name = "Verification objective", cell = { in row : SysML::VerificationCaseDefinition; RelatedElements(source = row, relationshipKind = "verification", direction = "outgoing", maxDepth = 1)->SequenceFunctions::size() != 0 })))
    }
    calc def PlannedDefinitions specializes DocumentQueries::Query { WhereType(source = Descendants(source = Named(qualifiedName = ("BlueDogVerificationRequirements", "BlueDogVerificationChallenge", "BlueDogVerificationPlanning", "BlueDogSimulationVerification"))), type = "VerificationCaseDefinition", exact = true) }
    calc def PlannedVerdicts specializes DocumentQueries::Query { Project(source = PlannedDefinitions(), columns = (Column(name = "Case", path = "name"), Column(name = "Declared plan result", path = "verdict"))) }
    calc def IntegrationPlans specializes DocumentQueries::Query { Named(qualifiedName = ("BlueDogVerificationPlanning::interfaceBench", "BlueDogVerificationPlanning::recoveryUseTrial")) }
    calc def IntegrationConfigurations specializes DocumentQueries::Query { Project(source = IntegrationPlans(), columns = (Column(name = "Plan", path = "name"), Column(name = "Planned design", path = "plannedDesign"), Column(name = "Planned assembly", path = "plannedAssembly"), Column(name = "Purpose", path = "purpose"), Column(name = "Actual article", path = "articleIdentity"), Column(name = "Released procedure", path = "procedureIdentity"), Column(name = "Instruments", path = "instrumentConfiguration"))) }
}
