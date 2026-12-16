package BlueDogPlanningDecisions {
    private import ScalarValues::*;
    doc /* Hierarchy selected by owner direction on 2026-12-08; algorithms below
     * are candidates for comparison, not fitted or accepted implementations.
     * No scores, calibrated probabilities, processor fit or physical safety
     * claims are assigned. Existing mission constraints remain noncompensable. */
    enum def Layer { reach; tactical; feedback; }
    part def AlgorithmCandidate {
        attribute layer : Layer;
        attribute label : String;
        attribute role : String;
        attribute benefit : String;
        attribute limitation : String;
        attribute evidenceNeeded : String;
        attribute source : String;
    }
    part stochasticGraph : AlgorithmCandidate {
        attribute :>> layer = Layer::reach;
        attribute :>> label = "Scenario-based graph search / dynamic programming";
        attribute :>> role = "Search heading/leg alternatives on a bounded spatial and time graph, replan after the first committed transition.";
        attribute :>> benefit = "Inspectable baseline with explicit tack costs and obstacle corridors.";
        attribute :>> limitation = "Discretization, horizon truncation and scenario sampling can miss good routes; a deterministic A* route alone is not a stochastic policy.";
        attribute :>> evidenceNeeded = "Refinement and scenario sensitivity; compare completion distributions and CPU/RAM cost on the same configuration.";
        attribute :>> source = "https://www.merl.com/publications/docs/TR2022-102.pdf (related planning/MDP approaches; this candidate is project synthesis)";
    }
    part mdp : AlgorithmCandidate {
        attribute :>> layer = Layer::reach;
        attribute :>> label = "Finite-state MDP / semi-Markov policy";
        attribute :>> role = "Choose legs and tacks from state-dependent outcome distributions; semi-Markov actions account for variable maneuver duration.";
        attribute :>> benefit = "Explicit expected future cost; offline solution may permit compact onboard policy evaluation.";
        attribute :>> limitation = "State explosion; Markov adequacy requires wind regime, maneuver state and mission progress. Point-estimate state hides observation uncertainty.";
        attribute :>> evidenceNeeded = "Transition calibration, state abstraction error, failed-tack and out-of-domain policy behavior, memory/timing.";
        attribute :>> source = "https://www.merl.com/publications/docs/TR2022-102.pdf";
    }
    part beliefPlanning : AlgorithmCandidate {
        attribute :>> layer = Layer::reach;
        attribute :>> label = "Approximate POMDP / belief-space scenario MPC";
        attribute :>> role = "Plan over uncertain state and wind/current predictions; execute a bounded prefix and update belief from observations.";
        attribute :>> benefit = "Can distinguish uncertain position/wind from a precisely known state with random future disturbances.";
        attribute :>> limitation = "Belief propagation and online search may exceed MCU resources; particle/covariance approximations and risk bounds need validation.";
        attribute :>> evidenceNeeded = "Decision benefit over estimated-state baseline, calibration, horizon sensitivity, bounded solve time and valid incumbent/fallback.";
        attribute :>> source = "Project candidate; sailing stochastic-control precedent: https://eikonal-equation.github.io/Threshold-Aware-Sailing-Public/";
    }
    part maneuverLibrary : AlgorithmCandidate {
        attribute :>> layer = Layer::tactical;
        attribute :>> label = "Guarded maneuver state machine with adaptive procedure selection";
        attribute :>> role = "Prepare speed, wait within limits, initiate, complete or recover from a failed tack; rank supported procedures by contextual outcomes.";
        attribute :>> benefit = "Inspectable phases and bounded execution; small-vessel experimental precedent for adaptive selection.";
        attribute :>> limitation = "Past success does not establish future probability; no unqualified online exploration during an attempt. Swell-phase timing is not demonstrated by the cited work.";
        attribute :>> evidenceNeeded = "Identified procedure trials across speed, wind, waves, actuator limits and loss of observations; timeout/retry/replan behavior.";
        attribute :>> source = "https://ceur-ws.org/Vol-2331/paper10.pdf";
    }
    part tacticalMpc : AlgorithmCandidate {
        attribute :>> layer = Layer::tactical;
        attribute :>> label = "Short-horizon scenario/NMPC maneuver planning";
        attribute :>> role = "Optimize start time and rudder/sail targets using estimated wave encounters and vessel dynamics within the reach-plan corridor/window.";
        attribute :>> benefit = "Can account for transient loss of steering and coupled wave/maneuver effects.";
        attribute :>> limitation = "Wave estimation and phase-resolved maneuver dynamics are missing; no general best wave phase is assumed. Numerical feasibility is not physical safety.";
        attribute :>> evidenceNeeded = "Held-out phase/direction/steepness trials, noisy/late wave predictions, missed windows, solver overruns and conventional fallback comparison.";
        attribute :>> source = "Project hypothesis, not a demonstrated wave-timed tack controller; maneuver precedent: https://marco-tranzatto.github.io/publications/iee_2015_debut_of_aeolus.pdf";
    }
    part scheduledControl : AlgorithmCandidate {
        attribute :>> layer = Layer::feedback;
        attribute :>> label = "Gain-scheduled PID or identified LQR";
        attribute :>> role = "Separate course-holding and maneuver tracking controllers selected by tactical phase.";
        attribute :>> benefit = "Bounded computational cost and experimentally supported dedicated-tack architecture.";
        attribute :>> limitation = "Gain schedules and linear models have limited domains; actuator saturation, stall and poor speed observations need explicit handling.";
        attribute :>> evidenceNeeded = "Identified yaw/actuator dynamics, stability/tracking and mode-transition tests, saturation and disturbance rejection.";
        attribute :>> source = "https://marco-tranzatto.github.io/publications/iee_2015_debut_of_aeolus.pdf";
    }
    doc /* Hierarchy precedent: Stelzer/Jafarmadar 2007, layered routing,
     * maneuver execution and emergency responses;
     * https://cas.ee.ic.ac.uk/people/cmwitk/TAROS_2007_proceedings_active.pdf#page=163 */
}
