package BlueDogWaveEstimation {
    private import ScalarValues::*;
    private alias base for BlueDogHeaveEstimation::Inputs;

    doc /* Opt-in NR-01 experiment on the V2 MEMS observation stream. The
     * primary controller estimates its own local vertical response. Neither
     * the incident wave field nor wave direction is observable from this
     * signal alone. No authorization, deployment or mission-rule change. */
    analysis Inputs {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        doc /* Compile-time priors for three stochastically driven modes.
         * Periods in seconds, dimensionless damping ratios and stationary
         * displacement deviations in metres, ordered slow to fast. The
         * forcing decay rate is forceRatio times angular frequency. Residual
         * acceleration bias walks in m/s² per square root second. Velocity
         * aiding is accepted raw CG vertical GNSS velocity at its capture.
         * Validate the assumed deviations against independent records. */
        out attribute packetVersion : Integer = BlueDogMemsNavigation::Filter.packetVersion;
        out attribute periodS : Real [3] ordered nonunique = (5.5,2.5,1.1);
        out attribute damping : Real [3] ordered nonunique = (0.18,0.24,0.35);
        out attribute displacementSigmaM : Real [3] ordered nonunique = (0.04,0.05,0.02);
        out attribute forceRatio : Real = 2;
        out attribute accelSigmaMps2 : Real = 0.055;
        out attribute velocitySigmaMps : Real = 0.08;
        out attribute biasSigmaMps2 : Real = 0.08;
        out attribute biasWalk : Real = 0.003;
        out attribute velocityPeriodMs : Integer = BlueDogMemsNavigation::Inputs.gnssPeriodMs;
        out attribute horizonMs : Integer = 500;
        out attribute warmupMs : Integer = base.warmupMs;
        out attribute maxGapMs : Integer = base.maxGapMs;
        out attribute maxAgeMs : Integer = base.maxAgeMs;
    }

    item def LocalResponse {
        item heave : BlueDogHeaveEstimation::MotionEstimate;
        attribute heaveSigmaM : Real [0..1];
        attribute forecastCaptureMs : Integer [0..1];
        attribute forecastTargetMs : Integer [0..1];
        attribute predictedM : Real [0..1];
        attribute predictedSigmaM : Real [0..1];
        attribute strongestModeS : Real [0..1];
        doc /* Same effective CG and local mean as heave. Times in boot
         * milliseconds. Positive displacement is upward. One-sigma values
         * are conditional on this model, with no empirical coverage claim.
         * Report only a valid, fresh readout. No zero substitution. The
         * strongest model component is not a measured wave period. */
    }
    part trial {
        ref part navigation = BlueDogMemsNavigation::primaryTrial;
        attribute algorithm : String = "projects/sailing/src/wave.rs";
        attribute study : String = "projects/sailing/analysis/wave_estimation.md";
        attribute selection : String = "estimation_trial";
        doc /* Retain the three-pole V2 comparison. With the trial selected,
         * provide the same heave contract to steady trim. No forecasts
         * enter safety or authorize a maneuver. Do not interpret an
         * unavailable forecast as calm water. */
    }
    verification def ResponseCheck {
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        subject simulator : BlueDogSimulationArchitecture::Simulator;
        doc /* Compare the compiled assumptions to Inputs. With identical
         * timestamped acceleration and velocity observations compare the
         * two causal estimators across multiple periods, off-grid mixtures,
         * bias, transient acceleration, loss and reacquisition. Report gain,
         * phase and error distributions against held-out trajectories. Pair
         * each issued prediction with CG motion at the exact target instant.
         * Count missing, censored and usable estimates separately. Assess
         * empirical two-sigma coverage. See projects/sailing/tests/wave.rs.
         * Independent reference motion, uncertainty calibration and limits
         * for specific uses remain open. */
        objective acceptance {
            verify BlueDogSimulationRequirements::productionFirmware;
            verify BlueDogSimulationRequirements::sensorAndServiceModels;
            verify BlueDogSimulationRequirements::interfaceIsolation;
        }
        return verdict : VerificationCases::VerdictKind = VerificationCases::VerdictKind::inconclusive;
    }
    dependency comparison from trial to BlueDogHeaveEstimation::trial;
    dependency profile from trial to Inputs;
    dependency planning from LocalResponse to BlueDogPlanningArchitecture::WaveEncounterEstimate;
    dependency uncertainty from LocalResponse to BlueDogPlanningArchitecture::UncertaintyDescription;
    dependency source from LocalResponse to BlueDogMemsNavigation::NavigationState;
    dependency examination from ResponseCheck to trial;
    dependency measurements from ResponseCheck to LocalResponse;
    dependency matching from ResponseCheck to BlueDogSimulationInterfaces::WorldTruth;
}
