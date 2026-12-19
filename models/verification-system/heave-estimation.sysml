package BlueDogHeaveEstimation {
    private import ScalarValues::*;
    doc /* NR-01 virtual trial in the existing sailing loop. Navigation estimates
     * vertical displacement at the vessel centre of gravity (CG). Compare a
     * provisional filter on synthetic data before choosing sensors or limits.
     * No recovery controller, incoming-wave forecast or science acceptance. */

    analysis Inputs {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        doc /* Review values for the compiled Rust experiment. Check against
         * the identified source before transferring results. Times are integer
         * milliseconds in the current boot epoch. All bounds are inclusive. */
        out attribute packetVersion : Integer = 1;
        out attribute scoreVersion : Integer = 2;
        out attribute capturePeriodMs : Integer = 50;
        out attribute deliveryDelayMs : Integer = 30;
        out attribute grantPeriodMs : Integer = 100;
        out attribute envelopeAgeMs : Integer = 300;
        out attribute warmupMs : Integer = 6000;
        out attribute maxGapMs : Integer = 100;
        out attribute maxAgeMs : Integer = 150;
        out attribute maxRollRad : Real = 1.1;
        out attribute maxPitchRad : Real = 0.95;
        out attribute poleRadPerS : Real = 0.5;
    }

    item def IMUObservation :> BlueDogFirmwareArchitecture::PlatformObservation {
        attribute verticalAccelerationMps2 : Real;
        doc /* Packet V1 IMU data[4], upward, gravity removed and aligned to
         * world vertical at CG. Zero lever arm. Convert capture and received
         * milliseconds to nanoseconds by multiplying by 1000000. The plant
         * uses midpoint acceleration from the preceding integration step.
         * Sensor noise is synthetic. Alignment, gravity leakage, correlated
         * bias and mounting errors need separate trials. */
    }
    item def MotionEstimate :> BlueDogArchitectureLogical::HeaveEstimate {
        attribute :>> referencePoint = "Effective vessel CG";
        attribute :>> referenceLevel = "Local mean CG elevation inferred from oscillatory motion";
        doc /* Receiver.at(now) projects Belief.heave in metres upward,
         * heave_at_ms as observedAt at IMU capture and heave_valid as valid.
         * Packet epoch supplies time context. Reference names are fixed by
         * this profile. Use heave_m(now) at consumption. Invalid storage has
         * no physical meaning. No absolute elevation or wave phase. */
    }
    part trial {
        ref part loopTrial = BlueDogLoopVerification::experiment;
        attribute implementation : String = "projects/sailing/src/observation.rs";
        attribute consumer : String = "projects/sailing/src/energy.rs";
        attribute simulation : String = "projects/sailing/src/river/sensors.rs";
        attribute scoring : String = "projects/sailing/src/river/heave.rs";
        attribute procedure : String = "projects/sailing/analysis/heave.md";
        doc /* Three leaky integrations of vertical acceleration. Transfer from
         * acceleration to displacement is s/(s+p)^3 with p = Inputs.poleRadPerS.
         * Apply the trapezoidal rule with consecutive capture intervals.
         * Constant bias decays after transients. Long-period displacement is
         * attenuated and phase changes with frequency. Startup eligibility
         * alone cannot establish convergence or an accuracy bound.
         *
         * Discard wrong session, malformed chronology, replay and expired
         * envelopes. A newly admitted invalid IMU packet, excessive tilt or
         * excessive age clears acquisition. Start a new window after a gap
         * beyond maxGapMs or controller reset. Missing heave alone neither
         * invalidates horizontal navigation nor requests abort. Actuator
         * economy retains reference control until fresh motion is available
         * and its own quiet interval has elapsed. */
    }

    calc def ReadoutEligible {
        doc /* Review one readout after transport checks. The window starts
         * at the first accepted capture since reset. Supply continuous=true
         * only for a valid, finite, in-tilt sequence in one epoch with consecutive
         * gaps of 1..maxGapMs and all samples admitted within maxAgeMs. */
        in continuous : Boolean;
        in startedMs : Integer;
        in captureMs : Integer;
        in nowMs : Integer;
        return : Boolean;
        continuous and startedMs >= 0 and captureMs-startedMs >= Inputs.warmupMs and
            nowMs >= captureMs and nowMs-captureMs <= Inputs.maxAgeMs
    }

    item def HeaveScore {
        attribute version : Integer = Inputs.scoreVersion;
        attribute grants : Integer;
        attribute comparisons : Integer;
        attribute unavailable : Integer;
        attribute duplicates : Integer;
        attribute unmatched : Integer;
        attribute maxAgeMs : Integer [0..1];
        attribute rmseM : Real [0..1];
        doc /* metrics.heave. Every control grant contributes exactly once.
         * Classify invalid estimates as unavailable, reused or older captures
         * as duplicates, missing exact truth as unmatched. For comparisons
         * pair each new valid estimate once with world CG z minus the effective
         * configuration's still-water CG z at that capture. Any persistent
         * shift of mean draft remains in the residual. Report max_age_ms and
         * root mean squared displacement error rmse_m over comparisons only.
         * Both are absent with no comparisons. Keep truth outside firmware. */
    }
    verification def HeaveCheck {
        subject simulator : BlueDogSimulationArchitecture::Simulator;
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Exercise startup, invalidation, delayed and reordered samples,
         * tilt, restart and reacquisition through the Rust receiver. Measure
         * magnitude and phase on known sinusoids and inspect bias transients.
         * Verify grant accounting and reject time-shifted truth using
         * river/heave.rs::compare_capture_not_grant_time_and_skip_reused_estimates
         * and projects/sailing/tests/test_sailing_loop.py::test_heave_capture_alignment_and_gaps.
         * These checks address part of SceneAndPlantVerification. Independent
         * reference motion, installed sensors, acceptable error and bandwidth,
         * target operation and fault qualification remain open. */
        objective acceptance {
            verify BlueDogSimulationRequirements::sensorAndServiceModels;
            verify BlueDogSimulationRequirements::interfaceIsolation;
            verify BlueDogSimulationRequirements::executionTime;
        }
        return verdict : VerificationCases::VerdictKind = VerificationCases::VerdictKind::inconclusive;
    }

    dependency implementationScope from trial to BlueDogArchitectureLogical::NavigationEstimation;
    dependency deployment from trial to BlueDogFirmwareArchitecture::VesselControlRust;
    dependency configuration from trial to Inputs;
    dependency delivery from IMUObservation to BlueDogSimulationInterfaces::SensorDelivery;
    dependency sourceObservation from MotionEstimate to IMUObservation;
    dependency validity from MotionEstimate to ReadoutEligible;
    dependency navigation from MotionEstimate to BlueDogArchitectureLogical::NavigationEstimate::heave;
    dependency planning from MotionEstimate to BlueDogPlanningArchitecture::PlanningObservations;
    dependency matching from HeaveScore to BlueDogSimulationInterfaces::WorldTruth;
    dependency estimate from HeaveScore to MotionEstimate;
    dependency article from HeaveCheck to trial;
    dependency dataProduct from HeaveCheck to HeaveScore;
    dependency objectiveScope from HeaveCheck to BlueDogSimulationVerification::SceneAndPlantVerification;
}
