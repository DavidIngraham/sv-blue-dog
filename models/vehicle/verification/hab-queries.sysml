package BlueDogHABQueries {
    private import DocumentQueries::*;
    calc def Gaps :> Query {
        WhereType(source = WhereType(source = OwnedElements(source = Named(qualifiedName = "BlueDogHABGaps")), type = "PartUsage", exact = true), type = "BlueDogHABGaps::Gap")
    }
    calc def Recommendations :> Query {
        WhereType(source = WhereType(source = OwnedElements(source = Named(qualifiedName = "BlueDogHABGaps")), type = "PartUsage", exact = true), type = "BlueDogHABGaps::Recommendation")
    }
    calc def Sources :> Query {
        WhereType(source = WhereType(source = OwnedElements(source = Named(qualifiedName = "BlueDogHABEvidence")), type = "PartUsage", exact = true), type = "BlueDogHABEvidence::Source")
    }
    calc def DataProducts :> Query {
        WhereType(source = WhereType(source = OwnedElements(source = Named(qualifiedName = "BlueDogHABScience")), type = "PartUsage", exact = true), type = "BlueDogHABScience::Datum")
    }
    calc def Links :> Query {
        WhereType(source = OwnedElements(source = Named(qualifiedName = "BlueDogHABGaps")), type = "Dependency")
    }
    calc def GapRegister :> Query {
        Project(source = Gaps(), columns = (
            Column(name = "ID", path = "identifier"),
            Column(name = "Missing data", path = "missingData"),
            Column(name = "Evidence scope", path = "evidenceStatus"),
            Column(name = "Closure evidence", path = "closureEvidence")))
    }
    calc def AcquisitionRegister :> Query {
        Project(source = DataProducts(), columns = (
            Column(name = "Product", path = "product"),
            Column(name = "Acquisition", path = "acquisition"),
            Column(name = "Limit", path = "limitation")))
    }
    calc def RecommendationRegister :> Query {
        Project(source = Recommendations(), columns = (
            Column(name = "Proposal", path = "proposal"),
            Column(name = "Priority", path = "priority"),
            Column(name = "Next evidence", path = "nextEvidence")))
    }
    calc def SourceRegister :> Query {
        Project(source = Sources(), columns = (
            Column(name = "Citation", path = "citation"),
            Column(name = "URL", path = "url"),
            Column(name = "Kind", path = "sourceKind"),
            Column(name = "Inspected", path = "inspected")))
    }
    calc def GapTraceChecks :> Query {
        metadata regression : BlueDogRegression::Case {
            purpose = "Every HAB gap has scoped evidence, a measurement product, a proposed response and closure evidence; these are model trace checks, not scientific validation.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        Project(source = Gaps(), columns = (
            Column(name = "Scoped evidence", cell = { in row : KerML::Root::Element; WhereFeature(source = row, feature = "evidenceStatus", operator = "!=", value = "")->SequenceFunctions::size() == 1 }),
            Column(name = "Evidence source", cell = { in row : KerML::Root::Element; WhereType(source = Links()->ControlFunctions::select { in d : KerML::Root::Dependency; d.client == row }->ControlFunctions::collect { in d : KerML::Root::Dependency; d.supplier }, type = "BlueDogHABEvidence::Source")->SequenceFunctions::size() != 0 }),
            Column(name = "Data product", cell = { in row : KerML::Root::Element; WhereType(source = Links()->ControlFunctions::select { in d : KerML::Root::Dependency; d.client == row }->ControlFunctions::collect { in d : KerML::Root::Dependency; d.supplier }, type = "BlueDogHABScience::Datum")->SequenceFunctions::size() != 0 }),
            Column(name = "Response", cell = { in row : KerML::Root::Element; WhereType(source = Links()->ControlFunctions::select { in d : KerML::Root::Dependency; d.supplier == row }->ControlFunctions::collect { in d : KerML::Root::Dependency; d.client }, type = "BlueDogHABGaps::Recommendation")->SequenceFunctions::size() != 0 }),
            Column(name = "Closure evidence", cell = { in row : KerML::Root::Element; WhereFeature(source = row, feature = "closureEvidence", operator = "!=", value = "")->SequenceFunctions::size() == 1 })))
    }
    calc def RecommendationChecks :> Query {
        metadata regression : BlueDogRegression::Case {
            purpose = "Each proposed science task addresses an evidenced gap and an allocated scientific responsibility, with evidence still needed.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        Project(source = Recommendations(), columns = (
            Column(name = "Gap basis", cell = { in row : KerML::Root::Element; WhereType(source = Links()->ControlFunctions::select { in d : KerML::Root::Dependency; d.client == row }->ControlFunctions::collect { in d : KerML::Root::Dependency; d.supplier }, type = "BlueDogHABGaps::Gap")->SequenceFunctions::size() != 0 }),
            Column(name = "Allocated responsibility", cell = { in row : KerML::Root::Element; RelatedElements(source = WhereType(source = Links()->ControlFunctions::select { in d : KerML::Root::Dependency; d.client == row }->ControlFunctions::collect { in d : KerML::Root::Dependency; d.supplier }, type = "ActionUsage"), relationshipKind = "allocation", direction = "outgoing", maxDepth = 1)->SequenceFunctions::size() != 0 }),
            Column(name = "Next evidence", cell = { in row : KerML::Root::Element; WhereFeature(source = row, feature = "nextEvidence", operator = "!=", value = "")->SequenceFunctions::size() == 1 })))
    }
}
