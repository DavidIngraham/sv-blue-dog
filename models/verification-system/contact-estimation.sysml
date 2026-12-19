package BlueDogContactEstimation {
    private import ScalarValues::*;

    doc /* Optional V2 MEMS estimation trial for the NR-01 predictive
     * and economy controllers. Same control authority and retrieval
     * behavior as BlueDogPredictivePassing. All tunings are hypotheses. */

    analysis Inputs {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        doc /* Compare this profile to trace.contact_profile in the compiled
         * controller. Times in boot ms. Noise values are assumed standard
         * deviations. The gate is normalized squared innovation in four
         * components. Process variance per second in (m/s)^2/s.
         * The planning margin is a sensitivity setting, not a calibrated
         * joint probability over a maneuver. */
        out attribute trackCapacity : Integer = 4;
        out attribute returnCapacity : Integer = 2;
        out attribute rangeSigmaM : Real = 0.6;
        out attribute bearingSigmaRad : Real = 0.025;
        out attribute speedSigmaMps : Real = 0.06;
        out attribute processVariance : Real = 0.0016;
        out attribute gate : Real = 18.47;
        out attribute tentativeMs : Integer = 3500;
        out attribute coastMs : Integer = 8500;
        out attribute marginSigma : Real = 2.0;
        out attribute horizonS : Integer = 28;
    }

    item def ContactReport :> BlueDogLoopVerification::ContactScan {
        attribute coverageConfirmed : Boolean;
        doc /* At the service boundary, distinguish producer validity from
         * reported ability to scan. A known loss of coverage or invalid
         * sensor data maps to V2 channel 4 valid=0, count=0 for both
         * controllers. This packet cannot distinguish the two causes.
         * A usable packet carries up to two ordered range, Earth bearing,
         * east and north relative velocity tuples in m, rad, m/s and m/s.
         * Zero tuples may reflect a miss, occlusion or undiagnosed
         * blindness. Missing delivery is a separate freshness failure.
         * No actor, class, visibility or true association crosses the wire. */
    }
    item def ContactState {
        attribute localTrackId : Integer;
        attribute observedAtMs : Integer;
        attribute grantMs : Integer;
        attribute positionM : Real [2] ordered nonunique;
        attribute velocityMps : Real [2] ordered nonunique;
        attribute positionSigmaM : Real;
        attribute velocitySigmaMps : Real;
        attribute hits : Integer;
        doc /* Diagnostic view of an internal controller track at grant.
         * Absolute east and north coordinates. Last observed time is the
         * latest assigned capture. Local IDs restart on controller reset
         * and cannot identify an actual vessel. Keep exposure to clutter
         * and unconfirmed tracks in the evaluation. */
    }
    part trial {
        ref part controller : BlueDogFirmwareArchitecture::VesselControlRust;
        item observation : ContactReport;
        item solution : ContactState [0..4];
        attribute implementation : String = "projects/sailing/src/tracker.rs";
        attribute procedure : String = "projects/sailing/analysis/contact_estimation.py";
        attribute interpretation : String = "projects/sailing/analysis/contact_estimation.md";
        doc /* Reconstruct sensor returns with buffered own motion at capture.
         * Use gated one-to-one assignment and constant-velocity filtering.
         * Include coasting uncertainty in passing and route return. Retain
         * immediate raw response even when no history or slot is available.
         * No claim of adequate coverage, classifier or safe separation. */
    }
    verification def ContactCheck {
        subject simulator : BlueDogSimulationArchitecture::Simulator;
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Replay paired multi-vessel, reversed-order, occlusion, known
         * outage, silent misses and clutter controls. Check unique updates,
         * bounded coasting, unconfirmed threats, reset, scan freshness and
         * command veto. Score keyed association swaps, reacquisition, false
         * track occupancy and matched position and velocity separately from
         * collision, nearest clearance through return, sample loss and
         * abort behavior. Use projects/sailing/tests/test_contact_estimation.py.
         * Field coverage, safe envelopes and deadlines remain unverified. */
        objective acceptance {
            verify BlueDogPredictivePassing::predictionScreen;
            verify BlueDogSimulationRequirements::interfaceIsolation;
            verify BlueDogRequirementsSafety::trafficTracking;
            verify BlueDogRequirementsSafety::collisionAssessmentCadence;
            verify BlueDogRequirementsSafety::avoidanceCommandDeadline;
        }
        return verdict : VerificationCases::VerdictKind = VerificationCases::VerdictKind::inconclusive;
    }
    dependency contactScope from ContactCheck to trial;
    dependency contactSettings from trial to Inputs;
    dependency contactEvidence from ContactCheck to BlueDogSimulationInterfaces::WorldTruth;
    dependency contactService from ContactReport to BlueDogArchitectureLogical::TrafficObservation;
    dependency contactSolution from ContactState to BlueDogArchitectureLogical::TrafficTrack;
    dependency contactMotion from trial to BlueDogMemsNavigation::NavigationState;
    dependency contactReuse from trial to BlueDogPredictivePassing::trial;
    dependency contactVessel from trial to BlueDogWingFeedback::trial105;
}
