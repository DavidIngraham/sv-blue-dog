# SC-01 configuration and resource estimates

[Science mission](index.md) · [Gorge archive](archive.md)

## What fits in SC-01?

The starting design uses a rigid wing, two sailing actuators, a central sealed enclosure, a removable battery and a replaceable instrument. A single propulsion channel is optional. The first comparison holds the scientific workload constant to see what assistance costs before crediting it with extra visits.

| Planning case | Counted mass | Daily energy | Time to reserve |
| --- | ---: | ---: | ---: |
| Sail | 4.865 kg | 59.71 Wh | 4.70 days |
| Optional motor, 30 minutes daily | 5.615 kg | 79.71 Wh | 3.52 days |

These are [model estimates](../models/science/budget.sysml). Counted mass includes the trial pack, control and distribution allowance, navigation, communications, journal, AIS, instrument and optional drive kit. The hull, wing, ballast, steering, signaling and unallocated mounts are outside the subtotal. The displacement and self-righting margin remain unknown.

Both cases need service or replenishment during the 14-day example. I would measure the motor’s effect on missed upstream visits and return capability before deciding whether the added mass and energy are worthwhile. [Follow the energy account](energy.md).

## Archived passage study

<details>
<summary>Historical configurations, calculations and engineering references</summary>

The [Gorge baseline](archive.md) below retains its original study assumptions. References to a current candidate, required voyage or qualification apply within that historical context only. Use the [SC-01 register](requirements.md) for the active mission.

**OOSEM:** Trades, optimization and analysis · [Current assessment](current-assessment.md)

**IC-01 is my reference design for sizing the first physical boat.** Its [selected equipment](../models/configurations/installation-shared.sysml) uses one C6490 primary processor and four active camera sectors, with a second physical orientation bank. The selected assemblies produce **16.55 W nighttime / 13.21 W daylight** electronics estimates. Its batteries are a **2,004.48 Wh main pack** and **250.56 Wh independent recovery pack**. The native whole-vessel estimate is **25.61 kg**, at unchanged dimensions; NR-01 allocates retrieval to team members with a kayak, omits all onboard recovery-only equipment and is **20.62 kg**. Both fixed-equipment budgets close against engineering estimates. Custom carrier/driver development, installation layout, actual power and physical qualification remain open. Earlier mission and sailing results retain their original configurations.

The [navigation-rule replay](encounter-feasibility.md#navigation-assessments-in-the-ic-01-replay)
retains the earlier 1,300 Wh configuration. It produces earlier aborts when encounter
assessments are missing, with no improvement in completion or accepted steering
choices. Its small energy reductions come from abandoned attempts, not greater
endurance. No new hardware load or sizing optimum is inferred from that study.

New geometry searches require native fixed-equipment admission. Explicit allocation studies retain their numerical results, but the installed frontier excludes them unless the named equipment closes and the numerical screens pass. Existing archived studies retain their original scope.

## Current candidate configurations

IC-01 and NR-01 share the primary observation and safety installation. IC-01 carries independent onboard recovery; NR-01 relies on team members with a kayak. The challenge permits both allocations. Mass, demand and recovery responsibility must stay bound to the same configuration when comparing their geometry and passage performance.

| Quantity | IC-01 | NR-01 | IC-03 |
| --- | --- | --- | --- |
| Retained hull length / beam | 1.2 m / 0.42 m | Same | Same |
| Modeled whole-vessel mass | 25.61 kg | 20.62 kg | 26.21 kg |
| Main storage | 2,004.48 Wh | 2,004.48 Wh | 2,004.48 Wh |
| Independent recovery storage | 250.56 Wh | None | 250.56 Wh |
| Recovery allocation | Independent onboard installation | Team members with a kayak | Independent onboard installation |
| Solar installation | None | None | 0.20 m² panel plus support |
| Current evidence | Fixed-equipment and energy accounting | Fixed-equipment and energy accounting | Mass and solar/no-sun energy comparison |

These configurations retain the same sizing geometry. No coupled sailing result is available for these selected equipment masses. Equipment placement and the complete installed swept envelope, including propulsors and signaling hardware, still need assessment against the length limit. IC-02 is a separate appendage-geometry comparison, described in the [current assessment](current-assessment.md); it is not the selected-pack comparison shown here.

The [equipment and energy assessment](energy.md) explains the hardware, demand, recovery independence and remaining uncertainties. NR-01 and IC-01 share 3.917 kg of fixed equipment; IC-01 adds 4.990 kg of recovery hardware and storage. The substantial difference follows from independent sensing and steering, rather than just a small motor.

## No-solar and solar configurations

IC-01 and NR-01 carry no PV. IC-03 retains IC-01's current battery/equipment and adds 0.20 m² PV plus support, reaching **26.21 kg**. Its harvest credit remains scenario-specific. IC-02 retains its separate geometry-comparison configuration. The native mass cases use current values with fingerprinted shape metrics; changing geometry requires regenerated metrics.

Neither fixed-equipment budget closure nor energy headroom establishes physical installation fit. The common equipment CG placeholder, unselected sailing drives/rig and unverified propulsor placement remain limits. Earlier resistance-domain, righting and passage results must be reassessed for these masses before a current sailing claim.

## Configuration-specific sailing evidence

The retained [PV-equipped IC-01 replay](../evidence/runs/2026-11-29-avoidance-budget/battery1450.json) finds balanced, feasible operating solutions for eight cases: two wind speeds, 5 and 8 m/s; sailing toward or away from the wind; and wind arriving from either side of the boat. Its challenge-profile energy, installation-volume, structural and sampled static-righting screens pass under the existing numerical tolerance. The separate strict appendage objective still reports the retained keel aspect-ratio boundary at approximately −2.2 × 10⁻¹²; this is not complete requirement satisfaction. These are steady sailing cases, not eight complete voyages.

The solved controls give a conditional westerly passage of **35.4 hours**, with **111 Wh** beyond allocated demand and reserve. This local solution uses different controls from the historical replay; the apparent speed improvement must not be attributed to adding battery mass. A [held-exposure comparison](../evidence/runs/2026-11-29-avoidance-budget/upright.json) uses the prior 38.9-hour passage and the revised maximum average load. It still leaves **34.6 Wh**, so the storage allocation does not depend on credit for the shorter solved passage in that record.

| Quantity | Retained 0.05 m² PV-equipped IC-01 result |
| --- | --- |
| Overall swept length / hull beam | 1.2 m / 0.42 m |
| Total modeled mass | 21.13 kg |
| Wing area | 0.4 m² |
| Main / independent recovery battery | 1,450 Wh / 60 Wh nameplate |
| Maximum sampled average / peak sailing bus load | 15.81 W / 18.04 W |
| Conditional westerly passage / energy exposure allowance | 35.4 h / 50.3 h |
| Main-pack departure / required energy | 1,044 Wh / 932.9 Wh |
| Main-pack headroom after allocated reserve | 111.1 Wh; 34.6 Wh at the prior exposure |

The hull remains **1.2 m long and 0.42 m wide**, with the same depth, deck height,
0.4 m² sail and appendages. Relative to the preserved IC-01 design, the larger
pack adds **1.07 kg** and **0.75 litres**. Upright, prescribed-zero-heel hydrostatics
place the waterline **3.2 mm higher**, with pitch changing by about 0.02 degrees.
Battery installation volume is 7.25 litres; the volume screen retains about
3.12 litres after the modeled battery and equipment allocations. This is not a
pack layout, sealing or access demonstration.

A 1,500 Wh comparison had positive energy headroom but exceeded the resistance
model's supported displacement-to-waterline-length ratio. It is retained as a
[failed domain trial](../evidence/runs/2026-11-29-avoidance-budget/battery1500-domain-failure.json),
not accepted by relaxing the limit. The 1,450 Wh choice is a feasible local
allocation under the stated assumptions, not a minimum-battery or minimum-hull
optimum. The record uses its own camera-interface and equipment assumptions. It does not establish feasibility of the selected installation in the table above.

The energy allowance includes the existing 25% passage multiplier and six-hour delay, with no harvest credit. The 15 kg handling limit applies to individual modeled assemblies, not total vessel mass; those assembly screens pass. Structural, installation-volume and sampled static righting screens also pass under their provisional material and geometry assumptions. Resistance-domain checks are necessary bounds, not experimental validation of every hull within them. Neither these screens nor the larger energy margin establish real sensing, dynamic capsize recovery or full-course safety.

<details>
<summary>Earlier 440 Wh reference: detailed result and provenance</summary>

## Retained nominal sizing reference

The **1.2 m overall-length, 440 Wh reference** passes the nominal refined Gorge static screens on the selected Hood River bridge route. It has a 260 mm hull beam, weighs **10.313 kg**, predicts a **33.87-hour** conditional westerly passage, and retains **3.97 Wh** beyond the allocated voyage energy. This is a separate configuration from IC-01. It remains a preliminary design requiring sensitivity studies and physical evidence. Its structural margins use the provisional analysis basis; they do not qualify material properties, functional deformation limits or casualty flotation.

The [power and energy budgets](energy.md#current-candidate-budget) distinguish the two configurations and break the retained reference's demand into electronics, wind sensing, actuation, discharge losses, self-discharge and protected recovery reserve. Both identify the remaining installation evidence needs.

```sysml-report BlueDogSRRCurrentDocuments::Summary
```

[Earlier reference replay, mission outcomes and limitations](site-and-environment-evidence.md#configuration-specific-desktop-records)

</details>

## Search for alternatives, then choose a design

I compare alternatives under the 1.2 m overall-length limit, including the space swept by the wing and rudder. Separate searches seek lower mass and shorter passage time. That leaves the choice visible: I can compare any savings against recovery capability, construction effort and cost. The [sizing method](sizing.md) explains the variables and acceptance checks.

The [archived search](../evidence/runs/2026-10-13-srr-frontier/srr-frontier.json) reached its six-iteration limit in all six solves. The retained 1.2 m passage candidate kept all 77 normalized starting values, including the mast station. I therefore treat the 17.8 cm aft mast inherited by NR-01 as a starting assumption. The 1.0 and 0.8 m alternatives remain unresolved.

The [sizing search](../tools/boat_analysis/optimization/frontier.py) now compares independent mast starts and records whether a retained feasible point improved on its start and coincided with a converged solution. For a different question, how well a fixed hull handles a short sampling reach, I compare [rig layouts under feedback control](simulation-studies.md#where-should-the-wing-turn). A mast near midships and a forward mast both merit testing. This short trial cannot select a passage design.

The [reversible crescent experiment](simulation-studies.md#can-the-crescent-exchange-leading-edges) keeps the forward mast station. Its shaft passes through the curved mean line halfway between interchangeable ends. The leading 20.37 kg trial covered all six sampling cells in 133 of 144 validation runs. The [recovery check](structures-and-recovery.md#follow-buoyancy-and-mass-through-a-capsize) found unstable pitch near inversion. I would keep this as a simulator and tank experiment.

The [loaded speed comparison](simulation-studies.md#how-fast-must-the-wing-turn) holds this geometry fixed and changes how early the boat turns and how quickly the wing can follow. I check sampling coverage and crossing traffic alongside the upwind finish rate. The [energy calculation](energy.md#what-does-a-turn-cost) follows the equipment through each maneuver.

<details>
<summary>Archived search evidence and configuration limits</summary>

The bounded local study examines 1.2, 1.0 and 0.8 m overall-length caps. It retains feasible accepted iterates even if a later solver step fails. An unresolved search is not proof that a smaller boat is impossible. These are local monohull alternatives; they do not establish a global optimum or compare every hull architecture.

There is no minimum sailing-speed floor, 72-hour challenge deadline or daily energy-neutrality requirement. Stored energy is sized for a finite passage and protected recovery. The passage multiplier and delay allowance remain provisional design allocations in [the concept policy](../models/analyses/sizing.sysml).

In the archived search configuration, both coarse-feasible outputs remained effectively the same 1.2 m seed: their masses differ by less than 0.1 g and their conditional passage times by about 2.4 minutes. This bounded run has not yet produced a useful spread of design choices. The 1.0 and 0.8 m searches remain unresolved; infeasible terminal points are listed for diagnosis, not offered as alternatives.



These figures describe their archived configuration. Their feasibility verdicts do not apply to the current course.

![Coarse-feasible mass and passage-time alternatives, with unresolved length caps identified.](figures/srr-frontier.svg)

```sysml-report BlueDogSRRFrontierDocuments::Summary
```

## What the finer replay establishes

```sysml-report BlueDogSRRFrontierDocuments::SeedReplay
```

In the archived seed replay, the retained 1.2 m seed balanced its operating cases, but the voyage-energy margin fell to −0.00556 as conditional passage changed from 33.66 to 33.74 hours. That seed is distinct from the 440 Wh candidate assessed above.

The sampled sealed-body recovery curves have pitch equilibria and positive restoring roll moments at all interior samples across four wing trims. That does not establish dynamic capsize recovery, pitch stability, structural integrity or recovery with damaged equipment. Unassisted self-righting can preserve qualification when safety capabilities remain available while inverted and upright control returns. Powered recovery to shore is a separate, disqualified outcome.

This replay applies to the retained seed, not automatically to every frontier alternative. It also does not include a calibrated weather-window completion probability. The environmental and traffic campaign must assess each selected candidate with the same scenario realizations before I compare mission outcomes.

</details>

## What needs to improve before selecting a boat

The useful next work is to place and qualify the selected equipment, measure complete-system demand, test sensitivity to construction and foil assumptions, and compare the candidates on the same chronological mission scenarios. Physical measurements of laminate stiffness, joints, actuator loads and wing behavior are still needed to establish model credibility.

Cost and construction effort need a bill of materials and process estimates. Recovery needs assessed onboard approaches and casualty capabilities for IC-01, and demonstrated kayak access, locating and retrieval for NR-01. Until those inputs exist, a mass-versus-time plot represents only part of the design decision.

The [current assessment](current-assessment.md) connects these findings to the requirements and remaining evidence. A solver pass does not qualify a vessel for an unattended trial.

[Archived run and source provenance](../evidence/runs/2026-10-13-srr-frontier/manifest.json) · [Generated model evidence](../models/evidence/srrfrontier.sysml)

**Next:** [Coupled sizing method](sizing.md) · [Series guide](index.md)

</details>
