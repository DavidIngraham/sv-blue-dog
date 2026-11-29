package BlueDogConfigurationDocuments {
    private import DocumentQueries::*;
    calc def IndependentDesigns :> Query {
        doc /* Package-owned design and parameter usages identify independent
         * study contexts at any namespace depth. Part-owned usages remain
         * contextual references rather than separate configurations. */
        in roots : ScalarValues::String [1..*];
        WhereType(source = WhereType(source = OwnedElements(source = Union(
            source = Named(qualifiedName = roots),
            other = WhereType(source = Descendants(source = Named(qualifiedName = roots)), type = "Package", exact = true))),
            type = "PartUsage", exact = true), type = ("MarineDesign::Design", "MarineDesign::Parameters"))
    }
    calc def ContextCoverage :> Query {
        in roots : ScalarValues::String [1..*];
        Project(source = IndependentDesigns(roots = roots), columns = (
            Column(name = "C02 Unclassified top-level design/parameter part", cell = { in row : KerML::Root::Element;
                WhereFeature(source = Contexts(), feature = "representedSubject", operator = "==", value = row.qualifiedName)->SequenceFunctions::size() != 0 })))
    }
    calc def Contexts :> Query {
        Project(source = WhereType(source = WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogConfigurationManagement")),
            type = "PartUsage"), type = "BlueDogConfigurationManagement::ContextRecord"), columns = (
            Column(name = "ID", path = "identifier"), Column(name = "Role", path = "role"),
            Column(name = "Represented subject", path = "representedSubject"),
            Column(name = "Intended use", path = "intendedUse"), Column(name = "Revision basis", path = "revisionBasis")))
    }
    calc def Installation :> Query {
        Project(source = Named(qualifiedName = "BlueDogConfigurationManagement::ic01Installation"), columns = (
            Column(name = "Planned design", path = "design"), Column(name = "Planned assembly", path = "assembly"),
            Column(name = "Actual article", path = "articleId"), Column(name = "Hardware revision", path = "hardwareRevision"),
            Column(name = "Software/data revision", path = "softwareDataRevision"), Column(name = "Procedure revision", path = "procedureRevision"),
            Column(name = "Reconciliation record", path = "reconciliationRecord"),
            Column(name = "Reconciled", path = "configurationReconciled")))
    }
    calc def Scopes :> Query {
        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogConfigurationManagement::ic01")),
            type = "BlueDogConfigurationManagement::ResourceScope"), columns = (
            Column(name = "Scope", path = "label"), Column(name = "Quantity kind", path = "quantityKind"),
            Column(name = "Configuration", path = "configuration"), Column(name = "Boundary", path = "boundary"),
            Column(name = "Mode", path = "mode"), Column(name = "Owner role", path = "ownerRole"),
            Column(name = "Basis", path = "basis"), Column(name = "Closure evidence", path = "closureEvidenceNeeded"),
            Column(name = "Ready preconditions", path = "ready")))
    }
    calc def Allocations :> Query {
        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogConfigurationManagement::ic01")),
            type = "BlueDogConfigurationManagement::ResourceScope"), columns = (
            Column(name = "Scope", path = "label"), Column(name = "Mass allowance", path = "massAllocation"),
            Column(name = "Average/active power allowance", path = "averagePowerAllocation"), Column(name = "Peak bound", path = "peakPowerBound"),
            Column(name = "Nameplate energy", path = "nameplateEnergy"), Column(name = "Departure energy", path = "departureEnergy"),
            Column(name = "Acquisition latency", path = "acquisitionLatency"), Column(name = "Assessment latency", path = "assessmentLatency"),
            Column(name = "Command latency", path = "commandLatency"), Column(name = "Maneuver duration", path = "maneuverDuration"),
            Column(name = "Estimated installation mass", path = "massEstimate"),
            Column(name = "Conditional sizing mass", path = "conditionalSizingMass")))
    }
    part def ConfigurationRegister :> Document {
        attribute redefines title = "Configuration contexts and planned installation";
        part contexts : Table {
            calc rows : Contexts;
        }
        part installation : Table {
            calc rows : Installation;
        }
    }
    part def BudgetRegister :> Document {
        attribute redefines title = "IC-01 accounting scopes and allocated quantities";
        part scopes : Table {
            calc rows : Scopes;
        }
        part values : Table {
            calc rows : Allocations;
        }
    }
    calc def ContextChecks specializes DocumentQueries::Query {
        Project(source = Contexts(), columns = (
            Column(name = "Complete context", cell = { in row : KerML::Root::Element; WhereFeature(source = row, feature = "identifier", operator = "matches", value = "(?s).+")->SequenceFunctions::size() == 1 and WhereFeature(source = row, feature = "role", operator = "matches", value = "(?s).+")->SequenceFunctions::size() == 1 and WhereFeature(source = row, feature = "intendedUse", operator = "matches", value = "(?s).+")->SequenceFunctions::size() == 1 and WhereFeature(source = row, feature = "revisionBasis", operator = "matches", value = "(?s).+")->SequenceFunctions::size() == 1 })))
    }
    calc def ScopeChecks specializes DocumentQueries::Query {
        Project(source = Scopes(), columns = (
            Column(name = "Complete context", cell = { in row : KerML::Root::Element; WhereFeature(source = row, feature = "contextIdentified", operator = "==", value = "true")->SequenceFunctions::size() == 1 }),
            Column(name = "Valid quantities", cell = { in row : KerML::Root::Element; WhereFeature(source = row, feature = "quantitiesValid", operator = "==", value = "true")->SequenceFunctions::size() == 1 })))
    }
    calc def MissingRequiredQuantities specializes DocumentQueries::Query { WhereFeature(source = Scopes(), feature = "requiredQuantitiesPresent", operator = "==", value = "false") }
    calc def UnboundedPowerPeaks specializes DocumentQueries::Query { WhereFeature(source = Project(source = Scopes(), columns = (Column(name = "Unbounded", cell = { in row : BlueDogConfigurationManagement::ResourceScope; row.averagePowerAllocation->SequenceFunctions::size() != 0 and row.peakPowerBound->SequenceFunctions::size() == 0 }))), feature = "Unbounded", operator = "==", value = "true") }
}
