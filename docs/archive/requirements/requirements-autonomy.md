# Autonomous sailing, navigation and wind sensing

**Historical study** · [Scope](../../archive.md) · [Current science mission](../../index.md)

> **Gorge archive.** These are historical passage obligations. Use the [active SC-01 register](../requirements.md) for environmental monitoring.

[Requirements overview](../requirements.md) · [Current assessment](../current-assessment.md)

The boat must make navigation and safety decisions onboard, using observations that are timely and valid. A restart must preserve qualification status and restrictions; losing shore communications must not remove its ability to act. The [mission supervisor](../mission-simulation.md#executable-supervisory-logic) exercises these decisions in simulation. Sensor quality and achieved control response need separate evidence.

## Navigation and control

Navigation estimates, guidance decisions and commands must remain coherent over time. The obligations below specify availability, cadence and command behavior so later tests can check more than whether the boat followed a plausible track.

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view Page_autonomy_3::thread direction=BT statements=true
package Page_autonomy_3 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        filter @SysML::RequirementUsage;
        expose BlueDogRequirementsOperation::challengeMotorInhibition;
        expose BlueDogRequirements::commandIntegrity;
        expose GorgeChallenge::commandIntegrity;
        expose BlueDogRequirements::communications;
        expose BlueDogRequirementsOperation::criticalEventRecording;
        expose BlueDogRequirements::energyAwareness;
        expose BlueDogRequirementsOperation::guidanceUpdateCadence;
        expose BlueDogRequirementsOperation::headingAccuracy;
        expose BlueDogRequirements::ingressResponse;
        expose BlueDogRequirements::lowEnergyRecovery;
        expose BlueDogRequirements::missionEvidence;
        expose BlueDogRequirements::multiDayEndurance;
        expose BlueDogRequirements::navigationAndControl;
        expose BlueDogRequirementsOperation::navigationAvailability;
        expose BlueDogRequirementsOperation::navigationDegradedTransition;
        expose BlueDogRequirementsOperation::navigationValidEpochs;
        expose BlueDogRequirementsOperation::positionAccuracy;
        expose BlueDogRequirements::roundTrip;
        expose BlueDogRequirementsOperation::sailCommandCadence;
        expose BlueDogRequirementsOperation::staleNavigationInvalidation;
        expose BlueDogRequirementsOperation::staleNavigationUseInhibition;
        expose BlueDogRequirementsOperation::steeringCommandCadence;
        expose BlueDogRequirements::trafficSafety;
        expose GorgeChallenge::trafficCoexistence;
        expose BlueDogRequirementsWind::windObservation;
        expose GorgeChallenge::courseCompletion;
        expose GorgeChallenge::emergencyIntervention;
        expose GorgeChallenge::liveObservation;
        expose GorgeChallenge::sailingPropulsion;
        expose GorgeChallenge::transGorgeChallenge;
        expose GorgeChallenge::unassistedAttempt;
        metadata Layout about GorgeChallenge::commandIntegrity { x = 320; y = 3200; }
        metadata Layout about BlueDogRequirementsOperation::challengeMotorInhibition { x = 0; y = 0; }
        metadata Layout about BlueDogRequirements::commandIntegrity { x = 320; y = 0; }
        metadata Layout about BlueDogRequirements::communications { x = 640; y = 0; }
        metadata Layout about BlueDogRequirementsOperation::criticalEventRecording { x = 960; y = 0; }
        metadata Layout about BlueDogRequirements::energyAwareness { x = 0; y = 400; }
        metadata Layout about BlueDogRequirementsOperation::guidanceUpdateCadence { x = 320; y = 400; }
        metadata Layout about BlueDogRequirementsOperation::headingAccuracy { x = 640; y = 400; }
        metadata Layout about BlueDogRequirements::ingressResponse { x = 960; y = 400; }
        metadata Layout about BlueDogRequirements::lowEnergyRecovery { x = 0; y = 800; }
        metadata Layout about BlueDogRequirements::missionEvidence { x = 320; y = 800; }
        metadata Layout about BlueDogRequirements::multiDayEndurance { x = 640; y = 800; }
        metadata Layout about BlueDogRequirements::navigationAndControl { x = 960; y = 800; }
        metadata Layout about BlueDogRequirementsOperation::navigationAvailability { x = 0; y = 1200; }
        metadata Layout about BlueDogRequirementsOperation::navigationDegradedTransition { x = 320; y = 1200; }
        metadata Layout about BlueDogRequirementsOperation::navigationValidEpochs { x = 640; y = 1200; }
        metadata Layout about BlueDogRequirementsOperation::positionAccuracy { x = 960; y = 1200; }
        metadata Layout about BlueDogRequirements::roundTrip { x = 0; y = 1600; }
        metadata Layout about BlueDogRequirementsOperation::sailCommandCadence { x = 320; y = 1600; }
        metadata Layout about BlueDogRequirementsOperation::staleNavigationInvalidation { x = 640; y = 1600; }
        metadata Layout about BlueDogRequirementsOperation::staleNavigationUseInhibition { x = 960; y = 1600; }
        metadata Layout about BlueDogRequirementsOperation::steeringCommandCadence { x = 0; y = 2000; }
        metadata Layout about BlueDogRequirements::trafficSafety { x = 320; y = 2000; }
        metadata Layout about BlueDogRequirementsWind::windObservation { x = 640; y = 2000; }
        metadata Layout about GorgeChallenge::courseCompletion { x = 960; y = 2000; }
        metadata Layout about GorgeChallenge::emergencyIntervention { x = 0; y = 2400; }
        metadata Layout about GorgeChallenge::liveObservation { x = 320; y = 2400; }
        metadata Layout about GorgeChallenge::sailingPropulsion { x = 640; y = 2400; }
        metadata Layout about GorgeChallenge::transGorgeChallenge { x = 960; y = 2400; }
        metadata Layout about GorgeChallenge::unassistedAttempt { x = 0; y = 2800; }
        metadata Layout about GorgeChallenge::trafficCoexistence { x = 0; y = 3200; }
    }
}
```

</details>


## Wind observation

Wind estimates need accuracy, update cadence and a clear response to stale or missing samples. A numerically valid sensor value is not enough if its timestamp makes it unusable for control.

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view Page_autonomy_4::thread direction=BT statements=true
package Page_autonomy_4 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        filter @SysML::RequirementUsage;
        expose BlueDogRequirementsWind::invalidWindUseInhibition;
        expose BlueDogRequirements::multiDayEndurance;
        expose BlueDogRequirements::navigationAndControl;
        expose BlueDogRequirements::roundTrip;
        expose BlueDogRequirementsWind::windDirectionAccuracy;
        expose BlueDogRequirementsWind::windLossResponse;
        expose BlueDogRequirementsWind::windObservation;
        expose BlueDogRequirementsWind::windSampleCadence;
        expose BlueDogRequirementsWind::windSensingEndurance;
        expose BlueDogRequirementsWind::windSpeedAccuracy;
        expose BlueDogRequirementsWind::windStaleInvalidation;
        expose GorgeChallenge::courseCompletion;
        expose GorgeChallenge::sailingPropulsion;
        expose GorgeChallenge::transGorgeChallenge;
        expose GorgeChallenge::unassistedAttempt;
        metadata Layout about BlueDogRequirementsWind::invalidWindUseInhibition { x = 0; y = 0; }
        metadata Layout about BlueDogRequirements::multiDayEndurance { x = 320; y = 0; }
        metadata Layout about BlueDogRequirements::navigationAndControl { x = 640; y = 0; }
        metadata Layout about BlueDogRequirements::roundTrip { x = 960; y = 0; }
        metadata Layout about BlueDogRequirementsWind::windDirectionAccuracy { x = 0; y = 400; }
        metadata Layout about BlueDogRequirementsWind::windLossResponse { x = 320; y = 400; }
        metadata Layout about BlueDogRequirementsWind::windObservation { x = 640; y = 400; }
        metadata Layout about BlueDogRequirementsWind::windSampleCadence { x = 960; y = 400; }
        metadata Layout about BlueDogRequirementsWind::windSensingEndurance { x = 0; y = 800; }
        metadata Layout about BlueDogRequirementsWind::windSpeedAccuracy { x = 320; y = 800; }
        metadata Layout about BlueDogRequirementsWind::windStaleInvalidation { x = 640; y = 800; }
        metadata Layout about GorgeChallenge::courseCompletion { x = 960; y = 800; }
        metadata Layout about GorgeChallenge::sailingPropulsion { x = 0; y = 1200; }
        metadata Layout about GorgeChallenge::transGorgeChallenge { x = 320; y = 1200; }
        metadata Layout about GorgeChallenge::unassistedAttempt { x = 640; y = 1200; }
    }
}
```

</details>

The [sensor budget](../energy.md#wind-sensing-configurations) identifies the wired mission installation and its electrical demand.

## Fault recovery and mission evidence

Ingress, resets and interrupted logging must not silently restore permission to sail or erase the event that ended qualification. Records must preserve enough timing and state to reconstruct the attempt.

### Ingress protection and restart response

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view Page_autonomy_5::thread direction=BT statements=true
package Page_autonomy_5 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        filter @SysML::RequirementUsage;
        expose BlueDogRequirementsOperation::challengeMotorInhibition;
        expose BlueDogRequirements::commandIntegrity;
        expose GorgeChallenge::commandIntegrity;
        expose BlueDogRequirements::communications;
        expose BlueDogRequirementsOperation::criticalEventRecording;
        expose BlueDogRequirements::energyAwareness;
        expose BlueDogRequirementsEnvironment::envelopeTransition;
        expose BlueDogRequirements::environmentalEnvelope;
        expose BlueDogRequirementsOperation::ingressDetection;
        expose BlueDogRequirementsOperation::ingressElectronicsProtection;
        expose BlueDogRequirementsSurvival::ingressEventDeadline;
        expose BlueDogRequirementsOperation::ingressFlotation;
        expose BlueDogRequirementsOperation::ingressPositionContinuity;
        expose BlueDogRequirementsOperation::ingressRecoveryRequest;
        expose BlueDogRequirements::ingressResponse;
        expose BlueDogRequirements::lowEnergyRecovery;
        expose BlueDogRequirements::missionEvidence;
        expose BlueDogRequirementsSurvival::motorQualificationInvariant;
        expose BlueDogRequirements::multiDayEndurance;
        expose BlueDogRequirements::navigationAndControl;
        expose BlueDogRequirementsOperation::navigationAvailability;
        expose BlueDogRequirementsOperation::reconnectLogPreservation;
        expose BlueDogRequirements::recoveryPropulsion;
        expose BlueDogRequirementsEnvironment::recoveryPropulsorWeeds;
        expose BlueDogRequirements::resetRecovery;
        expose BlueDogRequirementsOperation::restartDeadline;
        expose BlueDogRequirements::roundTrip;
        expose BlueDogRequirements::emergencyControl;
        expose BlueDogRequirements::capsizeResilience;
        expose BlueDogRequirementsWind::vegetationResilience;
        expose BlueDogRequirementsOperation::unknownQualificationFallback;
        expose BlueDogRequirementsEnvironment::weedBlockageResponse;
        expose GorgeChallenge::courseCompletion;
        expose GorgeChallenge::emergencyIntervention;
        expose GorgeChallenge::liveObservation;
        expose GorgeChallenge::sailingPropulsion;
        expose GorgeChallenge::transGorgeChallenge;
        expose GorgeChallenge::unassistedAttempt;
        metadata Layout about GorgeChallenge::commandIntegrity { x = 0; y = 3600; }
        metadata Layout about BlueDogRequirementsOperation::challengeMotorInhibition { x = 0; y = 0; }
        metadata Layout about BlueDogRequirements::commandIntegrity { x = 320; y = 0; }
        metadata Layout about BlueDogRequirements::communications { x = 640; y = 0; }
        metadata Layout about BlueDogRequirementsOperation::criticalEventRecording { x = 960; y = 0; }
        metadata Layout about BlueDogRequirements::energyAwareness { x = 0; y = 400; }
        metadata Layout about BlueDogRequirementsEnvironment::envelopeTransition { x = 320; y = 400; }
        metadata Layout about BlueDogRequirements::environmentalEnvelope { x = 640; y = 400; }
        metadata Layout about BlueDogRequirementsOperation::ingressDetection { x = 960; y = 400; }
        metadata Layout about BlueDogRequirementsOperation::ingressElectronicsProtection { x = 0; y = 800; }
        metadata Layout about BlueDogRequirementsSurvival::ingressEventDeadline { x = 320; y = 800; }
        metadata Layout about BlueDogRequirementsOperation::ingressFlotation { x = 640; y = 800; }
        metadata Layout about BlueDogRequirementsOperation::ingressPositionContinuity { x = 960; y = 800; }
        metadata Layout about BlueDogRequirementsOperation::ingressRecoveryRequest { x = 0; y = 1200; }
        metadata Layout about BlueDogRequirements::ingressResponse { x = 320; y = 1200; }
        metadata Layout about BlueDogRequirements::lowEnergyRecovery { x = 640; y = 1200; }
        metadata Layout about BlueDogRequirements::missionEvidence { x = 960; y = 1200; }
        metadata Layout about BlueDogRequirementsSurvival::motorQualificationInvariant { x = 0; y = 1600; }
        metadata Layout about BlueDogRequirements::multiDayEndurance { x = 320; y = 1600; }
        metadata Layout about BlueDogRequirements::navigationAndControl { x = 640; y = 1600; }
        metadata Layout about BlueDogRequirementsOperation::navigationAvailability { x = 960; y = 1600; }
        metadata Layout about BlueDogRequirementsOperation::reconnectLogPreservation { x = 0; y = 2000; }
        metadata Layout about BlueDogRequirements::recoveryPropulsion { x = 320; y = 2000; }
        metadata Layout about BlueDogRequirementsEnvironment::recoveryPropulsorWeeds { x = 640; y = 2000; }
        metadata Layout about BlueDogRequirements::resetRecovery { x = 960; y = 2000; }
        metadata Layout about BlueDogRequirementsOperation::restartDeadline { x = 0; y = 2400; }
        metadata Layout about BlueDogRequirements::roundTrip { x = 320; y = 2400; }
        metadata Layout about BlueDogRequirements::emergencyControl { x = 640; y = 2400; }
        metadata Layout about BlueDogRequirements::capsizeResilience { x = 960; y = 2400; }
        metadata Layout about BlueDogRequirementsWind::vegetationResilience { x = 1120; y = 2580; }
        metadata Layout about BlueDogRequirementsOperation::unknownQualificationFallback { x = 0; y = 2800; }
        metadata Layout about BlueDogRequirementsEnvironment::weedBlockageResponse { x = 320; y = 2800; }
        metadata Layout about GorgeChallenge::courseCompletion { x = 640; y = 2800; }
        metadata Layout about GorgeChallenge::emergencyIntervention { x = 960; y = 2800; }
        metadata Layout about GorgeChallenge::liveObservation { x = 0; y = 3200; }
        metadata Layout about GorgeChallenge::sailingPropulsion { x = 320; y = 3200; }
        metadata Layout about GorgeChallenge::transGorgeChallenge { x = 640; y = 3200; }
        metadata Layout about GorgeChallenge::unassistedAttempt { x = 960; y = 3200; }
    }
}
```

</details>

### Restoring mission state after reset

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view Page_autonomy_6::thread direction=BT statements=true
package Page_autonomy_6 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        filter @SysML::RequirementUsage;
        expose BlueDogRequirementsOperation::challengeMotorInhibition;
        expose BlueDogRequirements::commandIntegrity;
        expose GorgeChallenge::commandIntegrity;
        expose BlueDogRequirements::communications;
        expose BlueDogRequirements::energyAwareness;
        expose BlueDogRequirementsEnvironment::envelopeTransition;
        expose BlueDogRequirements::environmentalEnvelope;
        expose BlueDogRequirementsSurvival::freshRecoveryCommand;
        expose BlueDogRequirementsOperation::gateProgressRestoration;
        expose BlueDogRequirements::ingressResponse;
        expose BlueDogRequirementsOperation::logInterruptionDurability;
        expose BlueDogRequirements::lowEnergyRecovery;
        expose BlueDogRequirements::missionEvidence;
        expose BlueDogRequirementsOperation::missionStateRestoration;
        expose BlueDogRequirementsSurvival::motorQualificationInvariant;
        expose BlueDogRequirements::multiDayEndurance;
        expose BlueDogRequirementsOperation::qualificationPersistence;
        expose BlueDogRequirementsSurvival::qualificationRestoration;
        expose BlueDogRequirements::recoveryPropulsion;
        expose BlueDogRequirementsEnvironment::recoveryPropulsorWeeds;
        expose BlueDogRequirements::resetRecovery;
        expose BlueDogRequirementsOperation::resetRestrictionPreservation;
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
        metadata Layout about GorgeChallenge::commandIntegrity { x = 960; y = 2800; }
        metadata Layout about BlueDogRequirementsOperation::challengeMotorInhibition { x = 0; y = 0; }
        metadata Layout about BlueDogRequirements::commandIntegrity { x = 320; y = 0; }
        metadata Layout about BlueDogRequirements::communications { x = 640; y = 0; }
        metadata Layout about BlueDogRequirements::energyAwareness { x = 960; y = 0; }
        metadata Layout about BlueDogRequirementsEnvironment::envelopeTransition { x = 0; y = 400; }
        metadata Layout about BlueDogRequirements::environmentalEnvelope { x = 320; y = 400; }
        metadata Layout about BlueDogRequirementsSurvival::freshRecoveryCommand { x = 640; y = 400; }
        metadata Layout about BlueDogRequirementsOperation::gateProgressRestoration { x = 960; y = 400; }
        metadata Layout about BlueDogRequirements::ingressResponse { x = 0; y = 800; }
        metadata Layout about BlueDogRequirementsOperation::logInterruptionDurability { x = 320; y = 800; }
        metadata Layout about BlueDogRequirements::lowEnergyRecovery { x = 640; y = 800; }
        metadata Layout about BlueDogRequirements::missionEvidence { x = 960; y = 800; }
        metadata Layout about BlueDogRequirementsOperation::missionStateRestoration { x = 0; y = 1200; }
        metadata Layout about BlueDogRequirementsSurvival::motorQualificationInvariant { x = 320; y = 1200; }
        metadata Layout about BlueDogRequirements::multiDayEndurance { x = 640; y = 1200; }
        metadata Layout about BlueDogRequirementsOperation::qualificationPersistence { x = 960; y = 1200; }
        metadata Layout about BlueDogRequirementsSurvival::qualificationRestoration { x = 0; y = 1600; }
        metadata Layout about BlueDogRequirements::recoveryPropulsion { x = 320; y = 1600; }
        metadata Layout about BlueDogRequirementsEnvironment::recoveryPropulsorWeeds { x = 640; y = 1600; }
        metadata Layout about BlueDogRequirements::resetRecovery { x = 960; y = 1600; }
        metadata Layout about BlueDogRequirementsOperation::resetRestrictionPreservation { x = 0; y = 2000; }
        metadata Layout about BlueDogRequirements::roundTrip { x = 320; y = 2000; }
        metadata Layout about BlueDogRequirements::emergencyControl { x = 640; y = 2000; }
        metadata Layout about BlueDogRequirements::capsizeResilience { x = 960; y = 2000; }
        metadata Layout about BlueDogRequirementsWind::vegetationResilience { x = 1120; y = 2180; }
        metadata Layout about BlueDogRequirementsEnvironment::weedBlockageResponse { x = 0; y = 2400; }
        metadata Layout about GorgeChallenge::courseCompletion { x = 320; y = 2400; }
        metadata Layout about GorgeChallenge::emergencyIntervention { x = 640; y = 2400; }
        metadata Layout about GorgeChallenge::liveObservation { x = 960; y = 2400; }
        metadata Layout about GorgeChallenge::sailingPropulsion { x = 0; y = 2800; }
        metadata Layout about GorgeChallenge::transGorgeChallenge { x = 320; y = 2800; }
        metadata Layout about GorgeChallenge::unassistedAttempt { x = 640; y = 2800; }
    }
}
```

</details>

### Recording trustworthy mission evidence

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view Page_autonomy_7::thread direction=BT statements=true
package Page_autonomy_7 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        filter @SysML::RequirementUsage;
        expose BlueDogRequirementsOperation::challengeMotorInhibition;
        expose BlueDogRequirements::commandIntegrity;
        expose GorgeChallenge::commandIntegrity;
        expose BlueDogRequirements::communications;
        expose BlueDogRequirementsOperation::criticalEventRecording;
        expose BlueDogRequirements::energyAwareness;
        expose BlueDogRequirementsEnvironment::envelopeTransition;
        expose BlueDogRequirements::environmentalEnvelope;
        expose BlueDogRequirements::ingressResponse;
        expose BlueDogRequirementsOperation::invalidTimestampMarking;
        expose BlueDogRequirementsOperation::logGapIndication;
        expose BlueDogRequirementsOperation::logInterruptionDurability;
        expose BlueDogRequirementsOperation::logRetention;
        expose BlueDogRequirementsOperation::logTimestampAccuracy;
        expose BlueDogRequirements::lowEnergyRecovery;
        expose BlueDogRequirements::missionEvidence;
        expose BlueDogRequirements::multiDayEndurance;
        expose BlueDogRequirements::navigationAndControl;
        expose BlueDogRequirementsOperation::navigationAvailability;
        expose BlueDogRequirementsOperation::periodicLogCadence;
        expose BlueDogRequirementsOperation::qualificationPersistence;
        expose BlueDogRequirements::resetRecovery;
        expose BlueDogRequirements::roundTrip;
        expose BlueDogRequirements::emergencyControl;
        expose GorgeChallenge::courseCompletion;
        expose GorgeChallenge::emergencyIntervention;
        expose GorgeChallenge::liveObservation;
        expose GorgeChallenge::sailingPropulsion;
        expose GorgeChallenge::transGorgeChallenge;
        expose GorgeChallenge::unassistedAttempt;
        metadata Layout about GorgeChallenge::commandIntegrity { x = 320; y = 2800; }
        metadata Layout about BlueDogRequirementsOperation::challengeMotorInhibition { x = 0; y = 0; }
        metadata Layout about BlueDogRequirements::commandIntegrity { x = 320; y = 0; }
        metadata Layout about BlueDogRequirements::communications { x = 640; y = 0; }
        metadata Layout about BlueDogRequirementsOperation::criticalEventRecording { x = 960; y = 0; }
        metadata Layout about BlueDogRequirements::energyAwareness { x = 0; y = 400; }
        metadata Layout about BlueDogRequirementsEnvironment::envelopeTransition { x = 320; y = 400; }
        metadata Layout about BlueDogRequirements::environmentalEnvelope { x = 640; y = 400; }
        metadata Layout about BlueDogRequirements::ingressResponse { x = 960; y = 400; }
        metadata Layout about BlueDogRequirementsOperation::invalidTimestampMarking { x = 0; y = 800; }
        metadata Layout about BlueDogRequirementsOperation::logGapIndication { x = 320; y = 800; }
        metadata Layout about BlueDogRequirementsOperation::logInterruptionDurability { x = 640; y = 800; }
        metadata Layout about BlueDogRequirementsOperation::logRetention { x = 960; y = 800; }
        metadata Layout about BlueDogRequirementsOperation::logTimestampAccuracy { x = 0; y = 1200; }
        metadata Layout about BlueDogRequirements::lowEnergyRecovery { x = 320; y = 1200; }
        metadata Layout about BlueDogRequirements::missionEvidence { x = 640; y = 1200; }
        metadata Layout about BlueDogRequirements::multiDayEndurance { x = 960; y = 1200; }
        metadata Layout about BlueDogRequirements::navigationAndControl { x = 0; y = 1600; }
        metadata Layout about BlueDogRequirementsOperation::navigationAvailability { x = 320; y = 1600; }
        metadata Layout about BlueDogRequirementsOperation::periodicLogCadence { x = 640; y = 1600; }
        metadata Layout about BlueDogRequirementsOperation::qualificationPersistence { x = 960; y = 1600; }
        metadata Layout about BlueDogRequirements::resetRecovery { x = 0; y = 2000; }
        metadata Layout about BlueDogRequirements::roundTrip { x = 320; y = 2000; }
        metadata Layout about BlueDogRequirements::emergencyControl { x = 640; y = 2000; }
        metadata Layout about GorgeChallenge::courseCompletion { x = 960; y = 2000; }
        metadata Layout about GorgeChallenge::emergencyIntervention { x = 0; y = 2400; }
        metadata Layout about GorgeChallenge::liveObservation { x = 320; y = 2400; }
        metadata Layout about GorgeChallenge::sailingPropulsion { x = 640; y = 2400; }
        metadata Layout about GorgeChallenge::transGorgeChallenge { x = 960; y = 2400; }
        metadata Layout about GorgeChallenge::unassistedAttempt { x = 0; y = 2800; }
    }
}
```

</details>

## Onboard decisions during service outages

A weather-service outage differs from an invalid forecast. The boat may continue using an applicable held forecast; it must respond when that basis no longer supports continued operation.

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view SRR_Thread_autonomy::thread direction=BT statements=true
package SRR_Thread_autonomy {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        filter @SysML::RequirementUsage;
        expose GorgeChallenge::transGorgeChallenge;
        expose GorgeChallenge::communicationOutageAutonomy;
        expose GorgeChallenge::weatherOutageContinuation;
        expose GorgeChallenge::forecastAdmission;
        expose GorgeChallenge::unassistedAttempt;
        expose GorgeChallenge::liveObservation;
        metadata Layout about GorgeChallenge::transGorgeChallenge { x = 0; y = 0; }
        metadata Layout about GorgeChallenge::communicationOutageAutonomy { x = 320; y = 0; }
        metadata Layout about GorgeChallenge::weatherOutageContinuation { x = 640; y = 0; }
        metadata Layout about GorgeChallenge::forecastAdmission { x = 0; y = 400; }
        metadata Layout about GorgeChallenge::unassistedAttempt { x = 320; y = 400; }
        metadata Layout about GorgeChallenge::liveObservation { x = 640; y = 400; }
    }
}
```

</details>

**Continue:** [Candidate results](../results.md), or return to the [requirements overview](../requirements.md).
