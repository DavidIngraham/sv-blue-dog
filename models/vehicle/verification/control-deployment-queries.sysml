package BlueDogControlDeploymentQueries {
    private import DocumentQueries::*;
    calc def Functions :> Query {
        WhereType(source = OwnedElements(source = Named(qualifiedName = (
            "BlueDogFirmwareArchitecture::VesselControlRust",
            "BlueDogFirmwareArchitecture::RecoveryControlRust",
            "BlueDogFirmwareArchitecture::PerceptionRust"))), type = "PartUsage", exact = true)
    }
    calc def Allocations :> Query {
        Project(source = Functions(), columns = (
            Column(name = "Function", path = "qualifiedName"),
            Column(name = "Hardware", cell = { in row : KerML::Root::Element;
                RelatedElements(source = row, relationshipKind = "allocation", direction = "outgoing", maxDepth = 1) })))
    }
    calc def allocatedFunctions :> Query {
        metadata regression : BlueDogRegression::Case {
            purpose = "Every declared firmware functional module has a native hardware allocation; this does not establish executable firmware or target timing.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        Project(source = Functions(), columns = (
            Column(name = "Hardware allocation exists", cell = { in row : KerML::Root::Element;
                RelatedElements(source = row, relationshipKind = "allocation", direction = "outgoing", maxDepth = 1)->SequenceFunctions::size() != 0 })))
    }
    calc def Profiles :> Query {
        WhereType(source = WhereType(source = OwnedElements(source = Named(qualifiedName = "BlueDogControlDeployment")), type = "PartUsage", exact = true), type = "BlueDogControlDeployment::OperatingProfile")
    }
    calc def configuredCapabilities :> Query {
        metadata regression : BlueDogRegression::Case {
            purpose = "A configured required perception capability cannot be omitted from the declared installation; no mission waiver or power-saving evidence is inferred.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        Project(source = Profiles(), columns = (
            Column(name = "Required perception installed", path = "configurationConsistent")))
    }
}
