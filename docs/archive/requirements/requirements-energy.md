# Energy and recovery propulsion

**Historical study** · [Scope](../../archive.md) · [Current science mission](../../index.md)

> **Gorge archive.** These are historical passage obligations. Use the [active SC-01 register](../requirements.md) for environmental monitoring.

[Requirements overview](../requirements.md) · [Current assessment](../current-assessment.md)

Energy is a mission capability: the boat needs enough usable storage and power delivery for the planned passage, while preserving its allocated recovery option. Low-energy behavior must protect navigation and collision avoidance before optional loads. IC-01 allocates a separate recovery battery; the [energy analysis](../energy.md) evaluates that design choice against these obligations.

## Energy awareness and low-energy response

Available energy and the configuration-specific reserve must be estimated often enough to act before the boat loses its recovery option. IC-01 protects onboard recovery-route energy. NR-01 protects essential onboard functions while team members locate and retrieve it by kayak; no recovery-motor reserve is imposed on NR-01. Optional payloads yield to essential functions.

### Preserving essential functions at low energy

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view Page_energy_8::thread direction=BT statements=true
package Page_energy_8 {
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
        expose BlueDogRequirementsOperation::lowEnergyCollisionContinuity;
        expose BlueDogRequirementsOperation::lowEnergyEntry;
        expose BlueDogRequirementsOperation::lowEnergyExit;
        expose BlueDogRequirementsOperation::brownoutRecovery;
        expose BlueDogRequirementsOperation::lowEnergyNavigationContinuity;
        expose BlueDogRequirementsOperation::lowEnergyPayloadInhibition;
        expose BlueDogRequirements::lowEnergyRecovery;
        expose BlueDogRequirements::missionEvidence;
        expose BlueDogRequirementsSurvival::motorQualificationInvariant;
        expose BlueDogRequirements::multiDayEndurance;
        expose BlueDogRequirements::navigationAndControl;
        expose BlueDogRequirementsOperation::navigationAvailability;
        expose BlueDogRequirementsOperation::payloadRestartPermission;
        expose BlueDogRequirementsOperation::periodicLogCadence;
        expose BlueDogRequirements::recoveryPropulsion;
        expose BlueDogRequirementsEnvironment::recoveryPropulsorWeeds;
        expose BlueDogRequirements::resetRecovery;
        expose BlueDogRequirements::roundTrip;
        expose BlueDogRequirements::emergencyControl;
        expose BlueDogRequirements::capsizeResilience;
        expose BlueDogRequirementsWind::vegetationResilience;
        expose BlueDogRequirementsOperation::telemetryDeliveryCadence;
        expose BlueDogRequirementsEnvironment::weedBlockageResponse;
        expose GorgeChallenge::courseCompletion;
        expose GorgeChallenge::emergencyIntervention;
        expose GorgeChallenge::liveObservation;
        expose GorgeChallenge::sailingPropulsion;
        expose GorgeChallenge::transGorgeChallenge;
        expose GorgeChallenge::unassistedAttempt;
        metadata Layout about GorgeChallenge::commandIntegrity { x = 960; y = 3200; }
        metadata Layout about BlueDogRequirementsOperation::challengeMotorInhibition { x = 0; y = 0; }
        metadata Layout about BlueDogRequirements::commandIntegrity { x = 320; y = 0; }
        metadata Layout about BlueDogRequirements::communications { x = 640; y = 0; }
        metadata Layout about BlueDogRequirementsOperation::criticalEventRecording { x = 960; y = 0; }
        metadata Layout about BlueDogRequirements::energyAwareness { x = 0; y = 400; }
        metadata Layout about BlueDogRequirementsEnvironment::envelopeTransition { x = 320; y = 400; }
        metadata Layout about BlueDogRequirements::environmentalEnvelope { x = 640; y = 400; }
        metadata Layout about BlueDogRequirements::ingressResponse { x = 960; y = 400; }
        metadata Layout about BlueDogRequirementsOperation::lowEnergyCollisionContinuity { x = 0; y = 800; }
        metadata Layout about BlueDogRequirementsOperation::lowEnergyEntry { x = 320; y = 800; }
        metadata Layout about BlueDogRequirementsOperation::brownoutRecovery { x = 960; y = 3200; }
        metadata Layout about BlueDogRequirementsOperation::lowEnergyExit { x = 640; y = 800; }
        metadata Layout about BlueDogRequirementsOperation::lowEnergyNavigationContinuity { x = 960; y = 800; }
        metadata Layout about BlueDogRequirementsOperation::lowEnergyPayloadInhibition { x = 0; y = 1200; }
        metadata Layout about BlueDogRequirements::lowEnergyRecovery { x = 320; y = 1200; }
        metadata Layout about BlueDogRequirements::missionEvidence { x = 640; y = 1200; }
        metadata Layout about BlueDogRequirementsSurvival::motorQualificationInvariant { x = 960; y = 1200; }
        metadata Layout about BlueDogRequirements::multiDayEndurance { x = 0; y = 1600; }
        metadata Layout about BlueDogRequirements::navigationAndControl { x = 320; y = 1600; }
        metadata Layout about BlueDogRequirementsOperation::navigationAvailability { x = 640; y = 1600; }
        metadata Layout about BlueDogRequirementsOperation::payloadRestartPermission { x = 960; y = 1600; }
        metadata Layout about BlueDogRequirementsOperation::periodicLogCadence { x = 0; y = 2000; }
        metadata Layout about BlueDogRequirements::recoveryPropulsion { x = 320; y = 2000; }
        metadata Layout about BlueDogRequirementsEnvironment::recoveryPropulsorWeeds { x = 640; y = 2000; }
        metadata Layout about BlueDogRequirements::resetRecovery { x = 960; y = 2000; }
        metadata Layout about BlueDogRequirements::roundTrip { x = 0; y = 2400; }
        metadata Layout about BlueDogRequirements::emergencyControl { x = 320; y = 2400; }
        metadata Layout about BlueDogRequirements::capsizeResilience { x = 640; y = 2400; }
        metadata Layout about BlueDogRequirementsWind::vegetationResilience { x = 800; y = 2580; }
        metadata Layout about BlueDogRequirementsOperation::telemetryDeliveryCadence { x = 960; y = 2400; }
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

### Estimating available energy and reserve

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view Page_energy_9::thread direction=BT statements=true
package Page_energy_9 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        filter @SysML::RequirementUsage;
        expose BlueDogRequirementsOperation::conservativeEnergyEstimate;
        expose BlueDogRequirements::energyAwareness;
        expose BlueDogRequirementsOperation::energyEstimateAccuracy;
        expose BlueDogRequirementsOperation::energyEstimateCadence;
        expose BlueDogRequirements::lowEnergyRecovery;
        expose BlueDogRequirements::multiDayEndurance;
        expose BlueDogRequirementsOperation::reserveEstimateCadence;
        expose BlueDogRequirements::roundTrip;
        expose GorgeChallenge::courseCompletion;
        expose GorgeChallenge::sailingPropulsion;
        expose GorgeChallenge::transGorgeChallenge;
        metadata Layout about BlueDogRequirementsOperation::conservativeEnergyEstimate { x = 0; y = 0; }
        metadata Layout about BlueDogRequirements::energyAwareness { x = 320; y = 0; }
        metadata Layout about BlueDogRequirementsOperation::energyEstimateAccuracy { x = 640; y = 0; }
        metadata Layout about BlueDogRequirementsOperation::energyEstimateCadence { x = 960; y = 0; }
        metadata Layout about BlueDogRequirements::lowEnergyRecovery { x = 0; y = 400; }
        metadata Layout about BlueDogRequirements::multiDayEndurance { x = 320; y = 400; }
        metadata Layout about BlueDogRequirementsOperation::reserveEstimateCadence { x = 640; y = 400; }
        metadata Layout about BlueDogRequirements::roundTrip { x = 960; y = 400; }
        metadata Layout about GorgeChallenge::courseCompletion { x = 0; y = 800; }
        metadata Layout about GorgeChallenge::sailingPropulsion { x = 320; y = 800; }
        metadata Layout about GorgeChallenge::transGorgeChallenge { x = 640; y = 800; }
    }
}
```

</details>


## Sustained energy feasibility

This repeating-energy objective belongs to future sustained operation. The current Gorge mission requires adequate energy and protected reserve throughout its finite campaign.

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view Page_energy_10::thread direction=BT statements=true
package Page_energy_10 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        filter @SysML::RequirementUsage;
        expose BlueDogRequirementsEnergy::energyEvidenceReadiness;
        expose BlueDogRequirements::multiDayEndurance;
        expose BlueDogRequirementsEnergy::peakSupplyCapability;
        expose BlueDogRequirements::recoveryEnergy;
        expose BlueDogRequirements::recoveryPropulsion;
        expose BlueDogRequirementsEnergy::repeatableCycleBalance;
        expose BlueDogRequirementsEnergy::harvestCampaignCoverage;
        expose BlueDogRequirements::roundTrip;
        expose BlueDogRequirements::emergencyControl;
        expose BlueDogRequirementsEnergy::sustainedEnergyFeasibility;
        expose BlueDogRequirementsEnergy::sustainedReserveProtection;
        expose GorgeChallenge::courseCompletion;
        expose GorgeChallenge::emergencyIntervention;
        expose GorgeChallenge::repeatedOperation;
        expose GorgeChallenge::sailingPropulsion;
        expose GorgeChallenge::transGorgeChallenge;
        metadata Layout about BlueDogRequirementsEnergy::energyEvidenceReadiness { x = 320; y = 0; }
        metadata Layout about BlueDogRequirements::multiDayEndurance { x = 640; y = 0; }
        metadata Layout about BlueDogRequirementsEnergy::peakSupplyCapability { x = 960; y = 0; }
        metadata Layout about BlueDogRequirements::recoveryEnergy { x = 0; y = 400; }
        metadata Layout about BlueDogRequirements::recoveryPropulsion { x = 320; y = 400; }
        metadata Layout about BlueDogRequirementsEnergy::repeatableCycleBalance { x = 640; y = 400; }
        metadata Layout about BlueDogRequirements::roundTrip { x = 960; y = 400; }
        metadata Layout about BlueDogRequirements::emergencyControl { x = 0; y = 800; }
        metadata Layout about BlueDogRequirementsEnergy::sustainedEnergyFeasibility { x = 320; y = 800; }
        metadata Layout about BlueDogRequirementsEnergy::sustainedReserveProtection { x = 640; y = 800; }
        metadata Layout about GorgeChallenge::courseCompletion { x = 960; y = 800; }
        metadata Layout about GorgeChallenge::emergencyIntervention { x = 0; y = 1200; }
        metadata Layout about GorgeChallenge::repeatedOperation { x = 320; y = 1200; }
        metadata Layout about GorgeChallenge::sailingPropulsion { x = 640; y = 1200; }
        metadata Layout about GorgeChallenge::transGorgeChallenge { x = 960; y = 1200; }
        metadata Layout about BlueDogRequirementsEnergy::harvestCampaignCoverage { x = 0; y = 1600; }
    }
}
```

</details>


## Recovery propulsion and reserves

The motor is inhibited during qualification. Recovery requires explicit authority, a fresh valid command and sufficient reserve; stopping the motor or restarting the controller does not restore the attempt.

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view Page_energy_11::thread direction=BT statements=true
package Page_energy_11 {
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
        expose BlueDogRequirementsSurvival::freshRecoveryCommand;
        expose BlueDogRequirements::ingressResponse;
        expose BlueDogRequirementsOperation::launchEnergyAdmission;
        expose BlueDogRequirements::lowEnergyRecovery;
        expose BlueDogRequirements::missionEvidence;
        expose BlueDogRequirementsSurvival::motorQualificationInvariant;
        expose BlueDogRequirements::multiDayEndurance;
        expose BlueDogRequirements::navigationAndControl;
        expose BlueDogRequirementsOperation::navigationAvailability;
        expose BlueDogRequirementsOperation::qualificationPersistence;
        expose BlueDogRequirements::recoveryEnergy;
        expose BlueDogRequirements::recoveryPropulsion;
        expose BlueDogRequirementsEnvironment::recoveryPropulsorWeeds;
        expose BlueDogRequirements::resetRecovery;
        expose BlueDogRequirements::roundTrip;
        expose BlueDogRequirements::emergencyControl;
        expose BlueDogRequirements::capsizeResilience;
        expose BlueDogRequirementsWind::vegetationResilience;
        expose BlueDogRequirementsEnergy::sustainedReserveProtection;
        expose BlueDogRequirementsEnvironment::weedBlockageResponse;
        expose GorgeChallenge::courseCompletion;
        expose GorgeChallenge::emergencyIntervention;
        expose GorgeChallenge::liveObservation;
        expose GorgeChallenge::sailingPropulsion;
        expose GorgeChallenge::transGorgeChallenge;
        expose GorgeChallenge::unassistedAttempt;
        metadata Layout about GorgeChallenge::commandIntegrity { x = 0; y = 3200; }
        metadata Layout about BlueDogRequirementsOperation::challengeMotorInhibition { x = 0; y = 0; }
        metadata Layout about BlueDogRequirements::commandIntegrity { x = 320; y = 0; }
        metadata Layout about BlueDogRequirements::communications { x = 640; y = 0; }
        metadata Layout about BlueDogRequirementsOperation::criticalEventRecording { x = 960; y = 0; }
        metadata Layout about BlueDogRequirements::energyAwareness { x = 0; y = 400; }
        metadata Layout about BlueDogRequirementsEnvironment::envelopeTransition { x = 320; y = 400; }
        metadata Layout about BlueDogRequirements::environmentalEnvelope { x = 640; y = 400; }
        metadata Layout about BlueDogRequirementsSurvival::freshRecoveryCommand { x = 960; y = 400; }
        metadata Layout about BlueDogRequirements::ingressResponse { x = 0; y = 800; }
        metadata Layout about BlueDogRequirementsOperation::launchEnergyAdmission { x = 320; y = 800; }
        metadata Layout about BlueDogRequirements::lowEnergyRecovery { x = 640; y = 800; }
        metadata Layout about BlueDogRequirements::missionEvidence { x = 960; y = 800; }
        metadata Layout about BlueDogRequirementsSurvival::motorQualificationInvariant { x = 0; y = 1200; }
        metadata Layout about BlueDogRequirements::multiDayEndurance { x = 320; y = 1200; }
        metadata Layout about BlueDogRequirements::navigationAndControl { x = 640; y = 1200; }
        metadata Layout about BlueDogRequirementsOperation::navigationAvailability { x = 960; y = 1200; }
        metadata Layout about BlueDogRequirementsOperation::qualificationPersistence { x = 0; y = 1600; }
        metadata Layout about BlueDogRequirements::recoveryEnergy { x = 320; y = 1600; }
        metadata Layout about BlueDogRequirements::recoveryPropulsion { x = 640; y = 1600; }
        metadata Layout about BlueDogRequirementsEnvironment::recoveryPropulsorWeeds { x = 960; y = 1600; }
        metadata Layout about BlueDogRequirements::resetRecovery { x = 0; y = 2000; }
        metadata Layout about BlueDogRequirements::roundTrip { x = 320; y = 2000; }
        metadata Layout about BlueDogRequirements::emergencyControl { x = 640; y = 2000; }
        metadata Layout about BlueDogRequirements::capsizeResilience { x = 960; y = 2000; }
        metadata Layout about BlueDogRequirementsWind::vegetationResilience { x = 1120; y = 2180; }
        metadata Layout about BlueDogRequirementsEnergy::sustainedReserveProtection { x = 0; y = 2400; }
        metadata Layout about BlueDogRequirementsEnvironment::weedBlockageResponse { x = 320; y = 2400; }
        metadata Layout about GorgeChallenge::courseCompletion { x = 640; y = 2400; }
        metadata Layout about GorgeChallenge::emergencyIntervention { x = 960; y = 2400; }
        metadata Layout about GorgeChallenge::liveObservation { x = 0; y = 2800; }
        metadata Layout about GorgeChallenge::sailingPropulsion { x = 320; y = 2800; }
        metadata Layout about GorgeChallenge::transGorgeChallenge { x = 640; y = 2800; }
        metadata Layout about GorgeChallenge::unassistedAttempt { x = 960; y = 2800; }
    }
}
```

</details>

**Continue:** [Candidate results](../results.md), or return to the [requirements overview](../requirements.md).
