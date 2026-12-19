package BlueDogCurrentEstimation {
    private import ScalarValues::*;
    doc /* Opt-in NR-01 diagnostics on the shared V2 navigation path. No
     * additional hardware or motion truth input. No control, qualification,
     * recovery or wave forecast authority. No change to the course projection
     * calculation, which uses its own sign convention and assumptions. */

    analysis Inputs {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        doc /* Compiled review settings, provisional rather than measured
         * tolerances. Seconds for rates. Milliseconds in one boot epoch.
         * Noise and prior scales express uncertainty hypotheses. The normal
         * spread criterion is the smaller weighted eigenvalue divided by
         * total weight before any assumed slip prior contributes. */
        out attribute maximumSamples : Integer = 64;
        out attribute minimumSamples : Integer = 12;
        out attribute samplePeriodMs : Integer = 500;
        out attribute windowMs : Integer = maximumSamples*samplePeriodMs;
        out attribute maxAgeMs : Integer = 150;
        out attribute maxGapMs : Integer = 250;
        out attribute minimumSpread : Real = 0.10;
        out attribute minimumSpeedMps : Real = 0.25;
        out attribute minimumWindMps : Real = 0.5;
        out attribute turnLimitRadS : Real = 0.20;
        out attribute slipPriorMps : Real = 0.06;
        out attribute slipSigmaMps : Real = 0.12;
        out attribute residualFloorMps : Real = 0.12;
        out attribute residualLimitMps : Real = 0.20;
        out attribute innovationLimitMps : Real = 0.45;
        out attribute sigmaLimitMps : Real = 0.35;
        out attribute leewaySigmaLimitRad : Real = 0.40;
    }

    item def DriftEstimate {
        item context : BlueDogArchitectureInterfaces::ObservationContext;
        attribute atMs : Integer;
        attribute throughMs : Integer;
        attribute fitAtMs : Integer;
        attribute oldestMs : Integer;
        attribute samples : Integer;
        attribute eastMps : Real;
        attribute northMps : Real;
        attribute sigmaMps : Real;
        attribute residualMps : Real;
        attribute leewayRad : Real [0..1];
        attribute leewaySigmaRad : Real [0..1];
        doc /* Belief.current optional. Effective locally constant east and
         * north flow over the supported window. Timestamp is the inertial
         * capture underlying this readout. Fit age and oldest supporting
         * observation identify the actual history. Leeway is the signed angle
         * in the horizontal plane from bow to CG velocity through mean water,
         * positive to port. A missing value cannot establish zero drift.
         * The uncertainty scales are conditional on the slip hypothesis.
         * This trial has no independent speed-through-water observation. */
    }

    part combinedTrial {
        ref part primary = BlueDogMemsNavigation::primaryTrial;
        attribute source : String = "projects/sailing/src/current.rs";
        attribute evaluation : String = "projects/sailing/src/river/current.rs";
        attribute procedure : String = "projects/sailing/analysis/estimation_trial.py";
        attribute recipe : String = "projects/sailing/analysis/estimation_trial.md";
        doc /* Job estimation_trial=true. At each grant consider only fresh
         * navigation and wind. Project velocity over ground onto the port
         * normal and fit one current vector and an uncertain wind-dependent
         * sideslip term over a bounded history. Reject weak heading diversity,
         * low speed, rapid turns and excessive residual or uncertainty.
         * Discard obsolete history on invalidation and large innovations.
         * A current change along a steady heading can remain invisible.
         * Report diagnostics only. The baseline MEMS estimator remains
         * available with this experiment disabled. */
    }

    verification def CurrentCheck {
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        subject simulator : BlueDogSimulationArchitecture::Simulator;
        doc /* Inject constant and changing currents in synthetic velocity
         * triangles with held-out turns, weak excitation, missing observations,
         * reset and reacquisition. Count unavailable outputs, compare each
         * valid estimate to truth at the same inertial timestamp and report
         * current vector and signed leeway errors separately. Include all
         * grants and monitor age, uncertainty coverage and straight-run
         * publication. Pair the opt-in combination with the same V2 baseline
         * under identical weather, traffic, faults and installation. A useful
         * virtual result cannot establish physical accuracy. Synchronize a
         * water-speed or current reference, GNSS, rates, wind and hull attitude
         * over varying headings before using the estimate for guidance. */
        objective acceptance {
            verify BlueDogSimulationRequirements::interfaceIsolation;
            verify BlueDogSimulationRequirements::sensorAndServiceModels;
            verify BlueDogSimulationRequirements::firmwareComparison;
        }
        return verdict : VerificationCases::VerdictKind = VerificationCases::VerdictKind::inconclusive;
    }

    dependency navigation from DriftEstimate to BlueDogMemsNavigation::NavigationState;
    dependency windObservation from DriftEstimate to BlueDogMethod::WindEstimate;
    dependency referenceConvention from DriftEstimate to BlueDogAnalysisSailing::CourseProjection;
    dependency uncertainty from DriftEstimate to BlueDogPlanningArchitecture::UncertaintyDescription;
    dependency settings from combinedTrial to Inputs;
    dependency waveResponse from combinedTrial to BlueDogWaveEstimation::trial;
    dependency contactTracking from combinedTrial to BlueDogContactEstimation::trial;
    dependency publishedMotion from combinedTrial to DriftEstimate;
    dependency article from CurrentCheck to combinedTrial;
    dependency truthAtCapture from CurrentCheck to BlueDogSimulationInterfaces::WorldTruth;
    dependency installation from CurrentCheck to BlueDogWingFeedback::trial105;
    dependency matchedConditions from CurrentCheck to BlueDogSimulationRequirements::statisticalClaims;
}
