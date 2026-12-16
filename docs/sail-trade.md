# Comparing sail architectures

[Science mission](index.md) · [Gorge archive](archive.md)

## Does the wing improve the campaign?

A printed, glassed rigid wing is the SC-01 starting concept. Compare energy saved on repeat transects with heel, instrument movement, steering activity and time lost in calms. Include an assisted return, a no-wind start and a service interval. A sail that improves passage time may still reduce the number of usable observations. [Compare the study assumptions](simulation-studies.md).

## Archived passage study

<details>
<summary>Historical configurations, calculations and engineering references</summary>

The [Gorge baseline](archive.md) below retains its original study assumptions. References to a current candidate, required voyage or qualification apply within that historical context only. Use the [SC-01 register](requirements.md) for the active mission.

**OOSEM:** Candidate physical architectures · [Current assessment](current-assessment.md)

Which rig provides enough drive, manageable trim power and a workable recovery path? I am comparing a soft sail, a tail-controlled rigid wing and a directly rotated fixed-camber wing on equal terms for the finite Gorge mission. The comparison must include the complete installation: sail, controls, structure, electrical demand and behavior after a fault.

![Three conceptual rigs: a wing trimmed by a tail and elevator, a fixed-camber wing rotated at its mast, and a triangular soft sail controlled by a sheet.](figures/rig-concepts.svg)

*Three ways to trim a sail: elevator control, mast rotation and sheet tension.*

I compare control architecture separately from section camber. A tail-controlled wing and a directly rotated fixed-camber wing solve trim differently; either needs measured aerodynamic moments, actuator losses, structural loads and failure-state behavior. The soft sail is an equal contender for the finite Gorge mission. The fixed-camber CAD wing supplies the current sizing experiment; having more calculations for it does not give it a preference in selection.

The representative west-wind challenge puts the upstream return on a leeward course. That makes broad-reach/downwind performance important alongside windward efficiency. The [seasonal probability study](operating-constraints.md#gorge-weather-and-launch-windows) keeps easterly upriver performance as a separate sensitivity, especially for winter tests. It does not identify a winning rig from the attached-flow VSPAERO grid: broadside flow and separated downwind operation still need evidence. Durability, controllability and recovery remain acceptance gates, not benefits traded away by a low weather frequency.

| Concept | Main opportunity | Evidence most likely to decide it |
| --- | --- | --- |
| Tail-controlled rigid wing | Aerodynamic trim authority with a small control surface | Both-tack control moments, tail authority, installed energy and failure-state behavior |
| Directly rotated fixed-camber wing | A direct mechanical relationship between commanded and held trim | Mast torque, move/hold energy, separated-flow performance and locked-angle recovery |
| Soft sail | A lightweight rig with familiar sheet control and options for reducing sail | Unattended sheet handling, both-tack performance, wet durability and recovery after immersion |

I will compare each at the same mission duration and conditions. Long ocean endurance is not a reason to downgrade cloth for this finite mission. Material durability, tangling and handling are questions to test for each proposed installation.

## One experiment for all three rigs

I will use the same wind speeds, intended trim range and mission duty cycle for each concept. Each rig needs evidence from both tacks—wind arriving from either side—as well as broadside sailing, stall and transitions. I will measure lift, drag and the turning moment the controls must resist, then measure electrical energy through the same moving, holding and idle sequence. A gearbox that holds without motor current still has controller demand and movement losses.

The recovery comparison must use each rig's actual mass, center of gravity and flooding behavior. Free and locked trim positions can give different righting behavior, so both belong in static checks and dynamic release tests. Wet durability and unattended handling also need the same finite-mission exposure. Those measurements can change which rig I choose; a promising aerodynamic curve alone cannot.

```sysml-report BlueDogSailTradeDocuments::Conclusion
```

The candidate definitions and gate logic live in the [trade model](../models/analyses/sail-trade.sysml). The [design decisions](../models/vehicle/decisions/design.sysml) explain the baseline used for sizing. [Source evidence](../models/evidence/sources.sysml) preserves the prior-art findings and their limits, including the square-sail precedent, Oshen PC13, tail control and non-backdrivable gearing.

The [simulation studies](simulation-studies.md#compare-the-open-trades-on-common-terms) connect each working rig candidate to its voyage-level consequences and the evidence needed for comparison.

## Keep evidence gates separate from preferences

The comparison has six declared mandatory evidence groups and a separate
provisional reliability study. The current passage-duration obligation supplies
the performance gate; the older leg-progress ratio remains a study comparison.
The provisional probability target can guide an investigation, but missing or
adverse study evidence cannot quietly become a new challenge acceptance rule.
Required mission functions still apply.

All three rigs currently lack comparable evidence. Unknown evidence preserves an
open development question. A verified mandatory failure needs resolution; a supplied
passing gate state identifies a claim to review, rather than qualified hardware.
These groups organize the rig comparison and do not replace the complete system
acceptance argument. Manufacturing compatibility respects the hull/structure
requirement without requiring sailcloth to be printed.

<details>
<summary>Criterion applicability and supporting requirements</summary>

```sysml-report BlueDogDecisionDocuments::CriterionRegister
```

</details>

A trade result, recommendation and actual decision need separate records. The
working numerical baseline remains distinct from a rig selection. I need comparable
installation, safety, performance, energy, construction effort and consequential
uncertainty before choosing among the contenders. Cost and schedule matter where
they can change the choice; no defensible estimates or preference weights are yet
available. A close result should retain the affected alternatives while the next
measurement addresses what could reverse their order.

<details>
<summary>Working dispositions, design basis and open acceptance questions</summary>

```sysml-report BlueDogDecisionDocuments::DecisionRegister
```

</details>

The register presents 20 information items: eight design dispositions, six retained
requirement-basis records and six open questions. All use the same project-defined
decision-record item type. Fourteen have additional scope and reopening context;
the six mixed requirement-basis statements retain their original content pending
separate review of their constraints, assumptions and policies.
Actual authority, date, disposition-record and implementation identities remain
unset where no supporting record is identified. The six acceptance questions remain
open. This follows [NASA decision analysis](https://www.nasa.gov/reference/6-8-decision-analysis/)
with proportionate project scope; it does not impose NASA decision boards or invent
an approval on the owner's behalf.

## Aerodynamic evidence and sizing assumptions

The [reversible crescent comparison](simulation-studies.md#can-the-crescent-exchange-leading-edges) uses the full 0.40 m² planform. Viewed from above, each face reflects onto itself across midchord. The shaft passes through the curved mean line there. That leaves the same distance to either end even though the mean line bows to one side. Thickness changes the room for a shaft, bending stiffness and buoyancy as well as air loads.

I ran 48 sweeps with thickness represented on both surfaces, solving for both incoming edges and two mesh and wake settings on each of twelve shapes. Swapping ends gave the same loads in aerodynamic coordinates. Eight profiles exceeded the earlier lift sensitivity target of 0.03 when I changed the discretization. I would measure the torque about the shaft on both tacks before trusting small differences between profiles.

In a crescent wing the two ends can exchange roles as the wind changes sides, as [Figure 3 in Zhu's study](https://research.chalmers.se/publication/543872/file/543872_Fulltext.pdf#page=18) illustrates. The bend stays fixed in the material. A setting that produces thrust with one edge leading can put the brakes on with the other. In the [Blue Dog section comparison](simulation-studies.md#can-the-wing-drive-on-both-tacks), which trim angles the controller could reach changed which shape performed best. I would test the wing and its rotation mechanism together.

The existing numerical evidence covers only the fixed-camber wing. OpenVSP provides the geometry and its VSPAERO solver estimates aerodynamic loads. No equivalent tail-controlled-wing or soft-sail dataset is included, so these runs support that one sizing hypothesis rather than rank the three rigs.

The numerical mesh affects predicted loads, and heel changes the local airflow across the wing. Primary sizing therefore uses bounded operating angles and conservative aerodynamic coefficients. Physical measurements are needed to establish those bounds. Published [crescent-wing research](https://research.chalmers.se/publication/543872/file/543872_Fulltext.pdf) includes wind-tunnel comparisons, but uses different section geometry and test conditions; it cannot supply validated coefficients for this CAD.

![Reference alpha sweeps showing lift and pitching moment at three mesh settings.](https://davidingraham.github.io/sv-blue-dog/assets/vsp/reference-sweeps.svg)

*Lift and pitching moment change as the reference-wing mesh is refined.*

![At substantial heel, the simple projection overpredicts forward force at 45 and 90 degree apparent wind and underpredicts it at 135 degrees.](https://davidingraham.github.io/sv-blue-dog/assets/vsp/heel-projection-comparison.svg)

*The projection error changes with wind direction: it overpredicts forward force at 45° and 90° and underpredicts it at 135° at substantial heel.*

<details>
<summary>Full experiment gallery: geometry, sweeps, convergence, heel and reproduction</summary>

## Geometry and numerical coverage

The recorded work uses OpenVSP 3.54.0, with a reference wing and a 200-point aspect-ratio/camber grid for finite-wing trends, a separate heel/incidence study to expose the limits of the boat model's projection, and representative mesh/wake checks within the restricted sizing domain. Figures are regenerated from immutable run records during each site build. Publishing them does not rerun the aerodynamic solver.

### Tested geometry

The reference wing is rectangular, with area 1 m², span 2 m, chord 0.5 m and aspect ratio 4. It uses the section extracted at the 150 mm span station of `SweptCrescentWing.STEP`. The section is reflected into aerodynamic coordinates and its chord-line tilt removed. This is a section experiment, not a replica of the swept CAD planform or a complete sail-and-hull installation.

![Native OpenVSP shaded oblique screenshot of the tested reference wing](https://davidingraham.github.io/sv-blue-dog/assets/vsp/reference-perspective.png)

The oblique screenshot rotates the geometry for display only. The aerodynamic runs use the saved model orientation. [Download the tested OpenVSP model](../evidence/vsp-geometry/reference-64.vsp3); the [capture manifest](../evidence/vsp-geometry/manifest.json) records its provenance and screenshot hashes.

![Native OpenVSP planform screenshot of the reference wing](https://davidingraham.github.io/sv-blue-dog/assets/vsp/reference-planform.png)

The response grid holds area at 1 m² and changes aspect ratio through 2, 4, 6 and 8. Camber scales of 0.5, 1 and 1.5 retain the original thickness distribution. Each combination is run with forward and reversed chord coordinates; one additional zero-camber case at AR 4 provides a control. These are hypothetical section variants, not additional manufactured prototypes.

![Sections used in the camber study](https://davidingraham.github.io/sv-blue-dog/assets/vsp/sections.svg)

*Camber variants generated from the original CAD section while retaining its thickness distribution.*

### Alpha sweeps and mesh sensitivity

The reference sweeps cover −4° to 12° in 4° increments, with spanwise mesh parameters 16, 32 and 64 and corresponding chordwise tessellation `2 × mesh + 1`. These labels are tessellation settings, not total panel counts. The response grid uses mesh parameter 24 and covers −12° to 16° in 4° increments.

The original reference and response-grid sweeps use 5 m/s, air density 1.225 kg/m³, zero sideslip, Mach zero, and five wake iterations. Reynolds number is supplied as `5 × chord / 1.5e-5`; the reference value is approximately 167,000. Reference area, span and chord are set explicitly. Pitching moment is reported about midchord in the solver's axes.



Lift and pitching moment change with mesh refinement, so these curves should not be called mesh-independent. I check that sensitivity explicitly with mesh settings 24, 48 and 72 and wake counts 5, 15 and 30 at incidences −4°, 0°, 4° and 8°. The representative cases cover forward and reversed chord at zero spanwise inflow and forward chord at 20° spanwise inflow. This is 60 additional operating points, not a convergence certificate for every geometry in the response grid.

![Representative mesh and wake convergence checks](https://davidingraham.github.io/sv-blue-dog/assets/vsp/convergence.svg)

*Coefficient changes as mesh resolution and wake iterations increase.*

```sysml-report BlueDogEvidenceDocuments::AerodynamicChecks
```

All six final-increment checks pass the model's absolute coefficient-change screens. The coarse grid used for sizing still differs from the finest cases, as the second table shows; it is not mesh-independent. Passing means only that the last sampled increments are small enough for those screens. It does not validate separation, viscosity or the shedding-edge assumption. Markers are recorded samples; connecting lines do not imply additional solved points.

### Aspect ratio, camber and chord direction

![Aspect-ratio alpha sweeps at original camber](https://davidingraham.github.io/sv-blue-dog/assets/vsp/aspect-sweeps.svg)

*Alpha sweeps compare aspect ratios 2, 4, 6 and 8 at the original section camber.*

![Camber alpha sweeps at aspect ratio four](https://davidingraham.github.io/sv-blue-dog/assets/vsp/camber-sweeps.svg)

*Camber changes both sail forces and the moment the trim actuator must resist.*

![Induced-drag polars by aspect ratio](https://davidingraham.github.io/sv-blue-dog/assets/vsp/induced-polars.svg)

*Induced drag plotted against lift for each aspect ratio.*

The drag plots show **induced drag only**, not total sail drag or boat performance. The reference output also contains a profile-drag estimate, but I have not validated it for this section and Reynolds-number range. It is deliberately excluded from these comparisons.

![Forward and reversed-chord alpha sweeps](https://davidingraham.github.io/sv-blue-dog/assets/vsp/reverse-sweeps.svg)

*Alpha sweeps with the chord facing forward and reversed.*

The direction comparison shows raw solver coordinates. Reversing the chord array is a geometric sensitivity experiment, not a validated opposite-tack polar. The optimization adapter separately transforms angle, lift and moment signs when representing reverse flow; these plots do not apply that transformation.

A direct VSPAERO experiment at aspect ratio 4.890 and camber scale 1.132 checks interpolation between grid samples. The comparison uses the same reference thickness, unit area, mesh and wake settings as the response grid. It does not test a thicker manufactured section or validate physical performance; the alpha range includes points outside the restricted sizing domain.

![Direct VSPAERO versus interpolation at aspect ratio 4.890 and camber scale 1.132](https://davidingraham.github.io/sv-blue-dog/assets/vsp/candidate-interpolation.svg)

*Direct VSPAERO results compared with grid interpolation at the off-grid reference geometry.*

### What these results can establish

These runs support exploratory interpolation and sensitivity studies inside the sampled response grid. The plotted responses show the influence of camber and aspect ratio and the need to retain aerodynamic moments when sizing the trim actuator. They do not select a winning sail architecture or establish reliable performance bounds.

Primary sizing uses the [conservative aerodynamic policy](../models/analyses/aerodynamic-policy.sysml): reduced lift credit, increased drag, an independent pitching-moment allowance, nominal incidence limited to −4° through 8°, and sailing heel limited to ±20°. The geometry variables remain free. The [sizing results](results.md) report the current candidate and convergence outcome. Additional adverse aerodynamic assumptions are applied in replay. These factors are provisional engineering judgments, not measured confidence intervals or a demonstrated stall boundary; the [current results](results.md) must be read with that qualification.

The vortex lattice method (VLM) assumes attached, inviscid flow and a prescribed shedding edge. This CAD section has a rounded edge, making that shedding assumption particularly important. Increasing lift at the high-alpha endpoints does not demonstrate absence of stall. Broadside sailing, separation, real low-Re drag, both-tack transitions, gust response, mast interference and tail/elevator control are not validated here. No tail-controlled wing or soft-sail simulation is included in this dataset. The authoritative [aerodynamic decision and evidence gaps](../models/analyses/aerodynamic-policy.sysml) retain those limits.

### Reproduce the figures

`uv run python -m tools.boat_analysis.evidence.aerodynamics` writes plots to `build/vsp-figures`. The standard publishing command generates the same assets for Pages without installing or running VSP. The plotter reads the archived records, verifies their hashes, and labels the figures with the solver settings and quantities shown.

To recapture the native geometry screenshots on Windows after installing the isolated VSP environment, run `uv run --project tools/boat_analysis/aerodynamics/vsp python -m tools.boat_analysis.aerodynamics.vsp.capture` from the repository root. This opens the graphics event loop, captures the archived geometry, and exits. New captures must be reviewed and their evidence manifest updated explicitly.

## Heel and incidence sweeps

The response grid holds spanwise inflow at zero. The boat force-balance model applies a cosine projection to upright lift, while the heel study resolves the changed flow direction in VSPAERO to test that approximation. The study motivates restricted operating angles and conservative sizing assumptions; it is not yet a full replacement polar for the optimizer.

The [SysML analysis case](../models/analyses/wing-heel.sysml) defines coverage and assumptions. This study uses the same fixed-camber rectangular reference wing at AR 4 and area 1 m², with 5 m/s horizontal apparent wind. Apparent-wind angles are 45°, 90° and 135° from the bow; signed heels are −40°, −20°, 0°, 20° and 40°. Each combination sweeps eight nominal upright incidences from −12° to 16°: **15 sweeps and 120 solved operating points**. Mesh parameter 24 and five wake iterations match the response-grid settings; this does not establish convergence at high spanwise inflow.

For each nominal incidence, mast trim is fixed relative to the boat while heel changes. The local angle of attack and spanwise inflow therefore change together. A nominal 8° point means the trim that produces 8° incidence upright, not a controller that maintains 8° at every heel. Across the full study the actual solver alpha spans approximately −19.5° to +23.5°, and spanwise angle reaches ±40°. These extremes extend beyond the original alpha grid and are especially vulnerable to separated-flow and stall errors; a converged algebraic solution would not establish their physical validity.

### Frames and loads

The right-handed world frame is **X aft, Y starboard, Z up**. Positive heel rotates about the aft axis and tilts the mast toward port. The wind velocity is horizontal, with direction `(cos(AWA), −sin(AWA), 0)`. Wing axes are chord X, span Y and section-normal Z. The calculation transforms wind into those axes using `R = Rx(heel) Rz(nominal incidence − AWA) Rx(90°)` and recover the solver angles from the transformed vector. At beam wind, the solver's spanwise angle is the negative of heel; at zero heel, every case recovers the original incidence and zero spanwise flow.

The direction and moment normalization follow the [VSPAERO solver conventions](https://github.com/OpenVSP/OpenVSP/blob/master/src/vsp_aero/Solver/VSP_Solver.C). Forces and moments are transformed back into world axes after solving. Forward force is `−Fx`; starboard and upward loads retain their signs. All plotted loads use **inviscid surface-integration results**, excluding the unvalidated profile-drag estimate. Moments are dimensionalized before rotation: roll/yaw coefficients use reference span, pitch uses reference chord.

The moment origin is the **wing-root midchord**, not the boat center of gravity. These are isolated-wing loads, not net vessel roll moments or a righting assessment. Positive and negative heel are both sampled; they are not a substitute for modeling the opposite sailing tack.

![Heel and incidence sweeps at 45 degrees apparent wind](https://davidingraham.github.io/sv-blue-dog/assets/vsp/heel-awa-45.svg)

*With wind 45° from the bow, heel changes local incidence and spanwise inflow together.*

![Heel and incidence sweeps at beam wind](https://davidingraham.github.io/sv-blue-dog/assets/vsp/heel-awa-90.svg)

*At beam wind, the spanwise inflow angle is the negative of heel.*

![Heel and incidence sweeps at 135 degrees apparent wind](https://davidingraham.github.io/sv-blue-dog/assets/vsp/heel-awa-135.svg)

*Wing forces and moments as heel changes with wind 135° from the bow.*

### Compare with the boat model's approximation

The heel-projection comparison near the start of this article holds nominal incidence at 8°. The dashed curve uses the upright inviscid lift and drag from this same study, multiplying lift by `cos(heel)` before resolving forward force. This isolates the projection approximation from profile-drag and discrepancy assumptions used elsewhere in the sizing model. The solid curve comes from the coupled local-alpha/spanwise-inflow solutions.



The cosine projection overpredicts forward force for the 45° and 90° wind cases and underpredicts it for the 135° case at substantial heel in this fixed-trim comparison. Heel therefore cannot be represented by one direction-independent loss factor. The optimizer retains that approximation provisionally, with the tighter angle limits and conservative assumptions described above. Replacing it requires consistent heel/wind/trim coverage across the aspect-ratio and camber grid, force/moment interfaces, and numerical and physical validation. A free-air uniform-flow study does not include the water surface, wave-induced motion, wind shear, mast/hull interference, stall or dynamic roll.

The [archived heel results](../evidence/runs/2026-10-11-heel/wing-heel-sweep.json) include actual solver alpha/beta, dimensional loads, model settings and source hashes; the [manifest](../evidence/runs/2026-10-11-heel/manifest.json) protects the record bytes. Re-run with `uv run --project tools/boat_analysis/aerodynamics/vsp python -m tools.boat_analysis.aerodynamics.vsp.heel_sweep`. Plotting and Pages builds use the archived evidence without launching VSP.


</details>

**Next:** [Manufacturing, structure and recovery](structures-and-recovery.md) · [Series guide](index.md)

</details>
