package BlueDogRegressionRequirementPresentationScenarios {
    private import DocumentQueries::*;
    private import ScalarValues::*;
    part def Scenario {
        attribute viewName : String;
        attribute behaviorName : String;
    }
    part normal : Scenario {
        attribute :>> viewName = "Page_architecture_normal::scenario";
        attribute :>> behaviorName = "BlueDogMethod::Scenarios::NormalSailing";
    }
    part traffic : Scenario {
        attribute :>> viewName = "Page_architecture_traffic::scenario";
        attribute :>> behaviorName = "BlueDogMethod::Scenarios::TrafficEncounter";
    }
    part recovery : Scenario {
        attribute :>> viewName = "Page_architecture_recovery::scenario";
        attribute :>> behaviorName = "BlueDogMethod::Scenarios::AbortAndRecover";
    }
    calc def Scenarios :> Query {

        Project(source = WhereType(source = WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogRegressionRequirementPresentationScenarios")), type = "PartUsage", exact = true), type = "BlueDogRegressionRequirementPresentationScenarios::Scenario"), columns = (Column(name = "View", path = "viewName"), Column(name = "Behavior", path = "behaviorName")))
    }
    calc def Operations :> Query {

        Project(source = Named(qualifiedName = ("BlueDogMission::UseCases::sailGorge", "BlueDogMission::UseCases::avoidTraffic")), columns = (Column(name = "Objective", cell = { in row : SysML::UseCaseUsage; row.objectiveRequirement.declaredName }), Column(name = "Actors", cell = { in row : SysML::UseCaseUsage; RelatedElements(source = row.actorParameter, relationshipKind = "typing", direction = "outgoing", maxDepth = 1) })))
    }
    calc def Participants :> Query {

        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogArchitecture::MissionContext"), maxDepth = 1), type = "PartUsage", exact = true), columns = (Column(name = "Definition", cell = { in row : KerML::Root::Element; RelatedElements(source = row, relationshipKind = "typing", direction = "outgoing", maxDepth = 1) })))
    }
}
