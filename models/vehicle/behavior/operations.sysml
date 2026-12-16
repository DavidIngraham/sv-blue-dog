package BlueDogBehaviorOperations {
    private import ScalarValues::*;
    action def AssessEnvelope {
        doc /* Assessed observations, not a camera visibility estimator or weather
         * client. Unknown data arrives as unusable; unestablished limits cannot
         * permit continuation. Equality at withdrawal lead time initiates abort. */
        in plan : BlueDogConfigurationOperations::OperatingPlan [1];
        in observationsUsable : Boolean [1];
        in visibilityLowerBoundM : Real [1];
        in observationAgeS : Real [1];
        in restrictedVisibility : Boolean [1];
        in otherLimitsSupported : Boolean [1];
        in forecastApplicable : Boolean [1];
        in recoveryResourcesAvailable : Boolean [1];
        in personnelAvailable : Boolean [1];
        in timeToLimitS : Real [1];
        out continuationSupported : Boolean [1];
        first start;
        then action assess {
            assign continuationSupported := if not plan.limitsEstablished ? false
                else observationsUsable and observationAgeS >= 0
                and plan.maximumObservationAgeS >= 0
                and observationAgeS <= plan.maximumObservationAgeS
                and plan.minimumVisibilityM > 0
                and visibilityLowerBoundM >= plan.minimumVisibilityM
                and (not restrictedVisibility or plan.restrictedVisibilityAdmitted)
                and otherLimitsSupported and forecastApplicable
                and recoveryResourcesAvailable and personnelAvailable
                and plan.retrievalBoundS > 0 and plan.withdrawalMarginS >= 0
                and plan.supportedExposureS >= plan.retrievalBoundS
                and timeToLimitS > plan.retrievalBoundS + plan.withdrawalMarginS;
        }
        then done;
    }
    action def OperatingCycle {
        doc /* Compose envelope assessment with the existing persistent supervisor.
         * Use this contract for operations-plan evaluations. The numerical mission
         * simulator's historical supplied-safety studies do not implement the new
         * camera/weather estimator or establish deployment admission. */
        in plan : BlueDogConfigurationOperations::OperatingPlan [1];
        in observationsUsable : Boolean [1];
        in visibilityLowerBoundM : Real [1];
        in observationAgeS : Real [1];
        in restrictedVisibility : Boolean [1];
        in otherLimitsSupported : Boolean [1];
        in forecastApplicable : Boolean [1];
        in recoveryResourcesAvailable : Boolean [1];
        in personnelAvailable : Boolean [1];
        in timeToLimitS : Real [1];
        in windValid : Boolean [1];
        in navigationValid : Boolean [1];
        in capsized : Boolean [1];
        in requiredSafetyConfirmed : Boolean [1];
        in reserveThreatened : Boolean [1];
        in trafficConflict : Boolean [1];
        in abortRequested : Boolean [1];
        in abortLatched : Boolean [1];
        in qualificationLost : Boolean [1];
        in communicationsAvailable : Boolean [1];
        out abortLatchedNext : Boolean [1];
        out qualificationLostNext : Boolean [1];
        out sailingPermitted : Boolean [1];
        out onboardRecoveryRequested : Boolean [1];
        out teamRetrievalRequested : Boolean [1];
        out mode : String [1];
        out alert : String [1];
        first start;
        then action envelope : AssessEnvelope {
            in :>> plan = OperatingCycle::plan;
            in :>> observationsUsable = OperatingCycle::observationsUsable;
            in :>> visibilityLowerBoundM = OperatingCycle::visibilityLowerBoundM;
            in :>> observationAgeS = OperatingCycle::observationAgeS;
            in :>> restrictedVisibility = OperatingCycle::restrictedVisibility;
            in :>> otherLimitsSupported = OperatingCycle::otherLimitsSupported;
            in :>> forecastApplicable = OperatingCycle::forecastApplicable;
            in :>> recoveryResourcesAvailable = OperatingCycle::recoveryResourcesAvailable;
            in :>> personnelAvailable = OperatingCycle::personnelAvailable;
            in :>> timeToLimitS = OperatingCycle::timeToLimitS;
        }
        then action supervise : BlueDogBehavior::MissionLogic::SupervisoryCycle {
            in :>> windValid = OperatingCycle::windValid;
            in :>> navigationValid = OperatingCycle::navigationValid;
            in :>> capsized = OperatingCycle::capsized;
            in :>> requiredSafetyConfirmed = OperatingCycle::requiredSafetyConfirmed and envelope.continuationSupported;
            in :>> reserveThreatened = OperatingCycle::reserveThreatened;
            in :>> trafficConflict = OperatingCycle::trafficConflict;
            in :>> abortRequested = OperatingCycle::abortRequested;
            in :>> abortLatched = OperatingCycle::abortLatched;
            in :>> qualificationLost = OperatingCycle::qualificationLost;
            in :>> communicationsAvailable = OperatingCycle::communicationsAvailable;
            in :>> onboardRecoverySelected = plan.recovery.onboardAutonomous;
        }
        then action report {
            assign abortLatchedNext := supervise.abortLatchedNext;
            assign qualificationLostNext := supervise.qualificationLostNext;
            assign sailingPermitted := supervise.sailingPermitted;
            assign onboardRecoveryRequested := supervise.onboardRecoveryRequested;
            assign teamRetrievalRequested := supervise.teamRetrievalRequested;
            assign mode := supervise.mode;
            assign alert := supervise.alert;
        }
        then done;
    }
    action def AssessCommandAuthority {
        doc /* Logical ingestion/dispatch contract. Authentication, anti-replay
         * storage and authority handover need installed implementations. This
         * Accepted external control uses the existing unassisted-attempt policy
         * to end qualification before dispatch. It cannot clear a restriction. */
        in authenticated : Boolean [1];
        in unusedSequence : Boolean [1];
        in sessionCurrent : Boolean [1];
        in exclusiveAuthority : Boolean [1];
        in handoverAcknowledged : Boolean [1];
        in ageS : Real [1];
        in requestsSafetyOverride : Boolean [1];
        in qualificationLost : Boolean [1];
        out accepted : Boolean [1];
        out qualificationLostNext : Boolean [1];
        first start;
        then action assess {
            assign accepted := authenticated and unusedSequence and sessionCurrent
                and exclusiveAuthority and handoverAcknowledged and ageS >= 0
                and ageS <= BlueDogRequirementsCommunications::maximumCommandAgeS
                and not requestsSafetyOverride;
        }
        then action classify : BlueDogBehavior::MissionLogic::HandleEvent {
            in :>> eventKind = if accepted ? "operator_intervention" else "unsupported";
            in :>> qualificationLost = AssessCommandAuthority::qualificationLost;
        }
        then action retainQualification {
            assign qualificationLostNext := classify.qualificationLostNext;
        }
        then done;
    }
    action operationsSupervisor : OperatingCycle;
    action commandAuthority : AssessCommandAuthority;
    allocate operationsSupervisor to BlueDogArchitectureLogical::vessel.supervision;
    allocate commandAuthority to BlueDogArchitectureLogical::vessel.communications;
    dependency envelopeRule from AssessEnvelope to BlueDogRequirementsOperations::operatingEnvelope;
    dependency recoveryReadiness from AssessEnvelope to BlueDogRequirementsOperations::recoveryReadiness;
    dependency responseRule from OperatingCycle to BlueDogRequirementsOperations::abortThroughRetrieval;
    dependency launchScenario from BlueDogMethod::Scenarios::PrepareAndLaunch to BlueDogAnalysisOperations::Admission;
    dependency operatingScenario from BlueDogMethod::Scenarios::NormalSailing to OperatingCycle;
    dependency responseScenario from OperatingCycle to BlueDogMethod::Scenarios::AbortAndRecover;
    dependency humanResponse from OperatingCycle to BlueDogOperations::coordinateRecovery;
    dependency commandRule from AssessCommandAuthority to BlueDogRequirementsOperations::protectedControl;
    dependency existingCommandRule from AssessCommandAuthority to BlueDogRequirements::commandIntegrity;
    dependency interventionRule from AssessCommandAuthority to GorgeChallenge::unassistedAttempt;
    dependency currentDispatch from commandAuthority to BlueDogBehavior::Contracts::SailingActuationGate;
    dependency recoveryDispatch from commandAuthority to BlueDogBehavior::Contracts::RecoveryActuationGate;
    doc /* Bind accepted authority into commandApplicable before either existing
     * dispatch gate. Authority acceptance alone cannot enable an actuator, bypass
     * durable disqualification, or establish an achieved safe response. */
}
