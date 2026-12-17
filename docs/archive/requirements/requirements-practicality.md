# Manufacturing, handling and serviceability

**Historical study** · [Scope](../../archive.md) · [Current science mission](../../index.md)

> **Gorge archive.** These are historical passage obligations. Use the [active SC-01 register](../requirements.md) for environmental monitoring.

[Requirements overview](../requirements.md) · [Current assessment](../current-assessment.md)

I want to manufacture, transport, assemble, launch and retrieve the boat myself. Printed parts must fit my 250 × 250 × 250 mm printer; assembled structures may be larger. Those owner constraints shape the construction and handling of the intended IC-01-scale first build.

## Construction

The owner-selected printer envelope and construction process are design constraints. The sizing study assumes 230 mm tiles for seams and mass. Actual tiles may be larger when their complete print job, including supports and clearance, fits the owner-selected 250 mm cube.

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view Page_practicality_construction::thread direction=BT statements=true
package Page_practicality_construction {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        expose BlueDog::DesignIntent;
        expose BlueDogRequirements::desktopManufacture;
        expose BlueDogRequirementsStructure::hybridConstruction;
        expose BlueDogRequirementsStructure::printTileEnvelope;
        metadata Layout about BlueDog::DesignIntent { x = 0; y = 0; }
        metadata Layout about BlueDogRequirements::desktopManufacture { x = 400; y = 0; }
        metadata Layout about BlueDogRequirementsStructure::hybridConstruction { x = 800; y = 0; }
        metadata Layout about BlueDogRequirementsStructure::printTileEnvelope { x = 0; y = 400; }
    }
}
```

The structural tile envelope refines the same owner printer limit; its verification also requires an accepted build configuration.

```sysml-view Page_practicality_printEnvelope::thread direction=BT statements=true
package Page_practicality_printEnvelope {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        filter @SysML::RequirementUsage;
        expose BlueDogRequirements::desktopManufacture;
        expose BlueDogRequirementsStructure::printTileEnvelope;
        metadata Layout about BlueDogRequirements::desktopManufacture { x = 0; y = 0; }
        metadata Layout about BlueDogRequirementsStructure::printTileEnvelope { x = 0; y = 300; }
    }
}
```
</details>

## Construction qualification

Load, deflection, wet laminate coupon and glass-to-print bond criteria establish whether the chosen process can carry the modeled loads. These requirements derive from structural integrity; selecting the construction process does not demonstrate compliance. Material strength and stiffness are qualified inputs, not fixed minimum targets. Functional deformation limits require evidence; the preliminary sizing percentages do not close these requirements. See [requirements versus design assumptions](../methods/modeling.md#requirements-versus-design-assumptions).

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view Page_practicality_materials::thread direction=BT statements=true
package Page_practicality_materials {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        filter @SysML::RequirementUsage;
        expose GorgeChallenge::transGorgeChallenge;
        expose GorgeChallenge::courseCompletion;
        expose GorgeChallenge::sailingPropulsion;
        expose BlueDogRequirements::roundTrip;
        expose BlueDogRequirements::environmentalEnvelope;
        expose BlueDogRequirements::marineDurability;
        expose BlueDogRequirementsEnvironment::wetMechanicalIntegrity;
        expose BlueDogRequirementsStructure::structuralIntegrity;
        expose BlueDogRequirementsStructure::wetCouponStrength;
        expose BlueDogRequirementsStructure::wetCouponStiffness;
        expose BlueDogRequirementsStructure::bondProof;
        expose BlueDogRequirementsStructure::bendingStrength;
        expose BlueDogRequirementsStructure::appendageDeflection;
        expose BlueDogRequirementsStructure::hullDeflection;
        expose BlueDogRequirementsStructure::panelStrength;
        expose BlueDogRequirementsStructure::panelDeflection;
        expose BlueDogRequirementsStructure::rootProofLoad;
        metadata Layout about GorgeChallenge::transGorgeChallenge { x = 0; y = 0; }
        metadata Layout about GorgeChallenge::courseCompletion { x = 320; y = 0; }
        metadata Layout about GorgeChallenge::sailingPropulsion { x = 640; y = 0; }
        metadata Layout about BlueDogRequirements::roundTrip { x = 960; y = 0; }
        metadata Layout about BlueDogRequirements::environmentalEnvelope { x = 0; y = 400; }
        metadata Layout about BlueDogRequirements::marineDurability { x = 320; y = 400; }
        metadata Layout about BlueDogRequirementsEnvironment::wetMechanicalIntegrity { x = 640; y = 400; }
        metadata Layout about BlueDogRequirementsStructure::structuralIntegrity { x = 960; y = 400; }
        metadata Layout about BlueDogRequirementsStructure::wetCouponStrength { x = 0; y = 800; }
        metadata Layout about BlueDogRequirementsStructure::wetCouponStiffness { x = 320; y = 800; }
        metadata Layout about BlueDogRequirementsStructure::bondProof { x = 640; y = 800; }
        metadata Layout about BlueDogRequirementsStructure::bendingStrength { x = 960; y = 800; }
        metadata Layout about BlueDogRequirementsStructure::appendageDeflection { x = 0; y = 1200; }
        metadata Layout about BlueDogRequirementsStructure::hullDeflection { x = 320; y = 1200; }
        metadata Layout about BlueDogRequirementsStructure::panelStrength { x = 640; y = 1200; }
        metadata Layout about BlueDogRequirementsStructure::panelDeflection { x = 960; y = 1200; }
        metadata Layout about BlueDogRequirementsStructure::rootProofLoad { x = 0; y = 1600; }
    }
}
```

</details>

[Structural load and deflection requirements](../structures-and-recovery.md)

<a id="transport-and-manufacture"></a>

## Transport and handling

Assess the assembled mass, component breakdown and handling aids together. One-person operation must work at the actual launch and retrieval sites, not only in the workshop.

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view Page_practicality_23::thread direction=BT statements=true
package Page_practicality_23 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        filter @SysML::RequirementUsage;
        expose BlueDogRequirementsHandling::liftMass;
        expose BlueDogRequirementsHandling::packDuration;
        expose BlueDogRequirementsHandling::setupDuration;
        expose BlueDogRequirementsHandling::soloLaunch;
        expose BlueDogRequirementsHandling::soloRetrieval;
        expose BlueDogRequirementsHandling::soloTransport;
        expose BlueDogRequirements::transportability;
        metadata Layout about BlueDogRequirementsHandling::liftMass { x = 0; y = 0; }
        metadata Layout about BlueDogRequirementsHandling::packDuration { x = 320; y = 0; }
        metadata Layout about BlueDogRequirementsHandling::setupDuration { x = 640; y = 0; }
        metadata Layout about BlueDogRequirementsHandling::soloLaunch { x = 960; y = 0; }
        metadata Layout about BlueDogRequirementsHandling::soloRetrieval { x = 0; y = 400; }
        metadata Layout about BlueDogRequirementsHandling::soloTransport { x = 320; y = 400; }
        metadata Layout about BlueDogRequirements::transportability { x = 640; y = 400; }
    }
}
```

</details>


## Serviceability

Inspection, repair and replacement need accessible interfaces. Those practical tasks belong in the design before the sealed installation is built.

<details>
<summary>Model relationships and authoritative requirement statements</summary>

```sysml-view Page_practicality_24::thread direction=BT statements=true
package Page_practicality_24 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view thread : GeneralView {
        filter @SysML::RequirementUsage;
        expose BlueDogRequirementsHandling::nondestructiveService;
        expose BlueDogRequirementsHandling::postServiceActuation;
        expose BlueDogRequirementsHandling::postServiceSealing;
        expose BlueDogRequirementsHandling::replacementDuration;
        expose BlueDogRequirementsHandling::batteryServiceIsolation;
        expose BlueDogRequirements::serviceability;
        metadata Layout about BlueDogRequirementsHandling::nondestructiveService { x = 0; y = 0; }
        metadata Layout about BlueDogRequirementsHandling::postServiceActuation { x = 320; y = 0; }
        metadata Layout about BlueDogRequirementsHandling::postServiceSealing { x = 640; y = 0; }
        metadata Layout about BlueDogRequirementsHandling::batteryServiceIsolation { x = 320; y = 400; }
        metadata Layout about BlueDogRequirementsHandling::replacementDuration { x = 960; y = 0; }
        metadata Layout about BlueDogRequirements::serviceability { x = 0; y = 400; }
    }
}
```

</details>

**Continue:** [Candidate results](../results.md), or return to the [requirements overview](../requirements.md).
