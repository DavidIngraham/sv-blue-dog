package BlueDogAnalysisQueries {
    private import DocumentQueries::*;
    calc def Uses :> Query {
        in packageNames : ScalarValues::String[1..*];
        Project(source = WhereType(source = Descendants(source = Named(qualifiedName =
            packageNames)),
            type = ("AnalysisCaseDefinition", "AnalysisCaseUsage")), columns = (
            Column(name = "Analysis", path = "qualifiedName"),
            Column(name = "Category", path = "BlueDogAnalysisAnalysisCredibility::UseIntent::category"),
            Column(name = "Intended use", path = "BlueDogAnalysisAnalysisCredibility::UseIntent::intendedUse"),
            Column(name = "Domain", path = "BlueDogAnalysisAnalysisCredibility::UseIntent::domain"),
            Column(name = "Excluded interpretations", path = "BlueDogAnalysisAnalysisCredibility::UseIntent::excludedUses"),
            Column(name = "Needed evidence", path = "BlueDogAnalysisAnalysisCredibility::UseIntent::evidenceNeeded")))
    }
    calc def CompleteUses :> Query {
        in packageNames : ScalarValues::String[1..*];
        WhereText(source = WhereText(source = WhereText(source = WhereText(source = WhereText(source = Uses(packageNames = packageNames), columns = ("Category"), operator = "matches", value = "[^[:space:]]"), columns = ("Intended use"), operator = "matches", value = "[^[:space:]]"), columns = ("Domain"), operator = "matches", value = "[^[:space:]]"), columns = ("Excluded interpretations"), operator = "matches", value = "[^[:space:]]"), columns = ("Needed evidence"), operator = "matches", value = "[^[:space:]]")
    }
    calc def UseChecks :> Query {
        in packageNames : ScalarValues::String[1..*];
        Union(source = Project(source = CompleteUses(packageNames = packageNames), columns = (Column(name = "A05 Missing use or limitation", expression = true))),
            other = Project(source = Except(source = Uses(packageNames = packageNames), exclude = CompleteUses(packageNames = packageNames)), columns = (Column(name = "A05 Missing use or limitation", expression = false))))
    }
}
