package BlueDogPlanningArchitecture {
    private import ScalarValues::*;
    private import BlueDogArchitectureLogical::*;
    doc /* Owner-directed hierarchy for primary sailing in IC-01 and NR-01:
     * optimize a sequence of sailing legs over a receding horizon; delegate
     * local maneuver timing/procedure to tactics; track commands with feedback
     * control. A sailing leg includes close-hauled beats as well as reaches.
     * This decomposition selects responsibilities, not algorithms, numerical
     * rates, operating permissions or demonstrated firmware. */

    enum def ManeuverPhase { idle; preparing; waiting; committed; completing; completed; rejected; interrupted; failed; }
    item def UncertaintyDescription {
        attribute representation : String;
        attribute schemaIdentity : String;
        attribute dataIdentity : String;
        attribute calibrationEvidence : String [0..1];
        doc /* Versioned covariance, ensemble or discrete belief payload. Schema
         * defines variables, units, frames, correlation, ordering and coverage.
         * Absence is unknown uncertainty, never a zero covariance. No numeric
         * probability or confidence calibration is selected by this contract. */
    }
    item def PlanningObservations {
        item context : BlueDogArchitectureInterfaces::ObservationContext;
        attribute observedAt : ISQ::TimeValue;
        attribute valid : Boolean;
        attribute motionSchemaIdentity : String;
        attribute motionDataIdentity : String;
        item uncertainty : UncertaintyDescription [0..1];
        item waves : WaveEncounterEstimate [0..1];
        doc /* Sensor-derived INS motion: position, velocity, attitude, angular
         * rates and heave at declared reference points. Payload schema must bind
         * units/frames, timestamps and estimator validity. Navigation owns this
         * estimate; the hardware/simulation platform supplies observations.
         * Full INS and wave estimation remain unimplemented. */
    }
    item def WaveEncounterEstimate {
        item context : BlueDogArchitectureInterfaces::ObservationContext;
        attribute observedAt : ISQ::TimeValue;
        attribute validThrough : ISQ::TimeValue;
        attribute valid : Boolean;
        attribute predictionSchemaIdentity : String;
        attribute predictionDataIdentity : String;
        item uncertainty : UncertaintyDescription;
        doc /* Short-term encounter prediction from onboard observations, with
         * wave direction, phase/time-of-arrival and vessel response distinguished.
         * Wind sea, swell and crossing seas may require several components.
         * Heave alone is not an observation of incoming wave phase. Missing or
         * stale predictions cannot mean calm water or a favorable tack window.
         * Simulator wave truth/future realization is prohibited as planner input. */
    }
    item def PlanningBelief {
        item context : BlueDogArchitectureInterfaces::ObservationContext;
        item navigation : NavigationEstimate;
        item wind : BlueDogMethod::WindEstimate;
        item motion : PlanningObservations [0..1];
        item uncertainty : UncertaintyDescription [0..1];
        attribute predictionModelIdentity : String;
        attribute forecastDataIdentity : String [0..1];
        attribute validThrough : ISQ::TimeValue;
        doc /* Current state and conditional wind/current/boat predictions.
         * Forecast issue time, horizon, correlated temporal/spatial uncertainty
         * and admitted domain belong to the versioned prediction schema. An
         * estimated-state MDP is an explicit approximation; no perfect state
         * or independent disturbance assumption follows from this item. */
    }
    item def SailingIntent {
        item context : BlueDogArchitectureInterfaces::CommandContext;
        attribute missionIdentity : String;
        attribute courseConfigurationIdentity : String;
        attribute targetGateIdentity : String;
        attribute permittedDomainIdentity : String;
        attribute objectiveIdentity : String;
        doc /* Supervisor supplies current course/gate progress and applicable
         * domain. Objective and risk criterion must be configured before an
         * optimum can be claimed. This intent grants no actuation permission. */
    }
    item def SailingLeg {
        attribute legIdentity : String;
        attribute targetRegionIdentity : String;
        attribute corridorIdentity : String;
        attribute headingReference : String;
        attribute nominalHeading : ISQ::AngularMeasureValue;
        attribute earliestInitiation : ISQ::TimeValue;
        attribute latestInitiation : ISQ::TimeValue;
        attribute completionDeadline : ISQ::TimeValue;
        attribute maximumManeuverEnergy : ISQ::EnergyValue;
        doc /* Corridor/regions resolve to configured geometry with units and
         * datum. Window and budget are plan outputs within authorized limits,
         * not new mission thresholds. Completion and initiation differ. */
    }
    item def ReachPlan {
        item context : BlueDogArchitectureInterfaces::CommandContext;
        attribute planIdentity : String;
        attribute beliefIdentity : String;
        attribute algorithmIdentity : String;
        attribute objectiveIdentity : String;
        item legs : SailingLeg [1..*] ordered;
        doc /* Ordered proposed sequence over a finite moving horizon. Tactics
         * executes only an acknowledged active leg; later legs are predictions.
         * Replan on changed belief, obstruction, reserve, delay or failure.
         * A replacement never silently restarts a committed maneuver. */
    }
    item def ManeuverDirective {
        item context : BlueDogArchitectureInterfaces::CommandContext;
        attribute planIdentity : String;
        attribute legIdentity : String;
        attribute maneuverIdentity : String;
        attribute procedureIdentity : String;
        attribute phase : ManeuverPhase;
        item target : BlueDogMethod::SailingCommand;
        doc /* Tactics owns initiation, preparation, turn/trim progression and
         * completion criteria. Each control target has current authority and
         * expiry. Feedback control may reject an unachievable target; final
         * SailingActuationGate remains authoritative on every command. */
    }
    item def ManeuverFeedback {
        item context : BlueDogArchitectureInterfaces::ObservationContext;
        attribute planIdentity : String;
        attribute legIdentity : String;
        attribute maneuverIdentity : String;
        attribute phase : ManeuverPhase;
        attribute observedAt : ISQ::TimeValue;
        attribute predictedCompletion : ISQ::TimeValue [0..1];
        attribute predictedEnergy : ISQ::EnergyValue [0..1];
        attribute dispositionReason : String;
        attribute replanRequested : Boolean;
        doc /* Acknowledgment, readiness, achieved motion, delay, rejection and
         * failed completion return upstream. Epoch/sequence/identity checks
         * reject delayed feedback for an older plan. Predicted completion is
         * not achieved completion; interruption takes precedence over success. */
    }

    port def ObservationOutput { out item observation : PlanningObservations; }
    port def ObservationInput { in item observation : PlanningObservations; }
    port def BeliefOutput { out item belief : PlanningBelief; }
    port def BeliefInput { in item belief : PlanningBelief; }
    port def IntentOutput { out item intent : SailingIntent; }
    port def IntentInput { in item intent : SailingIntent; }
    port def PlanOutput { out item plan : ReachPlan; }
    port def PlanInput { in item plan : ReachPlan; }
    port def DirectiveOutput { out item directive : ManeuverDirective; }
    port def DirectiveInput { in item directive : ManeuverDirective; }
    port def FeedbackOutput { out item feedback : ManeuverFeedback; }
    port def FeedbackInput { in item feedback : ManeuverFeedback; }

    part def SituationEstimation {
        port navigation : NavigationInput;
        port wind : WindInput;
        port observations : ObservationInput;
        port belief : BeliefOutput;
        doc /* Assemble state uncertainty and observation-conditioned forecasts.
         * Navigation owns INS/wave estimates; wind estimation owns measured
         * apparent wind. Conversion to true wind/current and prediction needs
         * identified frames, vessel motion, estimator models and evidence. */
    }
    part def ReachPlanner {
        port belief : BeliefInput;
        port intent : IntentInput;
        port tracks : TracksInput;
        port boundary : BoundaryInput;
        port reserve : ReserveInput;
        port permissions : PermissionInput;
        port feedback : FeedbackInput;
        port plans : PlanOutput;
        doc /* Optimize a sequence of feasible legs/tacks over a moving horizon.
         * Include maneuver duration/loss/failure, correlated wind/current,
         * traffic, domain and energy constraints. Replanning cadence and horizon
         * are independent of the command-refresh criterion and remain TBD.
         * Bounded solve time, incumbent validity and no-feasible-plan response
         * must be established; no candidate reward can buy mission permission. */
    }
    part def TacticalPlanner {
        port belief : BeliefInput;
        port plans : PlanInput;
        port tracks : TracksInput;
        port boundary : BoundaryInput;
        port reserve : ReserveInput;
        port permissions : PermissionInput;
        port achieved : FeedbackInput;
        port directives : DirectiveOutput;
        port feedback : FeedbackOutput;
        doc /* Select maneuver procedure and initiation within the accepted plan
         * window/corridor. Consider available speed, steering authority, swell
         * encounter and actuator limits; coordinate sail and rudder progression.
         * Waiting consumes room/time/energy. Report infeasibility or delay to
         * reach planning. Missing wave evidence permits only a separately
         * supported conventional maneuver, never wave-timing credit. Existing
         * urgent avoidance/abort precedence cannot wait for a favorable wave. */
    }
    part def FeedbackControl {
        port belief : BeliefInput;
        port directives : DirectiveInput;
        port permissions : PermissionInput;
        port commands : CommandOutput;
        port achieved : FeedbackOutput;
        doc /* Track tactical heading/turn/trim targets against estimated motion;
         * report saturation, tracking failure and observed completion. No claim
         * of physical actuation follows from a request. Independent actuator
         * feedback and rate limits require implementation. */
    }
    dependency missionBasis from ReachPlanner to BlueDogRequirements::navigationAndControl;
    dependency maneuverBasis from TacticalPlanner to BlueDogRequirementsSafety::avoidanceCommandDeadline;
    dependency controlBasis from FeedbackControl to BlueDogRequirementsOperation::steeringCommandCadence;
    dependency permissionBasis from ManeuverDirective to BlueDogBehavior::Contracts::SailingActuationGate;
}
