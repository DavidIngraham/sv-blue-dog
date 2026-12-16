# Manufacturing, structure and recovery

[Science mission](index.md) · [Gorge archive](archive.md)

## Where does the science payload go?

The removable pack and instrument need independent access without disturbing the sealed core or bonded wing. I would start with a low pack position, a repeatable instrument datum and a removable ballast surrogate. Check cable strain, accessible service clearances, full and empty payload states, changing trim and the actual location of the water surface relative to the sensor.

Reweigh the complete assembly and test flotation, sealing, passive righting and retrieval with power removed. Retain the wing and rib studies as manufacturing evidence. Their mass distributions do not establish [SC-01](results.md) stability.

## Archived passage study

<details>
<summary>Historical configurations, calculations and engineering references</summary>

The [Gorge baseline](archive.md) below retains its original study assumptions. References to a current candidate, required voyage or qualification apply within that historical context only. Use the [SC-01 register](requirements.md) for the active mission.

**OOSEM:** Candidate physical architectures · [Current assessment](current-assessment.md)

Can I build a sufficiently stiff boat without making it too heavy, and will its shape and sealed volumes help it recover after an upset? These are coupled questions. More laminate adds stiffness and mass; where that mass sits changes stability. A sealed wing adds buoyancy when immersed, while a leaking wing may lose that buoyancy or carry trapped water. I need to evaluate the construction and recovery behavior together.

The original CAD work made construction part of the sizing problem. Printed walls and ribs, wet glass/epoxy, seams and finish contribute to mass. That design is historical; my first complete build will be a refined IC-01-scale boat. Component fixtures and coupons can answer construction questions before I commit to its geometry.

![SolidWorks rendering of the original testbed, showing the wing's internal structure and the hull, drive, keel and ballast arrangement.](figures/testbed-solidworks.png)

## Account for the whole structure

I count printed walls, ribs, laminate, joints and finish in the mass budget. I credit bending stiffness only where the structural model and material evidence support it. Coupon tests must establish properties under the intended wet and temperature conditions; assembly tests must then establish whether joints and attachments preserve the predicted load path.

![Construction section: a glass and epoxy skin surrounds the printed support and hollow interior.](figures/laminate-section.svg)

*Glass and epoxy form the outer skin around printed walls and ribs. The mass model includes both; the bending model credits the glass laminate.*

I initially used 10 GPa stiffness and 50 MPa strength to explore the laminate sizing. Those remain unverified study inputs, not material acceptance floors. Coupon evidence establishes the properties I can credit; geometry and reinforcement must then satisfy the applicable loads and validated functional deformation limits. The [design-basis record](methods/modeling.md#requirements-versus-design-assumptions) separates these inputs from requirements, including the preliminary pressure, freeboard, reserve-buoyancy and launch screens.

The current stiffness calculation uses finite laminate sections from inward offsets of the actual geometry. The calculation credits the glass laminate for bending while treating printed support, joints and attachments as separate evidence obligations.

<details>
<summary>Model links for strength, stiffness and proof-load checks</summary>

```sysml-view Page_structures_and_recovery_0::StrengthRelationships direction=BT
package Page_structures_and_recovery_0 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view StrengthRelationships : GeneralView {
        filter @SysML::RequirementUsage;
        expose BlueDogRequirementsStructure::structuralIntegrity;
        expose BlueDogRequirementsStructure::bendingStrength;
        expose BlueDogRequirementsStructure::panelStrength;
        expose BlueDogRequirementsStructure::rootProofLoad;
        metadata Layout about BlueDogRequirementsStructure::structuralIntegrity { x = 400; y = 0; }
        metadata Layout about BlueDogRequirementsStructure::bendingStrength { x = 0; y = 240; }
        metadata Layout about BlueDogRequirementsStructure::panelStrength { x = 400; y = 240; }
        metadata Layout about BlueDogRequirementsStructure::rootProofLoad { x = 800; y = 240; }
    }
}
```

```sysml-view Page_structures_and_recovery_1::StiffnessRelationships direction=BT
package Page_structures_and_recovery_1 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view StiffnessRelationships : GeneralView {
        filter @SysML::RequirementUsage;
        expose BlueDogRequirementsStructure::structuralIntegrity;
        expose BlueDogRequirementsStructure::appendageDeflection;
        expose BlueDogRequirementsStructure::hullDeflection;
        expose BlueDogRequirementsStructure::panelDeflection;
        metadata Layout about BlueDogRequirementsStructure::structuralIntegrity { x = 400; y = 0; }
        metadata Layout about BlueDogRequirementsStructure::appendageDeflection { x = 0; y = 240; }
        metadata Layout about BlueDogRequirementsStructure::hullDeflection { x = 400; y = 240; }
        metadata Layout about BlueDogRequirementsStructure::panelDeflection { x = 800; y = 240; }
    }
}
```

</details>

## Follow buoyancy and mass through a capsize

![Recovery concepts: a sealed wing retains air volume, a freely flooded wing exchanges water, and a water-retaining wing carries trapped water.](figures/recovery-states.svg)

*Water ingress changes the wing’s buoyancy and carried mass. Recovery depends on both roll restoration and pitch stability.*

The first sizing check asks whether buoyancy and gravity produce a moment toward upright at sampled roll angles. A fuller calculation also allows the hull to move vertically and pitch until displaced water balances its weight and fore-aft moment. I inspect the resulting righting curves at several rig positions.

A moment toward upright is necessary evidence, but it does not establish that the boat will complete the motion. It could instead pitch into an unstable attitude, admit water or encounter a different balance as the rig moves. Sealed, freely flooded and trapped-water cases therefore remain separate. The full capsize assessment also extends well beyond the modest heel angles allowed in the sailing calculation.

The smaller finite-passage candidates are checked separately from the older full-curve study. Their current sealed-wing probe samples six roll angles at four locked mast positions and records pitch stability as well as restoring direction. The [current sizing results](results.md) distinguish IC-01 from the earlier reference. These are static samples; dynamic releases must establish whether the boat preserves its safety functions while inverted and regains upright control.

The [seven-position shaft study](simulation-studies.md#can-the-installed-wing-recover) illustrates why I check both rotations. The 100 N tip load gives an estimated 14.1 MPa bending stress and 9.94 mm tip displacement for trial 413, inside provisional limits of 50 MPa and 19.4 mm. The shell estimate leaves the root, bonds and shaft unqualified. The wing also traps air high above the deck. At 150° of heel, the calculated roll moment points towards upright, yet a small increase in bow angle can drive the bow still farther from equilibrium. Refining the hull mesh preserved all eight unstable pitch samples.

When I checked pitch one degree at a time, four of those poses also had a stable pitch balance with the bow 76° to 78° above horizontal. Holding the heel angle fixed makes that calculation possible. A real boat can roll away from that angle. I would observe both motions after a release with the wing locked and power off.

In the [reversible crescent comparison](simulation-studies.md#can-the-crescent-exchange-leading-edges), the lighter skin on trial 105 gives 25.1 MPa estimated bending stress and 15.1 mm tip movement under the same 100 N load. Under the adverse construction assumptions the tip moves about 19.0 mm, leaving just 0.4 mm to the provisional limit. All 33 shortlisted installations restored roll in the 24 sampled poses and had eight unstable pitch equilibria. I would test a wet, jointed wing before relying on the light skin, then repeat the locked-wing release with the measured mass distribution.

The [printed wing comparison](../cad/ais/mast/weight/README.md) replaces the 541 g print allowance in trial 105 with the actual volumes of the thirteen modeled sections. The thicker crossing sheets raise the boat’s center of gravity by 25 mm. Thinning the sheets while keeping their 50 mm pitch brings that rise down to 16 mm. Both versions give a restoring roll moment at every angle I sampled, including 175° on either side. At that angle a small pitch disturbance tends to grow. The static result cannot tell me where the boat goes next. The glass alone carries bending in this calculation, so I still need to check whether the thinner sheets can keep the skin from buckling.

## Archived 2.009 m ingress study

The following archived 2.009 m reference study covers sealed, freely flooded and retained-water states in fresh and salt water. It contains pitch-unstable equilibria and adverse flooded-wing restoring samples. These are historical sensitivity results, not a replay of the smaller candidate; sealed-wing results cannot establish ingress tolerance.

<details>
<summary>Archived ingress results and full recovery curves for the 2.009 m reference</summary>

```sysml-report BlueDogEvidenceDocuments::Recovery
```

![Restoring moment versus heel for the archived 2.009 m reference, comparing sealed, freely flooded and water-retaining wing states. Crosses mark pitch-unstable equilibria.](figures/coupled-recovery.svg)

</details>

Every team must provide a means of recovery; the challenge does not mandate an onboard system. NR-01 allocates retrieval to team members with a kayak and carries no recovery-only propulsion, controller or battery. Its flotation, component retention and primary safety-hold functions still need evidence, as do kayak access, locating and pickup under the declared conditions.

Unassisted self-righting and powered recovery answer different needs. A boat that preserves the required safety capabilities while inverted and regains upright control without motor use or intervention may continue qualifying. IC-01 also allocates inverted powered recovery for a casualty that cannot do so; using that path ends qualification. Neither sampled static righting moments nor a simulated shore approach demonstrates either physical capability.

The model owns material assumptions, numerical allocations, practical handling constraints and their rationale. Wet coupons, assembly proof tests, ingress/drainage and dynamic releases must replace those assumptions with evidence before qualification.

[Sizing method](sizing.md) · [Recorded numerical evidence](results.md)

**Next:** [Comparing recovery propulsion](recovery-propulsion.md) · [Series guide](index.md)

</details>
