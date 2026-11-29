package BlueDogSafetyDocuments {
    private import DocumentQueries::*;
    calc def Hazards :> Query {
        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogAnalysisSafety::gorge")),
            type = "BlueDogAnalysisSafety::HazardRecord"), columns = (
            Column(name = "ID", path = "identifier"), Column(name = "Condition", path = "condition"),
            Column(name = "Potential mishap", path = "potentialMishap"), Column(name = "Modes", path = "modes"),
            Column(name = "Owner role", path = "ownerRole"), Column(name = "Configuration", path = "configuration"),
            Column(name = "Control intent", path = "controlIntent")))
    }
    calc def Basis :> Query {
        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogAnalysisSafety"), maxDepth = 1),
            type = "Dependency"), columns = (
            Column(name = "Link", path = "name"),
            Column(name = "Client", cell = { in row : KerML::Root::Dependency; row.client }),
            Column(name = "Supporting element", cell = { in row : KerML::Root::Dependency; row.supplier }),
            Column(name = "Rationale", path = "rationale.text")))
    }
    calc def Dispositions :> Query {
        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogAnalysisSafety::gorge")),
            type = "BlueDogAnalysisSafety::HazardRecord"), columns = (
            Column(name = "ID", path = "identifier"),
            Column(name = "Implementation evidence", path = "implementationEvidenceAccepted"),
            Column(name = "Effectiveness evidence", path = "effectivenessEvidenceAccepted"),
            Column(name = "Residual-risk assessment", path = "residualRiskAssessmentAccepted"),
            Column(name = "Risk disposition", path = "riskDispositionAccepted"),
            Column(name = "Control evidence record", path = "controlEvidenceRecord"),
            Column(name = "Acceptance record", path = "acceptanceRecord"),
            Column(name = "Acceptance authority", path = "acceptanceAuthority"),
            Column(name = "Closed preconditions", path = "closed")))
    }
    calc def FailureModes :> Query {
        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogAnalysisSafetyDFMEA::starter")),
            type = "FailureAnalysis::ReviewRow"), columns = (
            Column(name = "ID", path = "identifier"), Column(name = "Safety critical", path = "safetyCritical"),
            Column(name = "Owner role", path = "ownerRole"), Column(name = "Disposition accepted", path = "dispositionAccepted"),
            Column(name = "Action evidence accepted", path = "actionEvidenceAccepted")))
    }
    part def HazardRegister :> Document {
        attribute redefines title = "Initial Gorge hazard and control basis";
        part hazards : Table {
            calc rows : Hazards;
        }
        part links : Table {
            calc rows : Basis;
        }
    }
    part def DispositionRegister :> Document {
        attribute redefines title = "Hazard evidence and disposition status";
        part dispositions : Table {
            calc rows : Dispositions;
        }
    }
    calc def HazardChecks specializes DocumentQueries::Query {
        Project(source = Hazards(), columns = (
            Column(name = "Complete context", cell = { in row : KerML::Root::Element; WhereFeature(source = row, feature = "contextIdentified", operator = "==", value = "true")->SequenceFunctions::size() == 1 })))
    }
    calc def Support specializes DocumentQueries::Query { Project(source = Hazards(), columns = (Column(name = "contributors", cell = { in row : KerML::Root::Element; Basis()->ControlFunctions::select { in link : KerML::Root::Dependency; link.client->ControlFunctions::select { in e : KerML::Root::Element; e.qualifiedName == row.qualifiedName }->SequenceFunctions::size() != 0 }->ControlFunctions::collect { in link : KerML::Root::Dependency; Except(source = WhereType(source = link.supplier, type = "FailureAnalysis::ReviewRow"), exclude = Except(source = WhereType(source = link.supplier, type = "FailureAnalysis::ReviewRow"), exclude = FailureModes())) } }), Column(name = "controls", cell = { in row : KerML::Root::Element; Basis()->ControlFunctions::select { in link : KerML::Root::Dependency; link.client->ControlFunctions::select { in e : KerML::Root::Element; e.qualifiedName == row.qualifiedName }->SequenceFunctions::size() != 0 }->ControlFunctions::collect { in link : KerML::Root::Dependency; WhereType(source = link.supplier, type = "RequirementUsage") } }), Column(name = "verificationPlans", cell = { in row : KerML::Root::Element; Basis()->ControlFunctions::select { in link : KerML::Root::Dependency; link.client->ControlFunctions::select { in e : KerML::Root::Element; e.qualifiedName == row.qualifiedName }->SequenceFunctions::size() != 0 }->ControlFunctions::collect { in link : KerML::Root::Dependency; WhereType(source = link.supplier, type = "VerificationCaseDefinition") } }))) }
    calc def SupportChecks specializes DocumentQueries::Query {
        Project(source = Hazards(), columns = (
            Column(name = "contributors", cell = { in row : KerML::Root::Element; Basis()->ControlFunctions::select { in link : KerML::Root::Dependency; link.client->ControlFunctions::select { in e : KerML::Root::Element; e.qualifiedName == row.qualifiedName }->SequenceFunctions::size() != 0 }->ControlFunctions::collect { in link : KerML::Root::Dependency; Except(source = WhereType(source = link.supplier, type = "FailureAnalysis::ReviewRow"), exclude = Except(source = WhereType(source = link.supplier, type = "FailureAnalysis::ReviewRow"), exclude = FailureModes())) }->SequenceFunctions::size() != 0 }),
            Column(name = "controls", cell = { in row : KerML::Root::Element; Basis()->ControlFunctions::select { in link : KerML::Root::Dependency; link.client->ControlFunctions::select { in e : KerML::Root::Element; e.qualifiedName == row.qualifiedName }->SequenceFunctions::size() != 0 }->ControlFunctions::collect { in link : KerML::Root::Dependency; WhereType(source = link.supplier, type = "RequirementUsage") }->SequenceFunctions::size() != 0 }),
            Column(name = "verificationPlans", cell = { in row : KerML::Root::Element; Basis()->ControlFunctions::select { in link : KerML::Root::Dependency; link.client->ControlFunctions::select { in e : KerML::Root::Element; e.qualifiedName == row.qualifiedName }->SequenceFunctions::size() != 0 }->ControlFunctions::collect { in link : KerML::Root::Dependency; WhereType(source = link.supplier, type = "VerificationCaseDefinition") }->SequenceFunctions::size() != 0 })))
    }
    calc def CriticalCoverageChecks specializes DocumentQueries::Query {
        Project(source = WhereFeature(source = FailureModes(), feature = "safetyCritical", operator = "==", value = "true"), columns = (
            Column(name = "Mapped hazard", cell = { in row : KerML::Root::Element; Basis()->ControlFunctions::select { in link : KerML::Root::Dependency; link.supplier->ControlFunctions::select { in e : KerML::Root::Element; e.qualifiedName == row.qualifiedName }->SequenceFunctions::size() != 0 }->ControlFunctions::collect { in link : KerML::Root::Dependency; Except(source = WhereType(source = link.client, type = "BlueDogAnalysisSafety::HazardRecord"), exclude = Except(source = WhereType(source = link.client, type = "BlueDogAnalysisSafety::HazardRecord"), exclude = Hazards())) }->SequenceFunctions::size() != 0 })))
    }
}
