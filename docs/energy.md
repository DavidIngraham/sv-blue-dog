# Power and energy budget for the Gorge candidate

**OOSEM:** Trades, optimization and analysis · [Current assessment](current-assessment.md)

I compare NR-01's shared equipment with IC-01's additional independent recovery installation. The challenge requires every team to provide a recovery means, but does not require onboard or autonomous recovery. NR-01 relies on team members with a kayak; IC-01 selects onboard shore recovery. Both use one primary perception/guidance processor and no solar. IC-03 retains the IC-01 equipment and adds the separate solar comparison.

<a id="installed-load-rollup-and-its-limits"></a>
The [selected shared assemblies](../models/configurations/installation-shared.sysml), [recovery assemblies](../models/configurations/installation-recovery.sysml) and [packs](../models/configurations/installation-storage.sysml) supply the mass and power estimates used in sizing. The [source register](../evidence/sensing/2026-11-29-installation/sources.json) distinguishes supplier specifications from custom-board, enclosure, mounting and duty estimates. These are concrete engineering selections, not purchased or physically qualified installations.

## Current candidate budget

| Quantity | NR-01 | IC-01 | IC-03 solar comparison |
| --- | ---: | ---: | ---: |
| Selected fixed-equipment estimate | 3.917 kg | 8.907 kg | 8.907 kg plus PV support |
| Main pack, 4S32P Molicel P45B | 2,004.48 Wh / 10.16 kg | Same | Same |
| Separate recovery pack, 4S4P | None | 250.56 Wh / 1.42 kg | Same as IC-01 |
| Sailing electronics/services, lamps on | 17.05 W | 17.05 W | 17.25 W |
| Adequate-visibility daylight electronics/services | 13.71 W | 13.71 W | 13.91 W |
| Whole-vessel conditional mass | 20.62 kg | 25.61 kg | 26.21 kg |
| PV area | None | None | 0.20 m² |

Recovery-pack mass is already included in IC-01's fixed-equipment total. The main pack is separate. Wind equipment, structural attachments and modeled sailing drives are also separate, so none is added twice. The whole-vessel result still uses conditional structure/rig/drive estimates and a common fixed-equipment CG location; it is not a weighed article or a completed installation layout.

The [native closure cases](../models/analyses/installation-closure.sysml) pass for both named fixed-equipment fits. Passive brackets and storage accounts require mass and source coverage, without fictitious consumer-power entries. Active assemblies retain paired mode-power estimates and independent allocation limits. A [native budget assessment](../models/analyses/installed-equipment.sysml) checks the selected estimates, recovery exclusion, electrical envelopes and recovery storage. Search admission uses these concrete estimates; it still does not establish hull fit, sailing feasibility or hardware qualification.

## Shared equipment and its demand

| Assembly | Selected hardware | Installed estimate |
| --- | --- | ---: |
| Primary navigation | SparkFun MAX-M10S, opposite-orientation GPS-14986 antennas, RF selection and local supply | 0.200 kg |
| Telemetry | Waveshare SIM7080G LTE-M HAT, antenna and isolated UART interface | 0.100 kg |
| Primary perception/guidance | Thundercomm C6490 SOM, custom four-CSI carrier, Camera Module 3 Wide banks, QK-A024 AIS, attitude, cooling and wiring | 0.792 kg |
| Signaling | Hella NaviLED Compact/360 heads, Marinco 10035 horns, shape mechanism, drivers and mounts | 2.300 kg |
| Retained mission records | Swissbit S-56u industrial microSD journal, local supply and socket | 0.025 kg |
| Distribution/support | TPS543620/TPS55288 rails, watchdog, monitoring, enclosure and harness | 0.500 kg |

The C6490 module exposes five camera interfaces; the custom carrier uses four. Eight camera heads provide four azimuth sectors in each of two orientation banks, with four cameras active at a time. This adds physical heads without another primary processor or blind-sector scanning. The model retains the detector/tracker/selective-classifier pipeline. Driver/ISP integration for IMX708 Wide, bank transition, marine visibility and achieved throughput remain unproven. The module/carrier price and development cost need a quote; this selection does not establish a low total cost.

The signal assembly includes opposite-orientation heads and horns, plus white/red displays and a latching shape mechanism. These are retained safety functions in NR-01 as well as IC-01. The proposed mode matrix is in the model; its arcs, spacing, visibility, sound level, shape applicability and immersion survival still need deployment-specific review. The 2.3 kg installed estimate includes both orientation banks, the shape mechanism, drivers and support. The heavier Hella Trio remains an unselected reference, not the installed lamp.

| Normal nighttime bus contribution | Estimate |
| --- | ---: |
| Whole primary compute rail including conversion | 5.56 W |
| Four active camera rails including conversion | 5.56 W |
| AIS and attitude/carrier interface | 1.00 W |
| Sailing lamps including conversion | 3.33 W |
| Cellular active/listening average | 0.42 W |
| Navigation | 0.17 W |
| Horn duty and shape transitions | 0.44 W |
| Housekeeping and wind | 0.47 W |
| Retained journal | 0.10 W |

The host's 5 W and camera's 1.25 W estimates are not demonstrated workload measurements. Cellular reporting uses the explicit active/listening hypothesis; it takes no deep-sleep credit. Passive optical hoods are selected, with no heater, cleaner or illuminator. That choice leaves wet-window and darkness capability unqualified rather than assigning missing equipment zero mass.

The retained journal is independent of primary boot storage. NR-01 connects it directly to the primary host; IC-01 adds exclusive bus ownership and isolated supply takeover so its recovery controller can access it after primary failure. Record size, atomic writes, brownout integrity and takeover still need implementation/testing.

The selected fixed equipment has an **86.60 W coincident peak design envelope**. The main pack's protected bus design envelope is 200 W at its low-voltage boundary. This comparison excludes sailing-actuator peaks, and neither number is a measured electrical rating. Rail thermal performance, inrush, antenna siting and reconnect behavior remain test needs.

## IC-01's independent recovery installation

IC-01 adds **4.990 kg**: four T200 thrusters, four Basic ESC R3 drives with inhibition/current monitoring, opposed mounts/guards, a separate C6490 controller and camera banks, independent navigation, isolated service takeover and a protected recovery pack. Two thrusters operate as a differential pair in either orientation. This avoids relying on the main rudder after inversion, but mounting clearance, added drag, vegetation tolerance and thrust at the power cap remain unqualified.

The active pair is budgeted at **100 W**, with a **120 W pair peak cap** that must be implemented in the drive protection. Manufacturer full-throttle thrust cannot be claimed at that cap. The recovery essential-load estimate is **24.57 W**, including independent observations and conservative shared telemetry/signaling demand. The essential-load budget covers the independent recovery controller and observations as well as shared services. Complete recovery peak demand is **204.63 W**, against a 250 W protected pack design envelope.

The independent 250.56 Wh pack starts with **180.40 Wh** under the existing usable/departure policy. Standby draws 0.05 W at the bus, or 0.0756 W from storage after the same discharge/self-loss policy used for the main bank. After 55 hours it retains **176.25 Wh**. The retained half-hour motor/two-hour essential-load comparison, with 1.2 uncertainty and the separate arrival allowance, leaves **42.00 Wh**. Recovery planning uses 111.11 W motor and 27.32 W essential **stored-energy withdrawal**, distinct from the 100 W and 24.57 W load-bus estimates. Losses are applied once and self-discharge is not added to both loads. This is a planning exposure, not a qualified worst-course recovery route. Existing recovery speeds remain unvalidated hypotheses.

NR-01 carries none of this recovery-only equipment, standby demand or recovery storage. Its kayak, crew and retrieval equipment are external team resources with an unassessed team budget. Its primary safety-hold reserve uses two hours of the complete restricted-visibility primary load, losses and uncertainty. That duration must be checked against the team plan; it is not an accepted kayak response guarantee. IC-01's current main reserve protects at least the same hold and retains the modeled main-bank contingency floor. Neither calculation credits transferring energy from the main bank after its failure.

## Solar credit and weather availability

The [native chronological cases](../models/analyses/configuration-energy.sysml) use the existing 55-hour profile, current selected loads and the separate 0.35 W average sailing-actuation study input. Daylight lamp-off credit requires adequate visibility. The NR-01 restricted-visibility case keeps lamps on and uses ten seconds of horn operation per two minutes throughout; it is an engineering exposure, not a substituted navigation rule.

| Native 55-hour case | Minimum energy above protected reserve |
| --- | ---: |
| IC-01 or NR-01, declared daylight lamp credit | 369.2 Wh |
| IC-01, lamps always on | 324.8 Wh |
| NR-01, lamps always on and restricted-visibility horn exposure | 145.6 Wh |
| IC-03, illustrative sun | 613.5 Wh |
| IC-03, zero harvest | 357.0 Wh |

The 4S32P main pack uses the cell's minimum 4.35 Ah capacity. Its modeled mass includes cells, protection, busbars, holders, sealed housing and restraint. The native comparisons retain positive reserve headroom in the normal and restricted-visibility cases. Cold/aged usable capacity and actual passage duration remain unmeasured; extra energy margin is not proof of endurance.

IC-03 adds 0.40 kg panel and 0.20 kg/0.20 W support. It receives harvest credit only in the explicit illuminated scenario; all hardware remains in the zero-harvest case. No solar-based battery reduction is claimed.

The [earlier geometry-domain preflight](../evidence/runs/2026-11-29-configuration-accounting/results.json) and [PV-equipped replay](../evidence/runs/2026-11-29-avoidance-budget/battery1450.json) belong to their original equipment and battery configurations. Their sailing, righting and fit results do not qualify these heavier selections. The next physical design question is whether the selected assemblies, antenna/optical sightlines and independent propulsors can be installed with acceptable CG, drag and clearance in the retained 1.2 m hull.

<details>
<summary>Earlier 440 Wh reference: detailed ledger and fixed-passage sensitivity</summary>

## Retained 440 Wh reference budget

```sysml-report BlueDogCandidateEnergyDocuments::Budget
```

**How to read it:** the energy column covers **48.34 hours**: the predicted 33.87-hour westerly passage, multiplied by 1.25, plus six hours of delay. The screen carries the maximum sampled average load throughout that exposure. Average contributions use the governing energy case; peak contributions use the governing total-peak case. In this replay both are the 8 m/s windward case on tack −1. These are operating samples, not a proven worst-case electrical surge envelope.

The electronics line is **4.5 W** plus a separately counted **0.07049 W wind installation**. Wing and rudder values come from the native drive-power calculation using the archived torque and duty assumptions: 2% moving for the wing, 5% for the rudder, with controller and holding demand included. Wind conversion/margin allowances and actuator motor/gearbox losses are already inside their bus loads. Battery withdrawal then applies the separate 90% discharge efficiency once. The bus and battery energy columns are alternative views of the same consumption; do not add them together.

The energy ledger adds **236.39 Wh delivered to loads**, **26.27 Wh discharge losses**, **0.97 Wh self-discharge** and **49.2 Wh protected recovery reserve**. The result is **312.83 Wh required**, leaving **3.97 Wh** from **316.8 Wh at departure**. Storage capacity rows describe successive limits and are not additive. The reserve is a synthetic comparison allocation—50 W motor for half an hour and 8 W essentials for two hours, with a 1.2 allowance—not demonstrated recovery coverage. Recovery propulsion is not a qualifying sailing load; its installed peak and casualty performance remain open.

This finite-passage screen credits **no solar harvest**. The [chronological simulator](mission-simulation.md) separately follows harvest and battery state, and can add explicit maneuver-energy allowances. Its candidate adapter uses maximum sampled average load as well. A simulation trajectory and this conservative static exposure are different assessments; their energy totals must not be combined.

The [native budget](../models/analyses/candidate-energy.sysml) reconstructs the [retained replay](../evidence/runs/2026-10-13-srr-readiness/srr-readiness.json). Its [generated inputs](../models/evidence/srrcurrent.sysml) retain the archived parameters, governing cases and source revision. The report interprets the archived inputs and their average power, peak power, departure energy and required energy within that replay's scope. Updating hardware assumptions requires a new replay; editing this report cannot silently make an archived candidate feasible.

<a id="equipment-still-needing-an-allocation"></a>
### Unresolved loads in the earlier reference

```sysml-report BlueDogCandidateEnergyDocuments::MissingAllocations
```

The reference's **4.5 W electronics line is one unresolved allowance**, not a sum of established component budgets. Its function list describes intended coverage, not proof those functions fit. That historical integration used an 8 W increment. Current IC-01 instead binds the shared-computer equipment accounts above; acquisition and inference still need installed measurements. Unknown demand is not zero, and none of the proposed sensing capabilities is credited as installed. The selected installation needs measured component/mode loads, accounting once for any shared processor, followed by sizing and chronological passage/recovery replay.

<a id="what-an-additional-watt-costs"></a>
### What an additional watt costs in the reference

For a transparent first sensitivity, hold the published 33.87-hour passage fixed and apply the existing 1.25 duration multiplier plus six hours: **48.34 hours** of exposure. The following are hypothetical *additional battery-withdrawal powers*, not sensor specifications or a resized vessel. Their energy is power times exposure; loads specified at a regulated bus would also need battery discharge losses.

| Additional continuous battery demand | Additional energy over 48.34 h |
| --- | --- |
| 1 W | 48.3 Wh |
| 5 W | 241.7 Wh |
| 10 W | 483.4 Wh |
| 20 W | 966.8 Wh |

This arithmetic identifies sensitivity, not a feasible battery choice. Resizing changes mass, sailing performance, passage time, packaging and recovery energy. IC-01 evaluates those couplings for one allocated hypothesis; measured or alternative pipelines require their own replay. If new compute replaces the existing controller, account for the replacement once rather than adding the full old and new loads. Duty cycling is admissible only when the resulting observation gaps still meet encounter timing needs.

The [sensing and encounter comparison](encounter-feasibility.md#choosing-an-installed-sensing-stack) examines the complementary observations and measured performance needed to justify those loads.

</details>

## Illustrative load-accounting example

<details>
<summary>Separate synthetic example: how duty and conversion allowances roll up</summary>

```sysml-report BlueDogDocuments::EnergyBudget
```

This [example configuration](../models/configurations/examples.sysml) demonstrates component accounting. It is **not the retained 440 Wh reference**: its 2 W computer, 1 W traffic sensor and actuator allocations do not feed that historical reference's 4.5 W electronics allowance or torque-based actuation calculations. Its totals must not be substituted for, or added to, the candidate budget above.

</details>

## Wind-sensing configurations

The [wind-observation thread](requirements/requirements-autonomy.md#wind-observation) connects autonomous sailing to the observations needed for trim. The vessel-powered ULP Wired Mini is the current sizing allocation. My battery-powered Bluetooth Portable Mini remains available for component experiments; it does not define a separate planned testbed build.

| Installation | Role | Energy accounting |
| --- | --- | --- |
| ULP Wired Mini | Current candidate allocation | Continuous vessel power, including interface and conversion allowances |
| Bluetooth Portable Mini | Component experiments | Its own battery, charged ashore |

The [native equipment record](../models/configurations/wind-equipment.sysml) retains supplier specifications and installation allowances.

The portable sensor carries its own battery and is charged ashore. Its supplier runtime is a planning input for individual tests. The sizing allocation budgets the wired sensor continuously, including conversion losses and an interface allowance. Installed mass includes the mount and cabling; the sizing model accounts for the installation's elevated center of gravity. These allowances and their sources live in the [equipment model](../models/configurations/acoustic-equipment.sysml), separately from the manufacturer's specifications.

The wired component allocation feeds the current energy and mass calculations, including the finite-passage size study. Each archive retains its own inputs. Bench measurements will replace the interface, mounting and power allowances before hardware qualification.

## Mission energy flow

```mermaid
flowchart TB
    accTitle: IC-01 main and independent recovery energy accounts
    accDescr: The main battery supplies sailing functions. The independent recovery battery supplies standby during sailing and propulsion plus essential functions after abort. Remaining energy and peak supply are checked separately.
    main["Main battery"] --> sailing["Sensing, control, communications and actuation"]
    recovery["Independent recovery battery"] --> standby["Standby during sailing"]
    recovery --> active["Recovery propulsion and essential functions after abort"]
    sailing --> check["Check remaining energy and peak supply separately"]
    standby --> check
    active --> check
```

IC-01 credits no solar harvest in either its static passage screen or its local integration record. The static screen carries the maximum sampled average load through a conservative passage allowance. The [chronological simulation](mission-simulation.md#two-batteries-through-the-voyage) follows the actual sequence of sailing, standby, abort and recovery. Their totals answer different questions and must not be added together.

Peak supply capability is a separate question from stored energy. Moving a wing, holding it still and powering its controller create different loads. A non-backdrivable drive may reduce holding current while introducing a locked failure state. The sampled peak is therefore a design input to test against measured start, stall and simultaneous-load behavior.

The reusable framework can model harvest, charge limits, losses, outages and duty changes. For a future solar-assisted scenario, I would use the same weather trajectory for sailing progress, daylight, cloud and energy. An average daily surplus cannot excuse an empty battery during a particular night or recovery.

<details>
<summary>Future sustained operation: repeating-energy requirements</summary>

These requirements address sustained repeated operation, beyond the finite Gorge mission. They are retained here as a reference for the reusable energy framework.

```sysml-view Page_energy_0::EnergySemantics direction=BT
package Page_energy_0 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view EnergySemantics : GeneralView {
        filter @SysML::RequirementUsage;
        expose BlueDogRequirementsEnergy::sustainedEnergyFeasibility;
        expose BlueDogRequirementsEnergy::sustainedReserveProtection;
        expose BlueDogRequirementsEnergy::SustainedReserveProtectionCriterion;
        expose BlueDogAnalysisEnergy::SustainedEnergyVerification;
        expose BlueDogArchitecture::missionContext::boat::energy;
        metadata Layout about BlueDogRequirementsEnergy::sustainedEnergyFeasibility { x = 0; y = 0; }
        metadata Layout about BlueDogRequirementsEnergy::sustainedReserveProtection { x = 360; y = 0; }
        metadata Layout about BlueDogRequirementsEnergy::SustainedReserveProtectionCriterion { x = 0; y = 200; }
        metadata Layout about BlueDogAnalysisEnergy::SustainedEnergyVerification { x = 360; y = 200; }
        metadata Layout about BlueDogArchitecture::missionContext::boat::energy { x = 0; y = 400; }
    }
}
```

</details>

## Reconcile measured installation loads

A shared-compute installation replaces a declared part of the base electronics load and adds its measured complete stack load. The [native calculation](../models/libraries/energy/actuation.sysml) uses **increment = measured bus load − explicitly replaced base load**; the [measurement procedure](validation-plan.md#measure-sensing-and-shared-compute-as-an-installation) retains power, latency, misses and configuration together. This keeps acquisition and processing from being counted twice.

No measured installation has been supplied. The four earlier sensing stacks remain hypotheses; IC-01 is a resized working candidate with an allocated capability target, rather than a selected hardware stack. The [measurement workflow](reference/sensing-measurements.md) also provides a fixed-passage capacity bound using the earlier reference’s demand, usable fraction and departure charge. Added battery mass, propulsion demand, packaging and passage time require a coupled solve before that number can become a candidate budget. Compare measured pipelines on the same held-out encounters, then replay the feasible resized candidates chronologically.

## Scope the current accounting before adding loads

IC-01's fixed-equipment allowance already includes the additional equipment and
recovery battery mass. Its electronics allowance already includes the additional
shared primary avoidance/perception allocation and provisioned wired wind installation. Adding those contributions a
second time would change the answer without changing the boat. A measured shared
installation must identify what it replaces before its demand is added.

Each account obtains its value from the declared source and unit conversion.
The native accounting assessment checks that the accounts refer to the
installation's configuration. The account boundaries above govern which
contributions can be added; installed quantities and operating adequacy still
require the identified measurements below.

<details>
<summary>IC-01 accounting boundaries, owners and allocated quantities</summary>

```sysml-report BlueDogConfigurationDocuments::BudgetRegister
```

</details>

The seven scopes distinguish whole-vessel and fixed-equipment mass, sailing
electronics, recovery essentials, main and recovery storage, and response timing. They bind the current owned
values without creating a complete bill of materials or measured budget. Empty
peak bounds remain unknown; setting review flags cannot make those power scopes
ready while the required bounds are absent. Nameplate and departure energy are
successive states, not additive capacity. Recovery demand retains its existing
battery-withdrawal boundary, and storage/telemetry supply assignments remain open.

The whole-vessel mass estimate remains unset in this register until a new,
identified coupled mass and center-of-gravity result is connected to it. The
fixed-equipment allowance cannot fill that field. The main bank's existing
allocations are 1,300 Wh nameplate and 936 Wh at departure, while the independent
recovery bank has its own account. Neither pair is additive capacity.
I need installed measurements and non-overlapping coverage before comparing
estimates, uncertainty allowances and remaining margin. The [PSM/INCOSE Technical
Measurement report, sections 6.3–6.4](https://www.incose.org/docs/default-source/ProductsPublications/technical-measurement-guide---dec-2005.pdf?sfvrsn=4&sfvrsn=4)
provides historical guidance on useful measures and aggregation; [NASA technical
assessment](https://www.nasa.gov/reference/6-7-technical-assessment/) connects their
status to decisions. I have not adopted a standard contingency percentage.
Individual response-stage allowances also need scheduling, occupied-actuator and
achieved-motion evidence before they establish a whole-path timing bound.

**Next:** [Sailing the challenge before building the boat](mission-simulation.md) · [Series guide](index.md)
