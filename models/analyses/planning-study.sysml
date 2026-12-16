package BlueDogPlanningStudy {
    private import ScalarValues::*;
    part comparison {
        ref part ic01 = BlueDogPlanningConfiguration::ic01;
        ref part nr01 = BlueDogPlanningConfiguration::nr01;
        attribute question : String = "Does planning sequences of sailing legs with maneuver feedback outperform local guidance within the same mission constraints, and does estimated-wave timing improve tack success?";
        attribute baseline : String = "Existing local heading ranking plus conventional maneuver; retained as a baseline, not replaced or relabeled as production firmware";
        attribute experiment : String = "Paired scenarios on one identified configuration; compare graph/MDP/belief planning, then conventional/adaptive/wave-conditioned tactics independently";
        attribute outputs : String = "Completion/censoring, progress/time, tack success and duration, speed loss, energy/reserve, corridor/clearance events, estimate calibration, solve overruns, CPU/RAM";
        attribute evidence : String = "Configuration-bound polars and maneuver outcomes; conditional wind/current models; estimated-wave versus withheld truth; separate calibration and held-out physical observations";
        attribute limitations : String = "No executed hierarchical-planner comparison. Existing weather/traffic probabilities and tack-loss defaults are uncalibrated; averaged-tack envelopes cannot validate wave-timed maneuver execution.";
        attribute nextInvestigation : String = "Implement one shared Rust planner/tactical/control slice; test delayed/rejected plans and failed tacks, then measure maneuver dynamics and wave-estimator usefulness on the identified boat.";
    }
    dependency alternatives from comparison to BlueDogPlanningDecisions::stochasticGraph;
    dependency stochasticPolicy from comparison to BlueDogPlanningDecisions::mdp;
    dependency beliefPolicy from comparison to BlueDogPlanningDecisions::beliefPlanning;
    dependency conventionalTactics from comparison to BlueDogPlanningDecisions::maneuverLibrary;
    dependency predictiveTactics from comparison to BlueDogPlanningDecisions::tacticalMpc;
    dependency tracking from comparison to BlueDogPlanningDecisions::scheduledControl;
    dependency baselineDynamics from comparison to BlueDogAnalysisManeuverDynamics::hypothesis;
    dependency baselineEnvironment from comparison to BlueDogAnalysisMissionSimulation::weatherHypothesis;
    dependency missionObjective from comparison to BlueDogRequirements::navigationAndControl;
    doc /* This is a study definition, not a numerical analysis result. Do not
     * replace current design inputs with the archived conceptual-vessel values.
     * Compare tails and failures, not only average passage time; missing or
     * unsupported runs remain visible. No online exploration is authorized. */
}
