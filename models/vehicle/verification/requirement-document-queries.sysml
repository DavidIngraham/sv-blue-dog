package BlueDogRequirementDocuments {
    private import DocumentQueries::*;
    private import ScalarValues::*;
    calc def RequirementDefinitions :> Query {

        WhereType(source = BlueDogAudit::GoverningElements(), type = "RequirementDefinition")
    }
    calc def Requirements :> Query {

        Project(source = RequirementDefinitions(), columns = (Column(name = "ID", path = "shortName"), Column(name = "Requirement", path = "name"), Column(name = "Status", path = "workStatus.status"), Column(name = "Statement", path = "documentation")))
    }
    calc def Derivations :> Query {

        Project(source = WhereType(source = BlueDogAudit::GoverningElements(), type = "ConnectionUsage"), columns = (
            Column(name = "Original", cell = { in row : KerML::Kernel::Connector; WhereMetadata(source = row.ownedEndFeature, 'metadata' = "RequirementDerivation::OriginalRequirementMetadata")->ControlFunctions::collect { in e : KerML::Core::Feature; e.ownedReferenceSubsetting.referencedFeature } }),
            Column(name = "Derived", cell = { in row : KerML::Kernel::Connector; WhereMetadata(source = row.ownedEndFeature, 'metadata' = "RequirementDerivation::DerivedRequirementMetadata")->ControlFunctions::collect { in e : KerML::Core::Feature; e.ownedReferenceSubsetting.referencedFeature } }),
            Column(name = "Status", path = "workStatus.status"), Column(name = "Rationale", path = "rationale.text")))
    }
    calc def UseCaseLinks :> Query {

        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogMission::UseCases")), type = "UseCaseUsage"), properties = ("name", "documentation"), columns = (Column(name = "Requirement", cell = { in row : SysML::UseCaseUsage; row.objectiveRequirement.ownedSubsetting.subsettedFeature })))
    }
    calc def SatisfactionLinks :> Query {

        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = ("BlueDogRequirements", "BlueDogRequirementsStructure", "BlueDogRequirementsEnvironment", "BlueDogRequirementsOperation", "BlueDogRequirementsHandling", "BlueDogRequirementsSafety", "BlueDogRequirementsCommunications", "BlueDogRequirementsSurvival", "BlueDogRequirementsEnergy", "BlueDogRequirementsPerformance", "BlueDogRequirementsWind", "BlueDogRequirementsOperations"))), type = "RequirementUsage"), properties = ("name"), columns = (Column(name = "Design element", cell = { in row : SysML::RequirementUsage; RelatedElements(source = row, relationshipKind = "satisfaction", direction = "incoming", maxDepth = 1) })))
    }
    calc def RationaleRows :> Query {

        Project(source = WhereMetadata(source = RequirementDefinitions(), 'metadata' = "ModelingMetadata::Rationale"), columns = (Column(name = "ID", path = "shortName"), Column(name = "Requirement", path = "name"), Column(name = "Text", path = "rationale.text")))
    }
    calc def IssueRows :> Query {

        Project(source = WhereMetadata(source = RequirementDefinitions(), 'metadata' = "ModelingMetadata::Issue"), columns = (Column(name = "ID", path = "shortName"), Column(name = "Requirement", path = "name"), Column(name = "Text", path = "issue.text")))
    }
    calc def VerificationSpecifications :> Query {

        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = ("BlueDogVerificationRequirements", "BlueDogAnalysisReliability", "BlueDogVerificationChallenge"))), type = "VerificationCaseDefinition"), properties = ("shortName", "name", "documentation"), columns = (Column(name = "Verifies", cell = { in row : SysML::VerificationCaseDefinition; RelatedElements(source = row, relationshipKind = "verification", direction = "outgoing", maxDepth = 1) })))
    }
    calc def Conditions :> Query {

        WhereText(source = Project(source = RequirementDefinitions(), columns = (Column(name = "ID", path = "shortName"), Column(name = "Requirement", path = "name"), Column(name = "Text", cell = { in row : KerML::Root::Element; row.ownedElement->ControlFunctions::select { in e : KerML::Root::Element; e.declaredName == "conditions" or e.declaredName == "vehicleConditions" }->ControlFunctions::collect { in c : KerML::Root::Comment; c.body } }))), columns = ("Text"), operator = "!=", value = "")
    }
    calc def Notes :> Query {

        WhereText(source = Project(source = RequirementDefinitions(), columns = (Column(name = "ID", path = "shortName"), Column(name = "Requirement", path = "name"), Column(name = "Text", cell = { in row : KerML::Root::Element; row.ownedElement->ControlFunctions::select { in e : KerML::Root::Element; e.declaredName == "notes" }->ControlFunctions::collect { in c : KerML::Root::Comment; c.body } }))), columns = ("Text"), operator = "!=", value = "")
    }
}
