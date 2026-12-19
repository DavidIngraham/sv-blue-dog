package BlueDogWingVerification {
    requirement def CoupledTrial {
        doc /* The section comparison shall use the same physical wing coordinates
         * for both VSPAERO directions, finite laminate, displaced volume and
         * browser. Trace the installed mass, pivot and rating to each transient.
         * Separate development, held-out validation, mesh and integration checks.
         * Report inaccessible trims, missing equilibria and negative margins.
         * Reject offset pivots or a mismatched skin pair. For a mirrored
         * apparent bearing, verify opposite physical edges, equal incidence,
         * equal drive and opposing side force and shaft moment. Check actual
         * transitions through tack and jibe with finite travel and noisy wind.
         * Compare longitudinal trim and transverse neutral on the same boat
         * and draws. Keep archived layout studies separate. */
    }
    requirement coupledTrial : CoupledTrial;
    verification def CompareWing {
        subject simulator : BlueDogSimulationArchitecture::Simulator;
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Run sail codesign via tools/boat_analysis/optimization/wing.py.
         * Check source/configuration mismatches, both edges, transmitted loads,
         * static free pitch recovery, paired sampling and adverse faults with
         * projects/sailing/tests/test_wing_search.py. See projects/sailing/analysis/wing.md.
         * No dynamic release or structural qualification inferred. */
        objective applicability {
            verify coupledTrial;
            verify BlueDogWingSearch::reversibleCrescent;
        }
        return verdict : VerificationCases::VerdictKind = VerificationCases::VerdictKind::inconclusive;
    }
    dependency inputs from coupledTrial to BlueDogWingSearch::Inputs;
    dependency previous from coupledTrial to BlueDogLoopVerification::sectionComparison;
    dependency root from coupledTrial to BlueDogRequirementsStructure::rootProofLoad;
    dependency bond from coupledTrial to BlueDogRequirementsStructure::bondProof;
}
