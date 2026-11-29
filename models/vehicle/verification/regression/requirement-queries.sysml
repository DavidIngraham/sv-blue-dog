package BlueDogRegressionRequirementQueries {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    private import DocumentQueries::*;
    doc /* Native record-completeness objectives for allocation and process responsibilities. Record completeness does not establish accepted physical evidence.*/
    calc def AllocationRecords specializes DocumentQueries::Query { WhereType(source = WhereType(source = Descendants(source = Named(qualifiedName = ("BlueDogRequirementsBasis", "BlueDogOperationalAllocations", "BlueDogEnvironmentalAllocations"))), type = "MetadataUsage"), type = "BlueDogRequirementsBasis::AllocationDecision") }
    calc def ProcessRecords specializes DocumentQueries::Query { WhereType(source = WhereType(source = Descendants(source = Named(qualifiedName = ("BlueDogRequirementsBasis", "BlueDogOperationalAllocations", "BlueDogEnvironmentalAllocations"))), type = "MetadataUsage"), type = "BlueDogRequirementsBasis::ProcessObligation") }
    calc def allocationClosure specializes DocumentQueries::Query {
        metadata regression : BlueDogRegression::Case {
            purpose = "Each allocation and procedure choice identifies its basis, scope, evidence, owner and closure action.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        Project(source = AllocationRecords(), columns = (
            Column(name = "Named record", cell = { in row : KerML::Root::Element; row.declaredName != "" }),
            Column(name = "source", cell = { in row : KerML::Root::Element; WhereFeature(source = row, feature = "source", operator = "!=", value = "")->SequenceFunctions::size() == 1 }),
            Column(name = "applicability", cell = { in row : KerML::Root::Element; WhereFeature(source = row, feature = "applicability", operator = "!=", value = "")->SequenceFunctions::size() == 1 }),
            Column(name = "valueJustification", cell = { in row : KerML::Root::Element; WhereFeature(source = row, feature = "valueJustification", operator = "!=", value = "")->SequenceFunctions::size() == 1 }),
            Column(name = "marginBasis", cell = { in row : KerML::Root::Element; WhereFeature(source = row, feature = "marginBasis", operator = "!=", value = "")->SequenceFunctions::size() == 1 }),
            Column(name = "evidenceNeeded", cell = { in row : KerML::Root::Element; WhereFeature(source = row, feature = "evidenceNeeded", operator = "!=", value = "")->SequenceFunctions::size() == 1 }),
            Column(name = "owner", cell = { in row : KerML::Root::Element; WhereFeature(source = row, feature = "owner", operator = "!=", value = "")->SequenceFunctions::size() == 1 }),
            Column(name = "closureAction", cell = { in row : KerML::Root::Element; WhereFeature(source = row, feature = "closureAction", operator = "!=", value = "")->SequenceFunctions::size() == 1 })))
    }
    calc def processClosure specializes DocumentQueries::Query {
        metadata regression : BlueDogRegression::Case {
            purpose = "Each process obligation has a responsible role, output and acceptance description.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        Project(source = ProcessRecords(), columns = (
            Column(name = "Named record", cell = { in row : KerML::Root::Element; row.declaredName != "" }),
            Column(name = "responsibleRole", cell = { in row : KerML::Root::Element; WhereFeature(source = row, feature = "responsibleRole", operator = "!=", value = "")->SequenceFunctions::size() == 1 }),
            Column(name = "output", cell = { in row : KerML::Root::Element; WhereFeature(source = row, feature = "output", operator = "!=", value = "")->SequenceFunctions::size() == 1 }),
            Column(name = "acceptance", cell = { in row : KerML::Root::Element; WhereFeature(source = row, feature = "acceptance", operator = "!=", value = "")->SequenceFunctions::size() == 1 })))
    }
}
