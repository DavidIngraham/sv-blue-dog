# Power and energy for repeated visits

[Series guide](index.md) · Previous · [When a motor helps](recovery-propulsion.md)

## How many visits can one charge support?

The [SC-01 study](../models/science/budget.sysml) asks for four visits per day over 14 days. A 10 W instrument runs for five minutes at each visit. Those provisional settings give 56 scheduled opportunities. The instrument alone consumes about 3.33 Wh per day before warmup and maintenance.

The [wet-lab comparison](results.md#which-wet-lab-goes-on-the-boat) uses the same provisional 1 kg and 3.33 Wh per day for one installed module. Include mounting hardware, cables and retained water in the mass. Compare daily energy at the battery, including conversion, standby, warmup, flow and cleaning. For example, even a 0.45 W continuous load draws 10.8 Wh per day before conversion. A lab that exceeds the allowance needs a revised campaign budget. The 10 W example sets no connector or inrush rating.

A removable 4S8P pack is a sizing probe. Its 501.12 Wh nameplate gives 350.78 Wh at the assumed 70% usable fraction. Ring-fencing 20% of that usable amount leaves **280.63 Wh** for planned work. Each actual leg also needs a conservative return estimate.

| Case | Daily load | 14-day demand | Shortfall against one deployment |
| --- | ---: | ---: | ---: |
| Sailing | 59.71 Wh | 835.89 Wh | 555.27 Wh |
| Add 40 W of motor assistance for 30 minutes per day | 79.71 Wh | 1,115.89 Wh | 835.27 Wh |

Even perfect scheduling would require at least three full pack allocations under sail or four with that assistance, with very little margin. These are lower bounds. No credit is taken for a dock or solar panel. Signaling, payload warmup, bulk transfers, pack overhead, rotary losses and survival demand still need measurements. The screen cannot prove peak capability, a return route or a battery exchange interval.

## How long could the current fit work without a visit?

I used the 960 mm wing and PV2 deck to repeat the [weather calculation](../studies/steering/service-energy.json). Each run starts at midnight with a full usable pack. The boat has to afford the next hour, the trip home, reserve and a two-hour powered wait for assistance before I credit that hour’s generation. The recovery wait is a planning assumption. I have no measured pickup time.

The scheduled case adds a short conservative sailing allowance at every visit and the incremental cost of the wing-tip wind head. That brings the estimate to **63.76 Wh/day** before charger losses. Replacing the wet lab with a sealed cover saves 3.33 Wh/day under this duty cycle. Leaving the 10 W instrument powered continuously would instead require about **300.42 Wh/day** including the rest of the vessel. That distinction matters because the short integrated sailing trial powers the lab while navigation runs.

| Days from full charge | Complete weather starts | Scheduled science duty above reserve | Platform only above reserve |
|---:|---:|---:|---:|
| 3 | 1,094 | 1,094 | 1,094 |
| 7 | 1,090 | 863 | 903 |
| 14 | 1,083 | 659 | 680 |
| 30 | 1,067 | 583 | 607 |
| 90 | 1,007 | 397 | 425 |

At 14 days the scheduled case clears all 276 June–August starts but only **7 of 258** December–February starts. These overlapping runs share the 2022–2024 weather, so the counts cannot estimate field reliability. The same calculation with eight of twelve strings connected clears 508 starts. Even the twelve-string estimate depends on a power-distribution interface I have yet to resolve.

To clear 90% of those starts I would have to save about 1.12 W continuously, add over 375 usable Wh above the protected allocation or increase the gross solar yield about 2.58 times while retaining the 20 W charger limit. Those are separate sizing tests. None checks the mass, volume, shading or thermal consequences of the change. Cutting actuator demand to its estimated enabled floor between the four daily operating hours lifts the count to 815. I need to measure powered holding and backdrive before I budget that saving.

Energy is only one limit. The [service study](../studies/steering/physical-baseline.md) keeps the weather in order and tests what happens when a dirty optical window, expired calibration or a failed part forces an earlier visit.

## Can solar carry a two-week survey?

I chose **two deck strips feeding one charger on PD1**. A full pack leaves a gap of 39.66 Wh per day under sail or 59.66 Wh with daily assistance. Those are average contributions needed over 14 days after losses. Repeating indefinitely would take the full daily load. Surplus energy spills when the battery fills, so the order of sunny and overcast days matters.

In the initial gross-area comparison I tried a midnight departure every day with enough weather left for a fortnight in a [three-year river proxy](simulation-studies.md#how-often-would-solar-keep-the-pack-above-reserve). Each count records starts that stayed strictly above reserve.

| H1 sizing comparison | Assumed peak at 1,000 W/m² | Added mass | June–August, 276 starts | December–February, 258 starts | All 1,083 starts |
| --- | ---: | ---: | ---: | ---: | ---: |
| Battery alone | 0 W | 0 | 0 | 0 | 0 |
| Deck | 21.6 W | 416 g | 276 | 0 | 629 |
| Wing | 20 W per face | 600 g | 276 | 106 | 833 |
| Both | Deck plus one directly lit face | 816 g | 276 | 166 | 964 |

![Worst energy above reserve by start month. Deck clears April through August, wing April through September and combined February through September.](figures/h1-solar.svg)

The wing catches low sun but puts mass high above the water. Its opposite faces cannot both point at the sun. With both faces fitted, the upright stability measure called metacentric height falls from 47 to 34 mm. With deck cells alone it stays near 46 mm. Even the combined case ran short by 245 Wh in the worst fortnight. I would plan for battery service or shorter campaigns in winter.

### How many panels need separate tracking?

Cells connected in series carry the same current, so one shaded cell can limit its neighbours. In the PV1 benchmark each 600 × 90 mm strip had **four 150 × 90 mm electrical sections**. A maximum power point tracker (MPPT) adjusts operating voltage to extract power. One tracker on [PD1](architecture.md#where-would-solar-charging-go) can serve several matched strings in parallel.

Four [catalogue strips](https://linksolar.net/products/sunpower-solar-cells-125mm-cut) fit each section as bare silicon. They supply only 2.5 V at peak power, below the [candidate charger's](https://www.ti.com/product/BQ25756E) 4.2 V input floor. Pairing adjacent sections gives four strings at 5 V. A 15% voltage drop and 0.05 V of blocking loss use up the entire margin. I selected twelve narrower cells in series per section for the [PV1 simulation](simulation-studies.md#how-does-pv1-change-the-survey). This leaves 6.325 V at the same hot operating point. The paired catalogue cells remain the bench comparison.

The [cell comparison](../projects/vessel/power/distribution/cad/README.md) gives about 72 Wh per summer day for the catalogue layout and 73 Wh for the proposed custom cut before curtailment. Both fall below the idealized deck estimate of 86 Wh on the finer grid. A second tracker did not improve summer coverage. I still need measured hot-cell voltage, seal clearances and actual charging losses before choosing the laminate.

### How much extra power can the lab use?

I chose [PV2](../projects/vessel/assembly/cad/PV2/README.md) for the [prototype](../projects/vessel/assembly/candidates/reference/cad/README.md). Its two 780 × 86 mm lanes leave 6 mm between the inner edge and mast sleeve and 6.2 mm at the tightest hull station. The twelve strings give an estimated **27.26 W** at standard illumination. After blocking and conversion the model gives 20.71 W before a 20 W limit. The array adds 52 g relative to PV1. The selection requires twelve protected inputs, four more than the PD1 bench layout provides. I need a combiner revision, a laminate quote and hot-cell measurements.

On the [1.20 m derivatives](../studies/steering/compact.md), the 530 mm beam lets the same area sit farther outboard. Twelve independent strings yield 71.2 Wh/day after charger costs. Pairing adjacent sections in series gives six inputs and 66.2 Wh/day. With the deeper rudder and constrained pilot that almost exactly matches the estimated 66.15 Wh/day load. The sequence of dark days still matters. Just 652 of 1,083 two-week starts clear the protected energy threshold, including all 276 summer starts and five of 258 winter starts. Twelve inputs raise the total to 672. Assuming the drives draw only their estimated enabled floor in hours without trips raises the six-input total to 810. I would measure holding power before counting that saving.

Moving the mast farther forward changes which panels see the wing shadow. The [variable wing screen](../studies/steering/reach.md) reached 665 of 1,083 energy windows with six inputs on a 530 mm beam. On the leading 0.28 m² rig, the model yields 68.4 Wh/day after charger costs against 65.95 Wh/day for scheduled service. Even with a positive average, 418 starts fail. Twelve inputs recover ten of those starts. These estimates use the drive duty from short sailing trials and assume the lab switches off between visits.

With [continuous feathering](../studies/steering/continuous.md) the simulated drives averaged 0.89 W on the fresh local Swell runs at 10 m/s, against 0.79 W with the earlier pilot. At three quarters of the local wave height the corresponding values were 0.87 and 0.67 W. On a [new pair of draws](../studies/steering/yaw.md), accounting for yaw work and shaft reversals reduced drive draw from 0.87 to 0.74 W at three quarters height but increased it from 0.82 to 0.88 W at full height. The energy the wing adds to a turn is mechanical work on the boat. It can fall even when the drives consume more electricity. Across five wind and wave settings on two unused draws the [antenna correction and steering constraint](../studies/steering/steerage.md) changed the mean drive draw from 0.834 to 0.839 W. This small difference includes the effects of changing how long the boat stayed underway. I have kept these short-run comparisons separate from the scheduled energy windows above. I would measure loaded reversals and holding losses over a complete return before assigning a new service duty.

The [layout search](../projects/vessel/assembly/analysis/coverage_trade.py) screened 225 combinations that fit the hull, using every 37th hour of the 2022–2024 weather series and equal time on each tack. It varied the position of two straight lanes, section count, cell count and mast station. I replayed the best layout for each cell count and mast station for all 26,304 hours, with four-cell bypass groups, the charger voltage range, spill at full charge and the protected return reserve. The table uses the 1,200 mm parent wing and the simpler 59.71 Wh/day sailing budget. A solar gain alone cannot establish helm balance or structural fit.

| Layout | Mast forward of origin | Summer Wh/day available | Summer starts above reserve at 75% production | Annual starts above reserve at nominal production |
| --- | ---: | ---: | ---: | ---: |
| PV1, eight 12-cell strings | 105 mm | 72.9 | 265/276 | 578/1,083 |
| Eight 16-cell strings | 105 mm | 98.8 | 276/276 | 669/1,083 |
| Twelve 12-cell strings | 45 mm | 107.1 | 276/276 | 698/1,083 |
| **PV2** | **105 mm** | **108.4** | **276/276** | **704/1,083** |
| Twelve 12-cell strings | 165 mm | 112.6 | 276/276 | 719/1,083 |

I retained the chassis mount. Moving it 60 mm forward buys 4.2 Wh per summer day and would require a new support and a sailing balance check. The bigger energy gain comes from filling more of the existing deck. Winter still averages only 25.6 Wh/day with PV2 and just 31 of 258 starts clear reserve.

With a full pack, the maximum extra constant load that clears every summer start is about 29.9 Wh/day at nominal production, 12.9 Wh/day at 75% production and **5.1 Wh/day** with the 15% hot voltage reduction and 75% production together. Adding 0.45 W continuously to the scheduled lab raises daily demand to 70.51 Wh. At nominal production all summer starts clear. Under the combined losses 264 of 276 clear, with a worst shortfall of 71.2 Wh. That leaves a reason to duty-cycle the lab even in summer. I retain the existing lab allocation and give no forecast solar credit for release.

### How much sunlight does the 960 mm wing block?

With the scheduled 63.76 Wh/day service load I [compared three layouts using the same cells](../projects/vessel/assembly/candidates/compact/README.md). On straight lanes, the wing and shaft block 18% of the light and cost 24% of the available electrical energy. Removing both shadows in the calculation raises average production from 64.03 to 84.51 Wh/day. Moving just two pairs of panels outboard recovers about 2 Wh/day. Moving five recovers only another 0.31 Wh/day. I would try the two-pair layout on a removable template and check immersion at heel and access to the batteries before changing the deck.

## How much of the load comes from steering?

The 1 W allowance for both drives accounts for 24 Wh per day. In [short H1 trials](simulation-studies.md#when-does-steering-save-energy) the economy pilot averaged 655 mW and the adaptive pilot averaged 597 mW across the same courses. Only the difference between pilots measures savings from control. The gap below 1 W also reflects the assumed motors, weather and time spent on each course. I retain the full allowance until I have measured a representative duty cycle.

The [electrical model](../models/science/budget.sysml) separates the two motor controllers from their shared switches. At 14.4 V the partial estimate for both axes is 7.37 mW asleep with motor supply disconnected, or 178 mW awake before producing torque. The latter leaves about 822 mW of the 1 W allocation for motion and omitted losses. The higher bridge bias case takes 293 mW. I count each shared circuit once. Neither case includes a measured duty cycle. Sleep excludes processor and communication leakage and assumes stationary shafts.

I give braking zero energy credit. One stop from the fast trial speeds releases about 12.47 mJ from the two modeled plates. Even a stop every minute for 14 days would recover only 0.070 Wh from those plates at perfect efficiency. The estimated open-circuit line peaks of 11.33 V and 5.21 V also fall below the nominal 14.4 V battery. Recovering that energy would require active switching and a receptive pack. Rotor inertia and sustained wind or water backdrive could change the result. I need synchronized motor and pack power measurements to quantify either effect.

With the [crescent and two worm drives](simulation-studies.md#can-a-faster-wing-cost-more-per-reading), the adaptive pilot averaged 246 mW in swell. The combined drives reached 8.40 W over a 10 ms step. The motors can sleep under load in this model. I need to verify that holding behavior and measure shorter peaks before sizing the supply. The faster passages also yielded fewer sampling opportunities.

With the [expanded wing response](simulation-studies.md#can-heel-control-improve-coverage), selective survey steering increased average wing demand from 130 to 249 mW in swell. Rudder demand changed from 97 to 100 mW. The highest combined 10 ms demand reached 9.20 W. Sailing the same lines took an extra 556 seconds. The other loads averaged 1.49 W throughout, so the extra time accounts for 0.23 Wh of the 0.38 Wh increase. The boat covered more of each line and spent 12.20 mWh per covered section against 14.39 for adaptive.

In the [upwind comparison](simulation-studies.md#can-the-boat-sample-while-sailing-upwind), mean drive demand rose from 472 to 487 mW. The wing took 378 mW and the rudder 109 mW during the new passes. Of the extra 0.147 Wh spent on eight upwind lines, 0.106 Wh went to other loads during the extra 256 seconds at sea. More stable sampling can cost more even when peak drive power falls.

The [endpoint pilot](simulation-studies.md#can-the-pilot-cover-both-ends-of-the-line) spent 1.206 Wh over eight upwind lines in swell. Mean wing and rudder demand reached 411 and 116 mW. On the full set of 32 outward runs its drive demand averaged 393 mW and reached 9.20 W over a 10 ms step. The battery cost of covering an upwind section fell by 16%. Across all courses, the cost per covered section increased slightly from 11.28 to 11.48 mWh.

The [leg-release trial](simulation-studies.md#what-changes-when-the-pilot-checks-headway) checks return progress separately from the 8 Wh allowance. On [twelve new returns](simulation-studies.md#which-assumptions-matter-most-before-building-h1), a 0.30 m/s adverse change in current raised total home energy from 0.569 to 1.353 Wh. Other onboard loads accounted for 0.654 Wh of the increase as the boat spent longer on the water. I still need measured pack current and return times in adverse current. Then I can replay full sorties with missed docking, lost radio, wind shifts and service delays. The [bank supervisor](../projects/vessel/power/supervisor/cad/README.md) handles voltage recovery separately from the energy reserve.

## How does the boat recover from a voltage dip?

The [PS1 design](../projects/vessel/power/supervisor/cad/README.md) provides the supervisor for the removable pack. Its [control contract](../models/vehicle/architecture/power-supervisor.sysml) separates supply qualification from the vessel controller’s permission to move. The [KiCad circuit](../projects/vessel/power/supervisor/cad/PS1.kicad_sch) clears drive permission in hardware. Restoring voltage leaves the latch off until the controller grants a fresh start. The proposed 20 mW supervisor standby target must fit inside the existing support allowance.

A motor start or a radio burst may pull a supply below the regulator’s operating range while the battery still has enough energy for the voyage. Once the load drops out, the voltage rises. Restarting on that rebound can repeat the failure. [Analog Devices explains the effect of supply resistance on lockout](https://www.analog.com/en/resources/analog-dialogue/articles/2021/02/18/14/04/adding-hysteresis-for-smooth-undervoltage-and-overvoltage-lockout.html).

I would qualify each load rail against the removable trial pack. Average pack voltage can mask a weak cell group. The [PS1 controller](../models/vehicle/architecture/power-supervisor.sysml) needs independent evidence of acceptable rail voltage and battery status.

| Event | Proposed response |
| --- | --- |
| A cell or rail reaches its falling threshold, protection trips or observations expire | Inhibit affected loads immediately. Keep independent protection active. Record the cause and block firmware activation. |
| Voltage rebounds after shedding the load | Stay inhibited. Require both cell and rail to reach their higher release limits continuously under a representative test load. A gap or dip restarts the timer. |
| The supply passes the test | Restore the controller and safety observations first. Reconcile the update journal and control ownership, then restore required services in stages. Check the rail after each step. Defer batch transfers and optional loads. |
| A stage collapses or the controller resets | Drop qualification. Retain failed starts across resets. Lock out automatic retries at the configured limit until local inspection and recommissioning. Keep the drive inhibited until the controller can establish fresh authority. |

A qualified rail grants no permission to move. The controller must still evaluate return and reserve energy and require fresh authority. The [passage screen](simulation-studies.md#can-the-boat-get-to-the-reach-and-back) charges for the return before counting any on-station time.

To choose the voltage gap I need synchronized traces at the weakest cell group, pack terminals and load inputs during starts, radio bursts and drive faults. A rebound must survive the next load step. Test repeated failures under intermittent charging.

### How can one person change a pack?

The proposed modes apply to the whole vessel. A controller restart cannot cancel local service selection. [TI’s BQ76922 manual, chapter 7](https://www.ti.com/lit/ug/sluucg7/sluucg7.pdf#page=63) distinguishes chip sleep and shutdown behavior. Neither proves that a service connector is isolated from other supplies.

| Mode | Allowed activity and exit condition |
| --- | --- |
| Storage | Disconnect discretionary loads and inhibit motion. Measure standing drain and verify a local wake path. |
| Isolated exchange | With the boat ashore, hold local isolation and verify that the pack, charger and any generation or service leads cannot energize the accessible interface. The removed pack remains live internally. No hot swap. |
| Charge only | Permit protected charging within cell and temperature limits in dry conditions. Inhibit motion and exchange. |
| Powered diagnostics | Supply only the intended service circuits with limited current. Prevent backfeed and keep drives inhibited. |
| Recommissioning | Require local release. Check pack identity, polarity, retention, seals and protection. Qualify the rails in stages before a controlled actuator check. |
| Operation | Apply normal authority, reserve and fault rules. An ordinary brownout can recover autonomously within the retry budget. |

I would time the complete exchange against [SC-008](requirements.md), including isolation, seal inspection, local release and reinstatement with hand tools.

## What happens to the survey during an exchange?

A pack change can take a perfectly good instrument off the water at the wrong time. I’d log the last accepted reading, isolation time, new pack identity and the first verified reading after restart. A window missed during service stays in the [record of gaps](reliability.md).

## Where does the energy decision sit?

```sysml-view SciencePowerArticle::supply direction=LR
package SciencePowerArticle {
    private import StandardViewDefinitions::*;
    view supply : InterconnectionView {
        attribute depth = 1;
        expose BlueDogScience::vessel::core;
    }
}
```

The pack and power supervisor protect the supply. The controller decides whether an extra leg still leaves enough energy for return. A working supply alone cannot settle that decision.

---

Continue with [Finding gaps in the record](reliability.md).
