package BlueDogEstimatorEffects {
    private import ScalarValues::*;
    private alias vessel for BlueDogWingFeedback::Candidate;
    private alias limit for BlueDogActuatorEnergy::Screen;

    doc /* Controlled comparisons on the W105 economy installation. The
     * source of the vertical displacement seen by command shaping is
     * separable from the published motion estimate. The navigation,
     * authorization and observation contracts remain unchanged. */
    analysis Inputs {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute candidateId : String = vessel.candidateId;
        out attribute controlMs : Integer = vessel.controlMs;
        out attribute combinedBusW : Real = limit.combinedBusW;
        out attribute finishFraction : Real = limit.finishFraction;
        out attribute historicalFirst : Integer = 549755988911;
        out attribute reservedFirst : Integer = 1099511722276;
        out attribute historicalDraws : Integer [3] ordered nonunique = (20,12,4);
        out attribute reservedDraws : Integer [3] ordered nonunique = (6,4,1);
        out attribute arms : String [9] ordered nonunique =
            ("reference","wave","tracking","current","combined",
             "retained","monitor","guarded","candidate");
        out attribute wave : String [9] ordered nonunique =
            ("baseline","trial","baseline","baseline","trial",
             "monitor","monitor","baseline","monitor");
        out attribute tracking : String [9] ordered nonunique =
            ("baseline","baseline","trial","baseline","trial",
             "trial","baseline","guarded","guarded");
        out attribute current : String [9] ordered nonunique =
            ("baseline","baseline","baseline","trial","trial",
             "trial","baseline","baseline","trial");
        doc /* Draws in ordinary, traffic and fault order, with independent
         * seed offsets of 0, 100 and 200 as in the original combined trial.
         * Every draw crosses both mirrored routes and both coefficient
         * assumptions. Compare the first six arms on historical routes.
         * Include monitor alone on the first draw of each group. Reserve
         * fresh routes for reference, combined, guarded and candidate.
         * Group by case and block before forming any mixed summary. */
    }
    part trial {
        ref part installation = BlueDogWingFeedback::trial105;
        ref part controller : BlueDogFirmwareArchitecture::VesselControlRust;
        attribute interfaceName : String = "estimators";
        attribute implementation : String = "projects/sailing/src/estimators.rs";
        attribute procedure : String = "projects/sailing/analysis/estimator_effects.py";
        attribute interpretation : String = "projects/sailing/analysis/estimator_effects.md";
        doc /* Only V2 jobs can supply explicit selectors. Omission preserves
         * the old default or the original estimation_trial combination.
         * Wave monitor sends the three-pole signal to the economy controller
         * and publishes the alternate estimate and prediction independently.
         * Current inference remains diagnostic. Tracking affects only the
         * predictive passing path including its return to route. */
    }
    verification def EffectsCheck {
        subject simulator : BlueDogSimulationArchitecture::Simulator;
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* With identical seeds, configuration and sensor assumptions,
         * compare integrated drive demand, actual commands, time eligible
         * for shaped control and motion-triggered resets. Attribute changes
         * to single substitutions and retain any interaction. Verify exact
         * trajectory equivalence for diagnostic-only changes. Report
         * completion, upwind counts, paired sample locations and gaps,
         * minimum clearance, added hazards and retrieval by case. Include
         * failures, repetitions and independent weather in the local study.
         * Fixed simulated electronics consumption excludes incremental
         * processor demand. No operational clearance or energy claim. */
        objective acceptance {
            verify BlueDogSimulationRequirements::firmwareComparison;
            verify BlueDogSimulationRequirements::interfaceIsolation;
            verify BlueDogSimulationRequirements::statisticalClaims;
            verify BlueDogActuatorEnergy::energyComparison;
        }
        return verdict : VerificationCases::VerdictKind = VerificationCases::VerdictKind::inconclusive;
    }
    dependency schedule from trial to Inputs;
    dependency commandShaping from trial to BlueDogActuatorEnergy::experiment;
    dependency referenceSignal from trial to BlueDogHeaveEstimation::trial;
    dependency publishedSignal from trial to BlueDogWaveEstimation::trial;
    dependency passing from trial to BlueDogContactEstimation::trial;
    dependency original from trial to BlueDogCurrentEstimation::combinedTrial;
    dependency comparison from EffectsCheck to trial;
    dependency truthAtCapture from EffectsCheck to BlueDogSimulationInterfaces::WorldTruth;
}
