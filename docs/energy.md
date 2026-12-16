# Power and energy for repeated visits

[Science mission](index.md) · [Gorge archive](archive.md)

## How many visits can one charge support?

The [SC-01 study](../models/science/budget.sysml) asks for four visits per day over 14 days. A 10 W instrument runs for five minutes at each visit. Those provisional settings give 56 scheduled opportunities. The instrument alone consumes about 3.33 Wh per day before warmup and maintenance.

A removable 4S8P pack is a sizing probe. Its 501.12 Wh nameplate gives 350.78 Wh at the assumed 70% usable fraction. Ring-fencing 20% of that usable amount leaves **280.63 Wh** for planned work. Each actual leg also needs a conservative return estimate.

| Case | Daily load | 14-day demand | Shortfall against one deployment |
| --- | ---: | ---: | ---: |
| Sailing | 59.71 Wh | 835.89 Wh | 555.27 Wh |
| Add 40 W of motor assistance for 30 minutes per day | 79.71 Wh | 1,115.89 Wh | 835.27 Wh |

Even perfect scheduling would require at least three full pack allocations under sail or four with that assistance, with very little margin. These are lower bounds. No credit is taken for a dock or solar panel. Signaling, payload warmup, bulk transfers, pack overhead, rotary losses and survival demand still need measurements. The screen cannot prove peak capability, a return route or a battery exchange interval.

Measure power at the battery while recording instrument state and actuator commands. Then replay full sorties with missed docking, lost radio, wind shifts and service delays. The [bank supervisor](../cad/power/PS1/README.md) handles voltage recovery separately from the energy reserve.

## How does the boat recover from a voltage dip?

The [PS1 design](../cad/power/PS1/README.md) puts a small supervisor on each protected bank. Its [control contract](../models/vehicle/architecture/power-supervisor.sysml) separates supply qualification from the vessel controller’s permission to move. The [KiCad circuit](../cad/power/PS1/PS1.kicad_sch) clears drive permission in hardware. Restoring voltage leaves the latch off until the controller grants a fresh start. The proposed 20 mW standby target per island must fit inside the existing support allowance.

A motor start or a radio burst may pull a supply below the regulator’s operating range while the battery still has enough energy for the voyage. Once the load drops out, the voltage rises. Restarting on that rebound can repeat the failure. [Analog Devices explains the effect of supply resistance on lockout](https://www.analog.com/en/resources/analog-dialogue/articles/2021/02/18/14/04/adding-hysteresis-for-smooth-undervoltage-and-overvoltage-lockout.html).

I would qualify each load rail against the removable trial pack. Average pack voltage can mask a weak cell group. The [PS1 controller](../models/vehicle/architecture/power-supervisor.sysml) needs independent evidence of acceptable rail voltage and battery status.

| Event | Proposed response |
| --- | --- |
| A cell or rail reaches its falling threshold, protection trips or observations expire | Inhibit affected loads immediately. Keep independent protection active. Record the cause and block firmware activation. |
| Voltage rebounds after shedding the load | Stay inhibited. Require both cell and rail to reach their higher release limits continuously under a representative test load. A gap or dip restarts the timer. |
| The supply passes the test | Restore the controller and safety observations first. Reconcile the update journal and control ownership, then restore required services in stages. Check the rail after each step. Defer batch transfers and optional loads. |
| A stage collapses or the controller resets | Drop qualification. Retain failed starts across resets. Lock out automatic retries at the configured limit until local inspection and recommissioning. Check the independent bank separately. |

A qualified rail grants no permission to move. The controller must still evaluate return and reserve energy and require fresh authority. The archived reserve thresholds are available for comparison only.

To choose the voltage gap I need synchronized traces at the weakest cell group, pack terminals and load inputs during starts, radio bursts and drive faults. A rebound must survive the next load step. Test repeated failures under intermittent charging.

### How can one person change a pack?

The proposed modes apply to the whole vessel. A controller restart cannot cancel local service selection. [TI’s BQ76922 manual, chapter 7](https://www.ti.com/lit/ug/sluucg7/sluucg7.pdf#page=63) distinguishes chip sleep and shutdown behavior. Neither proves that a service connector is isolated from other supplies.

| Mode | Allowed activity and exit condition |
| --- | --- |
| Storage | Disconnect discretionary loads and inhibit motion. Measure standing drain and verify a local wake path. |
| Isolated exchange | Between attempts, hold local isolation and verify no energy at the accessible interface from either pack, charger, solar or service leads. The removed pack remains live internally. No hot swap. |
| Charge only | Permit protected charging within cell and temperature limits in dry conditions. Inhibit motion and exchange. |
| Powered diagnostics | Supply only the intended service circuits with limited current. Prevent backfeed and keep drives inhibited. |
| Recommissioning | Require local release. Check pack identity, polarity, retention, seals and protection. Qualify the rails in stages before a controlled actuator check. |
| Operation | Apply normal authority, reserve and fault rules. An ordinary brownout can recover autonomously within the retry budget. |

I would time the complete exchange against [SC-008](requirements.md), including isolation, seal inspection, local release and reinstatement with hand tools.

## Archived passage study

<details>
<summary>Historical configurations, calculations and engineering references</summary>

The [Gorge baseline](archive.md) below retains its original study assumptions. References to a current candidate, required voyage or qualification apply within that historical context only. Use the [SC-01 register](requirements.md) for the active mission.

**OOSEM:** Trades, optimization and analysis · [Current assessment](current-assessment.md)

I compare NR-01's shared equipment with IC-01's additional independent recovery installation. The challenge requires every team to provide a recovery means, but does not require onboard or autonomous recovery. NR-01 relies on team members with a kayak; IC-01 selects onboard shore recovery. Both use an MCU vessel controller, one primary perception companion and no solar. IC-03 retains the IC-01 equipment and adds the separate solar comparison.

## What does ship control draw?

For repeated water sampling I first want to know how much energy goes into estimating the boat’s motion, choosing a course and moving the two control surfaces. The [ship control study](simulation-studies.md#what-does-it-cost-to-sample-a-strip) keeps the collision-sensing installation outside that question. It stays powered in the complete budget. These are averages at the equipment bus over 288 short, traffic-free voyages.

| State or control load | Mean W | Wh over 24 h at this mix |
| --- | ---: | ---: |
| Satellite receiver, antenna and carrier | 0.1742 | 4.18 |
| Wind sensor and wired interface | 0.0597 | 1.43 |
| Accelerometer and gyroscope | 0.0172 | 0.41 |
| Magnetic heading sensor | 0.00024 | 0.006 |
| Controller, including planning and navigation | 0.00118 | 0.028 |
| Local regulator idle | 0.0100 | 0.24 |
| Wing drive | 0.2623 | 6.29 |
| Rudder drive | 0.3042 | 7.30 |
| **State and drives** | **0.8290** | **19.90** |

The simultaneous peak was 8.26 W, before short electrical transients. The two drivers’ assumed standing demand and winding losses together account for 68% of mean drive power. I would measure those first. Reusing a recent plan reduced the processor estimate by only a few microwatts. It made little difference beside the 120 mW antenna and carrier allowance and the 50 mW wired interface allowance on their respective rails.

The [detailed calculation](../reviews/sailing_loop/state_power.md) includes conversion and keeps each overlapping allocation exactly once. The 0.38 W shared distribution and watchdog estimate and 0.32 W remaining attitude interface estimate stay separate. With unused allowance margins, other services, perception, the active science instrument and the minimum safety draw, the full bus averaged 27.61 W. Estimated battery withdrawal averaged 30.69 W. The 24-hour column repeats short-trip activity, including the high startup fraction of satellite reception. It cannot establish endurance.

I would test lower idle demand and better matched motor and gearbox losses. The [component sensitivities](../models/verification-system/state-power.sysml) together reduce the 0.829 W subtotal to 0.418 W at unchanged commands. Retaining the rest of the equipment budget leaves the full bus at 27.36 W. A separate estimate fitted to a commercial 37 mm gearmotor **increases** the subtotal to 0.898 W. I need measured holding, small-angle and stall performance before choosing a drive.

## What would let the wing sleep?

The [worm drive experiment](simulation-studies.md#can-a-worm-drive-hold-the-wing-between-corrections) asks for less than 150 mW averaged across voyages and again across the upwind subset. It also asks for less than 5 mW in standby. Both limits apply to the whole wing assembly at the equipment bus.

A steady wing can still draw current. In the [component budget](../reviews/sailing_loop/worm_assembly.md), the local controller, power supply and other standing loads draw 2.3 mW. Reading the shaft position every 20 ms adds 0.8 mW. That leaves 1.9 mW of margin against the standby target.

![Upwind power breakdown for the prior 200:1 drive and the 108:1 assembly with a 35 ms speed response](../reviews/sailing_loop/assembly-upwind.svg)

The 108:1 assembly slept for 64% of upwind time. Electronics local to the drive cost 29.7 mW on average. Gear loss alone cost 38.1 mW. Together with mechanical work, winding heat and power conversion, total wing demand came to **144.3 mW upwind**. The 5.7 mW margin is small. On the same 16 upwind stress cases, a higher-loss electronics estimate raised the mean from 144.2 to 164.2 mW. Higher starting and running friction raised it to 164.4 mW.

Rough water deserves its own budget. The wing alone averaged 268 mW there and the two drives together averaged 1.18 W, above the 1 W control target. Over all 384 ordinary voyages, the new wing reduced average equipment demand from 27.61 to 27.48 W. With two fewer complete strips, battery cost per complete strip rose from 1.053 to 1.057 Wh. These whole-boat figures use the [recorded W105 equipment allowances](../reviews/sailing_loop/worm_assembly_study.md#how-far-can-these-results-travel), including the earlier AIS receiver. I need [measurements on the complete assembly](validation-plan.md) and a representative mix of sea states to decide whether this trade helps the mission.

## What does a turn cost?

In the [short sailing experiment](simulation-studies.md#how-fast-must-the-wing-turn) I use the load and movement at the wing and rudder to estimate motor energy. A drive holding position, a rotating shaft and a jam draw different amounts. The computer that processes traffic observations draws its assumed peak during avoidance. The instrument uses 10 W while sailing is enabled. The [equipment model](../models/configurations/upwind.sysml) accounts for the cameras and remaining electronics separately.

I also try two hypothetical strips of solar cells on the deck. At each control cycle the simulation projects sunlight onto the tilted deck and checks which parts of the array can see the sun past the mast and moving wing. Battery losses apply to the difference between generation and demand. These short runs use fixed sunlight. To size the bank for several dark days, I would need measured local sunlight, actual panel wiring and a record of power use during sailing, sampling and retrieval.

At 0.60 rad/s the 80 upwind runs averaged 29.09 W at the equipment bus, including 1.11 W for the wing and 0.89 W for the rudder. Battery draw averaged 32.34 W after losses. On 80 mixed runs with the sun 45° above the southern horizon and 600 W/m² direct irradiance, the 0.05 m² array could have delivered 3.60 W without obstructions. Shadows reduced this to 2.42 W before the 0.20 W cost of the solar electronics. The [paired runs](../reviews/sailing_loop/upwind.md) leave a substantial battery deficit even in sunlight.

In the additional 192 upwind runs per speed, battery draw averaged 32.48 W at 1.45 rad/s. The faster boat took less time, so its mean battery use fell to 2.15 Wh per attempt from 2.32 Wh at 0.60 rad/s. I would measure this trade on the same drive under load. The simulation holds conversion efficiency fixed as speed changes.

The original 55-hour budget allows 0.35 W for the two sailing drives. Holding the same course still takes energy because the model charges each moving motor 1 W before useful shaft work. I tried collecting small requests during steady sailing and moving the shaft in brief pulses. The [actuator comparison](../reviews/sailing_loop/actuator_energy.md) keeps the same motor losses and predictive navigation.

![Wing and rudder demand with both controllers on the same 480 reserved runs](../reviews/sailing_loop/actuator-energy.svg)

The drives fell from 2.1472 to 0.9945 W across those runs. The wing spent 32% of the time moving, down from 90%. The whole boat drew 31.35 W from the battery, down from 32.62 W. Peak equipment demand remained close to 39 W. The average conceals real variation. The two drives drew 0.889 W going upwind and 2.451 W in rough water. Five of the 20 weather seeds put the average over 1 W. The [traffic cases](simulation-studies.md#can-small-corrections-wait) still expose losses in sampling coverage. I would keep the 55-hour allowance separate until actual shaft movement and bus current have been logged together.

The [NR-01-W105 experiment](simulation-studies.md#how-does-a-wing-trial-change-the-budget) asks what would happen if either of two short sailing patterns continued. With V1 navigation and the independently timed heave estimate, the drives alone would need an extra **15.5 Wh per day** on ordinary routes or **17.4 Wh per day** in traffic above the [0.35 W allowance](../models/analyses/configuration-energy.sysml). Over the existing 55-hour comparison those differences would be 35.5 and 39.8 Wh respectively. These figures refer to the equipment bus before battery losses. The [primary navigation trial](simulation-studies.md#how-well-can-the-controller-estimate-heave) uses a different set of weather draws. To revise the allowance I need measured demand and the fraction of time a sampling mission actually spends in each condition.

In the [deck layout comparison](../reviews/sailing_loop/solar_opportunities.md), widening two 500 mm strips from 50 to 75 mm kept a 160 mm centre lane. In 48 navigation runs at 1.45 rad/s under the same southern sun, collection rose from 2.59 to 3.92 W. This comparison excludes the disabled periods in fault cases. The added 50 g is an allowance relative to the narrower array. Its effect on stability and recovery still needs checking. Even the largest layout tested would supply only 35.8 Wh after electronics costs under six hours of that fixed light. Running the sample's average load for a day would take about 703 Wh.

The [motion comparison](simulation-studies.md#why-did-the-drives-use-more-power) isolates one way software can change this budget. Giving trim a different heave estimate kept the controller waiting longer for quiet water. The two drives drew an additional 0.378 W across 720 ordinary and traffic runs, equivalent to 9.1 Wh/day at the same mix. Monitoring that estimate separately avoids this change to trim. The electrical cost of the additional computation still needs measurement.

## Would a water-speed instrument save energy?

In the [undocked monitoring study](simulation-studies.md#does-a-water-speed-log-justify-a-service-visit), the provisional motor curve gives 20.48 W at 0.8 m/s through water. Avoiding 15 minutes of motor use saves 5.12 Wh at the equipment bus. A continuously powered sensor would have to draw less than **0.21 W** to save energy on that exchange. Running it for six hours instead raises the break-even power to 0.85 W. That comparison assumes equal observation coverage and ignores startup and data-interface losses. A sensor could also earn its place by preventing a missed visit.

The [two instrument references](../reviews/sailing_loop/water_speed_trade.md) illustrate why power measurements matter. The paddlewheel multisensor's supply limit at 12 V gives a ceiling of 57.6 Wh/day. The two-axis electromagnetic log's listed average gives 60 Wh/day. I cannot rank average consumption from a ceiling. Neither value has been added to the boat's budget.

## Mission comparisons

Weeks of [persistent river observation](simulation-studies.md#persistent-river-monitoring) pose a separate energy question: payload demand and current-compensation propulsion continue between useful sailing periods. That screen uses an explicitly hypothetical common battery/PV allowance across sail-only, hybrid, solar-electric and moored concepts. It supplies no capacity or endurance credit to the installations below. A future selection needs measured payload duty, propulsion demand, panel yield, dark-spell storage and servicing effort together.

The [dock-supported comparison](simulation-studies.md#dock-supported-electric-and-motor-sailing) introduces shore energy and charging downtime. It reports motor bus energy and grid energy separately, including charger and storage losses, and retains a return/retry allowance above protected reserve. A smaller mobile battery is useful only if the return and docking opportunities remain available. The assumed sheltered, shore-powered dock is a different energy system from a floating solar-only dock; the latter would need its own generation, storage and dark-spell analysis. Equal mobile battery/PV allowances do not establish equal installed mass or full campaign cost.

The [wave-coupled operating map](simulation-studies.md#waves-apparent-wind-and-the-assistance-envelope) compares motor power at the achieved progress, so a thrust-limited boat's lower speed cannot be mistaken for the same service at lower energy. Apparent wind changes with combined propulsion. Lost propeller immersion reduces delivered thrust while the model still charges commanded motor power. Measured thrust/power curves, actuator demand, rig drag and ventilation recovery are needed before sizing storage from this comparison.

<a id="installed-load-rollup-and-its-limits"></a>
The [selected shared assemblies](../models/configurations/installation-shared.sysml), [recovery assemblies](../models/configurations/installation-recovery.sysml) and [packs](../models/configurations/installation-storage.sysml) supply the mass and power estimates used in sizing. The [source register](../evidence/sensing/2026-11-29-installation/sources.json) distinguishes supplier specifications from custom-board, enclosure, mounting and duty estimates. These are engineering selections and allocations, not purchased or physically qualified installations. Housekeeping covers the baseline vessel controller. The AIS account covers N1 reception and decoding plus incremental vessel processing for serial reception and track association. The vessel MCU and its measured load remain open. The retained PCB mass and 0.4 W average / 0.6 W peak shared allowance must cover the expanded function. IC-01 recovery control similarly uses its existing support allowance. These are provisional budget allocations, with no MCU or sleep savings credited.

## Current candidate budget

I selected [the N1 mast node with local decoding](reference/sensing-configurations.md#how-little-power-can-ais-use). The [continuous watch calculation](../models/analyses/ais.sysml) uses a provisional 150 mW rail allowance for the complete receiver chain. At 90% conversion efficiency that costs **4 Wh/day** at the bus. The A024 reference costs 16 Wh/day on the same basis. The difference is **27.5 Wh over 55 hours** before battery losses and reserve adjustments. I retained the 0.200 kg installation allowance and 2.5 W peak rail allowance until I can weigh the assembly and measure startup current.

| Quantity | NR-01 | IC-01 | IC-03 solar comparison |
| --- | ---: | ---: | ---: |
| Selected fixed-equipment estimate | 3.917 kg | 8.907 kg | 8.907 kg plus PV support |
| Main pack, 4S32P Molicel P45B | 2,004.48 Wh / 10.16 kg | Same | Same |
| Separate recovery pack, 4S4P | None | 250.56 Wh / 1.42 kg | Same as IC-01 |
| Sailing electronics/services, lamps on | 16.55 W | 16.55 W | 16.75 W |
| Adequate-visibility daylight electronics/services | 13.21 W | 13.21 W | 13.41 W |
| Whole-vessel conditional mass | 20.62 kg | 25.61 kg | 26.21 kg |
| PV area | None | None | 0.20 m² |

Recovery-pack mass is already included in IC-01's fixed-equipment total. The main pack is separate. Wind equipment, structural attachments and modeled sailing drives are also separate, so none is added twice. The whole-vessel result still uses conditional structure/rig/drive estimates and a common fixed-equipment CG location; it is not a weighed article or a completed installation layout.

The daylight figure is a lamp-off operating case. The [service budget](../models/configurations/service-power.sysml) checks installation completeness at the lamps-on sizing duty only.

The [native closure cases](../models/analyses/installation-closure.sysml) pass for both named fixed-equipment fits. Passive brackets and storage accounts require mass and source coverage, without fictitious consumer-power entries. Active assemblies retain paired mode-power estimates and independent allocation limits. A [native budget assessment](../models/analyses/installed-equipment.sysml) checks the selected estimates, recovery exclusion, electrical envelopes and recovery storage. Search admission uses these concrete estimates; it still does not establish hull fit, sailing feasibility or hardware qualification.

## Shared equipment and its demand

| Assembly | Selected hardware | Installed estimate |
| --- | --- | ---: |
| Primary navigation | SparkFun MAX-M10S, opposite-orientation GPS-14986 antennas, RF selection and local supply | 0.200 kg |
| Telemetry | SARA-R510S-01B carrier, antenna and shared service interface allowance | 0.100 kg |
| Primary perception | Thundercomm C6490 SOM, custom four-CSI carrier, Camera Module 3 Wide banks, N1 AIS, attitude, cooling and wiring | 0.792 kg |
| Signaling | Hella NaviLED Compact/360 heads, Marinco 10035 horns, shape mechanism, drivers and mounts | 2.300 kg |
| Retained mission records | Swissbit S-56u industrial microSD journal, local supply and socket | 0.025 kg |
| Distribution/support | TPS543620/TPS55288 rails, watchdog, monitoring, enclosure and harness | 0.500 kg |

For [LTE service](requirements/requirements-safety.md#live-monitoring-and-telemetry) the routine budget assumes three active seconds per 30-second report. I will measure energy from one delivery through the next, including listening, retries and time the network keeps the radio awake. A batch log download sends data to shore. An over-the-air firmware update sends data in the opposite direction and requires storage and installation onboard. I need joules per complete transfer in each direction and the peak supply demand before assigning these activities a daily allowance. I retained the previous mass and power allowances for the selected SARA-R510S-01B carrier pending installed measurements. The two-wire link and optional tuning receiver need their own reconciliation. A firmware transfer also needs enough protected energy for local recovery if the trial fails.

The C6490 module exposes five camera interfaces; the custom carrier uses four. Eight camera heads provide four azimuth sectors in each of two orientation banks, with four cameras active at a time. This adds physical heads without another primary processor or blind-sector scanning. The model retains the detector/tracker/selective-classifier pipeline. Driver/ISP integration for IMX708 Wide, bank transition, marine visibility and achieved throughput remain unproven. The module/carrier price and development cost need a quote; this selection does not establish a low total cost.

The signal assembly includes opposite-orientation heads and horns, plus white/red displays and a latching shape mechanism. These are retained safety functions in NR-01 as well as IC-01. The proposed mode matrix is in the model; its arcs, spacing, visibility, sound level, shape applicability and immersion survival still need deployment-specific review. The 2.3 kg installed estimate includes both orientation banks, the shape mechanism, drivers and support. The heavier Hella Trio remains an unselected reference, not the installed lamp.

| Normal nighttime bus contribution | Estimate |
| --- | ---: |
| Whole primary compute rail including conversion | 5.56 W |
| Four active camera rails including conversion | 5.56 W |
| N1 including incremental vessel STM32 work | 0.17 W |
| Attitude/carrier interface | 0.33 W |
| Sailing lamps including conversion | 3.33 W |
| Cellular active/listening average | 0.42 W |
| Navigation | 0.17 W |
| Horn duty and shape transitions | 0.44 W |
| Housekeeping and wind | 0.47 W |
| Retained journal | 0.10 W |

The host's 5 W and camera's 1.25 W estimates are not demonstrated workload measurements. Cellular reporting uses the explicit active/listening hypothesis; it takes no deep-sleep credit. Passive optical hoods are selected, with no heater, cleaner or illuminator. That choice leaves wet-window and darkness capability unqualified rather than assigning missing equipment zero mass.

The retained journal is independent of primary boot storage. NR-01 connects it directly to the primary host; IC-01 adds exclusive bus ownership and isolated supply takeover so its recovery controller can access it after primary failure. Record size, atomic writes, brownout integrity and takeover still need implementation/testing.

The selected fixed equipment has an **86.67 W coincident peak design envelope**. The main pack's protected bus design envelope is 200 W at its low-voltage boundary. This comparison excludes sailing-actuator peaks, and neither number is a measured electrical rating. Rail thermal performance, inrush, antenna siting and reconnect behavior remain test needs.

## IC-01's independent recovery installation

IC-01 adds **4.990 kg**: four T200 thrusters, four Basic ESC R3 drives with inhibition/current monitoring, opposed mounts/guards, a separate C6490 controller and camera banks, independent navigation, isolated service takeover and a protected recovery pack. Two thrusters operate as a differential pair in either orientation. This avoids relying on the main rudder after inversion, but mounting clearance, added drag, vegetation tolerance and thrust at the power cap remain unqualified.

The active pair is budgeted at **100 W**, with a **120 W pair peak cap** that must be implemented in the drive protection. Manufacturer full-throttle thrust cannot be claimed at that cap. The recovery essential-load estimate is **24.57 W**, including independent observations and conservative shared telemetry/signaling demand. The essential-load budget covers the independent recovery controller and observations as well as shared services. Complete recovery peak demand is **204.63 W**, against a 250 W protected pack design envelope.

The independent 250.56 Wh pack starts with **180.40 Wh** under the existing usable/departure policy. Standby draws 0.05 W at the bus, or 0.0756 W from storage after the same discharge/self-loss policy used for the main bank. After 55 hours it retains **176.25 Wh**. The retained half-hour motor/two-hour essential-load comparison, with 1.2 uncertainty and the separate arrival allowance, leaves **42.00 Wh**. Recovery planning uses 111.11 W motor and 27.32 W essential **stored-energy withdrawal**, distinct from the 100 W and 24.57 W load-bus estimates. Losses are applied once and self-discharge is not added to both loads. This is a planning exposure, not a qualified worst-course recovery route. Existing recovery speeds remain unvalidated hypotheses.

NR-01 carries none of this recovery-only equipment, standby demand or recovery storage. Its kayak, crew and retrieval equipment are external team resources with an unassessed team budget. Its primary safety-hold reserve uses two hours of the complete restricted-visibility primary load, losses and uncertainty. That duration must be checked against the team plan; it is not an accepted kayak response guarantee. IC-01's current main reserve protects at least the same hold and retains the modeled main-bank contingency floor. Neither calculation credits transferring energy from the main bank after its failure.

## Solar credit and weather availability

The [native chronological cases](../models/analyses/configuration-energy.sysml) use the existing 55-hour profile, current selected loads and the separate 0.35 W average sailing-actuation study input. Daylight lamp-off credit requires adequate visibility. The NR-01 restricted-visibility case keeps lamps on and uses ten seconds of horn operation per two minutes throughout; it is an out-of-envelope stress study, not an admitted mission or a substituted navigation rule. The [operating plan](../models/configurations/operations.sysml) excludes planned fog operation. Existing equipment and conservative contingency loads remain pending a qualified smaller sounder and supported withdrawal/retrieval interval; no battery reduction is credited yet.

| Native 55-hour case | Minimum energy above protected reserve |
| --- | ---: |
| IC-01 or NR-01, declared daylight lamp credit | 401.1 Wh |
| IC-01, lamps always on | 356.7 Wh |
| NR-01, lamps always on and restricted-visibility horn exposure | 177.5 Wh |
| IC-03, illustrative sun | 644.1 Wh |
| IC-03, zero harvest | 388.9 Wh |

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

The wired sensor’s quoted 0.15 mA at 5 V applies at **one reading per second**. The [ship control experiment](simulation-studies.md#what-does-it-cost-to-sample-a-strip) delivers five. I use 3.75 mW for the sensor itself as a provisional rate scaling. The existing 50 mW interface allowance dominates that estimate. I would measure the complete mounted link at both rates and check command performance before accepting any reduction.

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

</details>
