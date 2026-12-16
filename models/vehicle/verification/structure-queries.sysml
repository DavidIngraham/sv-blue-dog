package BlueDogAudit {
    doc /* Historical passage coverage, including its retained experiments.
     * SC-01 uses BlueDogScienceRequirements::Coverage independently. */
    private import DocumentQueries::*;
    calc def GoverningElements :> Query {
        Descendants(source = Named(qualifiedName = ("GorgeChallenge", "BlueDogGoals", "BlueDogRequirements", "BlueDogRequirementsStructure", "BlueDogRequirementsEnvironment", "BlueDogRequirementsOperation", "BlueDogRequirementsHandling", "BlueDogRequirementsSafety", "BlueDogRequirementsCommunications", "BlueDogRequirementsSurvival", "BlueDogRequirementsEnergy", "BlueDogRequirementsPerformance", "BlueDogRequirementsWind", "BlueDogRequirementsOperations")))
    }
    calc def Deferred :> Query {
        WhereFeature(source = Project(source = WhereMetadata(source = WhereType(source = GoverningElements(), type = "RequirementDefinition"), 'metadata' = "BlueDogMission::Scope::Applicability"), columns = (
            Column(name = "Mission", path = "BlueDogMission::Scope::Applicability::mission"))), 'feature' = "Mission", operator = "matches", value = "future(Ocean|Endurance)$")
    }
    calc def StudyObjectives :> Query {
        WhereMetadata(source = WhereType(source = GoverningElements(), type = "RequirementDefinition"), 'metadata' = "BlueDogRequirementsBasis::StudyObjective")
    }
    calc def Derivations :> Query {
        Project(source = WhereMetadata(source = GoverningElements(), 'metadata' = "RequirementDerivation::DerivationMetadata"), columns = (
            Column(name = "Original", cell = { in row : KerML::Kernel::Connector;
                WhereMetadata(source = row.ownedEndFeature, 'metadata' = "RequirementDerivation::OriginalRequirementMetadata")->ControlFunctions::collect { in e : KerML::Core::Feature; e.ownedReferenceSubsetting.referencedFeature } }),
            Column(name = "Derived", cell = { in row : KerML::Kernel::Connector;
                WhereMetadata(source = row.ownedEndFeature, 'metadata' = "RequirementDerivation::DerivedRequirementMetadata")->ControlFunctions::collect { in e : KerML::Core::Feature; e.ownedReferenceSubsetting.referencedFeature } }),
            Column(name = "Rationale", path = "rationale.text")))
    }
    calc def Dependencies :> Query {
        in roots : ScalarValues::String [1..*] ordered;
        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = roots)), type = "Dependency"), columns = (
            Column(name = "Client", cell = { in row : KerML::Root::Dependency; row.client }),
            Column(name = "Supplier", cell = { in row : KerML::Root::Dependency; row.supplier }),
            Column(name = "Rationale", path = "rationale.text")))
    }
    calc def Refinements :> Query {
        in roots : ScalarValues::String [1..*] ordered;
        WhereMetadata(source = WhereType(source = Descendants(source = Named(qualifiedName = roots)), type = "Dependency"), 'metadata' = "ModelingMetadata::Refinement")
    }
    calc def Impact :> Query {
        in element : ScalarValues::String;
        in relationship : ScalarValues::String;
        in direction : ScalarValues::String;
        in depth : ScalarValues::Integer;
        Project(source = RelatedElements(source = Named(qualifiedName = element), relationshipKind = relationship, direction = direction, maxDepth = depth), properties = ("qualifiedName", "name"))
    }
    calc def Requirements specializes DocumentQueries::Query { WhereType(source = GoverningElements(), type = "RequirementUsage", exact = true) }
    calc def Definitions specializes DocumentQueries::Query { WhereType(source = GoverningElements(), type = "RequirementDefinition", exact = true) }
    calc def DeferredRequirements specializes DocumentQueries::Query { WhereFeature(source = CoverageClassification(), 'feature' = "Future only", operator = "==", value = "true") }
    calc def CurrentRequirements specializes DocumentQueries::Query { WhereFeature(source = CoverageClassification(), 'feature' = "Future only", operator = "==", value = "false") }
    calc def StudyRequirements specializes DocumentQueries::Query { WhereFeature(source = CoverageClassification(), 'feature' = "Study objective", operator = "==", value = "true") }
    calc def CurrentStudyRequirements specializes DocumentQueries::Query { WhereFeature(source = CurrentRequirements(), 'feature' = "Study objective", operator = "==", value = "true") }
    calc def CurrentDesignRequirements specializes DocumentQueries::Query { WhereFeature(source = CurrentRequirements(), 'feature' = "Study objective", operator = "==", value = "false") }
    calc def CoverageClassification specializes DocumentQueries::Query {
    Project(source = Requirements(), columns = (
    Column(name = "Future only", cell = { in row : SysML::RequirementUsage; WhereFeature(source = Project(source = WhereMetadata(source = RelatedElements(source = row, relationshipKind = "typing", direction = "outgoing", maxDepth = 1), 'metadata' = "BlueDogMission::Scope::Applicability"), columns = (Column(name = "Mission", path = "BlueDogMission::Scope::Applicability::mission"))), 'feature' = "Mission", operator = "matches", value = "future(Ocean|Endurance)$")->SequenceFunctions::size() != 0 }),
    Column(name = "Study objective", cell = { in row : SysML::RequirementUsage; WhereMetadata(source = RelatedElements(source = row, relationshipKind = "typing", direction = "outgoing", maxDepth = 1), 'metadata' = "BlueDogRequirementsBasis::StudyObjective")->SequenceFunctions::size() != 0 })))
}
    calc def CoverageChecks specializes DocumentQueries::Query {
    Project(source = Requirements(), columns = (
    Column(name = "Typed governing requirement", cell = { in row : SysML::RequirementUsage; RelatedElements(source = row, relationshipKind = "typing", direction = "outgoing", maxDepth = 1)->SequenceFunctions::size() != 0 }),
    Column(name = "Current verification objective", cell = { in row : SysML::RequirementUsage; (WhereFeature(source = Project(source = WhereMetadata(source = RelatedElements(source = row, relationshipKind = "typing", direction = "outgoing", maxDepth = 1), 'metadata' = "BlueDogMission::Scope::Applicability"), columns = (Column(name = "Mission", path = "BlueDogMission::Scope::Applicability::mission"))), 'feature' = "Mission", operator = "matches", value = "future(Ocean|Endurance)$")->SequenceFunctions::size() != 0) or (RelatedElements(source = row, relationshipKind = "verification", direction = "incoming", maxDepth = 1)->SequenceFunctions::size() != 0) })))
}
    calc def RequirementIDs specializes DocumentQueries::Query {
    Project(source = Requirements(), columns = (
    Column(name = "IDs", cell = { in row : SysML::RequirementUsage; WhereType(source = RelatedElements(source = row, relationshipKind = "typing", direction = "outgoing", maxDepth = 1), type = "RequirementDefinition", exact = true)->ControlFunctions::collect { in definition : KerML::Root::Element; definition.declaredShortName } })))
}
    calc def Coverage specializes DocumentQueries::Query { Project(source = Requirements(), columns = (Column(name = "Requirement", path = "qualifiedName"), Column(name = "Definitions", cell = { in row : SysML::RequirementUsage; RelatedElements(source = row, relationshipKind = "typing", direction = "outgoing", maxDepth = 1) }), Column(name = "Verification", cell = { in row : SysML::RequirementUsage; RelatedElements(source = row, relationshipKind = "verification", direction = "incoming", maxDepth = 1) }), Column(name = "Satisfaction", cell = { in row : SysML::RequirementUsage; RelatedElements(source = row, relationshipKind = "satisfaction", direction = "incoming", maxDepth = 1) }))) }
    calc def DerivationRelationships specializes DocumentQueries::Query { WhereMetadata(source = GoverningElements(), 'metadata' = "RequirementDerivation::DerivationMetadata") }
    calc def DerivationChecks specializes DocumentQueries::Query {
        Project(source = DerivationRelationships(), columns = (
        Column(name = "Valid arity", cell = { in row : KerML::Kernel::Connector; (WhereMetadata(source = row.ownedEndFeature, 'metadata' = "RequirementDerivation::OriginalRequirementMetadata")->ControlFunctions::collect { in e : KerML::Core::Feature; e.ownedReferenceSubsetting.referencedFeature }->SequenceFunctions::size() == 1) and (WhereMetadata(source = row.ownedEndFeature, 'metadata' = "RequirementDerivation::DerivedRequirementMetadata")->ControlFunctions::collect { in e : KerML::Core::Feature; e.ownedReferenceSubsetting.referencedFeature }->SequenceFunctions::size() != 0) }),
        Column(name = "Requirement ends", cell = { in row : KerML::Kernel::Connector; (WhereType(source = WhereMetadata(source = row.ownedEndFeature, 'metadata' = "RequirementDerivation::OriginalRequirementMetadata")->ControlFunctions::collect { in e : KerML::Core::Feature; e.ownedReferenceSubsetting.referencedFeature }, type = "RequirementUsage", exact = true)->SequenceFunctions::size() == WhereMetadata(source = row.ownedEndFeature, 'metadata' = "RequirementDerivation::OriginalRequirementMetadata")->ControlFunctions::collect { in e : KerML::Core::Feature; e.ownedReferenceSubsetting.referencedFeature }->SequenceFunctions::size()) and (WhereType(source = WhereMetadata(source = row.ownedEndFeature, 'metadata' = "RequirementDerivation::DerivedRequirementMetadata")->ControlFunctions::collect { in e : KerML::Core::Feature; e.ownedReferenceSubsetting.referencedFeature }, type = "RequirementUsage", exact = true)->SequenceFunctions::size() == WhereMetadata(source = row.ownedEndFeature, 'metadata' = "RequirementDerivation::DerivedRequirementMetadata")->ControlFunctions::collect { in e : KerML::Core::Feature; e.ownedReferenceSubsetting.referencedFeature }->SequenceFunctions::size()) }),
        Column(name = "Distinct ends", cell = { in row : KerML::Kernel::Connector; Except(source = WhereMetadata(source = row.ownedEndFeature, 'metadata' = "RequirementDerivation::OriginalRequirementMetadata")->ControlFunctions::collect { in e : KerML::Core::Feature; e.ownedReferenceSubsetting.referencedFeature }, exclude = WhereMetadata(source = row.ownedEndFeature, 'metadata' = "RequirementDerivation::DerivedRequirementMetadata")->ControlFunctions::collect { in e : KerML::Core::Feature; e.ownedReferenceSubsetting.referencedFeature })->SequenceFunctions::size() == WhereMetadata(source = row.ownedEndFeature, 'metadata' = "RequirementDerivation::OriginalRequirementMetadata")->ControlFunctions::collect { in e : KerML::Core::Feature; e.ownedReferenceSubsetting.referencedFeature }->SequenceFunctions::size() })))
    }
    calc def GoverningDependencies specializes DocumentQueries::Query { WhereType(source = GoverningElements(), type = "Dependency") }
    calc def GoverningRefinements specializes DocumentQueries::Query { WhereMetadata(source = GoverningDependencies(), 'metadata' = "ModelingMetadata::Refinement") }
    calc def GoverningDesignBasis specializes DocumentQueries::Query { Except(source = GoverningDependencies(), exclude = GoverningRefinements()) }
    package ImpactExamples {
        calc def capsizeDerivation specializes DocumentQueries::Query {  metadata intendedUse : BlueDogRegression::IntendedUse; in attribute element : ScalarValues::String default = "GorgeChallenge::capsizeRecovery"; in attribute relationship : ScalarValues::String default = "derivation"; in attribute direction : ScalarValues::String default = "incoming"; in attribute depth : ScalarValues::Integer default = 2; Project(source = Named(qualifiedName = element), columns = (Column(name = "Nonempty impact", cell = { in row : KerML::Root::Element; RelatedElements(source = row, relationshipKind = relationship, direction = direction, maxDepth = depth)->SequenceFunctions::size() != 0 }))) }
        calc def recoveryVerification specializes DocumentQueries::Query {  metadata intendedUse : BlueDogRegression::IntendedUse; in attribute element : ScalarValues::String default = "BlueDogRequirements::recoveryEnergy"; in attribute relationship : ScalarValues::String default = "verification"; in attribute direction : ScalarValues::String default = "incoming"; in attribute depth : ScalarValues::Integer default = 2; Project(source = Named(qualifiedName = element), columns = (Column(name = "Nonempty impact", cell = { in row : KerML::Root::Element; RelatedElements(source = row, relationshipKind = relationship, direction = direction, maxDepth = depth)->SequenceFunctions::size() != 0 }))) }
        calc def qualificationVerification specializes DocumentQueries::Query {  metadata intendedUse : BlueDogRegression::IntendedUse; in attribute element : ScalarValues::String default = "BlueDogRequirementsSurvival::capsizeQualificationRetention"; in attribute relationship : ScalarValues::String default = "verification"; in attribute direction : ScalarValues::String default = "incoming"; in attribute depth : ScalarValues::Integer default = 2; Project(source = Named(qualifiedName = element), columns = (Column(name = "Nonempty impact", cell = { in row : KerML::Root::Element; RelatedElements(source = row, relationshipKind = relationship, direction = direction, maxDepth = depth)->SequenceFunctions::size() != 0 }))) }
        calc def qualificationSatisfaction specializes DocumentQueries::Query {  metadata intendedUse : BlueDogRegression::IntendedUse; in attribute element : ScalarValues::String default = "BlueDogRequirementsSurvival::capsizeQualificationRetention"; in attribute relationship : ScalarValues::String default = "satisfaction"; in attribute direction : ScalarValues::String default = "incoming"; in attribute depth : ScalarValues::Integer default = 2; Project(source = Named(qualifiedName = element), columns = (Column(name = "Nonempty impact", cell = { in row : KerML::Root::Element; RelatedElements(source = row, relationshipKind = relationship, direction = direction, maxDepth = depth)->SequenceFunctions::size() != 0 }))) }
        calc def emergencySatisfaction specializes DocumentQueries::Query {  metadata intendedUse : BlueDogRegression::IntendedUse; in attribute element : ScalarValues::String default = "BlueDogRequirements::emergencyControl"; in attribute relationship : ScalarValues::String default = "satisfaction"; in attribute direction : ScalarValues::String default = "incoming"; in attribute depth : ScalarValues::Integer default = 2; Project(source = Named(qualifiedName = element), columns = (Column(name = "Nonempty impact", cell = { in row : KerML::Root::Element; RelatedElements(source = row, relationshipKind = relationship, direction = direction, maxDepth = depth)->SequenceFunctions::size() != 0 }))) }
        calc def supervisionAllocation specializes DocumentQueries::Query {  metadata intendedUse : BlueDogRegression::IntendedUse; in attribute element : ScalarValues::String default = "BlueDogArchitectureLogical::LogicalVessel::supervision"; in attribute relationship : ScalarValues::String default = "allocation"; in attribute direction : ScalarValues::String default = "outgoing"; in attribute depth : ScalarValues::Integer default = 2; Project(source = Named(qualifiedName = element), columns = (Column(name = "Nonempty impact", cell = { in row : KerML::Root::Element; RelatedElements(source = row, relationshipKind = relationship, direction = direction, maxDepth = depth)->SequenceFunctions::size() != 0 }))) }
    }
    calc def ImpactRequests specializes DocumentQueries::Query { Project(source = WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogAudit::ImpactExamples")), type = "CalculationDefinition", exact = true), columns = (Column(name = "Element", path = "element"), Column(name = "Relationship", path = "relationship"), Column(name = "Direction", path = "direction"), Column(name = "Depth", path = "depth"))) }
}
