package BlueDogCommandBoundary {
    private import ScalarValues::*;
    private import DocumentQueries::*;
    private import BlueDogScienceRequirements::*;
    private import BlueDogScienceUpdates::*;
    doc /* SC-01 command contracts for one recipient. Repeat per vessel for a fleet request.
     * These are logical exchanges. Session credentials and signing material stay at their
     * endpoints. The candidate field installation still requires independent acceptance. */

    item def Intent {
        attribute vesselId : String;
        attribute operation : String;
        attribute arguments : String;
        attribute reviewId : String [0..1];
        doc /* A request to review, then a reference to that review on confirmation.
         * Identity, role, vessel assignment and time come from the station. */
    }
    item def ControllerStatus :> StationRecord {
        attribute redefines schema = "blue.status.v1";
        attribute trial_ended : Boolean [0..1];
        attribute emergency : Boolean [0..1];
        attribute recovery : Boolean [0..1];
        attribute low_energy : Boolean [0..1];
        attribute position_valid : Boolean [0..1];
        doc /* These are fields of the reported payload. trial_ended is the controller's
         * indication that the current sortie ended, independent of any simulator score,
         * clock, run state or physical arrival. Require explicit false for trial_ended,
         * emergency and recovery before movement, valid position, a known current
         * chart, explicit energy state, an empty fault list and applicable capability. */
    }
    item def StatusBinding {
        attribute config_id : String;
        attribute authority_epoch : Integer;
        attribute clock_id : String;
        attribute epoch : Integer;
        attribute source_id : String;
        attribute chart_revision : Integer;
        attribute chart_sha256 : String [0..1];
        attribute level_digest : String [0..1];
        attribute last_seq : Integer;
        doc /* The boot epoch binds authority. Source epoch, clock and configuration
         * identify the observation stream. last_seq precedes the task sequence.
         * Encode absent optional digests as null. Check status freshness separately. */
    }
    item def SignedTask {
        attribute vesselId : String;
        attribute taskId : Integer;
        attribute configuration : String;
        attribute bootEpoch : Integer;
        attribute sequence : Integer;
        attribute issuedUtcS : Integer;
        attribute expiresUtcS : Integer;
        attribute operation : String;
        attribute arguments : String;
        attribute status_binding_sha256 : String [0..1];
        attribute signature : String;
        doc /* Bind immutable bytes to a verified signer. The receiver must establish
         * the mapping from UTC seconds to its clock before applying the command.
         * All motion includes the digest of canonical StatusBinding JSON inside
         * the signed metadata. Hold and Abort use the shorter identity binding. */
    }
    item def StopRequest :> Intent {
        doc /* Focus is not authority. Select hold or abort for this vessel with no
         * extra arguments. Review and confirm on the live operator channel. */
    }
    item def PriorityStop :> SignedTask {
        doc /* The station signs Hold as mode with mode=hold and Abort as abort.
         * Bind vessel, configuration, boot, next sequence and exclusive deadline.
         * The fleet confirmation issues a 25 s task. A direct stop still has to
         * satisfy TaskCurrent. Use the normal delivery path. No movement preview
         * or simulator permission. */
    }
    item def Disposition {
        attribute vesselId : String;
        attribute taskId : Integer [0..1];
        attribute operation : String;
        attribute stage : String;
        attribute outcome : String;
        attribute reason : String [0..1];
        doc /* Identify the affected operation even before any task exists. A station
         * denial, device rejection, delivery receipt and guidance observation represent
         * different stages. No evidence of delivery means pending or unknown. */
    }
    item def PublicObservation {
        attribute vesselId : String;
        attribute acquisitionUtcS : Integer;
        attribute approvedFields : String;
    }
    port def OperatorClient {
        out item request : Intent;
        in item result : Disposition;
        in item report : StationRecord;
    }
    port def CommandService {
        doc /* Enrolled control credential for this vessel. The station signs.
         * Device polling or acknowledgment cannot create work. */
        out item task : SignedTask;
        in item receipt : Disposition;
    }
    port def Producer {
        out item observation : StationRecord;
        doc /* Only enrolled sources for this vessel may upload. The telemetry
         * credential grants neither control delivery nor human privileges. */
    }
    port def Publication { out item projection : PublicObservation; }

    interface def ReviewSession {
        end operatorClient : OperatorClient;
        end station : ~OperatorClient;
        flow requestReview from operatorClient.request to station.request;
        flow showDecision from station.result to operatorClient.result;
        flow showReceived from station.report to operatorClient.report;
    }
    interface def Delivery {
        end station : CommandService;
        end device : ~CommandService;
        flow offerTask from station.task to device.task;
        flow acknowledge from device.receipt to station.receipt;
    }
    interface def ObservationUpload {
        end device : Producer;
        end station : ~Producer;
        flow submit from device.observation to station.observation;
    }
    interface def ReadOnly {
        doc /* Watch accepts no operator session, telemetry upload or commands. */
        end station : Publication;
        end reader : ~Publication;
        flow publish from station.projection to reader.projection;
    }

    part def Station {
        port desk : ~OperatorClient;
        port dispatch : CommandService;
        port telemetry : ~Producer;
        port publicFeed : Publication;
    }
    part def Endpoint {
        port commands : ~CommandService;
        port observations : Producer;
    }
    part def ControlPath {
        doc /* One typed contract across transports. Operator access uses received
         * evidence. The anonymous projection carries no task or authority path. */
        part desk { port client : OperatorClient; }
        part station : Station;
        part craft : Endpoint;
        part reader { port feed : ~Publication; }
        interface intent : ReviewSession connect desk.client to station.desk;
        interface orders : Delivery connect station.dispatch to craft.commands;
        interface records : ObservationUpload connect craft.observations to station.telemetry;
        interface reading : ReadOnly connect station.publicFeed to reader.feed;
    }

    item def Disturbance {
        attribute vesselId : String;
        attribute scenario : String;
        doc /* Conditions, instrument loss and fault stimuli. No local permit. */
    }
    item def TruthFrame {
        attribute vesselId : String;
        attribute simulationTimeS : Real;
        attribute modeledState : String;
    }
    port def Experiment {
        out item conditions : Disturbance;
        in item truth : TruthFrame;
    }
    interface def VirtualEnvironment {
        end instruments : Experiment;
        end plant : ~Experiment;
        flow impose from instruments.conditions to plant.conditions;
        flow inspect from plant.truth to instruments.truth;
    }
    item def DatalinkFrame {
        doc /* Opaque transport bytes. Preserve enrollment, signatures, task identity
         * and frame encoding. Arrival is transport evidence only. */
        attribute octets : Integer [1..*];
    }
    port def RadioEndpoint {
        out item tx : DatalinkFrame;
        in item rx : DatalinkFrame;
    }
    interface def SimulatedHop {
        end endpoint : RadioEndpoint;
        end transport : ~RadioEndpoint;
        flow transmit from endpoint.tx to transport.tx;
        flow receive from transport.rx to endpoint.rx;
    }
    item def DeviceInputs {
        doc /* Local monotonic time, physical device captures and interlock signals
         * in the documented MCU interface units. No recording limit or plant truth. */
        attribute captureUs : Integer;
        attribute samples : Integer [0..*];
    }
    item def DeviceOutputs {
        doc /* Timestamped requests to modeled hardware. Actual response returns
         * through observations, independently of the requested output. */
        attribute issuedUs : Integer;
        attribute values : Integer [0..*];
    }
    port def DeviceHal {
        in item inputs : DeviceInputs;
        out item outputs : DeviceOutputs;
    }
    interface def SimulatedDeviceIo {
        end firmware : DeviceHal;
        end plant : ~DeviceHal;
        flow observe from plant.inputs to firmware.inputs;
        flow actuate from firmware.outputs to plant.outputs;
    }
    item def HeadRequest {
        doc /* UART command 7, normal receiver assignment. Send A5, command and
         * its complement. Only one acquisition may own a pending reply. */
        attribute command : Integer;
    }
    item def HeadReply {
        doc /* Little-endian W1F1 header with sequence, wrapping acquisition
         * microseconds, command echo, status and CRC. Rejection ends after
         * 32 bytes. Valid command 7 adds AC, DB, AD, CB in head axes (m/s),
         * spread and peak (microseconds) and an independent payload CRC.
         * Require current boot and request, both checksums and a timely
         * reply. A missing or invalid reply cannot refresh the wind estimate. */
        attribute octets : Integer [32..60];
    }
    port def WindClient {
        out item request : HeadRequest;
        in item reply : HeadReply;
    }
    interface def WindSerial {
        end controller : WindClient;
        end head : ~WindClient;
        flow trigger from controller.request to head.request;
        flow report from head.reply to controller.reply;
    }
    part def SimulationStation :> Station { port radio : RadioEndpoint; }
    part def VirtualEndpoint :> Endpoint {
        port radio : RadioEndpoint;
        port vesselHal : DeviceHal;
        port windBus : WindClient;
    }
    part def SimulatedPath :> ControlPath {
        doc /* Target architecture. The inherited application exchanges are
         * realized over these independent endpoints. The transport models
         * Cat-M and LoRa delivery without issuing commands or accepting them
         * on behalf of a participant. The plugin controls the experiment. */
        part redefines station : SimulationStation;
        part redefines craft : VirtualEndpoint;
        part plugin { port experiment : Experiment; }
        part simulator {
            port controls : ~Experiment;
            port shoreRadio : ~RadioEndpoint;
            port vesselRadio : ~RadioEndpoint;
            port vesselIo : ~DeviceHal;
            port windIo : ~DeviceHal;
        }
        part windHead {
            doc /* Select the behavioral model, host firmware, emulated MCU
             * or an inhibited hardware fixture per peripheral instance.
             * Firmware and target timing credit are separate. The board
             * owns its HAL and UART reply. W1G is the first such substitution. */
            port hal : DeviceHal;
            port uart : ~WindClient;
        }
        interface experiment : VirtualEnvironment connect plugin.experiment to simulator.controls;
        interface shoreHop : SimulatedHop connect station.radio to simulator.shoreRadio;
        interface vesselHop : SimulatedHop connect craft.radio to simulator.vesselRadio;
        interface flightDevices : SimulatedDeviceIo connect craft.vesselHal to simulator.vesselIo;
        interface windDevices : SimulatedDeviceIo connect windHead.hal to simulator.windIo;
        interface windSerial : WindSerial connect craft.windBus to windHead.uart;
    }

    item def ChartRevision {
        attribute reachId : Integer;
        attribute revision : Integer;
        attribute digest : String;
        attribute approval : String;
    }
    port def ChartPublisher {
        out item approved : ChartRevision;
        in item status : Disposition;
    }
    interface def ChartSession {
        end reviewer : ChartPublisher;
        end navigator : ~ChartPublisher;
        flow provision from reviewer.approved to navigator.approved;
        flow reportRevision from navigator.status to reviewer.status;
    }
    part def Maintenance {
        part manager { port release : UpdateClient; port chart : ChartPublisher; }
        part installedDevice { port intake : ~UpdateClient; port map : ~ChartPublisher; }
        interface charts : ChartSession connect manager.chart to installedDevice.map;
        interface firmware : UpdateSession connect manager.release to installedDevice.intake;
    }
    part field : ControlPath {
        part maintenance : Maintenance;
        doc /* Authenticated hosted station on a local network or in the cloud.
         * Accept only enrolled field identities, never simulation steps or actors. */
    }
    part hostedDemo : SimulatedPath {
        part maintenance : Maintenance;
        doc /* Separate server, accounts and synthetic devices. Exercise updates only
         * against the demonstration's device journal and keys. */
    }
    part browserDemo : SimulatedPath {
        doc /* Session-local synthetic operator, application and virtual devices.
         * No network issuer, field key, live dispatch or update activation. */
    }

    // The parent requirement, scoped obligation and planned procedure remain distinct.
    requirement dispatchAuthority : ShoreAccess :> shoreAccess {
        doc /* For each recipient the station shall require an authenticated operator
         * with that vessel assigned or an authorized administrator. Recheck role,
         * session and anti-forgery protection for protected mutations. Recheck live
         * review, task arguments, object revisions, destination, configuration,
         * boot, sequence and chart basis on confirmation. Replay shall invalidate
         * pending reviews and prohibit dispatch, including stops. Confirmation
         * retries shall never sign a second task. Restrict direct commands to
         * identity-bound Hold or Abort. All other motion needs reviewed dispatch.
         * With ambiguous latest status, bar movement and report it unavailable.
         * Require every tied report to have valid control identity. Only unanimous
         * vessel, configuration and boot preserve eligibility to request a stop.
         * Bind the current station sequence independently of navigation and chart.
         * At any mission phase issue a valid stop ahead of movement previews and
         * queued motion. Invalidate older movement reviews for that recipient and
         * supersede older pending motion without altering delivered history. */
    }
    satisfy dispatchAuthority by BlueDogScience::operations.shoreReview.station.accessService;
    verification reviewDispatch : VerifyShoreAccess {
        objective access { verify BlueDogCommandBoundary::dispatchAuthority; }
        doc /* Compare mixed fleets on both stations. Change one binding between
         * review and confirm. Revoke access, enter replay, expire and retry.
         * Challenge direct movement and scope changes. Interrupt a pending preview
         * and active passage. Attempt to confirm an older movement review, enqueue
         * motion behind a pending stop and replay stale work after reconnection.
         * Verify Abort wins over Hold and other hulls keep their eligible work.
         * Tie report times with matching and conflicting identities, then omit one. */
    }

    requirement localAcceptance : ShoreAccess :> shoreAccess {
        doc /* The vessel shall enforce signed origin, scope, current configuration and
         * boot, sole owner, live clock and unconsumed sequence even for Hold or Abort.
         * Movement also requires the matching signed status binding, an explicit
         * open sortie, current valid state, no inhibit and a reviewed maneuver for
         * this task. Low energy bars discretionary action. Assess a protected return
         * independently. Reconnect shall never renew a queued order. A valid stop
         * shall cancel the passage despite stale or lost navigation, without waiting
         * for movement preview. Hold prevents automatic resumption. Only a new
         * eligible motion review can restart movement. Abort latches inhibition
         * across Hold and restart. Neither stop clears an existing safety latch. */
    }
    satisfy localAcceptance by BlueDogScience::vessel.core.vc1;
    verification rejectReplay : VerifyShoreAccess {
        objective delivery { verify BlueDogCommandBoundary::localAcceptance; }
        doc /* Inject delayed delivery, identity substitution, lost acknowledgment,
         * replay across reboot, competing owners, faults and rejected preview.
         * Verify stop acceptance without fresh position or wind, at low energy
         * and during return. Retry stale steering and Hold after Abort. Verify
         * retained inhibition and no spontaneous restart or passage completion. */
    }

    requirement operatorFeedback : ShoreAccess :> shoreAccess {
        doc /* For the focused vessel keep access to Hold and Abort visible throughout
         * live operation, including loss of navigation or link. For each vessel show
         * the reason for blocked or rejected work at the affected operation.
         * Distinguish motion, heading, loiter, return and stop eligibility. Show
         * offline, queued, superseded, expired or unconfirmed work separately from
         * an authenticated application receipt and observed guidance. Preserve
         * missing and stale indications. A receipt alone cannot establish physical
         * effect. No simulator truth may supply operator evidence. */
    }
    satisfy operatorFeedback by BlueDogScience::operations.shoreReview.station;
    verification explainDecision : VerifyShoreAccess {
        objective indication { verify BlueDogCommandBoundary::operatorFeedback; }
        doc /* Reconcile received age, task and reason against mixed results, late
         * rejection and loss while switching focus and replay. Interrupt a
         * passage, withhold the receipt through expiry and reconnect. Confirm
         * the correct target and no false application, task renewal or restart. */
    }

    requirement virtualReadiness : ShoreAccess :> shoreAccess {
        doc /* In both demonstration configurations a healthy virtual vessel shall
         * accept eligible requests after current local observations and a per-task preview
         * for the current boot, with no client grant. Use the latest status acquisition
         * for the same vessel, configuration and boot. A heartbeat or delivery retry
         * shall not refresh the acquisition clock. Neither simulation controls nor
         * telemetry confer authority. Reject attempts to supply a permit. The browser
         * visitor acts as an operator within this session alone. Isolate
         * virtual identity, keys, journal, time and truth from the field station.
         * A recording cutoff shall stop the harness alone. The vessel receives
         * monotonic time from its device clock and obtains a mission deadline only
         * through an admitted objective or loiter command. On a timed loiter the
         * deadline reserves time for return after dwell. A loiter without a deadline
         * stays active until superseded, stopped or withdrawn by onboard protection.
         * Inject faults through simulated device inputs. The fixture shall not write
         * controller latches, retained records, route intent or operational status. */
    }
    satisfy virtualReadiness by SimulatedPath::craft;
    verification isolateDemo : VerifyShoreAccess {
        objective synthetic { verify BlueDogCommandBoundary::virtualReadiness; }
        doc /* Exercise successful nominal motion and missing, stale, wrong-epoch and
         * inhibited state. Try client permission injection in both demonstration
         * adapters. Refuse simulator entry and synthetic credentials in production.
         * Replay the same configuration, clock, sensor and command sequence with
         * two recording cutoffs. Through the shared interval require identical
         * decisions, estimates, actuator output and reported vessel state.
         * Vary a signed mission deadline independently and exercise rejection.
         * Verify command delivery, containment, interruption and renewed objective.
         * Drop a Hold receipt, retry without another application, interrupt
         * delivery and reconnect. Challenge an expired chart and an insufficient
         * return energy budget. Replay the same acoustic delays through modeled
         * and firmware heads. Record pre-correction rejection separately from
         * downstream motion compensation. No timing credit from host clocks. */
    }

    requirement retainInhibit : GeographicRecovery :> geographicRecovery {
        doc /* If no reviewed maneuver remains, VC1 shall suspend sampling, request
         * retrieval and retain the package, level basis, clearance and decision
         * through restart. Loss of a link does not grant motion. Reconnection,
         * a fresh report or a new epoch alone shall never clear a latched inhibit. */
    }
    satisfy retainInhibit by BlueDogScience::vessel.core.vc1;
    verification restartInhibited : VerifyGeographicRecovery {
        objective recovery { verify BlueDogCommandBoundary::retainInhibit; }
        doc /* Remove required navigation data, then reconnect and restart. Check
         * retained retrieval and no output. An individual task refusal need not
         * cancel a different maneuver that remains reviewed and safe. */
    }

    requirement activationSeparation : FirmwareService :> firmwareService {
        doc /* Activation shall require its own signed, fresh, single-use grant and
         * the local interruption and rollback checks. In the hosted demonstration
         * additionally require Dock and applied Hold in the current boot,
         * with no abort or helm latch. Motion eligibility, transfer and staging grant
         * no activation or trial success. */
    }
    satisfy activationSeparation by BlueDogScience::vessel.core;
    verification challengeActivation : VerifyFirmwareService {
        objective activation { verify BlueDogCommandBoundary::activationSeparation; }
        doc /* Try activation while moving, after a restart and with a stale Hold.
         * Challenge the grant and local supply, then fail trial confirmation. */
    }

    requirement chartSeparation : ChartProvision :> chartProvision {
        doc /* The station shall independently approve the scoped revision. The vessel
         * shall check it before use and require renewed route admission. An upload,
         * command signature or update grant is insufficient. Report installation
         * separately from the revision in use. */
    }
    satisfy chartSeparation by BlueDogScience::operations.shoreReview.station.chartPreparation;
    verification challengeChart : VerifyChartProvision {
        objective chart { verify BlueDogCommandBoundary::chartSeparation; }
        doc /* Substitute a revision, interrupt staging and compare active, installed
         * and retained copies before any new course is authorized. */
    }

    requirement projectionOnly : SciencePublication :> sciencePublication {
        doc /* Only approved fields of accepted valid fixes and credited science
         * shall reach the anonymous view. Keep command details, device health,
         * credentials, private records, audit and simulation truth out of the feed.
         * Field credit and withdrawal require administrator authority. The isolated
         * browser may exercise these actions only on its own synthetic records. */
    }
    satisfy projectionOnly by BlueDogScience::operations.shoreReview.station.publication;
    verification challengeProjection : VerifySciencePublication {
        objective projection { verify BlueDogCommandBoundary::projectionOnly; }
        doc /* Compare public and private data on reconnect, withdrawal and replay.
         * Try telemetry-only credentials for command delivery and anonymous dispatch. */
    }

    // A per-task decision on the vessel. Proof of actor and signature, clock conversion
    // and the local review each occur at their own boundary. No positive default.
    calc def TaskCurrent {
        in issuedUtcS : Integer;
        in expiresUtcS : Integer;
        in nowUtcS : Integer;
        in clockEstablished : Boolean;
        return current : Boolean = clockEstablished and issuedUtcS > 0 and
            issuedUtcS <= nowUtcS and nowUtcS < expiresUtcS and
            expiresUtcS - issuedUtcS <= stationTrial.commandAgeS;
        doc /* This wire profile excludes the expiry instant. Never convert a queued
         * task into a new one on receipt. The limit applies at acceptance, independent
         * of the separately reviewed duration of an autonomous goal. */
    }
    calc def AcceptDelivery {
        in signedForRecipient : Boolean;
        in currentBootAndConfiguration : Boolean;
        in soleOwner : Boolean;
        in clockAndLifetimeValid : Boolean;
        in sequenceUnused : Boolean;
        in holdOrAbort : Boolean;
        in bindingMatches : Boolean;
        in sortieReportedOpen : Boolean;
        in healthyAndCurrent : Boolean;
        in reviewedManeuver : Boolean;
        in inhibitClear : Boolean;
        in lowEnergy : Boolean;
        in protectedReturn : Boolean;
        return accepted : Boolean = signedForRecipient and currentBootAndConfiguration and
            soleOwner and clockAndLifetimeValid and sequenceUnused and
            (holdOrAbort or (bindingMatches and sortieReportedOpen and healthyAndCurrent and
                reviewedManeuver and inhibitClear and
                (not lowEnergy or protectedReturn)));
        doc /* Derive operation class from the verified task. Missing local energy status
         * invalidates healthyAndCurrent. A valid protected return still needs the
         * current route, energy and recovery checks. A refusal grants no new activity. */
    }
    occurrence def PassageInterruption {
        doc /* Delivered branch, per recipient. Issuing the order suppresses older
         * pending motion even if the link fails here. It cannot recall bytes in
         * flight. Missing receipt through expiry means application unconfirmed.
         * A later authenticated receipt is distinct from a fresh controller report.
         * Neither proves that the hull stopped drifting or that rescue arrived. */
        part operatorDesk;
        part station;
        part controller;
        message selectStop of StopRequest from operatorDesk to station;
        then message confirmTarget of StopRequest from operatorDesk to station;
        then message supersedePending from station to station;
        then message deliverFirst of PriorityStop from station to controller;
        then message checkAndCancel from controller to controller;
        then message reportApplication of Disposition from controller to station;
        then message showReceipt of Disposition from station to operatorDesk;
    }

    calc def MayIssueStop {
        in sessionAuthorized : Boolean;
        in vesselAssigned : Boolean;
        in live : Boolean;
        in intentCurrent : Boolean;
        in latestCount : Integer;
        in everyIdentityValid : Boolean;
        in sameVesselConfigBoot : Boolean;
        in nextSequenceBound : Boolean;
        in abortPending : Boolean;
        in abortRequested : Boolean;
        return eligible : Boolean = sessionAuthorized and vesselAssigned and live and
            intentCurrent and latestCount > 0 and everyIdentityValid and sameVesselConfigBoot
            and nextSequenceBound and (not abortPending or abortRequested);
        doc /* Use all authenticated status sources tied at the latest acquisition UTC.
         * Validate each source, clock and ordering context independently. No unique
         * navigation fix is required. intentCurrent includes authorized confirmation
         * or the protected direct stop operation. Scope pending orders to this
         * identity. Issuance cannot bypass onboard AcceptDelivery. */
    }
    calc def SupersedePending {
        in stopIssued : Boolean;
        in sameRecipient : Boolean;
        in olderOutstanding : Boolean;
        in movement : Boolean;
        in pendingHold : Boolean;
        in issuingAbort : Boolean;
        return superseded : Boolean = stopIssued and sameRecipient and olderOutstanding and
            (movement or (pendingHold and issuingAbort));
        doc /* Applies to outstanding movement reviews, previews and undelivered tasks.
         * Abort takes priority over Hold. Preserve receipts and other vessels' work.
         * Expiration, clock recovery and reconnect never revive superseded orders. */
    }
    calc def MovementBlocked {
        in stopPending : Boolean;
        in abortLatched : Boolean;
        in otherInhibit : Boolean;
        in newReviewedMotion : Boolean;
        return blocked : Boolean = stopPending or abortLatched or otherInhibit or not newReviewedMotion;
        doc /* After interruption there is no automatic resume. Application of Abort
         * latches independently of this queue. Application of Hold does not clear a
         * latch. Removing a queue block never grants motion or activates an image. */
    }

    action requestTask;
    action reviewAndSign;
    action receiveCommand;
    action reportOutcome;
    action retainDecision;
    action applyFault;
    allocate requestTask to BlueDogScience::operations.dutyOperator;
    allocate reviewAndSign to BlueDogScience::operations.shoreReview.station.accessService;
    allocate receiveCommand to BlueDogScience::vessel.core.vc1;
    allocate reportOutcome to BlueDogScience::operations.shoreReview.station;
    allocate retainDecision to BlueDogScience::vessel.core.vc1;
    allocate applyFault to hostedDemo.simulator;
    allocate applyFault to browserDemo.simulator;

    action prioritizeStop;
    action cancelPassage;
    allocate prioritizeStop to BlueDogScience::operations.shoreReview.station.accessService;
    allocate cancelPassage to BlueDogScience::vessel.core.vc1;

    dependency interruptionNeed from PassageInterruption to reachAdmission;
    dependency interruptionRequest from PassageInterruption::selectStop to ReviewSession::requestReview;
    dependency interruptionAuthority from PassageInterruption::confirmTarget to dispatchAuthority;
    dependency priorityRule from prioritizeStop to MayIssueStop;
    dependency priorityOrder from prioritizeStop to SupersedePending;
    dependency priorityAction from PassageInterruption::supersedePending to prioritizeStop;
    dependency stopDelivery from PassageInterruption::deliverFirst to Delivery::offerTask;
    dependency localInterruption from PassageInterruption::checkAndCancel to cancelPassage;
    dependency interruptedTask from cancelPassage to localAcceptance;
    dependency localOrdering from cancelPassage to AcceptDelivery;
    dependency interruptedRecovery from cancelPassage to retainInhibit;
    dependency inhibitRestart from receiveCommand to MovementBlocked;
    dependency stopReceipt from PassageInterruption::reportApplication to Delivery::acknowledge;
    dependency interruptionFeedback from PassageInterruption::showReceipt to operatorFeedback;
    dependency verifyPriority from reviewDispatch to PassageInterruption;
    dependency verifyLocalStop from rejectReplay to PassageInterruption;
    dependency verifyReceipt from explainDecision to PassageInterruption;

    dependency operatorIntent from requestTask to ReviewSession::requestReview;
    dependency reviewInput from reviewAndSign to ReviewSession::requestReview;
    dependency roleCheck from reviewAndSign to evaluateAccess;
    dependency reviewRule from reviewAndSign to dispatchAuthority;
    dependency issuedBy from Delivery::offerTask to reviewAndSign;
    dependency consumer from receiveCommand to Delivery::offerTask;
    dependency reportSchema from ControllerStatus to ObservationUpload::submit;
    dependency contextEvidence from StatusBinding to ControllerStatus;
    dependency contextSignature from SignedTask to StatusBinding;
    dependency acceptanceTime from AcceptDelivery to TaskCurrent;
    dependency admission from receiveCommand to AcceptDelivery;
    dependency clockAndOrder from AcceptDelivery to BlueDogArchitectureInterfaces::CommandApplicable;
    dependency statusBasis from reviewAndSign to stationTrial;
    dependency displayPath from ReviewSession::showDecision to reportOutcome;
    dependency localRule from receiveCommand to localAcceptance;
    dependency routeCheck from receiveCommand to BlueDogScience::guardManeuver;
    dependency reserveCheck from receiveCommand to protectedReturn;
    dependency recoveryRule from retainDecision to retainInhibit;
    dependency recoveryBasis from retainDecision to BlueDogScience::guardManeuver;
    dependency outcomeRule from reportOutcome to operatorFeedback;
    dependency deliveredEvidence from reportOutcome to Delivery::acknowledge;
    dependency observedEvidence from reportOutcome to ObservationUpload::submit;
    dependency inspection from applyFault to VirtualEnvironment::impose;
    dependency virtualRule from SimulatedPath to virtualReadiness;
    dependency fieldRole from field to evaluateAccess;
    dependency fieldBasis from field to BlueDogScience::mission;
    dependency offlineExercise from browserDemo to stationTrial;
    dependency hostedExercise from hostedDemo to stationTrial;
    dependency updateRule from activationSeparation to PermitActivation;
    dependency updateEvidence from activationSeparation to ConfirmRunning;
    dependency approvedChart from chartSeparation to approveRelease;
    dependency inUse from chartSeparation to qualifyRevision;
    dependency bulkTraffic from Maintenance to localTransport;
    dependency projection from ReadOnly::publish to exposePublished;
    dependency publicRule from projectionOnly to PermitAutomaticPublication;

    calc def PriorityExchange :> Query {
        Project(source = WhereType(source = OwnedElements(source = Named(qualifiedName = "BlueDogCommandBoundary::PassageInterruption")), type = "FlowUsage", exact = true), columns = (
            Column(name = "Step", path = "name"),
            Column(name = "Source", path = "source"),
            Column(name = "Target", path = "target")))
    }
    calc def Trace :> Query {
        Project(source = WhereType(source = OwnedElements(source = Named(qualifiedName = "BlueDogCommandBoundary")), type = "Dependency", exact = true), columns = (
            Column(name = "Client", path = "client"),
            Column(name = "Supplier", path = "supplier")))
    }
    calc def Clauses :> Query {
        WhereType(source = OwnedElements(source = Named(qualifiedName = "BlueDogCommandBoundary")), type = "RequirementUsage", exact = true)
    }
    calc def Coverage :> Query {
        Project(source = Clauses(), columns = (
            Column(name = "Parent", cell = { in row : SysML::RequirementUsage; RelatedElements(source = row, relationshipKind = "subsetting", direction = "outgoing", maxDepth = 1) }),
            Column(name = "Verification", cell = { in row : SysML::RequirementUsage; RelatedElements(source = row, relationshipKind = "verification", direction = "incoming", maxDepth = 1) }),
            Column(name = "Procedure", cell = { in row : SysML::RequirementUsage; RelatedElements(source = RelatedElements(source = row, relationshipKind = "verification", direction = "incoming", maxDepth = 1), relationshipKind = "typing", direction = "outgoing", maxDepth = 1) }),
            Column(name = "Satisfaction", cell = { in row : SysML::RequirementUsage; RelatedElements(source = row, relationshipKind = "satisfaction", direction = "incoming", maxDepth = 1) })))
    }
    calc def Responsibilities :> Query {
        Project(source = WhereType(source = OwnedElements(source = Named(qualifiedName = "BlueDogCommandBoundary")), type = "ActionUsage", exact = true), columns = (
            Column(name = "Action", path = "name"),
            Column(name = "Allocated", cell = { in row : KerML::Root::Element; RelatedElements(source = row, relationshipKind = "allocation", direction = "outgoing", maxDepth = 1) })))
    }
    calc def Procedures :> Query {
        Project(source = WhereType(source = OwnedElements(source = Named(qualifiedName = "BlueDogCommandBoundary")), type = "VerificationCaseUsage", exact = true), columns = (
            Column(name = "Planned check", path = "documentation")))
    }
    calc def Channels :> Query {
        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogCommandBoundary")), type = "PortUsage", exact = true), columns = (
            Column(name = "Port", path = "name"),
            Column(name = "Contract", cell = { in row : KerML::Root::Element; RelatedElements(source = row, relationshipKind = "typing", direction = "outgoing", maxDepth = 1) }),
            Column(name = "Peer", cell = { in row : KerML::Root::Element; RelatedElements(source = row, relationshipKind = "connection", direction = "outgoing", maxDepth = 1) })))
    }
}
