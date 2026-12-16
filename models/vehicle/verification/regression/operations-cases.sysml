package BlueDogRegressionOperations {
    private import ScalarValues::*;
    doc /* Synthetic policy cases exercise the same production actions. Numbers
     * below are deliberately synthetic timing/visibility stimuli, not approved
     * Blue Dog limits, estimator accuracy, or physical retrieval evidence. */
    part def SyntheticPlan :> BlueDogConfigurationOperations::OperatingPlan {
        attribute :>> identifier = "SYNTHETIC-NR-OPERATIONS";
        ref part :>> recovery = BlueDogConfigurationRecovery::nr01;
        attribute :>> limitsEstablished = true;
        attribute :>> minimumVisibilityM = 100;
        attribute :>> maximumObservationAgeS = 5;
        attribute :>> withdrawalMarginS = 10;
        attribute :>> retrievalBoundS = 50;
        attribute :>> supportedExposureS = 100;
        attribute :>> configurationFingerprint = "synthetic-config";
        attribute :>> softwareFingerprint = "synthetic-software";
        attribute :>> evidenceFingerprint = "synthetic-evidence";
        attribute :>> identityEstablished = true;
        attribute :>> entryEvidenceAccepted = true;
        attribute :>> recoveryDemonstrated = true;
        attribute :>> personnelQualified = true;
        attribute :>> securityDemonstrated = true;
        attribute :>> coordinationResolved = true;
        attribute :>> materialChangeReviewed default = true;
    }
    part nrPlan : SyntheticPlan;
    part changedPlan : SyntheticPlan {
        attribute :>> materialChangeReviewed = false;
    }
    part icPlan : BlueDogConfigurationOperations::OperatingPlan {
        attribute :>> identifier = "SYNTHETIC-IC-OPERATIONS";
        ref part :>> recovery = BlueDogConfigurationRecovery::ic01;
        attribute :>> limitsEstablished = nrPlan.limitsEstablished;
        attribute :>> minimumVisibilityM = nrPlan.minimumVisibilityM;
        attribute :>> maximumObservationAgeS = nrPlan.maximumObservationAgeS;
        attribute :>> withdrawalMarginS = nrPlan.withdrawalMarginS;
        attribute :>> retrievalBoundS = nrPlan.retrievalBoundS;
        attribute :>> supportedExposureS = nrPlan.supportedExposureS;
    }
    analysis def Cycle {
        metadata definitionUse : BlueDogRegression::IntendedUse;
        subject plan : BlueDogConfigurationOperations::OperatingPlan default = nrPlan;
        in attribute usable : Boolean default = true;
        in attribute visibilityM : Real default = 200;
        in attribute ageS : Real default = 0;
        in attribute fog : Boolean default = false;
        in attribute forecast : Boolean default = true;
        in attribute resources : Boolean default = true;
        in attribute personnel : Boolean default = true;
        in attribute leadS : Real default = 1000;
        in attribute link : Boolean default = true;
        in attribute safety : Boolean default = true;
        in attribute latched : Boolean default = false;
        first start;
        then action actual : BlueDogBehaviorOperations::OperatingCycle {
            in :>> plan = Cycle::plan;
            in :>> observationsUsable = usable;
            in :>> visibilityLowerBoundM = visibilityM;
            in :>> observationAgeS = ageS;
            in :>> restrictedVisibility = fog;
            in :>> otherLimitsSupported = true;
            in :>> forecastApplicable = forecast;
            in :>> recoveryResourcesAvailable = resources;
            in :>> personnelAvailable = personnel;
            in :>> timeToLimitS = leadS;
            in :>> windValid = true;
            in :>> navigationValid = true;
            in :>> capsized = false;
            in :>> requiredSafetyConfirmed = safety;
            in :>> reserveThreatened = false;
            in :>> trafficConflict = false;
            in :>> abortRequested = false;
            in :>> abortLatched = latched;
            in :>> qualificationLost = latched;
            in :>> communicationsAvailable = link;
        }
        then action restored : BlueDogBehaviorOperations::OperatingCycle {
            in :>> plan = Cycle::plan;
            in :>> observationsUsable = true;
            in :>> visibilityLowerBoundM = 200;
            in :>> observationAgeS = 0;
            in :>> restrictedVisibility = false;
            in :>> otherLimitsSupported = true;
            in :>> forecastApplicable = true;
            in :>> recoveryResourcesAvailable = true;
            in :>> personnelAvailable = true;
            in :>> timeToLimitS = 1000;
            in :>> windValid = true;
            in :>> navigationValid = true;
            in :>> capsized = false;
            in :>> requiredSafetyConfirmed = true;
            in :>> reserveThreatened = false;
            in :>> trafficConflict = false;
            in :>> abortRequested = false;
            in :>> abortLatched = actual.abortLatchedNext;
            in :>> qualificationLost = actual.qualificationLostNext;
            in :>> communicationsAvailable = true;
        }
        then done;
        objective persistence {
            require constraint restorationCannotResume {
                not actual.abortLatchedNext or (restored.abortLatchedNext
                    and restored.qualificationLostNext and not restored.sailingPermitted)
            }
        }
    }
    analysis healthyOutage : Cycle {
        subject = nrPlan;
        in :>> link = false;
        metadata caseUse : BlueDogRegression::IntendedUse;
        metadata regression : BlueDogRegression::Case { purpose = "Loss of contact alone preserves safe autonomous continuation inside a supported operating envelope."; }
        objective policy { require constraint holds { actual.sailingPermitted and not actual.abortLatchedNext } }
    }
    analysis visibilityBoundary : Cycle {
        subject = nrPlan;
        in :>> visibilityM = nrPlan.minimumVisibilityM;
        in :>> ageS = nrPlan.maximumObservationAgeS;
        metadata caseUse : BlueDogRegression::IntendedUse;
        metadata regression : BlueDogRegression::Case { purpose = "Declared visibility and freshness boundaries remain usable when independent withdrawal lead time is sufficient."; }
        objective policy { require constraint holds { actual.sailingPermitted } }
    }
    analysis earlyWithdrawal : Cycle {
        subject = nrPlan;
        in :>> leadS = nrPlan.retrievalBoundS + nrPlan.withdrawalMarginS;
        metadata caseUse : BlueDogRegression::IntendedUse;
        metadata regression : BlueDogRegression::Case { purpose = "At the withdrawal deadline NR-01 requests team retrieval before visibility becomes unusable, without enabling onboard recovery."; }
        objective policy { require constraint holds { actual.abortLatchedNext and actual.teamRetrievalRequested and not actual.onboardRecoveryRequested and not actual.sailingPermitted } }
    }
    analysis observedFogOverridesForecast : Cycle {
        subject = nrPlan;
        in :>> fog = true;
        in :>> link = false;
        metadata caseUse : BlueDogRegression::IntendedUse;
        metadata regression : BlueDogRegression::Case { purpose = "Observed fog defeats a favorable forecast and initiates recovery without contact; the abort alert is queued."; }
        objective policy { require constraint holds { actual.qualificationLostNext and actual.teamRetrievalRequested and actual.alert == "queue" } }
    }
    analysis missingObservation : Cycle {
        subject = nrPlan;
        in :>> usable = false;
        metadata caseUse : BlueDogRegression::IntendedUse;
        metadata regression : BlueDogRegression::Case { purpose = "Missing or unusable local observations cannot be replaced by a favorable weather query."; }
        objective policy { require constraint holds { actual.abortLatchedNext and not actual.sailingPermitted } }
    }
    analysis staleObservation : Cycle {
        subject = nrPlan;
        in :>> ageS = nrPlan.maximumObservationAgeS + 1;
        metadata caseUse : BlueDogRegression::IntendedUse;
        metadata regression : BlueDogRegression::Case { purpose = "Stale visibility observations cannot sustain an admitted envelope."; }
        objective policy { require constraint holds { actual.abortLatchedNext } }
    }
    analysis kayakUnavailable : Cycle {
        subject = nrPlan;
        in :>> resources = false;
        metadata caseUse : BlueDogRegression::IntendedUse;
        metadata regression : BlueDogRegression::Case { purpose = "Loss of the assigned recovery resources invokes contingency instead of silently extending the retrieval wait."; }
        objective policy { require constraint holds { actual.abortLatchedNext and actual.teamRetrievalRequested } }
    }
    analysis operatorCoverageLost : Cycle {
        subject = nrPlan;
        in :>> personnel = false;
        metadata caseUse : BlueDogRegression::IntendedUse;
        metadata regression : BlueDogRegression::Case { purpose = "Lost required personnel coverage prevents continuing a qualifying attempt."; }
        objective policy { require constraint holds { actual.abortLatchedNext } }
    }
    analysis onboardFailureResponse : Cycle {
        subject = icPlan;
        in :>> safety = false;
        in :>> link = false;
        metadata caseUse : BlueDogRegression::IntendedUse;
        metadata regression : BlueDogRegression::Case { purpose = "IC-01 requests its allocated onboard response under combined safety and communications failure."; }
        objective policy { require constraint holds { actual.onboardRecoveryRequested and not actual.teamRetrievalRequested and actual.qualificationLostNext } }
    }
    analysis restoredConditions : Cycle {
        subject = nrPlan;
        in :>> latched = true;
        metadata caseUse : BlueDogRegression::IntendedUse;
        metadata regression : BlueDogRegression::Case { purpose = "Restored visibility, forecast and resources cannot erase an existing abort or resume qualification."; }
        objective policy { require constraint holds { actual.abortLatchedNext and actual.qualificationLostNext and not actual.sailingPermitted } }
    }
    analysis unknownLimits : Cycle {
        subject = BlueDogConfigurationOperations::nr01;
        metadata caseUse : BlueDogRegression::IntendedUse;
        metadata regression : BlueDogRegression::Case { purpose = "Unestablished deployment limits refuse continuation without evaluating unbound numeric thresholds as accepted values."; }
        objective policy { require constraint holds { actual.abortLatchedNext } }
    }
    part commandContext;
    analysis def Command {
        metadata definitionUse : BlueDogRegression::IntendedUse;
        subject context default = commandContext;
        in attribute authentic : Boolean default = true;
        in attribute unused : Boolean default = true;
        in attribute sessionValid : Boolean default = true;
        in attribute exclusive : Boolean default = true;
        in attribute acknowledged : Boolean default = true;
        in attribute age : Real default = 0;
        in attribute overrideSafety : Boolean default = false;
        first start;
        then action actual : BlueDogBehaviorOperations::AssessCommandAuthority {
            in :>> authenticated = authentic;
            in :>> unusedSequence = unused;
            in :>> sessionCurrent = sessionValid;
            in :>> exclusiveAuthority = exclusive;
            in :>> handoverAcknowledged = acknowledged;
            in :>> ageS = age;
            in :>> requestsSafetyOverride = overrideSafety;
            in :>> qualificationLost = false;
        }
        then action dispatch : BlueDogBehavior::Contracts::SailingActuationGate {
            in :>> commandApplicable = actual.accepted;
            in :>> permissionApplicable = true;
            in :>> sailingPermitted = true;
            in :>> abortLatched = false;
            in :>> qualificationLost = actual.qualificationLostNext;
            in :>> capsized = false;
            in :>> windUsable = true;
            in :>> navigationUsable = true;
            in :>> requiredSafetyConfirmed = true;
        }
        then done;
        objective authorityBoundary {
            require constraint rejectedCannotActuate { actual.accepted or not dispatch.actuate }
            require constraint interventionEndsQualification {
                not actual.accepted or (actual.qualificationLostNext and not dispatch.actuate)
            }
        }
    }
    analysis validCommandBoundary : Command {
        subject = commandContext;
        in :>> age = BlueDogRequirementsCommunications::maximumCommandAgeS;
        metadata caseUse : BlueDogRegression::IntendedUse;
        metadata regression : BlueDogRegression::Case { purpose = "A fresh authenticated command at the maximum accepted age can reach downstream safety gates."; }
        objective policy { require constraint holds { actual.accepted } }
    }
    analysis expiredCommand : Command {
        subject = commandContext;
        in :>> age = BlueDogRequirementsCommunications::maximumCommandAgeS + 1;
        metadata caseUse : BlueDogRegression::IntendedUse;
        metadata regression : BlueDogRegression::Case { purpose = "An otherwise valid expired command cannot acquire control."; }
        objective policy { require constraint holds { not actual.accepted } }
    }
    analysis replayedCommand : Command {
        subject = commandContext;
        in :>> unused = false;
        metadata caseUse : BlueDogRegression::IntendedUse;
        metadata regression : BlueDogRegression::Case { purpose = "Replayed commands cannot acquire control after reconnection."; }
        objective policy { require constraint holds { not actual.accepted } }
    }
    analysis conflictingAuthority : Command {
        subject = commandContext;
        in :>> exclusive = false;
        metadata caseUse : BlueDogRegression::IntendedUse;
        metadata regression : BlueDogRegression::Case { purpose = "Conflicting control ownership cannot pass command dispatch assessment."; }
        objective policy { require constraint holds { not actual.accepted } }
    }
    analysis incompleteHandover : Command {
        subject = commandContext;
        in :>> acknowledged = false;
        metadata caseUse : BlueDogRegression::IntendedUse;
        metadata regression : BlueDogRegression::Case { purpose = "An unacknowledged handover cannot transfer command authority."; }
        objective policy { require constraint holds { not actual.accepted } }
    }
    analysis safetyOverride : Command {
        subject = commandContext;
        in :>> overrideSafety = true;
        metadata caseUse : BlueDogRegression::IntendedUse;
        metadata regression : BlueDogRegression::Case { purpose = "An authenticated operator cannot suppress necessary autonomous safety behavior."; }
        objective policy { require constraint holds { not actual.accepted } }
    }
    analysis unauthenticatedCommand : Command {
        subject = commandContext;
        in :>> authentic = false;
        metadata caseUse : BlueDogRegression::IntendedUse;
        metadata regression : BlueDogRegression::Case { purpose = "Unauthenticated control cannot reach actuator or mission-state changes."; }
        objective policy { require constraint holds { not actual.accepted } }
    }
    analysis staleSession : Command {
        subject = commandContext;
        in :>> sessionValid = false;
        metadata caseUse : BlueDogRegression::IntendedUse;
        metadata regression : BlueDogRegression::Case { purpose = "Fresh messages from an obsolete control session cannot regain authority."; }
        objective policy { require constraint holds { not actual.accepted } }
    }
    analysis futureDatedCommand : Command {
        subject = commandContext;
        in :>> age = -1;
        metadata caseUse : BlueDogRegression::IntendedUse;
        metadata regression : BlueDogRegression::Case { purpose = "An inconsistent command clock cannot establish freshness."; }
        objective policy { require constraint holds { not actual.accepted } }
    }
    analysis supportedAdmission : BlueDogAnalysisOperations::Admission {
        subject = nrPlan;
        in :>> personnelAvailable = true;
        in :>> recoveryResourcesAvailable = true;
        in :>> observationsAndForecastSupportMission = true;
        metadata caseUse : BlueDogRegression::IntendedUse;
        metadata regression : BlueDogRegression::Case { purpose = "A synthetic fully supported operating plan permits departure without prescribing onboard recovery."; }
        objective policy { require constraint holds { departurePermitted } }
    }
    analysis changeRequiresReview : BlueDogAnalysisOperations::Admission {
        subject = changedPlan;
        in :>> personnelAvailable = true;
        in :>> recoveryResourcesAvailable = true;
        in :>> observationsAndForecastSupportMission = true;
        metadata caseUse : BlueDogRegression::IntendedUse;
        metadata regression : BlueDogRegression::Case { purpose = "A material configuration change prevents reuse of otherwise complete admission evidence until reviewed."; }
        objective policy { require constraint holds { not departurePermitted } }
    }
}
