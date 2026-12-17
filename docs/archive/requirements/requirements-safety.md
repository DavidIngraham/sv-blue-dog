# Traffic safety, communications and monitoring

**Historical study** · [Scope](../../archive.md) · [Current science mission](../../index.md)

> **Gorge archive.** These are historical passage obligations. Use the [active SC-01 register](../requirements.md) for environmental monitoring.

[Requirements overview](../requirements.md) · [Current assessment](../current-assessment.md)

Finishing the course cannot take priority over other river users. The boat needs onboard traffic assessment, conspicuous behavior and a recovery response when a required safety capability is lost. Shore telemetry lets me observe the attempt; intervention ends qualification.

The [challenge rules](../../../models/archive/gorge/gorge-challenge.sysml) apply to the whole operation, including the team. Entry evidence identifies hardware and software, operating limits, operator competence and coverage, command authority, recovery readiness and applicable external coordination. Safety responsibilities continue through retrieval. Material changes require reassessment of affected evidence; organizer approval is distinct from regulatory authorization.

These owner-defined obligations draw on the operating-plan and coordination intent of [USCG 5P-WI-002(1), sections D and F](https://www.dco.uscg.mil/Portals/9/DCO%20Documents/5p/CG-5PC/CG-CVC/CVC_MMS/5P-WI-002%281%29%20Oversight%20of%20Unmanned%20Autonomous%20and%20Remote-Control%20Operations-Final.pdf). The guidance is not itself a regulation. Blue Dog's [allocated requirements](../../../models/vehicle/requirements/operations-assurance.sysml) retain optional onboard recovery and safe autonomous continuation during communications outages. Authentication, freshness, replay rejection and exclusive authority protect emergency control; an operator cannot suppress a necessary safety response.

## Traffic and operating boundary

The [proposed AIS receiver requirements](../../../models/vehicle/requirements/ais.sysml) cover simultaneous listening on both local channels, delivery of position reports, stale data and loss of the receiver. I would test [receiver alternatives](../reference/sensing-configurations.md#how-little-power-can-ais-use) against the same encounters. A silent radio gives no assurance that the water is clear.

The boat must observe relevant traffic, assess conflicts and act within its timing and maneuvering capability. Distance depends on target class, relative motion, uncertainty, reviewed clearance and achieved response, including hazards arriving during an occupied maneuver. Timely acquisition and track reliability are separate evidence obligations. Occupied kayaks, stand-up paddleboards, people in the water and unoccupied craft remain distinct cases; uncertain occupancy must not receive a presumed low-consequence treatment. The [allocation reference](../reference/encounter-envelope.md) identifies the still-unresolved acceptance criteria.

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view Page_safety_18::thread direction=BT statements=true
package Page_safety_18 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        filter @SysML::RequirementUsage;
        expose BlueDogRequirementsSafety::avoidanceCommandDeadline;
        expose BlueDogRequirementsSafety::boundaryAvoidanceDeadline;
        expose BlueDogRequirementsSafety::boundaryAvoidanceRecording;
        expose BlueDogRequirementsSafety::boundaryDegradedEvidence;
        expose BlueDogRequirementsSafety::boundaryEvaluationCadence;
        expose BlueDogRequirementsSafety::boundaryStartInhibition;
        expose BlueDogRequirementsSafety::collisionAssessmentCadence;
        expose BlueDogRequirements::navigationAndControl;
        expose BlueDogRequirements::navigationConspicuity;
        expose GorgeChallenge::navigationRules;
        expose BlueDogRequirements::operatingBoundary;
        expose GorgeChallenge::restrictedWaters;
        expose BlueDogRequirements::roundTrip;
        expose BlueDogRequirementsSafety::trafficAwarenessFault;
        expose BlueDogRequirements::trafficSafety;
        expose GorgeChallenge::trafficCoexistence;
        expose BlueDogRequirementsSafety::trafficTracking;
        expose GorgeChallenge::courseCompletion;
        expose GorgeChallenge::sailingPropulsion;
        expose GorgeChallenge::transGorgeChallenge;
        expose GorgeChallenge::unassistedAttempt;
        metadata Layout about BlueDogRequirementsSafety::avoidanceCommandDeadline { x = 0; y = 0; }
        metadata Layout about BlueDogRequirementsSafety::boundaryAvoidanceDeadline { x = 320; y = 0; }
        metadata Layout about BlueDogRequirementsSafety::boundaryAvoidanceRecording { x = 640; y = 0; }
        metadata Layout about BlueDogRequirementsSafety::boundaryDegradedEvidence { x = 960; y = 0; }
        metadata Layout about BlueDogRequirementsSafety::boundaryEvaluationCadence { x = 0; y = 400; }
        metadata Layout about BlueDogRequirementsSafety::boundaryStartInhibition { x = 320; y = 400; }
        metadata Layout about BlueDogRequirementsSafety::collisionAssessmentCadence { x = 640; y = 400; }
        metadata Layout about BlueDogRequirements::navigationAndControl { x = 960; y = 400; }
        metadata Layout about BlueDogRequirements::navigationConspicuity { x = 0; y = 800; }
        metadata Layout about BlueDogRequirements::operatingBoundary { x = 320; y = 800; }
        metadata Layout about BlueDogRequirements::roundTrip { x = 640; y = 800; }
        metadata Layout about BlueDogRequirementsSafety::trafficAwarenessFault { x = 960; y = 800; }
        metadata Layout about BlueDogRequirements::trafficSafety { x = 0; y = 1200; }
        metadata Layout about BlueDogRequirementsSafety::trafficTracking { x = 320; y = 1200; }
        metadata Layout about GorgeChallenge::courseCompletion { x = 640; y = 1200; }
        metadata Layout about GorgeChallenge::sailingPropulsion { x = 960; y = 1200; }
        metadata Layout about GorgeChallenge::transGorgeChallenge { x = 0; y = 1600; }
        metadata Layout about GorgeChallenge::unassistedAttempt { x = 320; y = 1600; }
        metadata Layout about GorgeChallenge::navigationRules { x = 0; y = 2000; }
        metadata Layout about GorgeChallenge::restrictedWaters { x = 320; y = 2000; }
        metadata Layout about GorgeChallenge::trafficCoexistence { x = 640; y = 2000; }
    }
}
```

</details>


## Conspicuity, classification and recovery

Navigation signals and operating applicability depend on the actual vessel and mode. The model records obligations and release criteria; the site and installation evidence must support them.

### Deployment release and safe recovery

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view Page_safety_19::thread direction=BT statements=true
package Page_safety_19 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        filter @SysML::RequirementUsage;
        expose BlueDogRequirementsSafety::abortLatchDeadline;
        expose BlueDogRequirementsOperation::challengeMotorInhibition;
        expose BlueDogRequirements::commandIntegrity;
        expose GorgeChallenge::commandIntegrity;
        expose BlueDogRequirements::communications;
        expose BlueDogRequirementsSafety::controlLossLocationContinuity;
        expose BlueDogRequirementsSafety::deploymentComplianceRecord;
        expose BlueDogRequirementsSafety::deploymentReleaseGate;
        expose BlueDogRequirements::energyAwareness;
        expose BlueDogRequirementsEnvironment::envelopeTransition;
        expose BlueDogRequirements::environmentalEnvelope;
        expose BlueDogRequirements::ingressResponse;
        expose BlueDogRequirementsSafety::isolationRestartInhibition;
        expose BlueDogRequirements::lowEnergyRecovery;
        expose BlueDogRequirementsSafety::manualControlLossShutdown;
        expose BlueDogRequirements::missionEvidence;
        expose BlueDogRequirementsSafety::motorIsolationDeadline;
        expose BlueDogRequirementsSurvival::motorQualificationInvariant;
        expose BlueDogRequirements::multiDayEndurance;
        expose BlueDogRequirementsOperation::periodicLogCadence;
        expose BlueDogRequirementsOperation::qualificationPersistence;
        expose BlueDogRequirements::recoveryPropulsion;
        expose BlueDogRequirementsEnvironment::recoveryPropulsorWeeds;
        expose BlueDogRequirementsSafety::recoveryTelemetryCadence;
        expose BlueDogRequirements::regulatoryClassification;
        expose BlueDogRequirements::resetRecovery;
        expose BlueDogRequirements::roundTrip;
        expose BlueDogRequirements::emergencyControl;
        expose BlueDogRequirements::capsizeResilience;
        expose BlueDogRequirementsWind::vegetationResilience;
        expose BlueDogRequirementsEnvironment::weedBlockageResponse;
        expose GorgeChallenge::courseCompletion;
        expose GorgeChallenge::emergencyIntervention;
        expose GorgeChallenge::liveObservation;
        expose GorgeChallenge::sailingPropulsion;
        expose GorgeChallenge::transGorgeChallenge;
        expose GorgeChallenge::unassistedAttempt;
        metadata Layout about GorgeChallenge::commandIntegrity { x = 960; y = 3200; }
        metadata Layout about BlueDogRequirementsSafety::abortLatchDeadline { x = 0; y = 0; }
        metadata Layout about BlueDogRequirementsOperation::challengeMotorInhibition { x = 320; y = 0; }
        metadata Layout about BlueDogRequirements::commandIntegrity { x = 640; y = 0; }
        metadata Layout about BlueDogRequirements::communications { x = 960; y = 0; }
        metadata Layout about BlueDogRequirementsSafety::controlLossLocationContinuity { x = 0; y = 400; }
        metadata Layout about BlueDogRequirementsSafety::deploymentComplianceRecord { x = 320; y = 400; }
        metadata Layout about BlueDogRequirementsSafety::deploymentReleaseGate { x = 640; y = 400; }
        metadata Layout about BlueDogRequirements::energyAwareness { x = 960; y = 400; }
        metadata Layout about BlueDogRequirementsEnvironment::envelopeTransition { x = 0; y = 800; }
        metadata Layout about BlueDogRequirements::environmentalEnvelope { x = 320; y = 800; }
        metadata Layout about BlueDogRequirements::ingressResponse { x = 640; y = 800; }
        metadata Layout about BlueDogRequirementsSafety::isolationRestartInhibition { x = 960; y = 800; }
        metadata Layout about BlueDogRequirements::lowEnergyRecovery { x = 0; y = 1200; }
        metadata Layout about BlueDogRequirementsSafety::manualControlLossShutdown { x = 320; y = 1200; }
        metadata Layout about BlueDogRequirements::missionEvidence { x = 640; y = 1200; }
        metadata Layout about BlueDogRequirementsSafety::motorIsolationDeadline { x = 960; y = 1200; }
        metadata Layout about BlueDogRequirementsSurvival::motorQualificationInvariant { x = 0; y = 1600; }
        metadata Layout about BlueDogRequirements::multiDayEndurance { x = 320; y = 1600; }
        metadata Layout about BlueDogRequirementsOperation::periodicLogCadence { x = 640; y = 1600; }
        metadata Layout about BlueDogRequirementsOperation::qualificationPersistence { x = 960; y = 1600; }
        metadata Layout about BlueDogRequirements::recoveryPropulsion { x = 0; y = 2000; }
        metadata Layout about BlueDogRequirementsEnvironment::recoveryPropulsorWeeds { x = 320; y = 2000; }
        metadata Layout about BlueDogRequirementsSafety::recoveryTelemetryCadence { x = 640; y = 2000; }
        metadata Layout about BlueDogRequirements::regulatoryClassification { x = 960; y = 2000; }
        metadata Layout about BlueDogRequirements::resetRecovery { x = 0; y = 2400; }
        metadata Layout about BlueDogRequirements::roundTrip { x = 320; y = 2400; }
        metadata Layout about BlueDogRequirements::emergencyControl { x = 640; y = 2400; }
        metadata Layout about BlueDogRequirements::capsizeResilience { x = 960; y = 2400; }
        metadata Layout about BlueDogRequirementsWind::vegetationResilience { x = 1120; y = 2580; }
        metadata Layout about BlueDogRequirementsEnvironment::weedBlockageResponse { x = 0; y = 2800; }
        metadata Layout about GorgeChallenge::courseCompletion { x = 320; y = 2800; }
        metadata Layout about GorgeChallenge::emergencyIntervention { x = 640; y = 2800; }
        metadata Layout about GorgeChallenge::liveObservation { x = 960; y = 2800; }
        metadata Layout about GorgeChallenge::sailingPropulsion { x = 0; y = 3200; }
        metadata Layout about GorgeChallenge::transGorgeChallenge { x = 320; y = 3200; }
        metadata Layout about GorgeChallenge::unassistedAttempt { x = 640; y = 3200; }
    }
}
```

</details>

### Navigation signals and signaling faults

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view Page_safety_20::thread direction=BT statements=true
package Page_safety_20 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        filter @SysML::RequirementUsage;
        expose BlueDogRequirements::navigationAndControl;
        expose BlueDogRequirements::navigationConspicuity;
        expose GorgeChallenge::navigationRules;
        expose BlueDogRequirementsSafety::navigationLightPresentation;
        expose BlueDogRequirementsSafety::navigationShapePresentation;
        expose BlueDogRequirementsSafety::navigationSoundPresentation;
        expose BlueDogRequirements::roundTrip;
        expose BlueDogRequirementsSafety::signalingFaultRecording;
        expose BlueDogRequirementsSafety::signalingFaultReporting;
        expose BlueDogRequirementsSafety::signalingModeDeadline;
        expose BlueDogRequirements::trafficSafety;
        expose GorgeChallenge::trafficCoexistence;
        expose GorgeChallenge::courseCompletion;
        expose GorgeChallenge::sailingPropulsion;
        expose GorgeChallenge::transGorgeChallenge;
        expose GorgeChallenge::unassistedAttempt;
        metadata Layout about BlueDogRequirements::navigationAndControl { x = 0; y = 0; }
        metadata Layout about BlueDogRequirements::navigationConspicuity { x = 320; y = 0; }
        metadata Layout about BlueDogRequirementsSafety::navigationLightPresentation { x = 640; y = 0; }
        metadata Layout about BlueDogRequirementsSafety::navigationShapePresentation { x = 960; y = 0; }
        metadata Layout about BlueDogRequirementsSafety::navigationSoundPresentation { x = 0; y = 400; }
        metadata Layout about BlueDogRequirements::roundTrip { x = 320; y = 400; }
        metadata Layout about BlueDogRequirementsSafety::signalingFaultRecording { x = 640; y = 400; }
        metadata Layout about BlueDogRequirementsSafety::signalingFaultReporting { x = 960; y = 400; }
        metadata Layout about BlueDogRequirementsSafety::signalingModeDeadline { x = 0; y = 800; }
        metadata Layout about BlueDogRequirements::trafficSafety { x = 320; y = 800; }
        metadata Layout about GorgeChallenge::courseCompletion { x = 640; y = 800; }
        metadata Layout about GorgeChallenge::sailingPropulsion { x = 960; y = 800; }
        metadata Layout about GorgeChallenge::transGorgeChallenge { x = 0; y = 1200; }
        metadata Layout about GorgeChallenge::unassistedAttempt { x = 320; y = 1200; }
        metadata Layout about GorgeChallenge::navigationRules { x = 0; y = 1600; }
        metadata Layout about GorgeChallenge::trafficCoexistence { x = 320; y = 1600; }
    }
}
```

</details>


## Live monitoring and telemetry

I want to check the boat’s health over LTE, fetch a selected batch of logs and install authorized firmware remotely. The [communications requirements](../../../models/vehicle/requirements/operation.sysml) distinguish those jobs. In low-power mode I compare energy for the same delivered reports, keeping the 30-second delivery interval with a working link. A log download or firmware transfer must yield to current reports and commands. Receiving an image gives no permission to activate it. All project code, including boot and recovery software, and all vendor images with field update support need a remote installation path. A supplier image with documented lack of field update support stays in the inventory as exempt. The [update sequences](../../architecture.md#how-can-the-boat-update-its-own-communications-path) show how an interrupted update should leave the boat recoverable. The [verification plan](../../../models/vehicle/verification/requirements.sysml) includes an interrupted transfer and recovery after a failed boot.

Telemetry supports observation without becoming a required control link. Lost communications must preserve autonomous decisions, and important events must remain available after reconnection.

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view Page_safety_21::thread direction=BT statements=true
package Page_safety_21 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        filter @SysML::RequirementUsage;
        expose BlueDogRequirementsOperation::firmwareInventory;
        expose BlueDogRequirementsOperation::firmwareAdmission;
        expose BlueDogRequirementsOperation::interruptedStaging;
        expose BlueDogRequirementsOperation::activationAuthority;
        expose BlueDogRequirementsOperation::autonomousFirmwareRecovery;
        expose BlueDogRequirementsOperation::runningFirmwareEvidence;
        expose BlueDogRequirementsOperation::coordinatedRelease;
        expose BlueDogRequirementsOperation::lowPowerTelemetry;
        expose BlueDogRequirementsOperation::batchLogDownload;
        expose BlueDogRequirementsOperation::overAirFirmwareUpdate;
        expose BlueDogRequirementsOperation::bulkTransferPriority;
        expose BlueDogRequirementsOperation::backlogCurrentPriority;
        expose BlueDogRequirementsOperation::backlogOrdering;
        expose BlueDogRequirements::commandIntegrity;
        expose GorgeChallenge::commandIntegrity;
        expose BlueDogRequirements::communications;
        expose BlueDogRequirements::energyAwareness;
        expose BlueDogRequirementsOperation::logRetention;
        expose BlueDogRequirements::lowEnergyRecovery;
        expose BlueDogRequirements::missionEvidence;
        expose BlueDogRequirements::multiDayEndurance;
        expose BlueDogRequirementsOperation::outageAutonomy;
        expose BlueDogRequirementsOperation::reconnectCurrentRecord;
        expose BlueDogRequirementsOperation::reconnectLogPreservation;
        expose BlueDogRequirements::roundTrip;
        expose BlueDogRequirementsOperation::telemetryDeliveryCadence;
        expose BlueDogRequirementsCommunications::telemetryDisplayContent;
        expose BlueDogRequirementsCommunications::telemetryDuplicateSuppression;
        expose BlueDogRequirements::telemetryEquipment;
        expose BlueDogRequirementsCommunications::telemetryIdentityPreservation;
        expose BlueDogRequirementsCommunications::telemetryStaleIndication;
        expose GorgeChallenge::courseCompletion;
        expose GorgeChallenge::emergencyIntervention;
        expose GorgeChallenge::liveObservation;
        expose GorgeChallenge::sailingPropulsion;
        expose GorgeChallenge::transGorgeChallenge;
        expose GorgeChallenge::unassistedAttempt;
        metadata Layout about GorgeChallenge::commandIntegrity { x = 0; y = 3200; }
        metadata Layout about BlueDogRequirementsOperation::firmwareInventory { x = 0; y = 3200; }
        metadata Layout about BlueDogRequirementsOperation::firmwareAdmission { x = 320; y = 3200; }
        metadata Layout about BlueDogRequirementsOperation::interruptedStaging { x = 640; y = 3200; }
        metadata Layout about BlueDogRequirementsOperation::activationAuthority { x = 960; y = 3200; }
        metadata Layout about BlueDogRequirementsOperation::autonomousFirmwareRecovery { x = 0; y = 3600; }
        metadata Layout about BlueDogRequirementsOperation::runningFirmwareEvidence { x = 320; y = 3600; }
        metadata Layout about BlueDogRequirementsOperation::coordinatedRelease { x = 640; y = 3600; }
        metadata Layout about BlueDogRequirementsOperation::lowPowerTelemetry { x = 0; y = 2800; }
        metadata Layout about BlueDogRequirementsOperation::batchLogDownload { x = 320; y = 2800; }
        metadata Layout about BlueDogRequirementsOperation::overAirFirmwareUpdate { x = 640; y = 2800; }
        metadata Layout about BlueDogRequirementsOperation::bulkTransferPriority { x = 960; y = 2800; }
        metadata Layout about BlueDogRequirementsOperation::backlogCurrentPriority { x = 0; y = 0; }
        metadata Layout about BlueDogRequirementsOperation::backlogOrdering { x = 320; y = 0; }
        metadata Layout about BlueDogRequirements::commandIntegrity { x = 640; y = 0; }
        metadata Layout about BlueDogRequirements::communications { x = 960; y = 0; }
        metadata Layout about BlueDogRequirements::energyAwareness { x = 0; y = 400; }
        metadata Layout about BlueDogRequirementsOperation::logRetention { x = 320; y = 400; }
        metadata Layout about BlueDogRequirements::lowEnergyRecovery { x = 640; y = 400; }
        metadata Layout about BlueDogRequirements::missionEvidence { x = 960; y = 400; }
        metadata Layout about BlueDogRequirements::multiDayEndurance { x = 0; y = 800; }
        metadata Layout about BlueDogRequirementsOperation::outageAutonomy { x = 320; y = 800; }
        metadata Layout about BlueDogRequirementsOperation::reconnectCurrentRecord { x = 640; y = 800; }
        metadata Layout about BlueDogRequirementsOperation::reconnectLogPreservation { x = 960; y = 800; }
        metadata Layout about BlueDogRequirements::roundTrip { x = 0; y = 1200; }
        metadata Layout about BlueDogRequirementsOperation::telemetryDeliveryCadence { x = 320; y = 1200; }
        metadata Layout about BlueDogRequirementsCommunications::telemetryDisplayContent { x = 640; y = 1200; }
        metadata Layout about BlueDogRequirementsCommunications::telemetryDuplicateSuppression { x = 960; y = 1200; }
        metadata Layout about BlueDogRequirements::telemetryEquipment { x = 0; y = 1600; }
        metadata Layout about BlueDogRequirementsCommunications::telemetryIdentityPreservation { x = 320; y = 1600; }
        metadata Layout about BlueDogRequirementsCommunications::telemetryStaleIndication { x = 640; y = 1600; }
        metadata Layout about GorgeChallenge::courseCompletion { x = 960; y = 1600; }
        metadata Layout about GorgeChallenge::emergencyIntervention { x = 0; y = 2000; }
        metadata Layout about GorgeChallenge::liveObservation { x = 320; y = 2000; }
        metadata Layout about GorgeChallenge::sailingPropulsion { x = 640; y = 2000; }
        metadata Layout about GorgeChallenge::transGorgeChallenge { x = 960; y = 2000; }
        metadata Layout about GorgeChallenge::unassistedAttempt { x = 0; y = 2400; }
    }
}
```

</details>


## Command integrity

Commands need validity, freshness and preserved restrictions so stale messages or a restart cannot trigger an unsafe action or restore qualification.

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view Page_safety_22::thread direction=BT statements=true
package Page_safety_22 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        filter @SysML::RequirementUsage;
        expose BlueDogRequirementsCommunications::acceptedCommandDeadline;
        expose BlueDogRequirementsCommunications::acknowledgmentQueueing;
        expose BlueDogRequirementsOperation::challengeMotorInhibition;
        expose BlueDogRequirements::commandIntegrity;
        expose GorgeChallenge::commandIntegrity;
        expose BlueDogRequirements::communications;
        expose BlueDogRequirementsOperation::criticalEventRecording;
        expose BlueDogRequirements::energyAwareness;
        expose BlueDogRequirementsCommunications::expiredCommandRejection;
        expose BlueDogRequirementsCommunications::externalControlDisqualification;
        expose BlueDogRequirements::ingressResponse;
        expose BlueDogRequirements::lowEnergyRecovery;
        expose BlueDogRequirements::missionEvidence;
        expose BlueDogRequirements::multiDayEndurance;
        expose BlueDogRequirements::navigationAndControl;
        expose BlueDogRequirementsOperation::navigationAvailability;
        expose BlueDogRequirementsCommunications::onboardAcknowledgmentDeadline;
        expose BlueDogRequirementsOperation::qualificationPersistence;
        expose BlueDogRequirementsCommunications::replayCommandRejection;
        expose BlueDogRequirements::resetRecovery;
        expose BlueDogRequirements::roundTrip;
        expose BlueDogRequirements::emergencyControl;
        expose BlueDogRequirementsCommunications::unauthenticatedCommandRejection;
        expose GorgeChallenge::courseCompletion;
        expose GorgeChallenge::emergencyIntervention;
        expose GorgeChallenge::liveObservation;
        expose GorgeChallenge::sailingPropulsion;
        expose GorgeChallenge::transGorgeChallenge;
        expose GorgeChallenge::unassistedAttempt;
        metadata Layout about GorgeChallenge::commandIntegrity { x = 0; y = 2800; }
        metadata Layout about BlueDogRequirementsCommunications::acceptedCommandDeadline { x = 0; y = 0; }
        metadata Layout about BlueDogRequirementsCommunications::acknowledgmentQueueing { x = 320; y = 0; }
        metadata Layout about BlueDogRequirementsOperation::challengeMotorInhibition { x = 640; y = 0; }
        metadata Layout about BlueDogRequirements::commandIntegrity { x = 960; y = 0; }
        metadata Layout about BlueDogRequirements::communications { x = 0; y = 400; }
        metadata Layout about BlueDogRequirementsOperation::criticalEventRecording { x = 320; y = 400; }
        metadata Layout about BlueDogRequirements::energyAwareness { x = 640; y = 400; }
        metadata Layout about BlueDogRequirementsCommunications::expiredCommandRejection { x = 960; y = 400; }
        metadata Layout about BlueDogRequirementsCommunications::externalControlDisqualification { x = 0; y = 800; }
        metadata Layout about BlueDogRequirements::ingressResponse { x = 320; y = 800; }
        metadata Layout about BlueDogRequirements::lowEnergyRecovery { x = 640; y = 800; }
        metadata Layout about BlueDogRequirements::missionEvidence { x = 960; y = 800; }
        metadata Layout about BlueDogRequirements::multiDayEndurance { x = 0; y = 1200; }
        metadata Layout about BlueDogRequirements::navigationAndControl { x = 320; y = 1200; }
        metadata Layout about BlueDogRequirementsOperation::navigationAvailability { x = 640; y = 1200; }
        metadata Layout about BlueDogRequirementsCommunications::onboardAcknowledgmentDeadline { x = 960; y = 1200; }
        metadata Layout about BlueDogRequirementsOperation::qualificationPersistence { x = 0; y = 1600; }
        metadata Layout about BlueDogRequirementsCommunications::replayCommandRejection { x = 320; y = 1600; }
        metadata Layout about BlueDogRequirements::resetRecovery { x = 640; y = 1600; }
        metadata Layout about BlueDogRequirements::roundTrip { x = 960; y = 1600; }
        metadata Layout about BlueDogRequirements::emergencyControl { x = 0; y = 2000; }
        metadata Layout about BlueDogRequirementsCommunications::unauthenticatedCommandRejection { x = 320; y = 2000; }
        metadata Layout about GorgeChallenge::courseCompletion { x = 640; y = 2000; }
        metadata Layout about GorgeChallenge::emergencyIntervention { x = 960; y = 2000; }
        metadata Layout about GorgeChallenge::liveObservation { x = 0; y = 2400; }
        metadata Layout about GorgeChallenge::sailingPropulsion { x = 320; y = 2400; }
        metadata Layout about GorgeChallenge::transGorgeChallenge { x = 640; y = 2400; }
        metadata Layout about GorgeChallenge::unassistedAttempt { x = 960; y = 2400; }
    }
}
```

</details>

## Autonomous abort and allocated recovery

When continuing is unsafe, the boat must end qualification without waiting for contact. Every team must provide a recovery means; an onboard recovery system is optional when a separate team plan is provided. IC-01 selects autonomous shore recovery. NR-01 allocates retrieval to team members with a kayak and enters a nonqualifying retrieval wait, retaining available safety functions and attempting or queueing its alert. Capsize retrieval, flotation, signaling and reserve protection still apply to both configurations.

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view SRR_Thread_safety::thread direction=BT statements=true
package SRR_Thread_safety {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        filter @SysML::RequirementUsage;
        expose GorgeChallenge::transGorgeChallenge;
        expose GorgeChallenge::navigationRules;
        expose GorgeChallenge::safetyCapabilityAbort;
        expose GorgeChallenge::recoveryMeans;
        expose GorgeChallenge::abortAlert;
        expose GorgeChallenge::courseRecoveryReserve;
        expose GorgeChallenge::reserveAbort;
        expose GorgeChallenge::recoveryConspicuity;
        metadata Layout about GorgeChallenge::transGorgeChallenge { x = 0; y = 0; }
        metadata Layout about GorgeChallenge::navigationRules { x = 320; y = 0; }
        metadata Layout about GorgeChallenge::safetyCapabilityAbort { x = 640; y = 0; }
        metadata Layout about GorgeChallenge::recoveryMeans { x = 0; y = 400; }
        metadata Layout about GorgeChallenge::abortAlert { x = 320; y = 400; }
        metadata Layout about GorgeChallenge::courseRecoveryReserve { x = 640; y = 400; }
        metadata Layout about GorgeChallenge::reserveAbort { x = 0; y = 800; }
        metadata Layout about GorgeChallenge::recoveryConspicuity { x = 320; y = 800; }
    }
}
```

</details>

**Continue:** [Candidate results](../results.md), or return to the [requirements overview](../requirements.md).

## Entry review and qualification decisions

C-007 governs vessel navigation compliance. C-028 through C-032 identify the entrant, organizer and operator duties needed to review entry and adjudicate an attempt. Their process records remain subject to the planned review; traceability does not establish compliance.

<details>
<summary>Model process obligations and their source</summary>

```sysml-view Page_safety_process::thread direction=BT statements=true
package Page_safety_process {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        filter @SysML::RequirementUsage;
        expose GorgeChallenge::transGorgeChallenge;
        expose GorgeChallenge::navigationRules;
        expose GorgeChallenge::navigationRuleApplicability;
        expose GorgeChallenge::navigationRuleBaseline;
        expose GorgeChallenge::navigationEntryEvidence;
        expose GorgeChallenge::operatorSafetyIntervention;
        expose GorgeChallenge::navigationAdjudication;
        expose GorgeChallenge::declaredOperatingLimits;
        expose GorgeChallenge::safeAbortResponse;
        expose GorgeChallenge::recoveryMeans;
        expose GorgeChallenge::operatorReadiness;
        expose GorgeChallenge::commandIntegrity;
        expose GorgeChallenge::externalCoordination;
        expose BlueDogRequirementsOperations::operatingEnvelope;
        expose BlueDogRequirementsOperations::abortThroughRetrieval;
        expose BlueDogRequirementsOperations::recoveryReadiness;
        expose BlueDogRequirementsOperations::teamReadiness;
        expose BlueDogRequirementsOperations::protectedControl;
        expose BlueDogRequirementsOperations::deploymentCoordination;
        expose BlueDogRequirementsOperations::operatingPlan;
        metadata Layout about GorgeChallenge::declaredOperatingLimits { x = 0; y = 1200; }
        metadata Layout about GorgeChallenge::safeAbortResponse { x = 320; y = 1200; }
        metadata Layout about GorgeChallenge::recoveryMeans { x = 640; y = 1200; }
        metadata Layout about GorgeChallenge::operatorReadiness { x = 0; y = 1600; }
        metadata Layout about GorgeChallenge::commandIntegrity { x = 320; y = 1600; }
        metadata Layout about GorgeChallenge::externalCoordination { x = 640; y = 1600; }
        metadata Layout about BlueDogRequirementsOperations::operatingEnvelope { x = 0; y = 2000; }
        metadata Layout about BlueDogRequirementsOperations::abortThroughRetrieval { x = 320; y = 2000; }
        metadata Layout about BlueDogRequirementsOperations::recoveryReadiness { x = 640; y = 2000; }
        metadata Layout about BlueDogRequirementsOperations::teamReadiness { x = 0; y = 2400; }
        metadata Layout about BlueDogRequirementsOperations::protectedControl { x = 320; y = 2400; }
        metadata Layout about BlueDogRequirementsOperations::deploymentCoordination { x = 640; y = 2400; }
        metadata Layout about BlueDogRequirementsOperations::operatingPlan { x = 0; y = 2800; }
        metadata Layout about GorgeChallenge::transGorgeChallenge { x = 0; y = 0; }
        metadata Layout about GorgeChallenge::navigationRules { x = 320; y = 0; }
        metadata Layout about GorgeChallenge::navigationRuleApplicability { x = 0; y = 400; }
        metadata Layout about GorgeChallenge::navigationRuleBaseline { x = 320; y = 400; }
        metadata Layout about GorgeChallenge::navigationEntryEvidence { x = 640; y = 400; }
        metadata Layout about GorgeChallenge::operatorSafetyIntervention { x = 0; y = 800; }
        metadata Layout about GorgeChallenge::navigationAdjudication { x = 320; y = 800; }
    }
}
```

</details>
