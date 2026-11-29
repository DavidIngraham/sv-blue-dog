package BlueDogViews {
    private import StandardViewDefinitions::*;
    view requirements : GeneralView {
        expose GorgeChallenge::*;
        expose BlueDogGoals::*;
        expose BlueDogRequirements::*;
        expose BlueDogRequirementsStructure::*;
        expose BlueDogRequirementsEnvironment::*;
        expose BlueDogRequirementsOperation::*;
        expose BlueDogRequirementsHandling::*;
        expose BlueDogRequirementsSafety::*;
        expose BlueDogRequirementsCommunications::*;
        expose BlueDogRequirementsSurvival::*;
        expose BlueDogRequirementsEnergy::*;
        expose BlueDogRequirementsPerformance::*;
        expose BlueDogRequirementsWind::*;
        filter @SysML::RequirementUsage;
    }
}
