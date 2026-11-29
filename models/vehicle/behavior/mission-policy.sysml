package BlueDogBehavior {

    package Contracts {
        private import ScalarValues::*;
        private import ISQ::*;
        private import ModelingMetadata::refinement;
        doc /* Partial executable consumer contracts for the current Gorge mission.
         * NASA SE Handbook 4.3.1.2.2 and defense SE Guidebook 2026 section 6.2.3
         * inform end-to-end functions/allocation; SysML 2.0 sections 7.17-7.18
         * govern action semantics. Actual outcomes follow the named requirements.
         * No hardware scheduler, synchronized clock or durable storage is inferred. */

        action def AssessObservationUsability {
            in producerValid : Boolean [1];
            in contextApplicable : Boolean [1];
            in clockEstablished : Boolean [1];
            in observedAt : TimeValue [1];
            in now : TimeValue [1];
            in maximumAge : TimeValue [1];
            out usable : Boolean [1];
            first start;
            then action assess {
                assign usable := BlueDogArchitectureInterfaces::ObservationUsable(
                    producerValid,contextApplicable,clockEstablished,observedAt,now,maximumAge);
            }
            then done;
        }
        action def SailingActuationGate {
            doc /* Evaluate immediately before dispatch against current observations
             * and permission, not only at command creation. Boolean applicability
             * inputs are assessed using the interface contracts; they are not defaults. */
            in commandApplicable : Boolean [1];
            in permissionApplicable : Boolean [1];
            in sailingPermitted : Boolean [1];
            in abortLatched : Boolean [1];
            in qualificationLost : Boolean [1];
            in capsized : Boolean [1];
            in windUsable : Boolean [1];
            in navigationUsable : Boolean [1];
            in requiredSafetyConfirmed : Boolean [1];
            out actuate : Boolean [1];
            first start;
            then action gate {
                assign actuate := commandApplicable and permissionApplicable and sailingPermitted
                    and not abortLatched and not qualificationLost and not capsized
                    and windUsable and navigationUsable and requiredSafetyConfirmed;
            }
            then done;
        }
        action def RecoveryActuationGate {
            doc /* R-101 inhibits motor thrust while qualifying or status unknown.
             * E-138 requires durable disqualification before commanded motor enable.
             * R-102 requires established recovery authorization after restart.
             * Abort is intentionally not a motor inhibit: recovery follows abort. */
            in recoveryRequested : Boolean [1];
            in commandApplicable : Boolean [1];
            in recoveryAuthorized : Boolean [1];
            in qualificationStateKnown : Boolean [1];
            in qualifying : Boolean [1];
            in disqualificationStored : Boolean [1];
            in recoveryPathAvailable : Boolean [1];
            in inhibitActive : Boolean [1];
            out motorEnable : Boolean [1];
            first start;
            then action gate {
                assign motorEnable := recoveryRequested and commandApplicable and recoveryAuthorized
                    and qualificationStateKnown and not qualifying and disqualificationStored
                    and recoveryPathAvailable and not inhibitActive;
            }
            then done;
        }
        action def RestoreQualification {
            doc /* Explicit restart assessment, distinct from constructing a new
             * attempt. E-139/E-145 require nonqualifying fallback for missing or
             * inconsistent persisted state. A live disqualification cannot be erased
             * by restoring an older record. Persistence and the 30 s restoration
             * deadline still need an actual storage/restart implementation. */
            in recordValid : Boolean [1];
            in persistedQualificationLost : Boolean [1];
            in currentQualificationLost : Boolean [1];
            out qualificationLostNext : Boolean [1];
            first start;
            then action restore {
                assign qualificationLostNext := currentQualificationLost or not recordValid or persistedQualificationLost;
            }
            then done;
        }
        action navigationValidation : AssessObservationUsability;
        action sailingGate : SailingActuationGate;
        action recoveryGate : RecoveryActuationGate;
        action restartQualification : RestoreQualification;
        allocate navigationValidation to BlueDogArchitectureLogical::vessel.navigation;
        allocate sailingGate to BlueDogArchitectureLogical::vessel.actuation;
        allocate recoveryGate to BlueDogArchitectureLogical::vessel.recoveryActuation;
        allocate restartQualification to BlueDogArchitectureLogical::vessel.supervision;
        #refinement dependency navigationAssessment from AssessObservationUsability to BlueDogMethod::Scenarios::ValidateNavigation;
        #refinement dependency sailingAssessment from SailingActuationGate to BlueDogMethod::Scenarios::ApplySailingCommand;
        #refinement dependency recoveryAssessment from RecoveryActuationGate to BlueDogMethod::Scenarios::ApplyRecoveryCommand;
        dependency motorInvariant from RecoveryActuationGate to BlueDogRequirementsSurvival::motorQualificationInvariant;
        dependency durableAuthorization from RecoveryActuationGate to BlueDogRequirementsOperation::qualificationPersistence;
        dependency freshAuthorization from RecoveryActuationGate to BlueDogRequirementsSurvival::freshRecoveryCommand;
        dependency restorationPolicy from RestoreQualification to BlueDogRequirementsSurvival::qualificationRestoration;
        dependency unknownFallback from RestoreQualification to BlueDogRequirementsOperation::unknownQualificationFallback;
        metadata issue : ModelingMetadata::Issue {
            text = "B-01: Bind installed message contexts to usability, current permissions and consumer gates; scalar conceptual simulations do not implement serialization. B-02: Demonstrate atomic durable state, acknowledgment ordering, all restriction restoration and restart deadlines on selected hardware. B-03: Resolve controller concurrency, command arbitration, resource ownership and timeout budgets, including abort during capsize/recovery. B-04: Implement and measure estimators, achieved actuation and repeated dynamic recovery; descriptive scenarios do not prove these functions.";
        }
    }

    package MissionLogic {
        private import ScalarValues::*;
        private import ModelingMetadata::refinement;

        doc /* Executable supervisory policy for the conceptual mission simulator.
         * Geometry, sensing observations, heading search and vessel dynamics are supplied
         * by the simulator. These actions do not implement a physical autopilot.
         */
        action def HandleEvent {
            in eventKind : String;
            in qualificationLost : Boolean default = false;
            out directive : String;
            out capsized : Boolean;
            out recoveryPermitted : Boolean;
            out qualificationLostNext : Boolean;
            first start;
            then action classify {
                assign directive :=
                    if eventKind == "operator_intervention" or eventKind == "manual_weather_update" or eventKind == "motor_use" ? "disqualify"
                    else if eventKind == "communications_loss" ? "communications_outage"
                    else if eventKind == "weather_service_loss" ? "retain_forecast"
                    else if eventKind == "wind_sensor_loss" ? "wind_outage"
                    else if eventKind == "navigation_loss" ? "navigation_outage"
                    else if eventKind == "capsize" or eventKind == "unassisted_righting" ? "assess_capsize"
                    else if eventKind == "forecast_invalidated" or eventKind == "sensing_loss" or eventKind == "steering_loss" or eventKind == "power_loss" or eventKind == "safety_capability_loss" or eventKind == "refuge_entry" or eventKind == "grounding" or eventKind == "anchoring" or eventKind == "shore_attachment" ? "abort"
                    else if eventKind == "terminal_failure" ? "stop"
                    else "unsupported";
                assign capsized := eventKind == "capsize";
                assign recoveryPermitted := eventKind == "sensing_loss" or eventKind == "forecast_invalidated" or eventKind == "safety_capability_loss" or eventKind == "capsize";
                assign qualificationLostNext := qualificationLost or directive == "disqualify" or directive == "abort";
            }
            then done;
        }

        action def CapsizeDisposition {
            doc /* Explicit observation contract, not a righting dynamics prediction.
             * Safety must remain available while inverted. Resumption additionally
             * requires observed unassisted upright recovery and restored control.
             * Missing safety evidence fails closed; a prior abort cannot be cleared. */
            in currentlyCapsized : Boolean;
            in uprightRecoveryObserved : Boolean;
            in requiredSafetyConfirmed : Boolean;
            in abortLatched : Boolean;
            in qualificationLost : Boolean default = false;
            out directive : String;
            out qualificationLostNext : Boolean;
            first start;
            then action assess {
                assign directive := if abortLatched or qualificationLost or not requiredSafetyConfirmed ? "abort"
                    else if uprightRecoveryObserved and not currentlyCapsized ? "invalid_observation"
                    else if uprightRecoveryObserved ? "resume"
                    else "await_righting";
                assign qualificationLostNext := qualificationLost or abortLatched or not requiredSafetyConfirmed;
            }
            then done;
        }
        dependency capsizeQualification from CapsizeDisposition to BlueDogRequirementsSurvival::capsizeQualificationRetention;
        #refinement dependency capsizeScenarioPolicy from CapsizeDisposition to BlueDogMethod::Scenarios::AssessCapsizeContinuation;

        action def SupervisoryCycle {
            doc /* A nominal upright cycle assumes valid observations supplied by its caller.
             * Inversion or invalid primary navigation requires explicit confirmation of
             * retained safety capability. Qualification and safety abort are distinct
             * persistent states: intervention ends qualification even without a casualty.
             * The caller supplies geometry and energy assessments; this action owns the
             * response permissions. It does not predict righting or verify hardware. */
            in windValid : Boolean;
            in navigationValid : Boolean default = true;
            in capsized : Boolean default = false;
            in requiredSafetyConfirmed : Boolean;
            in reserveThreatened : Boolean default = false;
            in trafficConflict : Boolean;
            in abortRequested : Boolean;
            in abortLatched : Boolean;
            in qualificationLost : Boolean default = false;
            in communicationsAvailable : Boolean;
            in onboardRecoverySelected : Boolean default = BlueDogConfigurationRecovery::ic01.onboardAutonomous;
            out abortLatchedNext : Boolean;
            out qualificationLostNext : Boolean;
            out sailingPermitted : Boolean;
            out gateScoringPermitted : Boolean;
            out harvestPermitted : Boolean;
            out mode : String;
            out alert : String;
            out onboardRecoveryRequested : Boolean;
            out teamRetrievalRequested : Boolean;
            first start;
            then action chooseMode {
                assign abortLatchedNext := abortLatched or abortRequested or reserveThreatened or not requiredSafetyConfirmed;
                assign qualificationLostNext := qualificationLost or abortLatchedNext;
                assign sailingPermitted := windValid and navigationValid and not capsized and not qualificationLostNext;
                assign gateScoringPermitted := navigationValid and not capsized and not qualificationLostNext;
                assign harvestPermitted := not capsized;
                assign onboardRecoveryRequested := abortLatchedNext and onboardRecoverySelected;
                assign teamRetrievalRequested := abortLatchedNext and not onboardRecoverySelected;
                assign mode := if teamRetrievalRequested ? "await_team_recovery"
                    else if abortLatchedNext ? "abort_recovery"
                    else if qualificationLostNext ? "disqualified"
                    else if capsized ? "capsized_drift"
                    else if not navigationValid ? "navigation_degraded"
                    else if not windValid ? "degraded_drift"
                    else if trafficConflict ? "traffic_avoidance"
                    else "sailing";
                assign alert := if not abortLatchedNext or abortLatched ? "none"
                    else if communicationsAvailable ? "attempt" else "queue";
            }
            then done;
        }

        action def RecoveryAuthority {
            in eventKind : String;
            in ordinaryPermission : Boolean;
            in independentPath : Boolean;
            out permitted : Boolean;
            first start;
            then action chooseAuthority {
                assign permitted := ordinaryPermission or (independentPath and (eventKind == "steering_loss" or eventKind == "power_loss"));
            }
            then done;
        }
        action def FallbackPolicy {
            in recoveryAvailable : Boolean;
            in recoveryPermitted : Boolean;
            out attemptRecovery : Boolean;
            out continueDrift : Boolean;
            first start;
            then action chooseFallback {
                assign attemptRecovery := recoveryAvailable and recoveryPermitted;
                assign continueDrift := not (recoveryAvailable and recoveryPermitted);
            }
            then done;
        }
        dependency fallbackBasis from FallbackPolicy to BlueDogRequirements::autonomousShoreRecovery;

        dependency unassisted from HandleEvent to GorgeChallenge::unassistedAttempt;
        dependency propulsion from HandleEvent to GorgeChallenge::sailingPropulsion;
        dependency safeRecovery from SupervisoryCycle to GorgeChallenge::recoveryMeans;
        dependency normalScenario from SupervisoryCycle to BlueDogMethod::Scenarios::NormalSailing;
        dependency trafficScenario from SupervisoryCycle to BlueDogMethod::Scenarios::TrafficEncounter;
        dependency recoveryScenario from SupervisoryCycle to BlueDogMethod::Scenarios::AbortAndRecover;
        action supervisor : SupervisoryCycle;
        action nr01Supervisor : SupervisoryCycle {
            in :>> onboardRecoverySelected = BlueDogConfigurationRecovery::nr01.onboardAutonomous;
            doc /* NR-01 enters a nonqualifying team-retrieval wait on safety abort.
             * Available safety functions, alert queueing and abort persistence
             * remain active. This is no prediction of station keeping or kayak
             * response: drift and interception require separate analysis. */
        }
        action capsizeDisposition : CapsizeDisposition;
        action recoveryAuthority : RecoveryAuthority;
        action fallback : FallbackPolicy;
        allocate recoveryAuthority to BlueDogArchitectureLogical::vessel.recovery;
        allocate fallback to BlueDogArchitectureLogical::vessel.recovery;
        dependency recoveryAuthorityScenario from RecoveryAuthority to BlueDogMethod::Scenarios::AbortAndRecover;
        dependency fallbackScenario from FallbackPolicy to BlueDogMethod::Scenarios::AbortAndRecover;
        allocate supervisor to BlueDogArchitectureLogical::vessel.supervision;
        allocate capsizeDisposition to BlueDogArchitectureLogical::vessel.supervision;
    }

    package Navigation { doc /* Mission integration policy for supplied Inland pair assessments. Numerical thresholds below are engineering hypotheses, not statutory interpretations or physically validated limits.*/ private import ScalarValues::*; part context;
        analysis def Policy {
            subject encounter default = context;
            out attribute headingToleranceDeg : Real = 2.0;
            out attribute speedToleranceMps : Real = 0.05;
            out attribute substantialTurnDeg : Real = 15.0;
            out attribute bearingUncertaintyDeg : Real = 10.0;
            out attribute clearanceReleaseMultiplier : Real = 2.0;
        }
        analysis def Candidate {
            doc /* Filters a geometrically feasible proposal using the native pair response. Hold-course/speed tolerances and substantial-turn threshold are declared hypotheses. No supported candidate causes a navigation abort, not an inferred lawful emergency departure. Recovery is separately unassessed.*/
            subject encounter default = context;
            in attribute relevant : Boolean;
            in attribute supported : Boolean;
            in attribute candidateClear : Boolean;
            in attribute heldClear : Boolean;
            in attribute holdsCourseSpeed : Boolean;
            in attribute substantialChange : Boolean;
            in attribute missingTrackedDuty : Boolean;
            in attribute response : String;
            out attribute allowed : Boolean = not missingTrackedDuty and (if not relevant ? true else supported and candidateClear and (continuationSupported or (if response == "holdCourseSpeed" ? holdsCourseSpeed else if response == "mayAct" ? holdsCourseSpeed or substantialChange else if response == "keepClear" or response == "shallAct" ? (heldClear and holdsCourseSpeed) or substantialChange else response == "monitor")));
            out attribute completeComplianceEstablished : Boolean = false;
            in attribute continuationSupported : Boolean;
        }
        analysis def Geometry {
            doc /* Geometry-to-assessed-fact hypotheses. Past-and-clear requires an observed opening track beyond twice the protected envelope and no forecast conflict. Track loss never meets this condition. Substantial action here only recognizes a heading change; speed-only maneuvers need a separate validated criterion.*/
            subject encounter default = context;
            in attribute rangeM : Real;
            in attribute closingMps : Real;
            in attribute protectedRadiusM : Real;
            in attribute releaseMultiplier : Real;
            in attribute headingChangeDeg : Real;
            in attribute speedChangeMps : Real;
            in attribute headingToleranceDeg : Real;
            in attribute speedToleranceMps : Real;
            in attribute substantialTurnDeg : Real;
            in attribute heldConflict : Boolean;
            in attribute headingKnown : Boolean;
            in attribute trackAdequate : Boolean;
            out attribute pastAndClear : Boolean = trackAdequate and not heldConflict and closingMps < 0 and rangeM > protectedRadiusM * releaseMultiplier;
            out attribute holdsCourseSpeed : Boolean = headingKnown and headingChangeDeg <= headingToleranceDeg and speedChangeMps <= speedToleranceMps;
            out attribute substantialChange : Boolean = headingKnown and headingChangeDeg >= substantialTurnDeg;
        }
        analysis def Context {
            doc /* This controller integration is restricted to the assessed synthetic clear-visibility, non-channel context. Other contexts require a separate controller implementation, even without observed traffic. This scope gate is not a general legal prohibition.*/
            subject encounter default = context;
            in attribute inlandProfile : String;
            in attribute channelContext : String;
            in attribute restrictedVisibility : String;
            in attribute specialCircumstances : String;
            out attribute supported : Boolean = inlandProfile == "yes" and channelContext == "no" and restrictedVisibility == "no" and specialCircumstances == "no";
        }
    }
}
