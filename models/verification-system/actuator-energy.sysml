package BlueDogActuatorEnergy {
    private import ScalarValues::*;
    doc /* NR-01 virtual trial. Retain the equipment budget, trim installation,
     * permit, team recovery, actuator envelope and controller authority.
     * No credit to the separate campaign allowance or physical endurance. */
    analysis Screen {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute combinedBusW : Real = 1;
        out attribute finishFraction : Real = BlueDogUpwind::Rates.target;
        doc /* Strict upper bound on the elapsed-time weighted sum of wing
         * and rudder electrical demand. Evaluate every navigation attempt
         * including failures, report the upwind subset separately and
         * isolate fault and traffic trials. No credit for generation. */
    }
    part experiment {
        ref part control : BlueDogFirmwareArchitecture::VesselControlRust;
        attribute source : String = "projects/sailing/src/energy.rs";
        attribute comparison : String = "projects/sailing/analysis/actuator_energy.py";
        attribute report : String = "projects/sailing/analysis/actuator_energy.md";
        doc /* Bound changes to tracking demand during steady sailing.
         * Retain full maneuver, traffic, boundary, fault and reserve authority.
         * Controller uses estimates, commands and boot time only. */
    }
    requirement energyComparison {
        doc /* Compare identical draws against the unfiltered controller.
         * Check combined drive power below Screen.combinedBusW and upwind
         * completion at least Screen.finishFraction, no lost sampled cells
         * in paired runs, no added contacts, near misses or exclusion entries,
         * and preserved fault retrieval. Report gaps, eligible readings,
         * terminal outcomes, energy and model sensitivity. */
    }
    verification def CheckActuation {
        subject simulator : BlueDogSimulationArchitecture::Simulator;
        metadata virtualTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        objective paired { verify energyComparison; }
        return verdict : VerificationCases::VerdictKind = VerificationCases::VerdictKind::inconclusive;
    }
    dependency proposal from experiment to BlueDogPredictivePassing::trial;
    dependency limit from energyComparison to Screen;
    dependency comparison from energyComparison to BlueDogUpwindVerification::pairedStudy;
    dependency avoidance from energyComparison to BlueDogPredictivePassing::predictionScreen;
    dependency budget from Screen to BlueDogUpwind::Power;
    dependency calibration from energyComparison to BlueDogRequirementsEnergy::energyEvidenceReadiness;
}
