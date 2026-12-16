package BlueDogPlanningConfiguration {
    private import ScalarValues::*;
    part def StudyProfile {
        attribute identifier : String;
        attribute objectiveStatus : String = "Expected course completion/progress with maneuver and energy cost; objective, weights and risk criterion remain open";
        attribute algorithmSelection : String = "Unselected candidates in BlueDogPlanningDecisions";
        attribute computeBaseline : String = "One capable primary MCU; STM32U5 preferred; exact device, RTOS/executor, CPU/RAM fit unverified";
        attribute horizonStatus : String = "Reach horizon, tactical horizon and update periods require configuration-specific allocation";
        attribute waveTimingQualified : Boolean = false;
        attribute transitionProbabilitiesCalibrated : Boolean = false;
        doc /* Planned comparison context. Booleans describe missing evidence,
         * not runtime operating permissions. No task rates or energy savings
         * are assumed; current installation budgets remain provisional. */
    }
    part ic01 : StudyProfile {
        attribute :>> identifier = "IC-01-primary-hierarchical-planning-study";
        ref part design = BlueDogConfigurationIC01::design;
        ref part deployment = BlueDogArchitecturePhysical::ic01.primaryController;
        ref part operatingProfile = BlueDogControlDeployment::gorge;
    }
    part nr01 : StudyProfile {
        attribute :>> identifier = "NR-01-primary-hierarchical-planning-study";
        ref part design = BlueDogConfigurationNR01::design;
        ref part deployment = BlueDogControlDeployment::nr01.controller;
        ref part operatingProfile = BlueDogControlDeployment::gorge;
    }
    doc /* Primary sailing scope only. IC-01 independent powered recovery keeps
     * its existing planner; NR-01 keeps team retrieval. Future ocean operating
     * permission is not inferred. Select one profile and fingerprint actual
     * configuration, polars, dynamics, controller and runtime for each run. */
}
