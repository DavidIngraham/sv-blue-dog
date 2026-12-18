package BlueDogDecisionQueries {
    private import DocumentQueries::*;
    private import ScalarValues::*;
    calc def WorkingRecords :> Query {

        Project(source = WhereType(source = WhereType(source = Descendants(source = Named(qualifiedName = ("BlueDogDecisions::Design"))), type = "ItemUsage"), type = "EngineeringDecisions::DecisionRecord"), columns = (Column(name = "Record", path = "qualifiedName"), Column(name = "Kind", path = "BlueDogDecisions::Context::Context::kind"), Column(name = "Question", path = "BlueDogDecisions::Context::Context::decisionQuestion"), Column(name = "Scope", path = "BlueDogDecisions::Context::Context::scope"), Column(name = "Responsible role", path = "BlueDogDecisions::Context::Context::ownerRole"), Column(name = "Mandatory basis", path = "BlueDogDecisions::Context::Context::criteriaBasis"), Column(name = "Comparison basis", path = "BlueDogDecisions::Context::Context::comparisonBasis"), Column(name = "Reopening trigger", path = "BlueDogDecisions::Context::Context::reopenTrigger"), Column(name = "Recorded disposition", path = "disposition"), Column(name = "Needed evidence", path = "evidenceNeeded"), Column(name = "Actual disposition record", path = "BlueDogDecisions::Context::Context::dispositionRecord"), Column(name = "Actual authority", path = "BlueDogDecisions::Context::Context::authorityIdentity"), Column(name = "Actual decision date", path = "BlueDogDecisions::Context::Context::decisionDate"), Column(name = "Implementation evidence", path = "BlueDogDecisions::Context::Context::implementationEvidence")))
    }
    calc def OpenRecords :> Query {

        Project(source = WhereType(source = WhereType(source = Descendants(source = Named(qualifiedName = ("BlueDogDecisions::OpenQuestions", "BlueDogAnalysisSimulatorTrade"))), type = "ItemUsage"), type = "EngineeringDecisions::DecisionRecord"), columns = (Column(name = "Record", path = "qualifiedName"), Column(name = "Kind", path = "BlueDogDecisions::Context::Context::kind"), Column(name = "Question", path = "question"), Column(name = "Scope", path = "BlueDogDecisions::Context::Context::scope"), Column(name = "Responsible role", path = "owner"), Column(name = "Mandatory basis", path = "BlueDogDecisions::Context::Context::criteriaBasis"), Column(name = "Comparison basis", path = "BlueDogDecisions::Context::Context::comparisonBasis"), Column(name = "Reopening trigger", path = "BlueDogDecisions::Context::Context::reopenTrigger"), Column(name = "Needed evidence", path = "evidenceNeeded"), Column(name = "Actual disposition record", path = "BlueDogDecisions::Context::Context::dispositionRecord"), Column(name = "Actual authority", path = "BlueDogDecisions::Context::Context::authorityIdentity"), Column(name = "Actual decision date", path = "BlueDogDecisions::Context::Context::decisionDate"), Column(name = "Implementation evidence", path = "BlueDogDecisions::Context::Context::implementationEvidence"), Column(name = "Open-question acceptance", path = "accepted")))
    }
    calc def BasisRecords :> Query {

        Project(source = WhereType(source = WhereType(source = Descendants(source = Named(qualifiedName = ("BlueDogRequirementsBasis", "BlueDogOperationalAllocations", "BlueDogEnvironmentalAllocations"))), type = "ItemUsage"), type = "EngineeringDecisions::DecisionRecord"), columns = (Column(name = "Record", path = "qualifiedName"), Column(name = "Recorded disposition", path = "disposition"), Column(name = "Needed evidence", path = "evidenceNeeded")))
    }
    calc def RecordStates :> Query {

        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = ("BlueDogDecisions::Design", "BlueDogDecisions::OpenQuestions", "BlueDogAnalysisSimulatorTrade", "BlueDogRequirementsBasis", "BlueDogOperationalAllocations", "BlueDogEnvironmentalAllocations"))), type = "EngineeringDecisions::DecisionRecord"), columns = (Column(name = "Record", path = "qualifiedName"), Column(name = "Record state", path = "recordState"), Column(name = "Recorded disposition", path = "disposition"), Column(name = "Question", path = "question"), Column(name = "Needed evidence", path = "evidenceNeeded")))
    }
    calc def Criteria :> Query {

        Project(source = Except(source = WhereType(source = WhereType(source = Descendants(source = Named(qualifiedName = ("BlueDogDecisions::TradeCriteria"))), type = "PartUsage"), type = "BlueDogDecisions::TradeCriteria::Criterion"), exclude = Named(qualifiedName = "BlueDogDecisions::TradeCriteria::criteria")), columns = (Column(name = "Evidence-vector position", path = "position"), Column(name = "Criterion", path = "label"), Column(name = "Class", path = "kind"), Column(name = "Applicability", path = "scope"), Column(name = "Evidence needed", path = "evidenceNeeded")))
    }
    calc def Basis :> Query {

        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = ("BlueDogDecisions::TradeCriteria"))), type = "Dependency"), columns = (
            Column(name = "Criterion", cell = { in row : KerML::Root::Dependency; row.client }),
            Column(name = "Supporting requirement", cell = { in row : KerML::Root::Dependency; row.supplier })))
    }
    calc def DesignBasis :> Query {

        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = ("BlueDogDecisions::Design"))), type = "Dependency"), columns = (
            Column(name = "Decision", cell = { in row : KerML::Root::Dependency; row.client }),
            Column(name = "Supporting element", cell = { in row : KerML::Root::Dependency; row.supplier })))
    }
    calc def AllocationReviews :> Query {

        Project(source = WhereType(source = WhereType(source = Descendants(source = Named(qualifiedName = ("BlueDogRequirementsBasis", "BlueDogOperationalAllocations", "BlueDogEnvironmentalAllocations"))), type = "MetadataUsage"), type = "BlueDogRequirementsBasis::AllocationDecision"), columns = (Column(name = "Record", path = "name"), Column(name = "Source", path = "source"), Column(name = "Applicability", path = "applicability"), Column(name = "Value justification", path = "valueJustification"), Column(name = "Margin basis", path = "marginBasis"), Column(name = "Evidence needed", path = "evidenceNeeded"), Column(name = "Owner", path = "owner"), Column(name = "Closure action", path = "closureAction"), Column(name = "Accepted", path = "accepted")))
    }
    calc def Registered :> Query {

        WhereType(source = WhereType(source = Descendants(source = Named(qualifiedName = ("BlueDogDecisions::Design", "BlueDogDecisions::OpenQuestions", "BlueDogAnalysisSimulatorTrade", "BlueDogRequirementsBasis", "BlueDogOperationalAllocations", "BlueDogEnvironmentalAllocations"))), type = "ItemUsage"), type = "EngineeringDecisions::DecisionRecord")
    }
    calc def ActiveRecords :> Query {

        WhereType(source = WhereType(source = Descendants(source = Named(qualifiedName = ("BlueDogDecisions::Design", "BlueDogDecisions::OpenQuestions", "BlueDogAnalysisSimulatorTrade"))), type = "ItemUsage"), type = "EngineeringDecisions::DecisionRecord")
    }
    calc def Assessments :> Query {

        WhereType(source = WhereType(source = Descendants(source = Named(qualifiedName = ("BlueDogAnalysisSailTrade")), maxDepth = 1), type = "AnalysisCaseUsage", exact = true), type = "BlueDogAnalysisSailTrade::TradeAssessment")
    }
    calc def AllRecords :> Query {
        in recordIds : String [0..*] ordered;
        Except(source = Named(qualifiedName = (recordIds, "BlueDogDecisions")), exclude = Named(qualifiedName = "BlueDogDecisions"))
    }
    calc def AllAllocationReviews :> Query {
        in annotationIds : String [0..*] ordered;
        Except(source = Named(qualifiedName = (annotationIds, "BlueDogDecisions")), exclude = Named(qualifiedName = "BlueDogDecisions"))
    }
}
