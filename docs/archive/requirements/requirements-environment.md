# Environment, durability and casualty recovery

**Historical study** · [Scope](../../archive.md) · [Current science mission](../../index.md)

> **Gorge archive.** These are historical passage obligations. Use the [active SC-01 register](../requirements.md) for environmental monitoring.

[Requirements overview](../requirements.md) · [Current assessment](../current-assessment.md)

The boat must keep its essential functions within a declared operating envelope and recover when it cannot continue safely. That includes wet structures and electronics, weeds, capsize and retention of damaged components. N-003 addresses capsize recovery and N-004 addresses vegetation resilience. Each has its own planned assessment. Self-righting is one recovery solution; powered inverted recovery is another, but motor use ends qualification.

## Operating environments

Operational and casualty exposures serve different decisions. Wind, current, waves, temperature and visibility must be assessed in relevant combinations rather than treated as unrelated worst-case numbers.

### Gorge conditions and survival transitions

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view Page_environment_12::thread direction=BT statements=true
package Page_environment_12 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        filter @SysML::RequirementUsage;
        expose BlueDogRequirementsOperation::challengeMotorInhibition;
        expose BlueDogRequirements::energyAwareness;
        expose BlueDogRequirementsEnvironment::envelopeTransition;
        expose BlueDogRequirements::environmentalEnvelope;
        expose BlueDogRequirementsEnvironment::freshwaterExposure;
        expose BlueDogRequirementsEnvironment::gorgeCurrent;
        expose BlueDogRequirementsEnvironment::gorgeEnvironment;
        expose BlueDogRequirementsEnvironment::gorgeSurvivalWaves;
        expose BlueDogRequirementsEnvironment::gorgeSurvivalWind;
        expose BlueDogRequirementsEnvironment::gorgeWaves;
        expose BlueDogRequirementsEnvironment::gorgeWind;
        expose BlueDogRequirements::ingressResponse;
        expose BlueDogRequirements::lowEnergyRecovery;
        expose BlueDogRequirements::marineDurability;
        expose BlueDogRequirements::missionEvidence;
        expose BlueDogRequirementsSurvival::motorQualificationInvariant;
        expose BlueDogRequirements::multiDayEndurance;
        expose BlueDogRequirementsOperation::periodicLogCadence;
        expose BlueDogRequirements::recoveryPropulsion;
        expose BlueDogRequirementsEnvironment::recoveryPropulsorWeeds;
        expose BlueDogRequirements::resetRecovery;
        expose BlueDogRequirementsSurvival::resumptionBlockEvidence;
        expose BlueDogRequirements::roundTrip;
        expose BlueDogRequirements::emergencyControl;
        expose BlueDogRequirementsSurvival::sailingResumptionDeadline;
        expose BlueDogRequirementsSurvival::sailingResumptionInhibition;
        expose BlueDogRequirements::capsizeResilience;
        expose BlueDogRequirementsWind::vegetationResilience;
        expose BlueDogRequirementsEnvironment::submergedWeedPassage;
        expose BlueDogRequirementsSurvival::survivalEntryDeadline;
        expose BlueDogRequirementsSurvival::survivalTransitionRecording;
        expose BlueDogRequirementsEnvironment::weedBlockageResponse;
        expose BlueDogRequirementsEnvironment::weedSnagShedding;
        expose GorgeChallenge::courseCompletion;
        expose GorgeChallenge::emergencyIntervention;
        expose GorgeChallenge::sailingPropulsion;
        expose GorgeChallenge::transGorgeChallenge;
        expose GorgeChallenge::unassistedAttempt;
        metadata Layout about BlueDogRequirementsOperation::challengeMotorInhibition { x = 0; y = 0; }
        metadata Layout about BlueDogRequirements::energyAwareness { x = 320; y = 0; }
        metadata Layout about BlueDogRequirementsEnvironment::envelopeTransition { x = 640; y = 0; }
        metadata Layout about BlueDogRequirements::environmentalEnvelope { x = 960; y = 0; }
        metadata Layout about BlueDogRequirementsEnvironment::freshwaterExposure { x = 0; y = 400; }
        metadata Layout about BlueDogRequirementsEnvironment::gorgeCurrent { x = 320; y = 400; }
        metadata Layout about BlueDogRequirementsEnvironment::gorgeEnvironment { x = 640; y = 400; }
        metadata Layout about BlueDogRequirementsEnvironment::gorgeSurvivalWaves { x = 960; y = 400; }
        metadata Layout about BlueDogRequirementsEnvironment::gorgeSurvivalWind { x = 0; y = 800; }
        metadata Layout about BlueDogRequirementsEnvironment::gorgeWaves { x = 320; y = 800; }
        metadata Layout about BlueDogRequirementsEnvironment::gorgeWind { x = 640; y = 800; }
        metadata Layout about BlueDogRequirements::ingressResponse { x = 960; y = 800; }
        metadata Layout about BlueDogRequirements::lowEnergyRecovery { x = 0; y = 1200; }
        metadata Layout about BlueDogRequirements::marineDurability { x = 320; y = 1200; }
        metadata Layout about BlueDogRequirements::missionEvidence { x = 640; y = 1200; }
        metadata Layout about BlueDogRequirementsSurvival::motorQualificationInvariant { x = 960; y = 1200; }
        metadata Layout about BlueDogRequirements::multiDayEndurance { x = 0; y = 1600; }
        metadata Layout about BlueDogRequirementsOperation::periodicLogCadence { x = 320; y = 1600; }
        metadata Layout about BlueDogRequirements::recoveryPropulsion { x = 640; y = 1600; }
        metadata Layout about BlueDogRequirementsEnvironment::recoveryPropulsorWeeds { x = 960; y = 1600; }
        metadata Layout about BlueDogRequirements::resetRecovery { x = 0; y = 2000; }
        metadata Layout about BlueDogRequirementsSurvival::resumptionBlockEvidence { x = 320; y = 2000; }
        metadata Layout about BlueDogRequirements::roundTrip { x = 640; y = 2000; }
        metadata Layout about BlueDogRequirements::emergencyControl { x = 960; y = 2000; }
        metadata Layout about BlueDogRequirementsSurvival::sailingResumptionDeadline { x = 0; y = 2400; }
        metadata Layout about BlueDogRequirementsSurvival::sailingResumptionInhibition { x = 320; y = 2400; }
        metadata Layout about BlueDogRequirements::capsizeResilience { x = 640; y = 2400; }
        metadata Layout about BlueDogRequirementsWind::vegetationResilience { x = 800; y = 2580; }
        metadata Layout about BlueDogRequirementsEnvironment::submergedWeedPassage { x = 960; y = 2400; }
        metadata Layout about BlueDogRequirementsSurvival::survivalEntryDeadline { x = 0; y = 2800; }
        metadata Layout about BlueDogRequirementsSurvival::survivalTransitionRecording { x = 320; y = 2800; }
        metadata Layout about BlueDogRequirementsEnvironment::weedBlockageResponse { x = 640; y = 2800; }
        metadata Layout about BlueDogRequirementsEnvironment::weedSnagShedding { x = 960; y = 2800; }
        metadata Layout about GorgeChallenge::courseCompletion { x = 0; y = 3200; }
        metadata Layout about GorgeChallenge::emergencyIntervention { x = 320; y = 3200; }
        metadata Layout about GorgeChallenge::sailingPropulsion { x = 640; y = 3200; }
        metadata Layout about GorgeChallenge::transGorgeChallenge { x = 960; y = 3200; }
        metadata Layout about GorgeChallenge::unassistedAttempt { x = 0; y = 3600; }
    }
}
```

</details>

### Temperature, humidity and visibility

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view Page_environment_13::thread direction=BT statements=true
package Page_environment_13 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        filter @SysML::RequirementUsage;
        expose BlueDogRequirementsEnvironment::airTemperature;
        expose BlueDogRequirementsEnvironment::calmOperation;
        expose BlueDogRequirementsEnvironment::envelopeTransition;
        expose BlueDogRequirements::environmentalEnvelope;
        expose BlueDogRequirementsEnvironment::humidity;
        expose BlueDogRequirements::marineDurability;
        expose BlueDogRequirementsSurvival::restrictedVisibilityCollisionAssessment;
        expose BlueDogRequirementsSurvival::restrictedVisibilityEntry;
        expose BlueDogRequirementsSurvival::restrictedVisibilityEvidence;
        expose BlueDogRequirements::roundTrip;
        expose BlueDogRequirements::capsizeResilience;
        expose BlueDogRequirementsWind::vegetationResilience;
        expose BlueDogRequirementsEnvironment::visibility;
        expose BlueDogRequirementsSurvival::visibilityNavigationCapability;
        expose BlueDogRequirementsSurvival::visibilityTrafficCapability;
        expose BlueDogRequirementsEnvironment::waterTemperature;
        expose GorgeChallenge::courseCompletion;
        expose GorgeChallenge::sailingPropulsion;
        expose GorgeChallenge::transGorgeChallenge;
        metadata Layout about BlueDogRequirementsEnvironment::airTemperature { x = 0; y = 0; }
        metadata Layout about BlueDogRequirementsEnvironment::calmOperation { x = 320; y = 0; }
        metadata Layout about BlueDogRequirementsEnvironment::envelopeTransition { x = 640; y = 0; }
        metadata Layout about BlueDogRequirements::environmentalEnvelope { x = 960; y = 0; }
        metadata Layout about BlueDogRequirementsEnvironment::humidity { x = 0; y = 400; }
        metadata Layout about BlueDogRequirements::marineDurability { x = 320; y = 400; }
        metadata Layout about BlueDogRequirementsSurvival::restrictedVisibilityCollisionAssessment { x = 640; y = 400; }
        metadata Layout about BlueDogRequirementsSurvival::restrictedVisibilityEntry { x = 960; y = 400; }
        metadata Layout about BlueDogRequirementsSurvival::restrictedVisibilityEvidence { x = 0; y = 800; }
        metadata Layout about BlueDogRequirements::roundTrip { x = 320; y = 800; }
        metadata Layout about BlueDogRequirements::capsizeResilience { x = 640; y = 800; }
        metadata Layout about BlueDogRequirementsWind::vegetationResilience { x = 800; y = 980; }
        metadata Layout about BlueDogRequirementsEnvironment::visibility { x = 960; y = 800; }
        metadata Layout about BlueDogRequirementsSurvival::visibilityNavigationCapability { x = 0; y = 1200; }
        metadata Layout about BlueDogRequirementsSurvival::visibilityTrafficCapability { x = 320; y = 1200; }
        metadata Layout about BlueDogRequirementsEnvironment::waterTemperature { x = 640; y = 1200; }
        metadata Layout about GorgeChallenge::courseCompletion { x = 960; y = 1200; }
        metadata Layout about GorgeChallenge::sailingPropulsion { x = 0; y = 1600; }
        metadata Layout about GorgeChallenge::transGorgeChallenge { x = 320; y = 1600; }
    }
}
```

</details>

### Inactive ocean-study conditions

These ocean limits are retained only to interpret out-of-scope studies. They do not define a planned voyage, constrain Gorge acceptance or supply an environmental profile for Columbia River sampling.

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view Page_environment_14::thread direction=BT statements=true
package Page_environment_14 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        filter @SysML::RequirementUsage;
        expose BlueDogRequirementsEnvironment::oceanCurrent;
        expose BlueDogRequirementsEnvironment::oceanEnvironment;
        expose BlueDogRequirementsEnvironment::oceanSurvivalWaves;
        expose BlueDogRequirementsEnvironment::oceanSurvivalWind;
        expose BlueDogRequirementsEnvironment::oceanWaves;
        expose BlueDogRequirementsEnvironment::oceanWind;
        expose BlueDogRequirementsEnvironment::saltwaterExposure;
        metadata Layout about BlueDogRequirementsEnvironment::oceanCurrent { x = 960; y = 0; }
        metadata Layout about BlueDogRequirementsEnvironment::oceanEnvironment { x = 0; y = 400; }
        metadata Layout about BlueDogRequirementsEnvironment::oceanSurvivalWaves { x = 320; y = 400; }
        metadata Layout about BlueDogRequirementsEnvironment::oceanSurvivalWind { x = 640; y = 400; }
        metadata Layout about BlueDogRequirementsEnvironment::oceanWaves { x = 960; y = 400; }
        metadata Layout about BlueDogRequirementsEnvironment::oceanWind { x = 0; y = 800; }
        metadata Layout about BlueDogRequirementsEnvironment::saltwaterExposure { x = 640; y = 800; }
    }
}
```

</details>


## Marine exposure and integrity

Wet material behavior, sealing and ingress response connect the environmental envelope to flotation, structure and essential electronics.

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view Page_environment_15::thread direction=BT statements=true
package Page_environment_15 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        filter @SysML::RequirementUsage;
        expose BlueDogRequirementsSurvival::batteryChargeTemperatureInhibition;
        expose BlueDogRequirementsEnvironment::enclosureSealing;
        expose BlueDogRequirements::environmentalEnvelope;
        expose BlueDogRequirementsEnvironment::freshwaterExposure;
        expose BlueDogRequirementsEnvironment::gorgeEnvironment;
        expose BlueDogRequirementsSurvival::hotSunBatteryTemperature;
        expose BlueDogRequirementsSurvival::hotSunElectronicsOperation;
        expose BlueDogRequirements::marineDurability;
        expose BlueDogRequirementsEnvironment::printedMaterialAging;
        expose BlueDogRequirements::roundTrip;
        expose BlueDogRequirementsEnvironment::solarHeating;
        expose BlueDogRequirementsSurvival::wetConductorResistance;
        expose BlueDogRequirementsEnvironment::wetElectricalIntegrity;
        expose BlueDogRequirementsSurvival::wetInsulationResistance;
        expose BlueDogRequirementsSurvival::wetJointIntegrity;
        expose BlueDogRequirementsEnvironment::wetMechanicalIntegrity;
        expose BlueDogRequirementsSurvival::wetMechanismTravel;
        expose GorgeChallenge::courseCompletion;
        expose GorgeChallenge::sailingPropulsion;
        expose GorgeChallenge::transGorgeChallenge;
        metadata Layout about BlueDogRequirementsSurvival::batteryChargeTemperatureInhibition { x = 0; y = 0; }
        metadata Layout about BlueDogRequirementsEnvironment::enclosureSealing { x = 320; y = 0; }
        metadata Layout about BlueDogRequirements::environmentalEnvelope { x = 640; y = 0; }
        metadata Layout about BlueDogRequirementsEnvironment::freshwaterExposure { x = 960; y = 0; }
        metadata Layout about BlueDogRequirementsEnvironment::gorgeEnvironment { x = 0; y = 400; }
        metadata Layout about BlueDogRequirementsSurvival::hotSunBatteryTemperature { x = 320; y = 400; }
        metadata Layout about BlueDogRequirementsSurvival::hotSunElectronicsOperation { x = 640; y = 400; }
        metadata Layout about BlueDogRequirements::marineDurability { x = 960; y = 400; }
        metadata Layout about BlueDogRequirementsEnvironment::printedMaterialAging { x = 0; y = 800; }
        metadata Layout about BlueDogRequirements::roundTrip { x = 320; y = 800; }
        metadata Layout about BlueDogRequirementsEnvironment::solarHeating { x = 640; y = 800; }
        metadata Layout about BlueDogRequirementsSurvival::wetConductorResistance { x = 960; y = 800; }
        metadata Layout about BlueDogRequirementsEnvironment::wetElectricalIntegrity { x = 0; y = 1200; }
        metadata Layout about BlueDogRequirementsSurvival::wetInsulationResistance { x = 320; y = 1200; }
        metadata Layout about BlueDogRequirementsSurvival::wetJointIntegrity { x = 640; y = 1200; }
        metadata Layout about BlueDogRequirementsEnvironment::wetMechanicalIntegrity { x = 960; y = 1200; }
        metadata Layout about BlueDogRequirementsSurvival::wetMechanismTravel { x = 0; y = 1600; }
        metadata Layout about GorgeChallenge::courseCompletion { x = 320; y = 1600; }
        metadata Layout about GorgeChallenge::sailingPropulsion { x = 640; y = 1600; }
        metadata Layout about GorgeChallenge::transGorgeChallenge { x = 960; y = 1600; }
    }
}
```

</details>


## Stability and capsize recovery

Capsize alone need not end the attempt. Unassisted recovery may preserve qualification if no motor or outside intervention is used and the required safety capabilities remain available. The physical test must establish the actual recovery behavior.

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view Page_environment_16::thread direction=BT statements=true
package Page_environment_16 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        filter @SysML::RequirementUsage;
        expose BlueDogRequirementsSurvival::capsizeBallastRetention;
        expose BlueDogRequirementsEnvironment::capsizeControlRecovery;
        expose BlueDogRequirementsSurvival::capsizeElectronicsSealing;
        expose BlueDogRequirementsSurvival::capsizeGateProgressRetention;
        expose BlueDogRequirementsSurvival::capsizeQualificationRetention;
        expose BlueDogRequirementsSurvival::capsizeRestrictionRetention;
        expose BlueDogRequirementsSurvival::capsizeRigRetention;
        expose BlueDogRequirementsSurvival::controlRecoveryDeadline;
        expose BlueDogRequirements::environmentalEnvelope;
        expose BlueDogRequirementsEnvironment::gorgeEnvironment;
        expose BlueDogRequirements::recoveryPropulsion;
        expose BlueDogRequirementsEnvironment::recoveryPropulsorWeeds;
        expose BlueDogRequirementsSurvival::rightingDeadline;
        expose BlueDogRequirements::roundTrip;
        expose BlueDogRequirements::emergencyControl;
        expose BlueDogRequirementsEnvironment::selfRighting;
        expose BlueDogRequirements::capsizeResilience;
        expose BlueDogRequirementsWind::vegetationResilience;
        expose BlueDogRequirementsEnvironment::submergedWeedPassage;
        expose BlueDogRequirementsEnvironment::weedBlockageResponse;
        expose BlueDogRequirementsEnvironment::weedSnagShedding;
        expose GorgeChallenge::courseCompletion;
        expose GorgeChallenge::emergencyIntervention;
        expose GorgeChallenge::sailingPropulsion;
        expose GorgeChallenge::transGorgeChallenge;
        metadata Layout about BlueDogRequirementsSurvival::capsizeBallastRetention { x = 0; y = 0; }
        metadata Layout about BlueDogRequirementsEnvironment::capsizeControlRecovery { x = 320; y = 0; }
        metadata Layout about BlueDogRequirementsSurvival::capsizeElectronicsSealing { x = 640; y = 0; }
        metadata Layout about BlueDogRequirementsSurvival::capsizeGateProgressRetention { x = 960; y = 0; }
        metadata Layout about BlueDogRequirementsSurvival::capsizeQualificationRetention { x = 0; y = 400; }
        metadata Layout about BlueDogRequirementsSurvival::capsizeRestrictionRetention { x = 320; y = 400; }
        metadata Layout about BlueDogRequirementsSurvival::capsizeRigRetention { x = 640; y = 400; }
        metadata Layout about BlueDogRequirementsSurvival::controlRecoveryDeadline { x = 960; y = 400; }
        metadata Layout about BlueDogRequirements::environmentalEnvelope { x = 0; y = 800; }
        metadata Layout about BlueDogRequirementsEnvironment::gorgeEnvironment { x = 320; y = 800; }
        metadata Layout about BlueDogRequirements::recoveryPropulsion { x = 640; y = 800; }
        metadata Layout about BlueDogRequirementsEnvironment::recoveryPropulsorWeeds { x = 960; y = 800; }
        metadata Layout about BlueDogRequirementsSurvival::rightingDeadline { x = 0; y = 1200; }
        metadata Layout about BlueDogRequirements::roundTrip { x = 320; y = 1200; }
        metadata Layout about BlueDogRequirements::emergencyControl { x = 640; y = 1200; }
        metadata Layout about BlueDogRequirementsEnvironment::selfRighting { x = 960; y = 1200; }
        metadata Layout about BlueDogRequirements::capsizeResilience { x = 0; y = 1600; }
        metadata Layout about BlueDogRequirementsWind::vegetationResilience { x = 160; y = 1780; }
        metadata Layout about BlueDogRequirementsEnvironment::submergedWeedPassage { x = 320; y = 1600; }
        metadata Layout about BlueDogRequirementsEnvironment::weedBlockageResponse { x = 640; y = 1600; }
        metadata Layout about BlueDogRequirementsEnvironment::weedSnagShedding { x = 960; y = 1600; }
        metadata Layout about GorgeChallenge::courseCompletion { x = 0; y = 2000; }
        metadata Layout about GorgeChallenge::emergencyIntervention { x = 320; y = 2000; }
        metadata Layout about GorgeChallenge::sailingPropulsion { x = 640; y = 2000; }
        metadata Layout about GorgeChallenge::transGorgeChallenge { x = 960; y = 2000; }
    }
}
```

</details>


## Weed tolerance

Fouling can reduce steering and recovery authority before it stops the boat completely. Detection and response therefore belong alongside the appendage and propulsor design.

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view Page_environment_17::thread direction=BT statements=true
package Page_environment_17 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        filter @SysML::RequirementUsage;
        expose BlueDogRequirementsOperation::challengeMotorInhibition;
        expose BlueDogRequirements::energyAwareness;
        expose BlueDogRequirementsEnvironment::envelopeTransition;
        expose BlueDogRequirements::environmentalEnvelope;
        expose BlueDogRequirementsEnvironment::gorgeEnvironment;
        expose BlueDogRequirements::ingressResponse;
        expose BlueDogRequirementsSurvival::lockedPropulsorShutdown;
        expose BlueDogRequirements::lowEnergyRecovery;
        expose BlueDogRequirementsSurvival::motorQualificationInvariant;
        expose BlueDogRequirements::multiDayEndurance;
        expose BlueDogRequirementsSurvival::poweredWeedCurrent;
        expose BlueDogRequirementsSurvival::poweredWeedSpeed;
        expose BlueDogRequirementsSurvival::poweredWeedTemperature;
        expose BlueDogRequirements::recoveryPropulsion;
        expose BlueDogRequirementsEnvironment::recoveryPropulsorWeeds;
        expose BlueDogRequirements::resetRecovery;
        expose BlueDogRequirements::roundTrip;
        expose BlueDogRequirements::emergencyControl;
        expose BlueDogRequirements::capsizeResilience;
        expose BlueDogRequirementsWind::vegetationResilience;
        expose BlueDogRequirementsEnvironment::submergedWeedPassage;
        expose BlueDogRequirementsSurvival::weedBlockageContingency;
        expose BlueDogRequirementsSurvival::weedBlockageFault;
        expose BlueDogRequirementsSurvival::weedBlockageLocation;
        expose BlueDogRequirementsEnvironment::weedBlockageResponse;
        expose BlueDogRequirementsSurvival::weedPassageSpeed;
        expose BlueDogRequirementsSurvival::weedPassageSteering;
        expose BlueDogRequirementsEnvironment::weedSnagShedding;
        expose BlueDogRequirementsSurvival::weedSnagSpeedRecovery;
        expose BlueDogRequirementsSurvival::weedSnagSteeringRecovery;
        expose GorgeChallenge::courseCompletion;
        expose GorgeChallenge::emergencyIntervention;
        expose GorgeChallenge::sailingPropulsion;
        expose GorgeChallenge::transGorgeChallenge;
        expose GorgeChallenge::unassistedAttempt;
        metadata Layout about BlueDogRequirementsOperation::challengeMotorInhibition { x = 0; y = 0; }
        metadata Layout about BlueDogRequirements::energyAwareness { x = 320; y = 0; }
        metadata Layout about BlueDogRequirementsEnvironment::envelopeTransition { x = 640; y = 0; }
        metadata Layout about BlueDogRequirements::environmentalEnvelope { x = 960; y = 0; }
        metadata Layout about BlueDogRequirementsEnvironment::gorgeEnvironment { x = 0; y = 400; }
        metadata Layout about BlueDogRequirements::ingressResponse { x = 320; y = 400; }
        metadata Layout about BlueDogRequirementsSurvival::lockedPropulsorShutdown { x = 640; y = 400; }
        metadata Layout about BlueDogRequirements::lowEnergyRecovery { x = 960; y = 400; }
        metadata Layout about BlueDogRequirementsSurvival::motorQualificationInvariant { x = 0; y = 800; }
        metadata Layout about BlueDogRequirements::multiDayEndurance { x = 320; y = 800; }
        metadata Layout about BlueDogRequirementsSurvival::poweredWeedCurrent { x = 640; y = 800; }
        metadata Layout about BlueDogRequirementsSurvival::poweredWeedSpeed { x = 960; y = 800; }
        metadata Layout about BlueDogRequirementsSurvival::poweredWeedTemperature { x = 0; y = 1200; }
        metadata Layout about BlueDogRequirements::recoveryPropulsion { x = 320; y = 1200; }
        metadata Layout about BlueDogRequirementsEnvironment::recoveryPropulsorWeeds { x = 640; y = 1200; }
        metadata Layout about BlueDogRequirements::resetRecovery { x = 960; y = 1200; }
        metadata Layout about BlueDogRequirements::roundTrip { x = 0; y = 1600; }
        metadata Layout about BlueDogRequirements::emergencyControl { x = 320; y = 1600; }
        metadata Layout about BlueDogRequirements::capsizeResilience { x = 640; y = 1600; }
        metadata Layout about BlueDogRequirementsWind::vegetationResilience { x = 800; y = 1780; }
        metadata Layout about BlueDogRequirementsEnvironment::submergedWeedPassage { x = 960; y = 1600; }
        metadata Layout about BlueDogRequirementsSurvival::weedBlockageContingency { x = 0; y = 2000; }
        metadata Layout about BlueDogRequirementsSurvival::weedBlockageFault { x = 320; y = 2000; }
        metadata Layout about BlueDogRequirementsSurvival::weedBlockageLocation { x = 640; y = 2000; }
        metadata Layout about BlueDogRequirementsEnvironment::weedBlockageResponse { x = 960; y = 2000; }
        metadata Layout about BlueDogRequirementsSurvival::weedPassageSpeed { x = 0; y = 2400; }
        metadata Layout about BlueDogRequirementsSurvival::weedPassageSteering { x = 320; y = 2400; }
        metadata Layout about BlueDogRequirementsEnvironment::weedSnagShedding { x = 640; y = 2400; }
        metadata Layout about BlueDogRequirementsSurvival::weedSnagSpeedRecovery { x = 960; y = 2400; }
        metadata Layout about BlueDogRequirementsSurvival::weedSnagSteeringRecovery { x = 0; y = 2800; }
        metadata Layout about GorgeChallenge::courseCompletion { x = 320; y = 2800; }
        metadata Layout about GorgeChallenge::emergencyIntervention { x = 640; y = 2800; }
        metadata Layout about GorgeChallenge::sailingPropulsion { x = 960; y = 2800; }
        metadata Layout about GorgeChallenge::transGorgeChallenge { x = 0; y = 3200; }
        metadata Layout about GorgeChallenge::unassistedAttempt { x = 320; y = 3200; }
    }
}
```

</details>

## No littering and casualty recovery

The casualty case includes flotation, retained major components and a recoverable boat. Reaching a modeled shore approach does not establish capture, retention or retrieval.

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view SRR_Thread_environment::thread direction=BT statements=true
package SRR_Thread_environment {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        filter @SysML::RequirementUsage;
        expose GorgeChallenge::transGorgeChallenge;
        expose GorgeChallenge::noLittering;
        expose GorgeChallenge::casualtyFlotation;
        expose GorgeChallenge::majorComponentRetention;
        expose GorgeChallenge::capsizeRecovery;
        metadata Layout about GorgeChallenge::transGorgeChallenge { x = 0; y = 0; }
        metadata Layout about GorgeChallenge::noLittering { x = 320; y = 0; }
        metadata Layout about GorgeChallenge::casualtyFlotation { x = 640; y = 0; }
        metadata Layout about GorgeChallenge::majorComponentRetention { x = 0; y = 400; }
        metadata Layout about GorgeChallenge::capsizeRecovery { x = 320; y = 400; }
    }
}
```

</details>

**Continue:** [Candidate results](../results.md), or return to the [requirements overview](../requirements.md).
