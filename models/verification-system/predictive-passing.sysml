package BlueDogPredictivePassing {
    private import ScalarValues::*;
    doc /* Virtual controller study. Applies to the NR-01 trial 105 reach
     * with the existing reversible installation and observation contract.
     * No change to operating permission, retrieval allocation or S-001. */
    part trial {
        ref part control : BlueDogFirmwareArchitecture::VesselControlRust;
        item contact : BlueDogLoopVerification::ContactScan;
        attribute policy : String = "predictive";
        attribute code : String = "projects/sailing/src/predictive.rs";
        attribute evidence : String = "projects/sailing/analysis/predictive.md";
        doc /* Temporal tracking and bounded predictions from received
         * contact scans and own estimated motion only. Compare clearance
         * through turn, pass and return to the sampling strip. Navigation
         * and safety retain veto, including on predicted boundary conflict.
         * Default firmware and live deployment assumptions stay unchanged. */
    }
    requirement predictionScreen {
        doc /* On matched and fresh virtual jobs report contacts, near misses,
         * true finishes and retrievals, including after scan loss. Target
         * zero overtaking contacts, at least 90 percent upwind finishes,
         * no new hazards and no lost sampled locations against the paired
         * upwind reference. Separately check gaps and lost finishes. Retain
         * blind controls. Exercise adverse aerodynamic cases and timing.
         * The synthetic distance convention has no field acceptance credit. */
    }
    verification def CheckPassing {
        subject simulator : BlueDogSimulationArchitecture::Simulator;
        metadata virtualTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        objective compare { verify predictionScreen; }
        return verdict : VerificationCases::VerdictKind = VerificationCases::VerdictKind::inconclusive;
    }
    dependency responsibility from trial to BlueDogPlanningDecisions::tacticalMpc;
    dependency sharedControl from trial to BlueDogLoopVerification::experiment;
    dependency track from predictionScreen to BlueDogRequirementsSafety::trafficTracking;
    dependency risk from predictionScreen to BlueDogRequirementsSafety::collisionAssessmentCadence;
    dependency latency from predictionScreen to BlueDogRequirementsSafety::avoidanceCommandDeadline;
    dependency boundary from predictionScreen to BlueDogRequirements::operatingBoundary;
    dependency sampling from predictionScreen to BlueDogUpwindVerification::pairedStudy;
}
