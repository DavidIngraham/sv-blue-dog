package BlueDogTrackingConfidence {
    private import ScalarValues::*;
    doc /* Optional guarded contact selection in the V2 predictive or
     * economy controller. Reuse the trial's anonymous observations,
     * fixed capacity, motion model, covariance and 28 s clearance screen.
     * Tests of sustained diversion under clutter and of overtaking
     * geometry carry no change to mission permission or deployment. */

    analysis Inputs {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        doc /* Compare with trace.confidence_profile. Dimensionless,
         * uncalibrated hypotheses for a track-conditioned evidence update.
         * Clutter is the assumed expected count in a four-dimensional
         * validation gate. Bound the odds multiplier for a single hit.
         * Revisit distant, uncorroborated conflicts on fresh scans.
         * Keep the immediate guard for close, urgent or overtaking
         * returns. Steering must consider the upwind pointing limit. */
        out attribute birthProbability : Real = 0.20;
        out attribute detectionProbability : Real = 0.50;
        out attribute gateClutter : Real = 0.50;
        out attribute hitMultiplierLimit : Real = 4.0;
        out attribute oddsLimit : Real = 64.0;
        out attribute sustainedProbability : Real = 0.75;
        out attribute urgentS : Real = 8.5;
        out attribute closeM : Real = 8.0;
        out attribute pointingRad : Real = 0.77;
    }

    item def SupportedContact :> BlueDogContactEstimation::ContactState {
        attribute existence : Real;
        doc /* Diagnostic probability conditional on association, modeling
         * assumptions and healthy scan opportunities. It is neither a
         * calibrated vessel probability nor a clearance certificate. */
    }
    part guarded {
        ref part controller : BlueDogFirmwareArchitecture::VesselControlRust;
        item scan : BlueDogContactEstimation::ContactReport;
        item estimate : SupportedContact [0..4];
        attribute implementation : String = "projects/sailing/src/tracker.rs";
        attribute guidance : String = "projects/sailing/src/predictive.rs";
        attribute procedure : String = "projects/sailing/analysis/tracking_confidence.py";
        attribute interpretation : String = "projects/sailing/analysis/tracking_confidence.md";
        doc /* Update once per new, usable scan with own motion at capture.
         * A missing, unaligned or invalid scan cannot lower the odds.
         * Keep the raw threat check even without a track. Preserve the
         * independent veto, including on loss of coverage. Undiagnosed
         * blindness remains indistinguishable from healthy empty scans. */
    }
    verification def GuardedCheck {
        subject simulator : BlueDogSimulationArchitecture::Simulator;
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Pair trial and guarded tracking on the same configuration
         * and other estimator choices. Use separate development and
         * confirmation seeds. Score clutter, clutter with real traffic,
         * crossings, overtaking at varied speed and offset, occlusion,
         * detected loss and blind controls. Inspect clearance through
         * return, time diverted, finishes, sample loss, actuator energy,
         * false track persistence and missed hazards independently.
         * Repeat projects/sailing/tests/test_tracking_confidence.py.
         * Existing predictionScreen targets still apply. */
        objective acceptance {
            verify BlueDogPredictivePassing::predictionScreen;
            verify BlueDogSimulationRequirements::interfaceIsolation;
            verify BlueDogRequirementsSafety::trafficTracking;
            verify BlueDogRequirementsSafety::collisionAssessmentCadence;
            verify BlueDogRequirementsSafety::avoidanceCommandDeadline;
        }
        return verdict : VerificationCases::VerdictKind = VerificationCases::VerdictKind::inconclusive;
    }
    dependency guardedProcedure from GuardedCheck to guarded;
    dependency guardedInputs from guarded to Inputs;
    dependency guardedScope from guarded to BlueDogContactEstimation::trial;
    dependency guardedComparison from GuardedCheck to BlueDogContactEstimation::ContactCheck;
    dependency guardedTruth from GuardedCheck to BlueDogSimulationInterfaces::WorldTruth;
    dependency guardedVessel from guarded to BlueDogWingFeedback::trial105;
}
