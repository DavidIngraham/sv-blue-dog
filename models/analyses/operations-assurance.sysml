package BlueDogAnalysisOperations {
    private import ScalarValues::*;
    analysis def Admission {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::UseIntent {
            category = "Operational assurance";
            intendedUse = "Assess declared operating-plan evidence and live departure prerequisites for the identified configuration.";
            domain = "Current IC/NR responsibility allocations and explicitly supplied evidence/observation statuses.";
            excludedUses = "Not authority approval, measured visibility, authenticated commands, physical retrieval or an accepted safe operating envelope.";
            evidenceNeeded = "Reviewed configuration and software identity, limit/estimator calibration, personnel and recovery trials, security demonstration and coordination dispositions.";
        }
        subject plan : BlueDogConfigurationOperations::OperatingPlan;
        in attribute personnelAvailable : Boolean;
        in attribute recoveryResourcesAvailable : Boolean;
        in attribute observationsAndForecastSupportMission : Boolean;
        out attribute evidenceReady : Boolean = plan.identityEstablished
            and plan.configurationFingerprint != "unestablished"
            and plan.softwareFingerprint != "unestablished"
            and plan.evidenceFingerprint != "unestablished"
            and plan.entryEvidenceAccepted and plan.recoveryDemonstrated
            and plan.personnelQualified and plan.securityDemonstrated
            and plan.coordinationResolved and plan.materialChangeReviewed;
        out attribute limitsConsistent : Boolean = if not plan.limitsEstablished ? false
            else plan.minimumVisibilityM > 0 and plan.maximumObservationAgeS >= 0
            and plan.withdrawalMarginS >= 0 and plan.retrievalBoundS > 0
            and plan.supportedExposureS >= plan.retrievalBoundS;
        out attribute departurePermitted : Boolean = evidenceReady and limitsConsistent
            and plan.nightOperationRequired and personnelAvailable
            and recoveryResourcesAvailable and observationsAndForecastSupportMission;
        doc /* Model-owned admission assessment. Input declarations of accepted
         * evidence must be backed by reviewed records; this calculation cannot
         * grant authority approval or validate camera estimates and retrieval. */
    }
    analysis IC01Admission : Admission {
        subject = BlueDogConfigurationOperations::ic01;
        in :>> personnelAvailable = false;
        in :>> recoveryResourcesAvailable = false;
        in :>> observationsAndForecastSupportMission = false;
    }
    analysis NR01Admission : Admission {
        subject = BlueDogConfigurationOperations::nr01;
        in :>> personnelAvailable = false;
        in :>> recoveryResourcesAvailable = false;
        in :>> observationsAndForecastSupportMission = false;
    }
    dependency admissionPolicy from Admission to BlueDogRequirementsOperations::operatingPlan;
    dependency authorityPolicy from Admission to BlueDogRequirementsOperations::deploymentCoordination;
    dependency personnelPolicy from Admission to BlueDogRequirementsOperations::teamReadiness;
    metadata icUse : BlueDogRegression::IntendedUse about IC01Admission;
    metadata nrUse : BlueDogRegression::IntendedUse about NR01Admission;
}
