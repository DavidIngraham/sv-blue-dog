# From a survey plan to a water sample

[Series guide](index.md) · Previous · [Following a decision in SysML](methods/modeling.md)

## How should a monitoring campaign work?

Consider a return pass at noon. I need to bring together the boat’s position, the depth of the optical window and a reading from a station ashore or on a mooring. If the station’s clock was wrong by an hour, a perfect track on the map won’t rescue the comparison.

A researcher and a reference partner choose one question, a reach and a schedule. The operator checks access, traffic coverage and recovery before releasing the boat. Blue Dog repeats a transect or holds an observation area, records conditions and instrument status, then returns before spending its protected recovery energy. Shore review pairs records with the reference and accounts for every missing interval.

The [SC-01 architecture](../models/science/mission.sysml) separates a **visit** from an **accepted measurement**. The vessel can report where it was and what it recorded. The scientific user decides whether the paired record supports the intended product.

| Responsibility | Proposed hardware or operator | Response to a lost input |
| --- | --- | --- |
| Schedule and record | VC1 vessel controller, local journal and removable storage | Retain the window identifier, record the gap and reconcile after reset. |
| Protect and switch power | PD1 with [PS1](../projects/vessel/power/supervisor/cad/README.md) and a removable protected pack | Drop affected loads and require fresh readiness before restart. |
| Observe traffic and report | Rotating wing with N1 AIS, wind sensor and LTE gateway | Suspend unsupported work. Require a separately reviewed watch for hazards outside AIS coverage. |
| Collect the observation | Workshop-fitted wet lab on a protected supply | Keep the raw record and rejection reason. Never substitute an old reading. |
| Sail or assist | Wing and rudder drives with an optional electronic speed controller (ESC) | Keep motor power inhibited without authority. Retain independent retrieval. |
| Validate and service | Investigator, reference partner and retrieval team | Record missed visits, failed sorties and actual labour. |

The [current assembly](../projects/vessel/assembly/candidates/reference/cad/README.md) combines the [C1 bonded frame](structures-and-recovery.md#what-stays-bonded) with the [modular K1 keel](structures-and-recovery.md#would-i-take-the-entire-keel-off). The hull, blade and ballast shoe close separately. I want to remove the lab with both joints locked. The steering compartment limits the spread of a leak around the rudder stock. The wing turns on a hollow spindle in a separate drive housing. The fitted seals and cable exits still need testing under load.

One sealed enclosure holds the control and power boards. The battery stays removable without opening it. The optional ESC has a separately protected branch. I want to measure the energy cost of a Controller Area Network (CAN) against a simpler serial link under the same actuator workload. The [update procedure](#how-can-the-boat-update-its-own-communications-path) has to work over whichever link I choose. The firmware study assumes one controller with an independent local recovery path.

A leak monitor watches the central sump. The powered response to confirmed ingress is to suspend sampling, record the gap and request recovery. The design reserves space for a future pump. It has no discharge fitting, active pump branch or pumping credit. The current energy allowance includes the leak watch in the control load pending measurement.

## What turns with the wing?

The [W1G head](../projects/vessel/sensors/wind/cad/up/README.md) sits on the wing axis. Four upward-facing transducers use an overhead reflector. In the [experimental installation](simulation-studies.md#what-wind-does-the-wing-tip-see), the head must send four signed path speeds, timing quality and a capture time. VC1 combines them with the shaft encoder, measured attitude, angular rates and satellite navigation velocity. It estimates apparent wind at the wing for trim and earth-relative wind for navigation. A rejected burst cannot refresh the wind estimate. The normal reply carries a combined vector. An opt-in [W1 bench reply](../projects/vessel/sensors/wind/firmware/README.md) reports the four paths after the same quality and agreement checks. A failed acquisition supplies no usable vector or individual paths. I still need measured clock alignment and a qualified connection to VC1.

The rotating wing carries an [AIS receiver and separate radio antennas](../projects/vessel/assembly/candidates/reference/cad/rig.md#internal-installation-and-receiver-risk). Satellite navigation and the inertial sensors stay in the hull. There is no dedicated deck mast. I would test both wing sizes with the motor running. Shortening the wing folds the receiver wires back on themselves. The [free-space calculation](../projects/vessel/assembly/candidates/reference/cad/rig-rf.json) shows that this reverses the sign of their electrical reactance. Each kit needs its own check of tuning and receiver sensitivity in the wet assembly.

## Where would solar charging go?

I chose **deck-only solar** for H1. The [PD1 bench layout](../projects/vessel/power/distribution/cad/README.md) combines the PS1 supervisor, one maximum power point tracker, battery charging and switched supplies. That keeps solar current out of the rotating mast joint. The board can protect eight independent inputs. The [larger array](energy.md#how-many-panels-need-separate-tracking) needs a revised twelve-channel combiner and tests of input current, fault isolation and thermal limits.

The [PV2 deck overlay](../projects/vessel/assembly/cad/PV2/README.md) uses twelve narrow cells in series per section. The port lane overlaps the reserved pump access, so I would isolate and remove it for service. The [assembled prototype](../projects/vessel/assembly/candidates/reference/cad/README.md) carries the full battery. The model allows 268 g for both laminates and 200 g for support equipment.

The [charging interface](../models/science/solar.sysml) keeps PS1 responsible for load protection and the pack responsible for cell protection. VC1 receives charge status and decides whether a leg leaves enough energy to return. Removing the battery in daylight leaves a live source on deck. I need to prove local isolation of both sources and check that a charger fault cannot restart the drives.

## How does PD1 distribute power?

The [Rev D power board](../projects/vessel/power/distribution/cad/README.md) has two energy sources. The protected four-cell series pack and the deck charger meet at BANK. The local supervisor stays powered whenever that bus is live. A fault can therefore remove motor authority while position feedback and diagnostics remain available. I need to disconnect both sources before service.

```sysml-view BlueDogScience::PowerDistribution direction=LR
```

J51 feeds the wing and J52 feeds the helm. Both [S1 controllers](../projects/vessel/actuation/servo/cad/S1/README.md) use protected battery voltage for their local logic converters. A second wire carries motor power through the latched drive switch and physical stop. Opening that path removes the supply, but a moving motor can still generate voltage. I need to test braking with a full battery and an open stop.

| Load | Source and switching |
| --- | --- |
| VC1 and rotating mast | A shared 5 V converter wakes for either request. Each branch has its own switch. |
| Navigation | A separate 3.3 V converter follows the navigation request. |
| Wet laboratory | The laboratory request switches an isolated 12 V converter. Its return stays separate through the data interface. |
| Optional propeller | The speed controller has its own command and physical interruption loop. |

The [S1 cartridges](../projects/vessel/actuation/servo/cad/README.md) use a 2804 motor on each axis. The helm gearbox couples directly to the rudder stock at 99.021∶1. The wing drive uses a final spur pair for a total reduction of 182.776∶1. This leaves a hollow spindle for the swiveling sensor cables. The earlier [coupled H1 study](simulation-studies.md) uses a different motor and transmission. Its 2.90 A phase peak is outside the S1 profile. The [S1 current loop](../projects/vessel/actuation/servo/firmware/README.md) limits the torque-producing command to 0.45 A. The remaining 0.10 A below the phase ceiling allows for switching ripple and measurement error. The positive shunt trip is a separate backup.

Both axes share their supplies. A controller that has permission to move one axis must keep the other locally inhibited. Each S1 needs its own command link and permission line. Before cutting logic power, remove permission, confirm both bridges disabled, open motor power and release the signal lines. A reset requires fresh authorization.

Each S1 has its own brake across the motor bus downstream of the physical stop. A voltage reference turns on a resistor bank even if the logic supply is off. I sized each bank to take the first pulse alone because one may switch before the other. This dissipates electrical energy that reaches the bus. It cannot guarantee deceleration while the motor phases coast.

The spring brake in the [wing gearbox study](simulation-studies.md#which-gearbox-should-drive-the-wing) is a separate mechanical option. It would need a release circuit and space in the housing. A reversible planetary train without that brake can lose wing position when the bridge is disabled. The alternative worm drives rely on friction to hold a stationary wing. The current fixture has no spring brake. I need to measure holding and coast under load before committing to that arrangement at sea.

I also modeled [shorting the three motor phases](simulation-studies.md#can-electrical-braking-replace-the-spring-brake) during small corrections. This uses the existing bridge while it has permission. The motor resists rotation, then field-oriented control corrects drift. A fault that disables the bridge removes both effects. In the [power-loss experiment](simulation-studies.md#does-the-wing-turn-into-the-wind-by-itself) a disconnected wing reached a mechanical stop in every available case. The unpowered position remains a mechanical design question.

I selected the [DFRobot FIT1034](https://www.dfrobot.com/product-3005.html) with its integrated rotor encoder for both axes. The four-cell pack feeds the motor bridge directly. The supplier lists operation up to 16 V. The controller accepts a fully charged 16.8 V pack and limits the effective voltage command to 16 V. Reserving 2 µs per cycle for current measurement lowers the full-charge ceiling to 15.96 V. The winding still sees individual full-bus pulses. I need to verify those pulses and the [thermal margins](simulation-studies.md#how-much-current-can-s1-command) in the assembled drive.

```sysml-view BlueDogScience::ServoPower direction=LR
```

## How does the boat know where it can sail?

I want the boat to carry a reviewed chart of its operating reach. The shore team selects the survey, marks exclusions and checks the relationship between the local river gauge and the elevation used for the chart. VC1, the onboard controller, reads a compact copy without needing a network connection. The [geographic requirements](../models/science/requirements.sysml) cover the chart, the river level service, the clearance calculation and the decision to request retrieval.

A [USGS gauge](https://api.waterdata.usgs.gov/docs/ogcapi/migration/) reports height relative to its own zero. A [USACE station](https://cwms-data.usace.army.mil/cwms-data/data-query) can report a different elevation reference. The shore service needs a reviewed conversion for the selected reach. It sends an observation time, uncertainty and expiry with each update. The boat allows for further water loss before it gets home. If reports expire, it can use a previously approved low-water bound while the chart remains valid. Without either basis, it requests retrieval.

There is no depth sounder in this configuration. A wrong survey can put the boat aground even with a perfect gauge reading. I would limit the first operation to surveyed water with a checked recovery route. Known and suspected weed beds can be marked as exclusions. The [weed-shedding checks](validation-plan.md#will-weed-slide-clear) still matter when vegetation moves.

## What stays ashore?

The [ecological sampling study](ecological-sampling.md) places the boat within a scientific observation system: remote imagery, fixed stations, mobile samples, a benthic field team, laboratory assays and data curation. The methane extension adds mobile gas mapping, chamber flux observations and fixed event references, with separate typed concentration and flux records. The [candidate labs](results.md#which-wet-lab-goes-on-the-boat) share a vessel interface. The instrument models and detailed connectors are still open.

The [persistent river mission](../models/missions/persistent-monitoring.sysml) adds scheduling, mobile control, fixed-station retention, measurement quality and shore service responsibilities. Its two- and four-week comparison includes sail-only, hybrid, solar-electric and moored concepts. Station-area retention and ordered repeat transects are different services: a fixed station supplies a time reference, while a mobile platform supplies spatial coverage. Their combination is an observing-system candidate, not an installed Blue Dog configuration.

The [dock-supported concept](../models/missions/dock-monitoring.sysml) allocates scheduling, return guidance, capture confirmation, charging, fixed reference observations and human servicing to distinct roles. A sheltered floating dock receives shore power; the mobile craft performs sorties and returns with energy for retries. Electric and motor-sailing boats share that arrangement. Localization, mechanical capture, electrical connection and sensor servicing remain unselected interfaces. The simulator exercises a conceptual cycle, not these physical interfaces.

Waves complicate the handoff. The boat may still be steering well while the inlet draws air. I need the lab to report when motion spoils a measurement. The [wave study](simulation-studies.md#waves-apparent-wind-and-the-assistance-envelope) uses assumed motion limits. I’ll need synchronized records of attitude, wind, water speed, propulsion and instrument status to replace those assumptions.

## How do I change laboratories?

I would change labs on a workshop bench between campaigns. That lets me use fasteners, replace seals and run a leak test before launch. The separate battery service target still applies to the battery. A lab change has no turnaround target.

The [F1 port fairing](structures-and-recovery.md#where-does-the-science-payload-go) separates the instrument from its dry support equipment. The trial head comes out through the side of the keel. The [HAB-01A packaging check](results.md#can-i-fit-the-bloom-sensors) leaves the actual optical mount open. Its closed receiver remains bonded to the hull. I lift the dry tray through the deck. I have to register both pieces as one laboratory before using any readings.

| What stays on the boat | What travels with the lab |
| --- | --- |
| Fixed frame, sealed pocket and blind seats | Shaped panel, sealed head, measured sensor offset and wet mass |
| Potted header and a separate dry connector bay | Mating interface, protected wiring and removable dry tray |
| PD1 protected power output under PS1 supervision | Local conversion, instrument controller and any pumps or wipers |
| VC1 controller, position, time, attitude and observation journal | Sensor serials, channel definitions, calibration history and raw readings |
| Dry boundary around the hull electronics | All tubing, membranes, sample vessels and surfaces that contact the sample |

For a change I first secure the specimens and close the observation log. I verify that motion is inhibited and that the lab supply is isolated. I can then open the dry compartment, disconnect the cable, unbolt the lab and clean the mounting surfaces. Once the replacement is secured, I check the seal and use limited power to read its identity before enabling equipment that can move or pump.

The [wet-lab model](../models/science/wet-labs.sysml) separates the power feed, identification and scheduling messages, and observation records. VC1 checks the reported hardware, firmware, calibration and load profile against the campaign plan. It issues a new installation number after a change, restart or disconnect. A late record keeps the original number for review. It cannot earn credit under the replacement. Reset recovery can recheck an unchanged fit without physically exchanging it.

The first head has 92 mL of gross instrument space. I need to compare that with actual optics and electronics. An intake or a membrane would require a different panel and a new sealing test. The six proposed labs do not all fit by assumption.

## Which equipment moves with the wing?

The [vessel model](../models/science/mission.sysml) assigns the gateway and Automatic Identification System (AIS) receiver to the rotating assembly. The [removable tray](../projects/vessel/assembly/candidates/reference/cad/rig.md) carries N1 and the SARA cellular module low in the wing. It slides out through the root without cutting the spar. I need to verify the harness, heat rejection, antenna pattern through wet laminate and power and data transfer across the rotating joint. The enclosure, protected bank and propulsion interface stay in the hull. The payload record crosses the enclosure boundary with its identity and quality context.

```sysml-view Page_science::vessel direction=LR
package Page_science {
    private import StandardViewDefinitions::*;
    view vessel : InterconnectionView {
        attribute depth = 1;
        expose BlueDogScience::vessel;
    }
}
```

## Which software can command a peripheral?

The [peripheral candidates](../models/science/updates.sysml) share a Rust build and use Embassy for embedded tasks and communication. Authority remains local to each device. The [N1 receiver](../projects/vessel/sensors/ais/firmware/README.md) works from captured radio samples. Losing a buffer leaves a gap in coverage. The [wind head](../projects/vessel/sensors/wind/firmware/README.md) reports observations. The vessel controller still has to decide whether they are fresh enough to steer.

In an [isolated simulation](simulation-studies.md#can-better-sensing-and-predictive-control-keep-the-boat-sailing) I can separate three decisions. Which wind reports can the boat use? What will the next wave do to heel and steering? May the pilot move the drives? The [experimental pilot](../libraries/autonomy/src/stability.rs) compares wing and rudder angles under two possible winds. It can change the requested angles while the supervisor permits sailing or a jibe, the downwind turn that takes the wind across the stern. It needs a clear traffic scan and fresh observations. The route controller still chooses the heading, decides when the turn is complete and stops an overdue maneuver. The simulated backup head supplies a separate wind measurement. Neither a mast load nor a forecast renews a wind measurement.

In the [compact hull study](../studies/steering/compact.md) I also limit the power requested during each correction. The pilot predicts how long each drive will move, adds holding power and shortens simultaneous movements before comparing their effect on heel and heading. It protects the route estimate, battery reserve and assisted recovery allowance. If even holding would use protected energy, it withdraws the grant. The electrical supervisor still monitors the simulated battery and actuators independently. This experiment runs in the host simulator.

The [wing and course comparison](../studies/steering/reach.md) adds forward speed through the water to that forecast. I subtract the chart current from estimated ground velocity, then project sail thrust, hull resistance and rudder authority through the next 600 ms. The rudder loses authority at zero speed and reverses its effect when the boat slides backward. A 450 ms look ahead offers an edge-on wing setting as heel builds or the bow swings away. The pilot can keep driving if unloading would cost too much steering speed.

On nearly downwind legs the optional course planner aims 20 degrees either side of downwind. It looks two seconds ahead across the track to decide when to jibe and hands the last 12 m back to ordinary guidance. Home, avoidance and chart protection retain priority. The forecast uses the estimated wind, measured motion and a simplified pressure model. The simulator separately computes wave flow, ventilation and changes in lift as the air reattaches to the wing.

I also tested [continuous feathering](../studies/steering/continuous.md) on a direct course. The wing rotates on its existing shaft. A sideways push at the mast creates two moments because the wing acts above and ahead of the center of gravity. It can oppose the roll while adding to the turn. Every 100 ms the pilot forecasts both effects for 600 ms, tries both signs of side force and adjusts the shaft angle and helm together. As forward speed falls it favors drive so that the rudder can still turn the hull. This remains an optional simulator setting.

The [yaw constraint](../studies/steering/yaw.md) gives the heading controller priority over the rudder. If the boat is moving astern faster than 0.15 m/s through the water, the pilot reverses the steering demand. The pilot estimates both shaft speeds from successive encoder reports. After applying the shared power limits it predicts the motion that continues while each drive slows down and takes up mechanical clearance. This changes when the wing can start to oppose a turn.

For each wing angle the pilot counts the energy the sail would add to rotation about the boat's vertical axis. It checks the worse of two wind estimates. It allows 0.035 J plus the additional rotational energy needed to start a commanded turn up to 0.5 rad/s. Later damping cannot cancel an earlier addition. If every angle tried exceeds that allowance, the pilot chooses the smallest predicted excess and reports it. The limit applies to each forecast. Waves and other forces can still turn the hull.

The [navigation and steering experiment](../studies/steering/steerage.md) connects that decision to the position of the satellite antenna. Rolling and turning move the antenna even when the center of gravity stays in place. I use the measured rotation and the installed antenna location to predict what the receiver should report. When a fix arrives late, the navigation filter applies it at capture and repeats the intervening calculations. The pilot uses the resulting center-of-gravity velocity to estimate water flow past the rudder.

The pilot now checks steering speed at every 100 ms step in both wind forecasts. If speed through water falls below 0.65 m/s, the required speed rises from the current estimate to 0.65 m/s over 600 ms. Among plans that respect the yaw allowance the pilot gives priority to those that meet the whole speed path. If none can do so, it weighs the shortfall against heel and heading error and reports the deficit. This optional constraint leaves the power limits and the conditions for stopping in force.

In the [turn timing experiment](../studies/steering/progress.md), the pilot compares its estimated heading with the target it chose at the start of a tack or jibe. At the first control update past 18 seconds, the absolute error must have fallen by at least 4.6 degrees over the preceding four seconds. That earns up to four seconds before the next check. The turn retains its original start time and cannot continue past 36 seconds. A gap in the observation history cancels the extension. The pilot still needs an empty, timely traffic scan, valid navigation and wind observations. Every command must clear the projected drift and sailing path on the chart and preserve the energy reserve. Home approaches and the embedded pilot retain the ordinary limit.

The [sail-assisted turning experiment](../studies/steering/assist.md) asks whether the rudder can produce the turning moment the pilot needs. The controller projects speed through the water, immersed blade fraction and actual helm angle after drive lag and backlash. It compares the resulting moment about the vertical axis with the moment needed to reach the requested turn rate. If the rudder falls short, side force from the wing ahead of the center of gravity can help rotate the boat. The same force can also increase heel. The controller weighs both effects with the energy needed to move the two shafts.

The experimental pilot checks both wind forecasts during ordinary tracking, tacks and jibes. One version can request help when a reversal leaves the helm pointing the wrong way. The second projects a measured slowdown and checks a less favorable estimate of stern immersion. It calls for help only when predicted steering flow falls below the reference level. The scoring system compares each request with the simulated wing moment at the predicted time. The controller cannot read that future load.

The [moment forecast](../studies/steering/moments.md) accounts for how the stern moves as the boat turns. At the rudder, flow depends on lateral drift and rotation as well as forward speed. As the hull starts to turn, the blade sees a different angle of attack. The pilot estimates that change and limits the predicted lift. At the wing it combines the turning effect of the side force with the torque about the shaft. A table calculated from the installed wing shape supplies both terms. The pilot projects the two shaft angles in ten steps per control update. It uses those angles to estimate the extra turning moment, the work done by the wing and the shortfall left after sharing drive power.

Each independently running controller has a hardware abstraction layer, the interface through which it reads devices and issues outputs. In the [simulation](../models/science/command-boundary.sysml), the vessel asks the wind head for a reading over a serial link. I can supply a modeled reply or run the head firmware on synthetic electrical samples. Either way the vessel sees the same message format. The experiment controls and simulated river conditions stay separate from that message.

Each [S1 drive](../projects/vessel/actuation/servo/firmware/README.md) needs its own calibrated sensors, shaft limits and local permission. The selected [DFRobot FIT1034](https://wiki.dfrobot.com/fit1034) is a 2804 motor with an AS5600 encoder. The paired simulations keep 180∶1 wing and 60∶1 rudder drives as controls. The new spur reverses the wing output direction. I need to measure electrical phase order, both encoder directions, stops and zero offsets again before enabling a new cartridge. A generic 2804 label cannot establish the winding, phase order or sensor alignment. An unidentified motor stays inhibited. The [boot service](../libraries/boot/README.md) must preserve the last confirmed image through a failed trial. A successful rollback gives the application no automatic permission to move.

## What if the cellular link disappears?

I can use the [shore service](../projects/shore/API.md) on a field computer without a remote server. The proposed radio paths are cellular LTE-M, also called Cat-M, and a separate local LoRa gateway. The automatic identification receiver only listens for traffic. The optional ExpressLRS receiver has a different job. The wing reserves room for an LTE-M radio and a RAK3172-T LoRa module. The carrier boards, shore gateway, installed link budget and data rate still need verification.

A measurement keeps its vessel, source, restart number and sequence wherever it goes. After an interruption, current status takes priority over the backlog. The station acknowledges a continuous range of stored records. A retry after a lost acknowledgment must leave one observation. A stale status warns me about the age of the evidence, even if the radio is receiving again.

The [transport trial](../models/science/updates.sysml) permits routine traffic and a small signed river-level update on LoRa when it matches the installed map. A complete chart or firmware image waits for the dock or cellular service. Dividing the file into small pieces cannot change this decision. I keep map preparation and independent review separate. The boat checks the release, the bytes, the geographic reference and the period of use. It keeps a chart already in use stable during a passage. A new chart still requires a fresh decision about the route home.

I can draw a hazard, mark a collection site or trace a survey area on a shared chart. Each mission points to a particular saved revision. If I move a site, I have to review the assignment again. A drawing can inform the operator without changing the depth grid that the boat trusts. That distinction matters when a temporary obstruction moves or a new chart arrives during a passage.

The [ground control station](../projects/shore/API.md#fleet-operations) checks the operator’s session and vessel assignments when I review a command and again when I confirm it. Each boat gets its own result and a separate signed instruction. Two boats can accept different assignments, even if a third has lost contact. When two requested loiter areas overlap, the station refuses both. This check covers the destinations. The approach paths may still cross.

The [command interfaces](../models/science/command-boundary.sysml) separate what the operator requests, what the station signs and what the boat admits. The boat checks who owns control, which restart the instruction belongs to, whether it is still timely and whether the maneuver leaves a viable return. If the boat refuses, I need to see its reason alongside the request. If the link fails before a reply arrives, the outcome is unknown.

A lost reply can hide a successful stop. In the [radio test](../projects/shore/backend/tests/fleet.py), a signed Hold reached the boat over LoRa while its return path was unavailable. The boat canceled the passage and retained its decision. The station still showed the order as queued. When the same order arrived over cellular, the boat returned its saved decision without applying Hold twice.

I can interrupt a passage even when the position is stale. The station needs a known vessel, configuration and controller restart to direct a signed Hold or Abort. It withdraws older movement orders from that boat’s queue and gives the interruption priority over a pending route check. It cannot recall a packet already on the air. Holding cancels the passage, while aborting also latches the inhibit. Neither makes a drifting boat stationary.

In a fresh exercise the simulated boat supplies its own healthy starting observations. The operator uses the same review and confirmation process as on the field station. I can interrupt the link or inject a steering failure in Simulation. Neither restoring the link nor restarting the boat clears a latched fault. Installing firmware requires a separate signed authorization and local checks that it is safe to interrupt service.

River Watch shows valid positions and credited measurements automatically. An administrator can withdraw an observation. Operator controls, equipment faults and detailed motion stay private. A reporting device has no command authority. The hosted station and the isolated [browser exercise](mission-simulation.md#what-does-the-operator-actually-see) use the same decision code. Only the hosted station has the credentials and network path for enrolled devices.

## How can the boat update its own communications path?

SC-011 applies to every fitted image that supports replacement and all project firmware. The gateway, vessel controller and power supervisor must each be recoverable when their normal communication partner is unavailable.

The [bank supervisor](../projects/vessel/power/supervisor/cad/README.md) can power the vessel controller with its drive outputs inhibited. Its own update must survive loss of that controller. Stage locally, update only one supervisor at a time and retain a known-good boot path. The [supervisor interface](../models/vehicle/architecture/power-supervisor.sysml) carries expiring requests and independent voltage feedback. The proposed boat has one main controller. I need to demonstrate recovery while that controller is offline. Reset invalidates the previous authority.

I selected the [SARA-R510S-01B cellular module](../models/science/mission.sysml) for the combined mast carrier. The gateway owns its local 1.8 V serial interface, with hardware flow control and wake signals. The proposed two-contact rotary link multiplexes traffic between the gateway and the hull. A report from the N1 travels over a local serial port and through the gateway to the vessel controller. The [service model](../models/science/updates.sysml) defines logical sessions over those links. The detailed electrical routing, timing, storage capacity and fault containment still need proof.

| Boundary | Data and authority | Consequence of loss |
|---|---|---|
| Shore to gateway | Signed release manifest, byte ranges and separate activation authority | Resume against the same digest after reconnecting. Keep the running image available. |
| Gateway to hull | Target identity, verified offset, ordered blocks and health receipts | Unconfirmed state stays pending. Never infer permission from a reconnect. |
| Controller to each target | Compatibility, local readiness, one-use grant and trial result | An independent local mechanism must restore a working image without LTE. |

A **target** is one image on one physical device. Reconcile each controller, sensor, gateway and fitted lab by serial number and hardware revision, including replacement units. The installed software includes boot and recovery stages, operating systems, radio stacks and vendor firmware. All project images and field-updatable vendor images require a remote route. A vendor tool that only runs locally still counts as update support.

The [MAX-M10S production notice](https://content.u-blox.com/sites/default/files/documents/u-blox_M10_portfolio_MP_IN_UBXDOC-963802114-12186.pdf) identifies ROM firmware. I can keep that receiver. For each matching unit, record the revision and the supplier evidence for the exemption. Check other images on the same assembly separately. Unknown support remains open.

The [SARA integration guide](https://content.u-blox.com/sites/default/files/SARA-R5_SysIntegrManual_UBX-19041356.pdf) describes host-driven firmware transfer. I still need to prove recovery when the modem itself stops responding. For the optional [ExpressLRS receiver](https://www.expresslrs.org/quick-start/receivers/updating/), the gateway needs access to boot entry and power even after a failed flash. The current N1 four-pin plug carries no independent reset or boot selection.

The ultrasonic wind head illustrates why the hardware revision matters. Two boards can report wind over the same link and need different firmware. I would try an incompatible image on the bench and check that the head refuses it while keeping its working software. For now I carry the [60 mW wind allowance](../models/science/budget.sysml) until I can measure the complete head, including its interface.

These six sequences describe proposed interactions. The [acceptance plan](../models/science/requirements.sysml) requires an installed test for each applicable image. Neither a sequence nor a successful download establishes that the boat can recover.

<details>
<summary>1. Live telemetry and log batches</summary>

The gateway yields between chunks for current status. The journal remains authoritative. The final batch message stands for the remaining exchange, with the same priority at each boundary.

```sysml-view BlueDogScienceUpdates::RoutineAndBatchView direction=auto
```

</details>

<details>
<summary>2. Inventory and staging</summary>

Reconcile every device and image with the build before accepting a release. Only verified durable bytes advance the checkpoint. Repeat the block exchange until the entire signed image is available.

```sysml-view BlueDogScienceUpdates::InventoryAndStageView direction=auto
```

</details>

<details>
<summary>3. Trial boot and confirmation</summary>

Installation requires a fresh, separate grant. The supervisor checks whether interruption is permitted. A trial version must run, pass its own tests and restore dependent services before confirmation.

```sysml-view BlueDogScienceUpdates::TrialAndCommitView direction=auto
```

</details>

<details>
<summary>4. Interrupted transfer and rejection</summary>

After reconnecting, send current telemetry first. Resume only against the same manifest. This example then fails final validation, so the current image remains selected.

```sysml-view BlueDogScienceUpdates::InterruptedAndRejectedView direction=auto
```

</details>

<details>
<summary>5. Failed trial and local recovery</summary>

A separate boot mechanism restores the authorized working image without waiting for shore. Timeout and reset must preserve safety latches. The coordinator reports the result when the link returns.

```sysml-view BlueDogScienceUpdates::FailedTrialView direction=auto
```

</details>

<details>
<summary>6. Updating the update path</summary>

Apply this sequence to one modem, gateway, coordinator or boot stage at a time. Stage a recovery copy and a verifier outside that component’s failure domain. A missing round trip invokes the failed-trial path. Power must be qualified for the target and its recovery path before activation. A [supply trip](energy.md#how-does-the-boat-recover-from-a-voltage-dip) invalidates the grant. After power returns, inspect the journal and recover locally before accepting a new grant.

```sysml-view BlueDogScienceUpdates::UpdateTransportView direction=auto
```

</details>

---

Continue with [What goes aboard?](results.md).
