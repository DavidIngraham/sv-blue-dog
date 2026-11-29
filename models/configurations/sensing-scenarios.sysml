package BlueDogConfigurationSensingScenarios {
    private import ScalarValues::*;
    part historicalEnvelope {
        attribute identifier : String = "SYN-750-40";
        attribute intendedUse : String = "Synthetic integration envelope, not current installed or class-specific sensing capability";
        attribute trafficRangeM : Real = BlueDogAnalysisEncounterReview::criteria.rangeAllocationM;
        attribute weedRangeM : Real = 40;
        attribute latencyS : Real = 1;
        attribute acceptedCapability : Boolean = false;
        doc /* Explicit hypothetical observation input retained to exercise the
         * orchestration loop. Never infer current camera performance from these
         * ranges. Acceptance uses the separate class-detection allocations and
         * requires installed observations; changing compute budget establishes none. */
    }
    dependency classEvidence from historicalEnvelope to BlueDogAnalysisClassDetection;
}
