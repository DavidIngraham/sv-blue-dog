package BlueDogAnalysisRecoveryAllocation {
    private import ScalarValues::*;
    analysis def Response {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::UseIntent {
            category = "Recovery allocation";
            intendedUse = "Execute configuration-specific abort and persistent retrieval response; check responsibility and onboard equipment consistency.";
            domain = "Current NR-01 and IC-01 declared recovery allocations, with available/unavailable communications and capsize.";
            excludedUses = "No demonstrated kayak response, safe interception, autonomous transit, physical recovery or accepted deployment plan.";
            evidenceNeeded = "Configuration-specific recovery procedure and trials; crew/equipment/access and response-time evidence for the team plan.";
        }
        subject recoveryPlan : BlueDogConfigurationRecovery::Allocation;
        in linkAvailable : Boolean default = true;
        in capsized : Boolean default = false;
        out attribute recoveryMode : String = aborted.mode;
        out attribute onboardRecoveryRequested : Boolean = aborted.onboardRecoveryRequested;
        out attribute teamRetrievalRequested : Boolean = aborted.teamRetrievalRequested;
        out attribute alert : String = aborted.alert;
        out attribute reserveWh : Real = recoveryPlan.protectedOnboardReserveWh;
        out attribute physicalEvidenceAccepted : Boolean = recoveryPlan.physicalEvidenceAccepted;
        first start;
        then action aborted : BlueDogBehavior::MissionLogic::SupervisoryCycle {
            in :>> windValid = true;
            in :>> navigationValid = true;
            in :>> capsized = Response::capsized;
            in :>> requiredSafetyConfirmed = false;
            in :>> trafficConflict = false;
            in :>> abortRequested = true;
            in :>> abortLatched = false;
            in :>> communicationsAvailable = linkAvailable;
            in :>> onboardRecoverySelected = recoveryPlan.onboardAutonomous;
        }
        then action restored : BlueDogBehavior::MissionLogic::SupervisoryCycle {
            in :>> windValid = true;
            in :>> navigationValid = true;
            in :>> requiredSafetyConfirmed = true;
            in :>> trafficConflict = false;
            in :>> abortRequested = false;
            in :>> abortLatched = aborted.abortLatchedNext;
            in :>> qualificationLost = aborted.qualificationLostNext;
            in :>> communicationsAvailable = true;
            in :>> onboardRecoverySelected = recoveryPlan.onboardAutonomous;
        }
        then done;
        objective consistentRecoveryResponsibility {
            require constraint meansAssigned { recoveryPlan.onboardAutonomous or recoveryPlan.teamKayak }
            require constraint onboardScope {
                if recoveryPlan.onboardAutonomous ? recoveryPlan.equipment.recoveryOnlyKg > 0
                else recoveryPlan.equipment.recoveryOnlyKg == 0 and not aborted.onboardRecoveryRequested
            }
            require constraint externalResponsibility {
                not aborted.teamRetrievalRequested or recoveryPlan.teamKayak
            }
            require constraint reservePresent { reserveWh > 0 }
            require constraint disqualifiedThroughRetrieval {
                aborted.qualificationLostNext and restored.qualificationLostNext and restored.abortLatchedNext
                and not aborted.sailingPermitted and not restored.sailingPermitted
                and not aborted.gateScoringPermitted and not restored.gateScoringPermitted
            }
        }
    }
    analysis NR01 : Response {
        subject = BlueDogConfigurationRecovery::nr01;
        metadata regression : BlueDogRegression::Case { purpose = "NR-01 retains safety abort and qualification persistence while assigning retrieval to the kayak team and carrying no onboard recovery equipment."; }
    }
    analysis NR01CapsizeOutage : Response {
        subject = BlueDogConfigurationRecovery::nr01;
        in :>> linkAvailable = false;
        in :>> capsized = true;
        metadata regression : BlueDogRegression::Case { purpose = "Capsize and communications loss do not turn NR-01 into an onboard-recovery boat or allow qualification to resume."; }
    }
    analysis IC01 : Response {
        subject = BlueDogConfigurationRecovery::ic01;
        in :>> linkAvailable = false;
        metadata regression : BlueDogRegression::Case { purpose = "IC-01 retains its selected autonomous-recovery response after abort without waiting for contact."; }
    }
    dependency responseRule from Response to GorgeChallenge::reserveAbort;
    dependency persistenceRule from Response to GorgeChallenge::abortPersistence;
    dependency meansRule from Response to GorgeChallenge::recoveryMeans;
    metadata nrUse : BlueDogRegression::IntendedUse about NR01;
    metadata nrOutageUse : BlueDogRegression::IntendedUse about NR01CapsizeOutage;
    metadata icUse : BlueDogRegression::IntendedUse about IC01;
}
