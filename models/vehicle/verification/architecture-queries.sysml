package BlueDogArchitectureAudit {
    private import DocumentQueries::*;
    doc /* Architecture consistency rules for the current candidate. Native
     * ownership, typing and allocation relationships select the applicable
     * elements; these predicates do not accept hardware or prove independence. */
    calc def LogicalParts :> Query {
        WhereType(source = OwnedElements(source = Named(qualifiedName = "BlueDogArchitectureLogical::LogicalVessel")), type = "PartUsage", exact = true)
    }
    calc def CandidateTypes :> Query {
        RelatedElements(source = Named(qualifiedName = "BlueDogArchitecturePhysical::ic01"), relationshipKind = "typing", direction = "outgoing", maxDepth = 1)
    }
    calc def CandidateParts :> Query {
        WhereType(source = OwnedElements(source = CandidateTypes()), type = "PartUsage", exact = true)
    }
    calc def CandidateFlows :> Query {
        WhereType(source = OwnedElements(source = CandidateTypes()), type = "FlowUsage", exact = true)
    }
    calc def ScenarioDefinitions :> Query {
        RelatedElements(source = WhereType(source = OwnedElements(source = Named(qualifiedName = "BlueDogMethod::Scenarios")), type = "ActionUsage", exact = true), relationshipKind = "typing", direction = "outgoing", maxDepth = 1)
    }
    calc def ScenarioSteps :> Query {
        WhereType(source = OwnedElements(source = ScenarioDefinitions()), type = "ActionUsage", exact = true)
    }
    calc def AllocatedTo :> Query {
        in source : KerML::Root::Element [1..*];
        RelatedElements(source = source, relationshipKind = "allocation", direction = "outgoing", maxDepth = 1)
    }
    calc def ResponsibilityChecks :> Query {
        Project(source = LogicalParts(), columns = (
            Column(name = "L02 Missing candidate allocation", cell = { in row : KerML::Root::Element; AllocatedTo(source = row)->SequenceFunctions::size() != 0 }),
            Column(name = "L03 Invalid candidate responsibility target", cell = { in row : KerML::Root::Element; Except(source = AllocatedTo(source = row), exclude = CandidateParts())->SequenceFunctions::size() == 0 })))
    }
    calc def ExchangeChecks :> Query {
        Project(source = LogicalExchanges(), columns = (
            Column(name = "I01 Unmapped logical exchange", cell = { in row : KerML::Root::Element; AllocatedTo(source = row)->SequenceFunctions::size() != 0 }),
            Column(name = "I01 Invalid exchange implementation", cell = { in row : KerML::Root::Element; Except(source = AllocatedTo(source = row), exclude = Union(source = CandidateParts(), other = CandidateFlows()))->SequenceFunctions::size() == 0 })))
    }
    calc def ScenarioChecks :> Query {
        Project(source = ScenarioSteps(), columns = (
            Column(name = "L01 Unowned scenario action", cell = { in row : KerML::Root::Element; AllocatedTo(source = row)->SequenceFunctions::size() != 0 }),
            Column(name = "L01 Invalid scenario owner", cell = { in row : KerML::Root::Element; Except(source = AllocatedTo(source = row), exclude = Union(source = LogicalParts(), other = Named(qualifiedName = "BlueDogArchitecture::MissionContext::operator")))->SequenceFunctions::size() == 0 })))
    }
    calc def MappingChecks :> Query {
        Project(source = Mappings(), columns = (
            Column(name = "L03 Missing mapping convention", cell = { in row : KerML::Root::Element; WhereType(source = row, type = ("BlueDogArchitectureContracts::ContextMapping", "BlueDogArchitectureContracts::CandidateMapping"))->SequenceFunctions::size() == 1 }),
            Column(name = "L02 Unscoped allocation", cell = { in row : KerML::Root::Element; WhereFeature(source = row, feature = "scope", operator = "matches", value = "[^[:space:]]", tolerate = true)->SequenceFunctions::size() == 1 }),
            Column(name = "C01 Wrong or missing candidate configuration", cell = { in row : KerML::Root::Element; WhereType(source = row, type = "BlueDogArchitectureContracts::ContextMapping")->SequenceFunctions::size() == 1 or WhereFeature(source = row, feature = "configurationConsistent", operator = "==", value = "true", tolerate = true)->SequenceFunctions::size() == 1 }),
            Column(name = "L05 Missing implementation path", cell = { in row : KerML::Root::Element; WhereType(source = row, type = "BlueDogArchitectureContracts::ContextMapping")->SequenceFunctions::size() == 1 or WhereFeature(source = row, feature = "path", operator = "matches", value = ".+", tolerate = true)->SequenceFunctions::size() == 1 })))
    }
    calc def Responsibilities :> Query {
        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogArchitectureLogical::LogicalVessel")), type = "PartUsage"), columns = (
            Column(name = "Logical responsibility", path = "name"),
            Column(name = "Implementation", cell = { in row : KerML::Root::Element;
                RelatedElements(source = row, relationshipKind = "allocation", direction = "outgoing", maxDepth = 1) })))
    }
    calc def LogicalExchanges :> Query {
        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogArchitectureLogical::LogicalVessel")), type = "FlowUsage"), columns = (
            Column(name = "Logical exchange", path = "name"),
            Column(name = "Implementation", cell = { in row : KerML::Root::Element;
                RelatedElements(source = row, relationshipKind = "allocation", direction = "outgoing", maxDepth = 1) })))
    }
    calc def ScenarioActions :> Query {
        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogMethod::Scenarios")), type = "ActionUsage"), columns = (
            Column(name = "Responsible element", cell = { in row : KerML::Root::Element;
                RelatedElements(source = row, relationshipKind = "allocation", direction = "outgoing", maxDepth = 1) }),
            Column(name = "Definition", cell = { in row : KerML::Root::Element;
                RelatedElements(source = row, relationshipKind = "typing", direction = "outgoing", maxDepth = 1) })))
    }
    calc def Mappings :> Query {
        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogArchitectureCorrespondence")), type = "AllocationUsage"), columns = (
            Column(name = "Scope", path = "scope"),
            Column(name = "Configuration", path = "configuration"),
            Column(name = "Path", path = "path"),
            Column(name = "Mapping definition", cell = { in row : KerML::Root::Element;
                RelatedElements(source = row, relationshipKind = "typing", direction = "outgoing", maxDepth = 1) })))
    }
    calc def Candidate :> Query {
        Project(source = Named(qualifiedName = "BlueDogArchitecturePhysical::ic01"), columns = (
            Column(name = "Configuration", path = "configuration"),
            Column(name = "Integration assumptions", path = "integration")))
    }
    calc def OpenDecisions :> Query {
        Project(source = Named(qualifiedName = "BlueDogArchitectureCorrespondence"), columns = (
            Column(name = "Interface decisions", path = "interfaceDecisions.text"),
            Column(name = "Context limits", path = "contextLimits.text")))
    }
}
