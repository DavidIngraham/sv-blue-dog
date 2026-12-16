package BlueDogPlanningVerification {
    private import DocumentQueries::*;
    calc def AlgorithmCandidates :> Query {
        Project(source = WhereType(source = OwnedElements(source = Named(qualifiedName = "BlueDogPlanningDecisions")), type = "BlueDogPlanningDecisions::AlgorithmCandidate"), columns = (
            Column(name = "Candidate", path = "label"),
            Column(name = "Role", path = "role"),
            Column(name = "Limit", path = "limitation"),
            Column(name = "Next evidence", path = "evidenceNeeded")))
    }
    calc def feedbackPaths :> Query {
        metadata regression : BlueDogRegression::Case { purpose = "The hierarchy retains explicit plan, tactical feedback and achieved-motion exchanges; absence of a return path must fail this check."; }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        Project(source = Named(qualifiedName = "BlueDogArchitectureLogical::Guidance"), columns = (
            Column(name = "Plan path", cell = { in row : KerML::Root::Element; WhereFeature(source = WhereType(source = OwnedElements(source = row), type = "FlowUsage", exact = true), feature = "name", operator = "==", value = "reachProposal")->SequenceFunctions::size() == 1 }),
            Column(name = "Replan feedback", cell = { in row : KerML::Root::Element; WhereFeature(source = WhereType(source = OwnedElements(source = row), type = "FlowUsage", exact = true), feature = "name", operator = "==", value = "replanFeedback")->SequenceFunctions::size() == 1 }),
            Column(name = "Achieved feedback", cell = { in row : KerML::Root::Element; WhereFeature(source = WhereType(source = OwnedElements(source = row), type = "FlowUsage", exact = true), feature = "name", operator = "==", value = "achievedMotion")->SequenceFunctions::size() == 1 })))
    }
    verification def HierarchicalPlanning {
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        metadata plannedAnalysis : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::analyze; }
        subject guidance : BlueDogArchitectureLogical::Guidance;
        doc /* Planned virtual/target/physical comparisons, not executed evidence.
         * Select the IC-01 or NR-01 study profile and identify the installed or
         * simulated article, source/build/runtime, procedure and instruments.
         * Compare ordered reach policies on identical held-out scenarios using
         * configured objectives and risk limits. Vary horizons, discretization,
         * belief error and correlated wind/current; count censored/failed runs.
         * Exercise delayed/reordered plans and acknowledgments, replacement
         * while committed, failed tacks, missed windows, reserve changes,
         * missing/stale observations, actuator saturation and solver overruns.
         * Abort/avoidance permissions must dominate wave waiting; restore
         * durable restrictions after reset without replaying a stale maneuver.
         * Measure target timing under INS, modem and storage load; command
         * refresh does not require a full planner solve each control cycle.
         * Wave-timing claims require estimated (not oracle) encounters, with
         * held-out motion/wave reference measurements across direction, phase,
         * steepness and crossing seas, and conventional-tactic comparisons.
         * The current bounded-rate/averaged-tack models cannot close that claim.
         * Native arbitration checks establish only partial software semantics. */
        objective acceptance {
            verify BlueDogRequirements::navigationAndControl;
            verify BlueDogRequirements::resetRecovery;
            verify BlueDogRequirementsSafety::avoidanceCommandDeadline;
            verify BlueDogRequirementsOperation::guidanceUpdateCadence;
            verify BlueDogRequirementsOperation::steeringCommandCadence;
            verify BlueDogSimulationRequirements::productionFirmware;
        }
        return verdict : VerificationCases::VerdictKind = VerificationCases::VerdictKind::inconclusive;
    }
    verification ic01 : HierarchicalPlanning {
        subject :>> guidance = BlueDogControlDeployment::applications.control.guidance;
        ref part configuration = BlueDogPlanningConfiguration::ic01;
    }
    verification nr01 : HierarchicalPlanning {
        subject :>> guidance = BlueDogControlDeployment::applications.control.guidance;
        ref part configuration = BlueDogPlanningConfiguration::nr01;
    }
}
