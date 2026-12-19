package BlueDogLowPowerControl {
    private import ScalarValues::*;
    doc /* Selectable NR-01 W105 command policies under identical V2
     * navigation and hardware assumptions. The existing economy controller
     * remains the reference. These settings are uncalibrated hypotheses. */
    analysis Inputs {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        doc /* Per-axis arrays are wing then rudder. Encoder travel is in
         * radians. Rough gain is a dimensionless discrete first-order
         * update fraction per control grant. A release threshold bounds
         * the gap between a held command and the current demand after
         * reducing the contribution from derivative yaw feedback on
         * disturbed legs by roughHelmRateS times the observed yaw rate. */
        out attribute controlMs : Integer = BlueDogWingFeedback::Candidate.controlMs;
        out attribute roughGain : Real [2] ordered nonunique = (0.40,0.90);
        out attribute roughBandRad : Real [2] ordered nonunique = (0.040,0.055);
        out attribute roughHelmRateS : Real = 0.50;
        out attribute roughReleaseRad : Real [2] ordered nonunique = (0.14,0.17);
        out attribute steadyBandRad : Real [2] ordered nonunique = (0.045,0.047);
        out attribute steadyGain : Real [2] ordered nonunique = (0.24,0.86);
        out attribute maxRollRad : Real = 0.30;
        out attribute maxPitchRad : Real = 0.32;
        out attribute maxHeadingRad : Real = 0.22;
        out attribute maxYawRateRadS : Real = 0.22;
        out attribute minimumWindMps : Real = 0.5;
        out attribute approachM : Real = 10;
        out attribute maximumPlanMs : Integer = 500;
        out attribute planWindRad : Real = 0.04;
        out attribute planLateralM : Real = 0.18;
        out attribute planMarginM : Real = 2;
        out attribute planLookaheadM : Real = 16;
    }
    part trial {
        ref part installation = BlueDogWingFeedback::trial105;
        ref part controller : BlueDogFirmwareArchitecture::VesselControlRust;
        attribute selector : String = "low_power_control";
        attribute implementation : String = "projects/sailing/src/energy.rs";
        attribute interpretation : String = "projects/sailing/analysis/low_power_control.md";
        doc /* Damped filters bounded wave-excited demands on stable legs.
         * Adaptive also changes settling and hold bands during steady
         * reaches and runs and permits brief reuse of a course away from
         * turns and approach. Both preserve a bounded lead pulse to avoid
         * long settling tails under load. Both preserve close-haul logic
         * on quiet water.
         * Neither reclassifies rough water as calm. Per-grant sensor health,
         * authority, domain, trim, heading and fault handling continue.
         * No new hardware, standby permission or observation exemption. */
    }
    verification def EnergyEffect {
        subject simulator : BlueDogSimulationArchitecture::Simulator;
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Record activity, propagation and route-plan counts. Match the
         * same W105 installation, physical drive assumptions, weather,
         * observations and faults. Compare elapsed-time-weighted actuator
         * demand, travel, command cadence and peak draw, with timing and
         * processor caveats. Retain early exits, paired sampling and gaps,
         * progress to goal, clearances, reserve and retrieval requests.
         * Check independent command precedence, invalid heave, large steps,
         * gaps and expiry. On-water measurements remain necessary. */
        objective acceptance {
            verify BlueDogActuatorEnergy::energyComparison;
            verify BlueDogSimulationRequirements::firmwareComparison;
            verify BlueDogSimulationRequirements::interfaceIsolation;
            verify BlueDogRequirementsEnergy::energyEvidenceReadiness;
        }
        return verdict : VerificationCases::VerdictKind = VerificationCases::VerdictKind::inconclusive;
    }
    dependency settings from trial to Inputs;
    dependency reference from trial to BlueDogActuatorEnergy::experiment;
    dependency observations from trial to BlueDogEstimatorEffects::trial;
    dependency trialCheck from EnergyEffect to trial;
    dependency reserveCheck from EnergyEffect to BlueDogRequirementsEnergy::sustainedReserveProtection;
    dependency peakCheck from EnergyEffect to BlueDogRequirementsEnergy::peakSupplyCapability;
}
