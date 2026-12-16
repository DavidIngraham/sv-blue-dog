package BlueDogArchitectureLogical {
    private import BlueDogArchitecture::*;
    private import OOSEM::*;
    private import ScalarValues::*;
    doc /* The onboard functions estimate position and wind, assess traffic and safety, plan sailing commands, decide which operations are allowed, operate the actuators, manage recovery, store records and communicate with shore. Their connections carry observations, permissions, commands and records. The physical architecture assigns these functions to proposed equipment.*/

    #ioEntity item def HeaveEstimate {
        item context : BlueDogArchitectureInterfaces::ObservationContext;
        attribute observedAt : ISQ::TimeValue;
        attribute valid : Boolean;
        attribute referencePoint : String;
        attribute referenceLevel : String;
        attribute displacement : ISQ::LengthValue;
        doc /* Estimated vertical translation, positive upward, of the declared
         * vessel reference point relative to a declared local mean level. This
         * is not GNSS altitude or height above the instantaneous water surface.
         * Reference-level construction, estimator bandwidth, sensor alignment,
         * lever arms, accuracy and freshness limits require configuration and
         * validation. Timestamp identifies the estimated state time. Startup,
         * reset, insufficient observations and loss of convergence must not
         * produce a valid zero-motion estimate. */
    }
    #ioEntity item def NavigationEstimate {
        attribute coordinateReference : String;
        attribute headingReference : String;
        item context : BlueDogArchitectureInterfaces::ObservationContext;
        attribute valid : Boolean;
        attribute observedAt : ISQ::TimeValue;
        attribute latitude : ISQ::AngularMeasureValue;
        attribute longitude : ISQ::AngularMeasureValue;
        attribute heading : ISQ::AngularMeasureValue;
        item heave : HeaveEstimate [0..1];
        doc /* Heave has independent validity and timing. Absent or invalid heave
         * does not imply zero motion and does not alone invalidate horizontal
         * navigation. Consumers needing heave must check its availability and
         * applicability; no new mission-abort condition is implied. */
    }
    #ioEntity item def SafetyObservation {
        attribute valid : ScalarValues::Boolean;
        item context : BlueDogArchitectureInterfaces::ObservationContext;
        attribute capsized : Boolean;
        attribute uprightControlRestored : Boolean;
        attribute requiredSafetyConfirmed : Boolean;
        attribute observedAt : ISQ::TimeValue;
        doc /* Reports whether navigation, traffic assessment, boundary awareness, energy and recovery remain available. A failed primary component may be covered by a working backup. Continued operation after capsize or a switch to backup equipment requires observations confirming that the required functions still work.*/
    }
    #ioEntity item def ReserveAssessment {
        attribute observedAt : ISQ::TimeValue;
        item context : BlueDogArchitectureInterfaces::ObservationContext;
        attribute usableEnergy : ISQ::EnergyValue;
        attribute protectedReserve : ISQ::EnergyValue;
        attribute threatened : Boolean;
        attribute valid : Boolean;
    }
    #ioEntity item def TrafficAssessment {
        item context : BlueDogArchitectureInterfaces::ObservationContext;
        attribute conflict : Boolean;
        attribute valid : Boolean;
        attribute observedAt : ISQ::TimeValue;
    }
    #ioEntity item def BoundaryAssessment {
        attribute observedAt : ISQ::TimeValue;
        item context : BlueDogArchitectureInterfaces::ObservationContext;
        attribute insidePermittedArea : Boolean;
        attribute avoidanceRequired : Boolean;
        attribute valid : Boolean;
        doc /* Evaluated against the configured water domain, exclusions and
         * current navigation observation; this is not a surveyed-site approval. */
    }
    #ioEntity item def TrafficTrack {
        attribute bearingReference : String;
        attribute rangeReference : String;
        attribute headingReference : String;
        item context : BlueDogArchitectureInterfaces::ObservationContext;
        attribute identity : String;
        attribute observedAt : ISQ::TimeValue;
        attribute bearing : ISQ::AngularMeasureValue;
        attribute range : ISQ::LengthValue;
        attribute speed : ISQ::SpeedValue;
        attribute heading : ISQ::AngularMeasureValue;
        attribute valid : Boolean;
        doc /* A tracked contact may come from AIS or non-cooperative sensing.
         * Declared observation validity does not establish detection coverage. */
    }
    #ioEntity item def TrafficObservation {
        attribute valid : ScalarValues::Boolean;
        attribute observedAt : ISQ::TimeValue;
        item context : BlueDogArchitectureInterfaces::ObservationContext;
        item tracks : TrafficTrack [0..*];
        attribute coverageConfirmed : Boolean;
    }
    #ioEntity item def OperationPermission {
        item context : BlueDogArchitectureInterfaces::CommandContext;
        attribute sailingPermitted : Boolean;
        attribute gateScoringPermitted : Boolean;
        attribute harvestPermitted : Boolean;
        attribute abortLatched : Boolean;
        attribute qualificationLost : Boolean;
    }
    #ioEntity item def RecoveryCommand {
        item context : BlueDogArchitectureInterfaces::CommandContext;
        attribute recoveryRequested : Boolean;
        attribute propulsionPermitted : Boolean;
        doc /* Powered recovery follows qualification loss. This command does
         * not assert shore reachability or available independent hardware. */
    }
    #ioEntity item def MissionRecord {
        item context : BlueDogArchitectureInterfaces::ObservationContext;
        attribute eventKind : String;
        attribute observedAt : ISQ::TimeValue;
        attribute qualificationLost : Boolean;
        attribute abortLatched : Boolean;
    }
    port def NavigationOutput { out item estimate : NavigationEstimate; }
    port def NavigationInput { in item estimate : NavigationEstimate; }
    port def WindOutput { out item estimate : BlueDogMethod::WindEstimate; }
    port def WindInput { in item estimate : BlueDogMethod::WindEstimate; }
    port def LinkOutput { out item observation : BlueDogMethod::LinkObservation; }
    port def LinkInput { in item observation : BlueDogMethod::LinkObservation; }
    port def SafetyOutput { out item observation : SafetyObservation; }
    port def SafetyInput { in item observation : SafetyObservation; }
    port def ReserveOutput { out item assessment : ReserveAssessment; }
    port def ReserveInput { in item assessment : ReserveAssessment; }
    port def TrafficOutput { out item assessment : TrafficAssessment; }
    port def TrafficInput { in item assessment : TrafficAssessment; }
    port def BoundaryOutput { out item assessment : BoundaryAssessment; }
    port def BoundaryInput { in item assessment : BoundaryAssessment; }
    port def TracksOutput { out item observation : TrafficObservation; }
    port def TracksInput { in item observation : TrafficObservation; }
    port def PermissionOutput { out item permission : OperationPermission; }
    port def PermissionInput { in item permission : OperationPermission; }
    port def CommandOutput { out item command : BlueDogMethod::SailingCommand; }
    port def CommandInput { in item command : BlueDogMethod::SailingCommand; }
    port def RecordOutput { out item record : MissionRecord; }
    port def RecordInput { in item record : MissionRecord; }
    port def RecoveryOutput { out item command : RecoveryCommand; }
    port def RecoveryInput { in item command : RecoveryCommand; }

    #logical part def NavigationEstimation {
        port navigation : NavigationOutput;
        doc /* Estimate position, attitude and heave from navigation/inertial observations in the shared Rust application. The planning output carries full INS motion and optional onboard wave-encounter estimates with uncertainty. It does not expose simulator truth. Sensor/estimator selection, convergence and incoming-wave observability require evidence; this is not an implemented or qualified estimator.*/
        port planning : BlueDogPlanningArchitecture::ObservationOutput;
    }
    #logical part def WindEstimation { port wind : WindOutput; }
    #logical part def SafetyAssessment { port safety : SafetyOutput; }
    #logical part def EnergyManagement { port reserve : ReserveOutput; }
    #logical part def TrafficObservationService { port tracks : TracksOutput; }
    #logical part def CollisionAssessment {
        port tracks : TracksInput;
        port navigation : NavigationInput;
        port traffic : TrafficOutput;
    }
    #logical part def BoundaryManagement {
        port navigation : NavigationInput;
        port boundary : BoundaryOutput;
    }
    #logical part def MissionSupervision {
        doc /* Supply current mission/gate/domain intent from the configured course and retained progress. Consume planner rejection/failure without treating success as permission or clearing restrictions. Tactical urgency cannot delay existing avoidance/abort response.*/
        port navigation : NavigationInput;
        port wind : WindInput;
        port link : LinkInput;
        port safety : SafetyInput;
        port reserve : ReserveInput;
        port traffic : TrafficInput;
        port boundary : BoundaryInput;
        port permissions : PermissionOutput;
        port events : RecordOutput;
        port intent : BlueDogPlanningArchitecture::IntentOutput;
        port planningFeedback : BlueDogPlanningArchitecture::FeedbackInput;
    }
    #logical part def Guidance {
        doc /* Primary sailing hierarchy: situation estimation, moving-horizon reach planning, tactical maneuver planning and feedback control. Internal exchanges are MCU software contracts, not a task schedule. Candidate algorithms are unselected; the existing supervisor and actuator consumer retain permission authority.*/
        port navigation : NavigationInput;
        port wind : WindInput;
        port boundary : BoundaryInput;
        port permissions : PermissionInput;
        port commands : CommandOutput;
        part situation : BlueDogPlanningArchitecture::SituationEstimation;
        part reachPlanner : BlueDogPlanningArchitecture::ReachPlanner;
        part tacticalPlanner : BlueDogPlanningArchitecture::TacticalPlanner;
        part control : BlueDogPlanningArchitecture::FeedbackControl;
        port observations : BlueDogPlanningArchitecture::ObservationInput;
        port intent : BlueDogPlanningArchitecture::IntentInput;
        port tracks : BlueDogArchitectureLogical::TracksInput;
        port reserve : BlueDogArchitectureLogical::ReserveInput;
        port feedback : BlueDogPlanningArchitecture::FeedbackOutput;
        flow navigationBelief from navigation.estimate to situation.navigation.estimate;
        flow windBelief from wind.estimate to situation.wind.estimate;
        flow motionBelief from observations.observation to situation.observations.observation;
        flow reachBelief from situation.belief.belief to reachPlanner.belief.belief;
        flow tacticalBelief from situation.belief.belief to tacticalPlanner.belief.belief;
        flow controlBelief from situation.belief.belief to control.belief.belief;
        flow missionIntent from intent.intent to reachPlanner.intent.intent;
        flow reachProposal from reachPlanner.plans.plan to tacticalPlanner.plans.plan;
        flow maneuverDirective from tacticalPlanner.directives.directive to control.directives.directive;
        flow achievedMotion from control.achieved.feedback to tacticalPlanner.achieved.feedback;
        flow replanFeedback from tacticalPlanner.feedback.feedback to reachPlanner.feedback.feedback;
        flow supervisorFeedback from tacticalPlanner.feedback.feedback to feedback.feedback;
        flow controlCommands from control.commands.command to commands.command;
        flow reachPlannerTracks from tracks.observation to reachPlanner.tracks.observation;
        flow reachPlannerBoundary from boundary.assessment to reachPlanner.boundary.assessment;
        flow reachPlannerReserve from reserve.assessment to reachPlanner.reserve.assessment;
        flow tacticalPlannerTracks from tracks.observation to tacticalPlanner.tracks.observation;
        flow tacticalPlannerBoundary from boundary.assessment to tacticalPlanner.boundary.assessment;
        flow tacticalPlannerReserve from reserve.assessment to tacticalPlanner.reserve.assessment;
        flow reachPlannerPermissions from permissions.permission to reachPlanner.permissions.permission;
        flow tacticalPlannerPermissions from permissions.permission to tacticalPlanner.permissions.permission;
        flow controlPermissions from permissions.permission to control.permissions.permission;
    }
    #logical part def SailingActuation {
        port commands : CommandInput;
        port permissions : PermissionInput;
    }
    #logical part def RecoveryManagement {
        doc /* Choose and update a reachable shore retrieval route using position, traffic, boundaries, remaining safety functions and available energy. Send permitted propulsion commands to RecoveryActuation. The recovery plan must also account for reaching and staying at a place where the operator can retrieve the boat.*/
        port navigation : NavigationInput;
        port tracks : TracksInput;
        port boundary : BoundaryInput;
        port events : RecordOutput;
        port safety : SafetyInput;
        port reserve : ReserveInput;
        port permissions : PermissionInput;
        port commands : RecoveryOutput;
    }
    #logical part def RecoveryActuation {
        port commands : RecoveryInput;
        doc /* Apply permitted recovery propulsion commands. Tests must measure delivered thrust, operation after capsize, arrival at the retrieval location and the ability to stay there.*/
    }
    #logical part def Recording {
        port events : RecordInput;
        port retained : RecordOutput;
    }
    #logical part def FirmwareMaintenance {
        doc /* Reconcile every installed image, distribute authenticated releases,
         * arbitrate activation, verify running software and retain outcomes.
         * Local target recovery is independent of link and coordinator survival. */
    }
    #logical part def Communications {
        part maintenance : FirmwareMaintenance;
        doc /* Deliver live status in a low-power reporting mode. Serve requested batches from retained records and coordinate firmware delivery and installation with the target. Give live and emergency traffic priority. Transport completion does not authorize activation. */
        port events : RecordInput;
        port retained : RecordInput;
        port status : LinkOutput;
    }
    part def LogicalVessel {
        doc /* Navigation and wind estimates feed guidance. Traffic, boundary, safety and energy assessments feed the supervisor, which grants or withdraws permission to sail or recover. Actuators apply permitted commands. Recovery planning selects a route to shore; recording and communications preserve and report the attempt history.*/
        part navigation : NavigationEstimation;
        part wind : WindEstimation;
        part safety : SafetyAssessment;
        part energy : EnergyManagement;
        part collision : CollisionAssessment;
        part boundary : BoundaryManagement;
        part trafficObservation : TrafficObservationService;
        part supervision : MissionSupervision;
        part guidance : Guidance;
        part actuation : SailingActuation;
        part recovery : RecoveryManagement;
        part recoveryActuation : RecoveryActuation;
        part recording : Recording;
        part communications : Communications;
        flow navigationToSupervisor from navigation.navigation.estimate to supervision.navigation.estimate;
        flow navigationToGuidance from navigation.navigation.estimate to guidance.navigation.estimate;
        flow windToGuidance from wind.wind.estimate to guidance.wind.estimate;
        flow windToSupervisor from wind.wind.estimate to supervision.wind.estimate;
        flow linkToSupervisor from communications.status.observation to supervision.link.observation;
        flow safetyToSupervisor from safety.safety.observation to supervision.safety.observation;
        flow safetyToRecovery from safety.safety.observation to recovery.safety.observation;
        flow reserveToSupervisor from energy.reserve.assessment to supervision.reserve.assessment;
        flow reserveToRecovery from energy.reserve.assessment to recovery.reserve.assessment;
        flow trafficToSupervisor from collision.traffic.assessment to supervision.traffic.assessment;
        flow tracksToCollision from trafficObservation.tracks.observation to collision.tracks.observation;
        flow navigationToCollision from navigation.navigation.estimate to collision.navigation.estimate;
        flow navigationToBoundary from navigation.navigation.estimate to boundary.navigation.estimate;
        flow boundaryToSupervisor from boundary.boundary.assessment to supervision.boundary.assessment;
        flow boundaryToGuidance from boundary.boundary.assessment to guidance.boundary.assessment;
        flow permissionsToGuidance from supervision.permissions.permission to guidance.permissions.permission;
        flow permissionsToActuation from supervision.permissions.permission to actuation.permissions.permission;
        flow permissionsToRecovery from supervision.permissions.permission to recovery.permissions.permission;
        flow sailingCommands from guidance.commands.command to actuation.commands.command;
        flow supervisorRecords from supervision.events.record to recording.events.record;
        flow supervisorTelemetry from supervision.events.record to communications.events.record;
        flow navigationToRecovery from navigation.navigation.estimate to recovery.navigation.estimate;
        flow tracksToRecovery from trafficObservation.tracks.observation to recovery.tracks.observation;
        flow boundaryToRecovery from boundary.boundary.assessment to recovery.boundary.assessment;
        flow recoveryCommands from recovery.commands.command to recoveryActuation.commands.command;
        flow recoveryRecords from recovery.events.record to recording.events.record;
        flow recoveryTelemetry from recovery.events.record to communications.events.record;
        flow retainedRecordsToCommunications from recording.retained.record to communications.retained.record;
        flow planningObservations from navigation.planning.observation to guidance.observations.observation;
        flow planningIntent from supervision.intent.intent to guidance.intent.intent;
        flow planningTracks from trafficObservation.tracks.observation to guidance.tracks.observation;
        flow planningReserve from energy.reserve.assessment to guidance.reserve.assessment;
        flow planningFeedback from guidance.feedback.feedback to supervision.planningFeedback.feedback;
    }
    part vessel : LogicalVessel;
}
