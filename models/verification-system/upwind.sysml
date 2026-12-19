package BlueDogUpwindVerification {
    requirement pairedStudy {
        doc /* Report failures at the sizing rate, a matched steering and
         * trim comparison across loaded rates and independent validation.
         * Score sampling and avoidance on all routes including failures.
         * Preserve retrieval on actuator and observation faults. Verify
         * storage change against integrated component demand, losses and
         * harvest, including darkness, occlusion, charge cap and reserve. */
    }
    verification def VerifyRates {
        subject simulator : BlueDogSimulationArchitecture::Simulator;
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* projects/sailing/src/guidance.rs and river/power.rs.
         * projects/sailing/tests/test_upwind.py and projects/sailing/analysis/upwind.py.
         * See projects/sailing/analysis/upwind.md for virtual evidence. No physical
         * actuator, power, solar installation or recovery validation inferred. */
        objective applicability { verify pairedStudy; }
        return verdict : VerificationCases::VerdictKind = VerificationCases::VerdictKind::inconclusive;
    }
    dependency criteria from pairedStudy to BlueDogUpwind::Rates;
    dependency wing from pairedStudy to BlueDogWingVerification::coupledTrial;
}
