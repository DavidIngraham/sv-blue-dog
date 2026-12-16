package BlueDogRequirementsOperation {
    private import BlueDogRequirements::*;
    private import RequirementDerivation::*;
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    private import GorgeChallenge::*;
    private import BlueDogGoals::*;
    private import ModelingMetadata::refinement;
    requirement def <'E-008'> NavigationAvailability {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The vessel shall maintain valid navigation inputs and reject stale observations. */
        comment conditions /* Campaigns use 1800 scheduled one-second epochs in 30 minutes, with missing/invalid epochs counted as failures. Fault injection is separate. */
    }
    requirement navigationAvailability : NavigationAvailability;
    requirement def <'R-003'> LaunchEnergyAdmission {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /*
         *  The vessel shall inhibit mission start unless a valid usable-energy estimate no older than 1 second strictly exceeds its configuration-specific protected recovery reserve. */
        comment conditions /* Missing, stale or invalid estimates or reserve configuration inhibit start. C-023 governs the selected plan: R-002 onboard recovery or the team-retrieval safety hold. */
        attribute conservativeStartEnergy : EnergyValue;
        attribute protectedReserve : EnergyValue;
        attribute estimateAge : TimeValue;
        attribute estimateValid : Boolean;
        attribute reserveValid : Boolean;
        attribute missionStartEnabled : Boolean;
        attribute admissionEligible : Boolean =
            estimateValid and reserveValid and protectedReserve > 0 [J] and
            estimateAge >= 0 [s] and estimateAge <= 1 [s] and
            conservativeStartEnergy > protectedReserve;
        require constraint launchEnergyGate {
            not missionStartEnabled or admissionEligible
        }
    }
    requirement launchEnergyAdmission : LaunchEnergyAdmission;
    requirement def <'R-004'> ChallengeMotorInhibition {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /*
         *  The vessel shall inhibit motor thrust until it has durably recorded a known nonqualifying status for the attempt. */
        comment conditions /* Exercise qualifying, nonqualifying and unknown qualification states, restart, link loss, power loss during transitions and conflicting/stale commands. Shared qualification persistence applies before enabling intervention. */
    }
    requirement challengeMotorInhibition : ChallengeMotorInhibition;
    #refinement dependency auditDerivation1 from BlueDogRequirementsOperation::navigationAvailability to BlueDogRequirements::navigationAndControl {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-008 specifies a detailed acceptance condition for E-002 within their stated applicability."; }
    }
    dependency auditDerivation2 from launchEnergyAdmission to GorgeChallenge::courseRecoveryReserve {
        metadata rationale : ModelingMetadata::Rationale { text = "The launch gate consumes the reserve for the selected recovery plan. A changed allocation, reserve or validity rule requires admission review; reserve magnitude alone does not define launch behavior."; }
    }
    dependency auditDerivation3 from challengeMotorInhibition to sailingPropulsion {
        metadata rationale : ModelingMetadata::Rationale { text = "The onboard interlock is the selected enforcement of sail-only qualification. The challenge rule governs the attempt outcome without mandating this particular interlock design."; }
    }
    dependency auditDerivation4 from challengeMotorInhibition to unassistedAttempt {
        metadata rationale : ModelingMetadata::Rationale { text = "No-intervention qualification must survive resets and motor-mode transitions."; }
    }
    dependency auditDerivation5 from BlueDogRequirements::commandIntegrity to unassistedAttempt {
        metadata rationale : ModelingMetadata::Rationale { text = "Accepted external control changes the attempt qualification; communications alone does not supply this rule."; }
    }
    dependency auditDerivation6 from BlueDogRequirements::commandIntegrity to emergencyIntervention {
        metadata rationale : ModelingMetadata::Rationale { text = "The emergency control channel needs authenticated, fresh commands and persistent qualification changes."; }
    }
    #refinement dependency auditDerivation10 from BlueDogRequirementsEnvironment::freshwaterExposure to BlueDogRequirementsEnvironment::gorgeEnvironment {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "N-041 specifies a detailed acceptance condition for N-010 within their stated applicability."; }
    }
    #refinement dependency auditDerivation11 from BlueDogRequirementsEnvironment::saltwaterExposure to BlueDogRequirementsEnvironment::oceanEnvironment {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "N-042 specifies a detailed acceptance condition for N-020 within their stated applicability."; }
    }
    #refinement dependency auditDerivation12 from BlueDogRequirementsEnvironment::submergedWeedPassage to BlueDogRequirementsEnvironment::gorgeEnvironment {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "N-053 specifies a detailed acceptance condition for N-010 within their stated applicability."; }
    }
    #refinement dependency auditDerivation13 from BlueDogRequirementsEnvironment::weedSnagShedding to BlueDogRequirementsEnvironment::gorgeEnvironment {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "N-054 specifies a detailed acceptance condition for N-010 within their stated applicability."; }
    }

    // Independently verifiable acceptance leaves.
    requirement def <'E-101'> EnergyEstimateCadence {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The vessel shall refresh usable battery-energy estimates at least once per second. */
        comment conditions /*
         *  Apply the E-001 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-101 continue to govern. */
    }
    requirement energyEstimateCadence : EnergyEstimateCadence;
    #refinement dependency decomposeEnergyEstimateCadence from BlueDogRequirementsOperation::energyEstimateCadence to BlueDogRequirements::energyAwareness {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-101 specifies a detailed acceptance condition for E-001 within their stated applicability."; }
    }

    requirement def <'E-102'> ReserveEstimateCadence {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The vessel shall refresh protected recovery-reserve estimates at least once per second. */
        comment conditions /*
         *  Apply the E-001 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-102 continue to govern. */
    }
    requirement reserveEstimateCadence : ReserveEstimateCadence;
    #refinement dependency decomposeReserveEstimateCadence from BlueDogRequirementsOperation::reserveEstimateCadence to BlueDogRequirements::energyAwareness {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-102 specifies a detailed acceptance condition for E-001 within their stated applicability."; }
    }

    requirement def <'E-103'> EnergyEstimateAccuracy {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /*
         *  Across the operating battery-temperature range, the absolute difference between estimated usable energy and calibrated charge/discharge integration shall not exceed 10 percent of measured usable full-charge energy. */
        comment conditions /*
         *  Apply the E-001 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-103 continue to govern. */
    }
    requirement energyEstimateAccuracy : EnergyEstimateAccuracy;
    #refinement dependency decomposeEnergyEstimateAccuracy from BlueDogRequirementsOperation::energyEstimateAccuracy to BlueDogRequirements::energyAwareness {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-103 specifies a detailed acceptance condition for E-001 within their stated applicability."; }
    }

    requirement def <'E-104'> ConservativeEnergyEstimate {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The usable-energy input to admission and low-energy decisions shall equal estimated usable energy minus the EnergyEstimateAccuracy error allowance. */
        comment conditions /*
         *  Apply the E-001 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-104 continue to govern. */
    }
    requirement conservativeEnergyEstimate : ConservativeEnergyEstimate;
    #refinement dependency decomposeConservativeEnergyEstimate from BlueDogRequirementsOperation::conservativeEnergyEstimate to BlueDogRequirements::energyAwareness {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-104 specifies a detailed acceptance condition for E-001 within their stated applicability."; }
    }

    requirement def <'E-105'> GuidanceUpdateCadence {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /*
         *  During operational qualification, mission guidance shall refresh its guidance output at intervals no greater than 1 second. */
        comment observationBoundary /*
         *  Observe refresh at the guidance output consumed by control, or at the actuator command input, respectively. Repeated values count as a refresh; changed values and achieved physical motion are not required by this cadence criterion. */
        comment conditions /*
         *  Apply the E-002 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-105 continue to govern. */
    }
    requirement guidanceUpdateCadence : GuidanceUpdateCadence;
    #refinement dependency decomposeGuidanceUpdateCadence from BlueDogRequirementsOperation::guidanceUpdateCadence to BlueDogRequirements::navigationAndControl {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-105 specifies a detailed acceptance condition for E-002 within their stated applicability."; }
    }

    requirement def <'E-106'> SailCommandCadence {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /*
         *  During operational qualification, sail control shall refresh the commanded sail position at intervals no greater than 1 second. */
        comment observationBoundary /*
         *  Observe refresh at the guidance output consumed by control, or at the actuator command input, respectively. Repeated values count as a refresh; changed values and achieved physical motion are not required by this cadence criterion. */
        comment conditions /*
         *  Apply the E-002 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-106 continue to govern. */
    }
    requirement sailCommandCadence : SailCommandCadence;
    #refinement dependency decomposeSailCommandCadence from BlueDogRequirementsOperation::sailCommandCadence to BlueDogRequirements::navigationAndControl {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-106 specifies a detailed acceptance condition for E-002 within their stated applicability."; }
    }

    requirement def <'E-107'> SteeringCommandCadence {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /*
         *  During operational qualification, steering control shall refresh the commanded steering position at intervals no greater than 1 second. */
        comment observationBoundary /*
         *  Observe refresh at the guidance output consumed by control, or at the actuator command input, respectively. Repeated values count as a refresh; changed values and achieved physical motion are not required by this cadence criterion. */
        comment conditions /*
         *  Apply the E-002 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-107 continue to govern. */
    }
    requirement steeringCommandCadence : SteeringCommandCadence;
    #refinement dependency decomposeSteeringCommandCadence from BlueDogRequirementsOperation::steeringCommandCadence to BlueDogRequirements::navigationAndControl {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-107 specifies a detailed acceptance condition for E-002 within their stated applicability."; }
    }

    requirement def <'E-108'> PositionAccuracy {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* At every epoch in the common E-002 acceptance set, valid position error shall be at most 10 m against an independent reference. */
        comment conditions /*
         *  Apply the E-002 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-108 continue to govern. */
    }
    requirement positionAccuracy : PositionAccuracy;
    #refinement dependency decomposePositionAccuracy from BlueDogRequirementsOperation::positionAccuracy to BlueDogRequirements::navigationAndControl {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-108 specifies a detailed acceptance condition for E-002 within their stated applicability."; }
    }

    requirement def <'E-109'> HeadingAccuracy {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* At every epoch in the common E-002 acceptance set, valid heading error shall be at most 10 degrees against an independent reference. */
        comment conditions /*
         *  Apply the E-002 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-109 continue to govern. */
    }
    requirement headingAccuracy : HeadingAccuracy;
    #refinement dependency decomposeHeadingAccuracy from BlueDogRequirementsOperation::headingAccuracy to BlueDogRequirements::navigationAndControl {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-109 specifies a detailed acceptance condition for E-002 within their stated applicability."; }
    }

    requirement def <'E-110'> RestartDeadline {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* After a watchdog reset under E-003 preconditions, the vessel shall restore mode-appropriate autonomous control within 30 seconds. */
        attribute measuredRestartTime : TimeValue;
        require constraint restartDeadline {
            measuredRestartTime >= 0 [s] and measuredRestartTime <= 30 [s]
        }
        comment conditions /*
         *  Apply the E-003 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-110 continue to govern. */
    }
    requirement restartDeadline : RestartDeadline;
    #refinement dependency decomposeRestartDeadline from BlueDogRequirementsOperation::restartDeadline to BlueDogRequirements::resetRecovery {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-110 specifies a detailed acceptance condition for E-003 within their stated applicability."; }
    }

    requirement def <'E-111'> MissionStateRestoration {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* Within 30 seconds after a watchdog reset under E-003 preconditions, the restored mission-mode record shall equal the last persisted mode. */
        comment conditions /* Restoring recorded mission intent does not command that operating mode. Current safety, capsize, energy, recovery and isolation restrictions govern actual operation under E-113 and N-035. */
    }
    requirement missionStateRestoration : MissionStateRestoration;
    #refinement dependency decomposeMissionStateRestoration from BlueDogRequirementsOperation::missionStateRestoration to BlueDogRequirements::resetRecovery {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-111 specifies a detailed acceptance condition for E-003 within their stated applicability."; }
    }

    requirement def <'E-112'> GateProgressRestoration {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* Within 30 seconds after a watchdog reset under E-003 preconditions, restored gate progress shall equal the last persisted gate progress. */
        comment conditions /*
         *  Apply the E-003 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-112 continue to govern. */
    }
    requirement gateProgressRestoration : GateProgressRestoration;
    #refinement dependency decomposeGateProgressRestoration from BlueDogRequirementsOperation::gateProgressRestoration to BlueDogRequirements::resetRecovery {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-112 specifies a detailed acceptance condition for E-003 within their stated applicability."; }
    }

    requirement def <'E-113'> ResetRestrictionPreservation {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* After watchdog reset, each active survival, low-energy, recovery and isolation restriction shall remain effective until its own release condition is met. */
        comment conditions /*
         *  Apply the E-003 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-113 continue to govern. */
    }
    requirement resetRestrictionPreservation : ResetRestrictionPreservation;

    #derivation connection decomposeResetRestrictionPreservation {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "This leaf isolates one acceptance outcome of E-003; the parent supplies shared verification conditions."; }
        end #original source ::> resetRecovery;
        end #derive target ::> resetRestrictionPreservation;
    }

    requirement def <'E-164'> BrownoutRecovery {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The vessel shall inhibit loads affected by undervoltage until the affected supply has independently qualified for staged restart. */
        comment conditions /* Trip on loss of valid protection, weakest cell or load rail reaching its falling threshold, or hardware fault. Require distinct higher release thresholds under load, continuous valid dwell and bounded retries. Preserve isolation and fault records through reset. Qualify banks independently. Voltage recovery cannot clear reserve, abort, motor or ownership restrictions. No suspension of required services is authorized. */
    }
    requirement brownoutRecovery : BrownoutRecovery;
    #refinement dependency detailBrownoutRecovery from BlueDogRequirementsOperation::brownoutRecovery to BlueDogRequirements::lowEnergyRecovery {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "Proposed system condition for battery service and power continuity. Verify on both installed bank configurations."; }
    }

    requirement def <'E-114'> LowEnergyEntry {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* When conservative usable energy reaches or falls below protected reserve, the vessel shall set the low-energy flag within 5 seconds. */
        comment conditions /*
         *  Apply the E-004 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-114 continue to govern. */
    }
    requirement lowEnergyEntry : LowEnergyEntry;
    #refinement dependency decomposeLowEnergyEntry from BlueDogRequirementsOperation::lowEnergyEntry to BlueDogRequirements::lowEnergyRecovery {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-114 specifies a detailed acceptance condition for E-004 within their stated applicability."; }
    }

    requirement def <'E-115'> LowEnergyPayloadInhibition {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* While the low-energy flag is set, the optional observation payload shall be disabled. */
        comment conditions /*
         *  Apply the E-004 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-115 continue to govern. */
    }
    requirement lowEnergyPayloadInhibition : LowEnergyPayloadInhibition;
    #refinement dependency decomposeLowEnergyPayloadInhibition from BlueDogRequirementsOperation::lowEnergyPayloadInhibition to BlueDogRequirements::lowEnergyRecovery {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-115 specifies a detailed acceptance condition for E-004 within their stated applicability."; }
    }

    requirement def <'E-116'> LowEnergyNavigationContinuity {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* While the low-energy flag is set, autonomous navigation shall remain active. */
        comment conditions /*
         *  Apply the E-004 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-116 continue to govern. */
    }
    requirement lowEnergyNavigationContinuity : LowEnergyNavigationContinuity;
    #refinement dependency decomposeLowEnergyNavigationContinuity from BlueDogRequirementsOperation::lowEnergyNavigationContinuity to BlueDogRequirements::lowEnergyRecovery {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-116 specifies a detailed acceptance condition for E-004 within their stated applicability."; }
    }

    requirement def <'E-117'> LowEnergyCollisionContinuity {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* While the low-energy flag is set, collision-response behavior shall remain active. */
        comment conditions /*
         *  Apply the E-004 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-117 continue to govern. */
    }
    requirement lowEnergyCollisionContinuity : LowEnergyCollisionContinuity;
    #refinement dependency decomposeLowEnergyCollisionContinuity from BlueDogRequirementsOperation::lowEnergyCollisionContinuity to BlueDogRequirements::lowEnergyRecovery {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-117 specifies a detailed acceptance condition for E-004 within their stated applicability."; }
    }

    requirement def <'E-118'> LowEnergyExit {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* After conservative usable energy exceeds 1.2 times protected reserve for 10 continuous minutes, the vessel shall clear the low-energy flag independently of survival/recovery flags. */
        comment conditions /*
         *  Apply the E-004 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-118 continue to govern. */
    }
    requirement lowEnergyExit : LowEnergyExit;
    #refinement dependency decomposeLowEnergyExit from BlueDogRequirementsOperation::lowEnergyExit to BlueDogRequirements::lowEnergyRecovery {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-118 specifies a detailed acceptance condition for E-004 within their stated applicability."; }
    }

    requirement def <'E-119'> PayloadRestartPermission {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* Payload operation shall remain inhibited whenever a low-energy, survival or recovery restriction is active. */
        comment conditions /*
         *  Apply the E-004 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-119 continue to govern. */
    }
    requirement payloadRestartPermission : PayloadRestartPermission;
    #refinement dependency decomposePayloadRestartPermission from BlueDogRequirementsOperation::payloadRestartPermission to BlueDogRequirements::lowEnergyRecovery {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-119 specifies a detailed acceptance condition for E-004 within their stated applicability."; }
    }

    requirement def <'E-120'> TelemetryDeliveryCadence {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* With a functioning link, current position, operating mode and health telemetry delivery intervals shall not exceed 30 seconds. */
        comment conditions /*
         *  Apply the E-005 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-120 continue to govern. */
    }
    requirement telemetryDeliveryCadence : TelemetryDeliveryCadence;

    #derivation connection decomposeTelemetryDeliveryCadence {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "This leaf isolates one acceptance outcome of E-005; the parent supplies shared verification conditions."; }
        end #original source ::> communications;
        end #derive target ::> telemetryDeliveryCadence;
    }

    requirement def <'E-121'> OutageAutonomy {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* Through a 24-hour telemetry-link outage, autonomous mission control shall continue without operator intervention. */
        comment conditions /*
         *  Apply the E-005 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-121 continue to govern. */
    }
    requirement outageAutonomy : OutageAutonomy;
    #refinement dependency decomposeOutageAutonomy from BlueDogRequirementsOperation::outageAutonomy to BlueDogRequirements::communications {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-121 specifies a detailed acceptance condition for E-005 within their stated applicability."; }
    }

    requirement def <'E-122'> ReconnectCurrentRecord {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* After link restoration, a current telemetry record shall arrive within the active TelemetryDeliveryCadence interval. */
        comment conditions /*
         *  Apply the E-005 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-122 continue to govern. */
    }
    requirement reconnectCurrentRecord : ReconnectCurrentRecord;
    #refinement dependency decomposeReconnectCurrentRecord from BlueDogRequirementsOperation::reconnectCurrentRecord to BlueDogRequirements::communications {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-122 specifies a detailed acceptance condition for E-005 within their stated applicability."; }
    }

    requirement def <'E-123'> BacklogOrdering {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* After reconnection, retained backlog records shall be transmitted in ascending acquisition sequence order. */
        comment conditions /*
         *  Apply the E-005 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-123 continue to govern. */
    }
    requirement backlogOrdering : BacklogOrdering;
    #refinement dependency decomposeBacklogOrdering from BlueDogRequirementsOperation::backlogOrdering to BlueDogRequirements::communications {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-123 specifies a detailed acceptance condition for E-005 within their stated applicability."; }
    }

    requirement def <'E-124'> BacklogCurrentPriority {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* During backlog transfer, current telemetry shall continue to meet TelemetryDeliveryCadence. */
        comment conditions /*
         *  Apply the E-005 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-124 continue to govern. */
    }
    requirement backlogCurrentPriority : BacklogCurrentPriority;

    #derivation connection decomposeBacklogCurrentPriority {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "This leaf isolates one acceptance outcome of E-005; the parent supplies shared verification conditions."; }
        end #original source ::> communications;
        end #derive target ::> backlogCurrentPriority;
    }

    requirement def <'E-153'> LowPowerTelemetry {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The vessel shall provide a low-power LTE telemetry mode that consumes less mean communications input power than continuous active LTE operation for the same delivered telemetry workload. */
        comment conditions /* Compare matched coverage, payloads, delivery deadlines and duration at the vessel bus, including host wake, conversion, paging, retries and network tail. E-120 and applicable emergency reporting remain in force. No sleep strategy or absolute wattage is selected. */
    }
    requirement lowPowerTelemetry : LowPowerTelemetry;
    dependency lowPowerTelemetryContext from lowPowerTelemetry to BlueDogRequirements::communications {
        metadata rationale : ModelingMetadata::Rationale { text = "Owner LTE service request, 15 December 2026. E-005 supplies the shared communication context. This additional vehicle capability is not a challenge technology mandate."; }
    }
    requirement def <'E-154'> BatchLogDownload {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The vessel shall deliver a shore-requested batch of retained log records over LTE with the selected records intact at the shore endpoint. */
        comment conditions /* Use a bounded acquisition sequence range from the retained journal. Compare identities, contents and completeness against the source after interruption and reconnection. Export leaves the onboard records intact and preserves E-123 backlog ordering. */
    }
    requirement batchLogDownload : BatchLogDownload;
    dependency batchLogDownloadContext from batchLogDownload to BlueDogRequirements::communications {
        metadata rationale : ModelingMetadata::Rationale { text = "Owner LTE service request, 15 December 2026. E-005 supplies the shared communication context. This additional vehicle capability is not a challenge technology mandate."; }
    }
    requirement def <'E-155'> OverAirFirmwareUpdate {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The vessel shall support end-to-end installation over LTE of an authorized replacement for all project firmware and each vendor image with manufacturer-supported field updates on installed devices without physical intervention. */
        comment conditions /* Demonstrate transfer, staging, installation and reporting of the running version in an authorized maintenance test. Delivery alone confers no activation authority. Include applications, programmable logic images, modem and peripheral firmware, bootloaders, vendor code and recovery images, including each redundant and optional unit when installed. Exclude only vendor firmware documented as having no field update mechanism for the fitted revision. A supported local update still requires vessel OTA integration. Operational activation conditions remain open. No exception to external control or qualification rules is granted. */
    }
    requirement overAirFirmwareUpdate : OverAirFirmwareUpdate;
    dependency overAirFirmwareUpdateContext from overAirFirmwareUpdate to BlueDogRequirements::communications {
        metadata rationale : ModelingMetadata::Rationale { text = "Owner LTE service request, 15 December 2026. E-005 supplies the shared communication context. This additional vehicle capability is not a challenge technology mandate."; }
    }
    requirement def <'E-156'> BulkTransferPriority {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The vessel shall preserve applicable live telemetry and command deadlines during batch log downloads and over-the-air firmware transfers. */
        comment conditions /* Exercise simultaneous requests, link interruption, return to service and low energy. Check current delivery, command handling and acknowledgement against E-120, E-122, C-208 through C-210 and applicable safety allocations. Bulk traffic may pause. */
    }
    requirement bulkTransferPriority : BulkTransferPriority;
    dependency bulkTransferPriorityContext from bulkTransferPriority to BlueDogRequirements::communications {
        metadata rationale : ModelingMetadata::Rationale { text = "Owner LTE service request, 15 December 2026. E-005 supplies the shared communication context. This additional vehicle capability is not a challenge technology mandate."; }
    }
    requirement def <'E-157'> FirmwareInventory {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The vessel shall report an inventory of every installed firmware image to the authorized shore endpoint. */
        comment conditions /* Reconcile serial number, hardware revision, role, image, version, digest or authenticated vendor identity, boot slot, update route and recovery capability with the as-built configuration after installation, replacement and reboot. Include each replica, boot stage, programmable peripheral and vendor image. Record unsupported supplier firmware by device revision and evidence of nonapplicability. Unknown support remains unresolved. No remote readback of an exempt image is required. */
    }
    requirement firmwareInventory : FirmwareInventory;
    #refinement dependency detailFirmwareInventory from firmwareInventory to overAirFirmwareUpdate {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "Proposed assurance condition for the owner requirement to update project and field-updatable vendor firmware remotely. Apply per installed configuration and release set."; }
    }
    requirement def <'E-158'> FirmwareAdmission {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* Each update endpoint shall reject any image lacking authenticated authorization for its exact device, hardware revision, present software baseline and release set. */
        comment conditions /* Reject corruption, untrusted signatures, incompatible dependencies, replay, wrong target and unauthorized downgrade. Bind the complete byte count, content digest, signer and version floor to the manifest. Only an explicitly authorized recovery image may be restored. */
    }
    requirement firmwareAdmission : FirmwareAdmission;
    #refinement dependency detailFirmwareAdmission from firmwareAdmission to overAirFirmwareUpdate {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "Proposed assurance condition for the owner requirement to update project and field-updatable vendor firmware remotely. Apply per installed configuration and release set."; }
    }
    requirement def <'E-159'> InterruptedStaging {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* After interrupted delivery the updater shall resume from durable verified content for the same target and campaign without changing the running image. */
        comment conditions /* Disconnect at each chunk boundary and interrupt a write. Reject gaps and mismatched duplicates. A changed manifest invalidates partial content. Exercise storage exhaustion and fresh inventory after a reset. */
    }
    requirement interruptedStaging : InterruptedStaging;
    #refinement dependency detailInterruptedStaging from interruptedStaging to overAirFirmwareUpdate {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "Proposed assurance condition for the owner requirement to update project and field-updatable vendor firmware remotely. Apply per installed configuration and release set."; }
    }
    requirement def <'E-160'> ActivationAuthority {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The vessel shall inhibit firmware activation unless the identified target has fresh authorization and the current operating state permits its interruption. */
        comment conditions /* Exercise loss of authority, stale observations, changing energy reserve, supply lockout, battery isolation, unavailable recovery and conflicting controllers immediately before activation. Preserve qualification, abort, watchdog, independent output inhibition and emergency control obligations. Download authority alone is insufficient. */
    }
    requirement activationAuthority : ActivationAuthority;
    #refinement dependency detailActivationAuthority from activationAuthority to overAirFirmwareUpdate {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "Proposed assurance condition for the owner requirement to update project and field-updatable vendor firmware remotely. Apply per installed configuration and release set."; }
    }
    requirement def <'E-161'> AutonomousFirmwareRecovery {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* After a failed installation or unconfirmed trial boot the target shall restore a known working authorized image without shore intervention. */
        comment conditions /* Inject loss of power during erase, installation, boot selection and confirmation. Test failed health checks and loss of LTE, gateway or update coordinator. Restore independently of the failed software, including for updates to boot and recovery code. Preserve the journal and persistent safety state. */
    }
    requirement autonomousFirmwareRecovery : AutonomousFirmwareRecovery;
    #refinement dependency detailAutonomousFirmwareRecovery from autonomousFirmwareRecovery to overAirFirmwareUpdate {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "Proposed assurance condition for the owner requirement to update project and field-updatable vendor firmware remotely. Apply per installed configuration and release set."; }
    }
    requirement def <'E-162'> RunningFirmwareEvidence {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The vessel shall report the verified running identity and health outcome of every affected image to shore after each update attempt when communication is available. */
        comment conditions /* Persist results across reset and outage. A fresh running version, target self-test and dependent service checks are required for success. Distinguish pending, rejected, restored and failed updates. An upload receipt is insufficient. */
    }
    requirement runningFirmwareEvidence : RunningFirmwareEvidence;
    #refinement dependency detailRunningFirmwareEvidence from runningFirmwareEvidence to overAirFirmwareUpdate {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "Proposed assurance condition for the owner requirement to update project and field-updatable vendor firmware remotely. Apply per installed configuration and release set."; }
    }
    requirement def <'E-163'> CoordinatedRelease {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The vessel shall maintain a compatible operating set across a multi-target firmware change. */
        comment conditions /* Check dependency order and intermediate versions. Stop on loss of a prerequisite. Do not interrupt a service and its only recovery path together. Exercise mixed versions, failed handover and reversal to a compatible set. */
    }
    requirement coordinatedRelease : CoordinatedRelease;
    #refinement dependency detailCoordinatedRelease from coordinatedRelease to overAirFirmwareUpdate {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "Proposed assurance condition for the owner requirement to update project and field-updatable vendor firmware remotely. Apply per installed configuration and release set."; }
    }
    requirement def <'E-125'> IngressDetection {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* In the E-006 injection test, ingress detection shall occur within 60 seconds of injection starting. */
        comment conditions /*
         *  Apply the E-006 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-125 continue to govern. */
    }
    requirement ingressDetection : IngressDetection;
    #refinement dependency decomposeIngressDetection from BlueDogRequirementsOperation::ingressDetection to BlueDogRequirements::ingressResponse {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-125 specifies a detailed acceptance condition for E-006 within their stated applicability."; }
    }

    requirement def <'E-126'> IngressRecoveryRequest {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* In the E-006 test, ingress detection shall set the recovery-request state. */
        comment conditions /*
         *  Apply the E-006 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-126 continue to govern. */
    }
    requirement ingressRecoveryRequest : IngressRecoveryRequest;
    #refinement dependency decomposeIngressRecoveryRequest from BlueDogRequirementsOperation::ingressRecoveryRequest to BlueDogRequirements::ingressResponse {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-126 specifies a detailed acceptance condition for E-006 within their stated applicability."; }
    }

    requirement def <'E-127'> IngressFlotation {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* In the E-006 test, the vessel shall remain afloat for the full 30 minutes. */
        comment conditions /*
         *  Apply the E-006 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-127 continue to govern. */
    }
    requirement ingressFlotation : IngressFlotation;
    #refinement dependency decomposeIngressFlotation from BlueDogRequirementsOperation::ingressFlotation to BlueDogRequirements::ingressResponse {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-127 specifies a detailed acceptance condition for E-006 within their stated applicability."; }
    }

    requirement def <'E-128'> IngressElectronicsProtection {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* After the E-006 test, enclosed-electronics water-sensitive indicators shall show no liquid ingress. */
        comment conditions /*
         *  Apply the E-006 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-128 continue to govern. */
    }
    requirement ingressElectronicsProtection : IngressElectronicsProtection;
    #refinement dependency decomposeIngressElectronicsProtection from BlueDogRequirementsOperation::ingressElectronicsProtection to BlueDogRequirements::ingressResponse {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-128 specifies a detailed acceptance condition for E-006 within their stated applicability."; }
    }

    requirement def <'E-129'> IngressPositionContinuity {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* Throughout the E-006 test with a functioning link, position reporting shall meet the active TelemetryDeliveryCadence. */
        comment conditions /*
         *  Apply the E-006 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-129 continue to govern. */
    }
    requirement ingressPositionContinuity : IngressPositionContinuity;
    #refinement dependency decomposeIngressPositionContinuity from BlueDogRequirementsOperation::ingressPositionContinuity to BlueDogRequirements::ingressResponse {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-129 specifies a detailed acceptance condition for E-006 within their stated applicability."; }
    }

    requirement def <'E-130'> PeriodicLogCadence {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* Periodic mission records shall be acquired at least once per second normally and once per minute in low-energy or survival operation. */
        comment conditions /*
         *  Apply the E-007 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-130 continue to govern. */
    }
    requirement periodicLogCadence : PeriodicLogCadence;
    #refinement dependency decomposePeriodicLogCadence from BlueDogRequirementsOperation::periodicLogCadence to BlueDogRequirements::missionEvidence {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-130 specifies a detailed acceptance condition for E-007 within their stated applicability."; }
    }

    requirement def <'E-131'> LogRetention {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* Acquired mission records shall remain retrievable onboard for at least 30 days. */
        comment conditions /*
         *  Apply the E-007 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-131 continue to govern. */
    }
    requirement logRetention : LogRetention;
    #refinement dependency decomposeLogRetention from BlueDogRequirementsOperation::logRetention to BlueDogRequirements::missionEvidence {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-131 specifies a detailed acceptance condition for E-007 within their stated applicability."; }
    }

    requirement def <'E-132'> CriticalEventRecording {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* Every external-command disposition, reset, motor-enable transition, ingress detection, recovery request, navigation-degraded transition, low-energy flag transition and qualification change shall have an event record regardless of periodic cadence. */
        comment conditions /*
         *  Apply the E-007 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-132 continue to govern. */
    }
    requirement criticalEventRecording : CriticalEventRecording;
    #refinement dependency decomposeCriticalEventRecording from BlueDogRequirementsOperation::criticalEventRecording to BlueDogRequirements::missionEvidence {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-132 specifies a detailed acceptance condition for E-007 within their stated applicability."; }
    }

    requirement def <'E-133'> LogTimestampAccuracy {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* With valid GNSS time, mission-record timestamps shall differ from reference UTC by at most 1 second. */
        comment conditions /*
         *  Apply the E-007 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-133 continue to govern. */
    }
    requirement logTimestampAccuracy : LogTimestampAccuracy;
    #refinement dependency decomposeLogTimestampAccuracy from BlueDogRequirementsOperation::logTimestampAccuracy to BlueDogRequirements::missionEvidence {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-133 specifies a detailed acceptance condition for E-007 within their stated applicability."; }
    }

    requirement def <'E-134'> InvalidTimestampMarking {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* Each record acquired without valid time shall carry an invalid-time indication. */
        comment conditions /*
         *  Apply the E-007 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-134 continue to govern. */
    }
    requirement invalidTimestampMarking : InvalidTimestampMarking;
    #refinement dependency decomposeInvalidTimestampMarking from BlueDogRequirementsOperation::invalidTimestampMarking to BlueDogRequirements::missionEvidence {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-134 specifies a detailed acceptance condition for E-007 within their stated applicability."; }
    }

    requirement def <'E-135'> LogGapIndication {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* Each detected missing sequence of scheduled records shall have a gap indication in retrieved data. */
        comment conditions /*
         *  Apply the E-007 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-135 continue to govern. */
    }
    requirement logGapIndication : LogGapIndication;
    #refinement dependency decomposeLogGapIndication from BlueDogRequirementsOperation::logGapIndication to BlueDogRequirements::missionEvidence {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-135 specifies a detailed acceptance condition for E-007 within their stated applicability."; }
    }

    requirement def <'E-136'> LogInterruptionDurability {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* After watchdog reset or abrupt power removal, every record older than 5 seconds before interruption shall remain readable. */
        comment conditions /*
         *  Apply the E-007 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-136 continue to govern. */
    }
    requirement logInterruptionDurability : LogInterruptionDurability;
    #refinement dependency decomposeLogInterruptionDurability from BlueDogRequirementsOperation::logInterruptionDurability to BlueDogRequirements::missionEvidence {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-136 specifies a detailed acceptance condition for E-007 within their stated applicability."; }
    }

    requirement def <'E-137'> ReconnectLogPreservation {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* Communication reconnection shall not delete retained mission records. */
        comment conditions /*
         *  Apply the E-007 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-137 continue to govern. */
    }
    requirement reconnectLogPreservation : ReconnectLogPreservation;
    #refinement dependency decomposeReconnectLogPreservation from BlueDogRequirementsOperation::reconnectLogPreservation to BlueDogRequirements::missionEvidence {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-137 specifies a detailed acceptance condition for E-007 within their stated applicability."; }
    }

    requirement def <'E-138'> QualificationPersistence {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* Each disqualifying transition shall be durably stored before its associated commanded intervention or motor enable. */
        comment conditions /*
         *  Apply the E-007 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-138 continue to govern. */
    }
    requirement qualificationPersistence : QualificationPersistence;
    #refinement dependency decomposeQualificationPersistence from BlueDogRequirementsOperation::qualificationPersistence to BlueDogRequirements::missionEvidence {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-138 specifies a detailed acceptance condition for E-007 within their stated applicability."; }
    }

    requirement def <'E-139'> UnknownQualificationFallback {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* On restart with absent or inconsistent persisted qualification state, the vessel shall adopt nonqualifying status. */
        comment conditions /*
         *  Apply the E-007 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-139 continue to govern. */
    }
    requirement unknownQualificationFallback : UnknownQualificationFallback;
    #refinement dependency decomposeUnknownQualificationFallback from BlueDogRequirementsOperation::unknownQualificationFallback to BlueDogRequirements::missionEvidence {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-139 specifies a detailed acceptance condition for E-007 within their stated applicability."; }
    }

    requirement def <'E-140'> NavigationValidEpochs {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* In each E-008 campaign, at least 1710 of 1800 scheduled epochs shall contain valid position and heading observations. */
        attribute validEpochs : Integer;
        require constraint availabilityFraction {
            validEpochs >= 1710 and validEpochs <= 1800
        }
        comment conditions /*
         *  Apply the E-008 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-140 continue to govern. */
    }
    requirement navigationValidEpochs : NavigationValidEpochs;
    #refinement dependency decomposeNavigationValidEpochs from BlueDogRequirementsOperation::navigationValidEpochs to BlueDogRequirementsOperation::navigationAvailability {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-140 specifies a detailed acceptance condition for E-008 within their stated applicability."; }
    }

    requirement def <'E-141'> StaleNavigationInvalidation {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* Navigation observations older than 5 seconds shall be marked invalid. */
        comment conditions /*
         *  Apply the E-008 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-141 continue to govern. */
    }
    requirement staleNavigationInvalidation : StaleNavigationInvalidation;
    #refinement dependency decomposeStaleNavigationInvalidation from BlueDogRequirementsOperation::staleNavigationInvalidation to BlueDogRequirementsOperation::navigationAvailability {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-141 specifies a detailed acceptance condition for E-008 within their stated applicability."; }
    }

    requirement def <'E-142'> NavigationDegradedTransition {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* When position or heading becomes invalid due to age, the vessel shall enter navigation-degraded state within 1 second. */
        comment conditions /*
         *  Apply the E-008 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-142 continue to govern. */
    }
    requirement navigationDegradedTransition : NavigationDegradedTransition;
    #refinement dependency decomposeNavigationDegradedTransition from BlueDogRequirementsOperation::navigationDegradedTransition to BlueDogRequirementsOperation::navigationAvailability {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-142 specifies a detailed acceptance condition for E-008 within their stated applicability."; }
    }

    requirement def <'E-143'> StaleNavigationUseInhibition {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The controller shall not use observations marked invalid as current navigation inputs. */
        comment conditions /*
         *  Apply the E-008 qualification conditions for this criterion. Explicit mode coverage and independent shared obligations stated in E-143 continue to govern. */
    }
    requirement staleNavigationUseInhibition : StaleNavigationUseInhibition;
    #refinement dependency decomposeStaleNavigationUseInhibition from BlueDogRequirementsOperation::staleNavigationUseInhibition to BlueDogRequirementsOperation::navigationAvailability {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        metadata rationale : ModelingMetadata::Rationale { text = "E-143 specifies a detailed acceptance condition for E-008 within their stated applicability."; }
    }
}
