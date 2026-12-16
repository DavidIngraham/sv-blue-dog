# Mission, context and architecture

[Science mission](index.md) · [Gorge archive](archive.md)

## How should a monitoring campaign work?

A researcher and a reference partner choose one question, a reach and a schedule. The operator checks access, traffic coverage and recovery before releasing the boat. Blue Dog repeats a transect or holds an observation area, records conditions and instrument status, then returns before spending its protected recovery energy. Shore review pairs records with the reference and accounts for every missing interval.

The [SC-01 architecture](../models/science/mission.sysml) separates a **visit** from an **accepted measurement**. The vessel can report where it was and what it recorded. The scientific user decides whether the paired record supports the intended product.

| Responsibility | Proposed hardware or operator | Response to a lost input |
| --- | --- | --- |
| Schedule and record | VC1 vessel controller, local journal and removable storage | Retain the window identifier, record the gap and reconcile after reset. |
| Protect and switch power | PD1 with [PS1](../cad/power/PS1/README.md) and a removable protected pack | Drop affected loads and require fresh readiness before restart. |
| Observe traffic and report | Rotating wing with N1 AIS, wind sensor and LTE gateway | Suspend unsupported work. Require a separately reviewed watch for hazards outside AIS coverage. |
| Collect the observation | Replaceable payload on a monitored supply | Keep the raw record and rejection reason. Never substitute an old reading. |
| Sail or assist | Wing and rudder drives with an optional electronic speed controller (ESC) | Keep motor power inhibited without authority. Retain independent retrieval. |
| Validate and service | Investigator, reference partner and retrieval team | Record missed visits, failed sorties and actual labour. |

One sealed enclosure holds the control and power boards. The battery stays removable without opening it. The optional ESC has a separately protected branch. Compare CAN and low-power differential serial on the same actuator workload before choosing a bus. There is no onboard vision processor or camera array. A proposed [power and firmware service](#how-can-the-boat-update-its-own-communications-path) is retained for interface review. Its duplicate-controller handover applies only to the archived installation.

[Read the system requirements](requirements.md).

The [ecological sampling study](ecological-sampling.md) places the boat within a scientific observation system: remote imagery, fixed stations, mobile samples, a benthic field team, laboratory assays and data curation. The methane extension adds mobile gas mapping, chamber flux observations and fixed event references, with separate typed concentration and flux records. These conceptual roles explain what the platform could contribute; a scientific payload and its vessel interfaces remain unallocated.

The [persistent river mission](../models/missions/persistent-monitoring.sysml) adds scheduling, mobile control, fixed-station retention, measurement quality and shore service responsibilities. Its two- and four-week comparison includes sail-only, hybrid, solar-electric and moored concepts. Station-area retention and ordered repeat transects are different services: a fixed station supplies a time reference, while a mobile platform supplies spatial coverage. Their combination is an observing-system candidate, not an installed Blue Dog configuration.

The [dock-supported concept](../models/missions/dock-monitoring.sysml) allocates scheduling, return guidance, capture confirmation, charging, fixed reference observations and human servicing to distinct roles. A sheltered floating dock receives shore power; the mobile craft performs sorties and returns with energy for retries. Electric and motor-sailing boats share that arrangement. Localization, mechanical capture, electrical connection and sensor servicing remain unselected interfaces. The simulator exercises a conceptual cycle, not these physical interfaces or the existing passage qualification supervisor.

The [wave-monitoring allocation](../models/missions/wave-monitoring.sysml) asks guidance to resolve motion relative to air and water. The payload must decide whether motion permits an observation. The campaign study supplies environmental conditions directly. In the [sailing experiment](simulation-studies.md#what-can-the-boat-infer-while-turning), the controller instead estimates its own vertical motion from delayed measurements. Testing either responsibility on the river would need synchronized attitude, apparent wind, water-relative speed, position, propulsion and instrument status.

## Which equipment moves with the wing?

The [vessel model](../models/science/mission.sysml) assigns the radio gateway and AIS receiver to the rotating assembly. The enclosure, protected bank and propulsion interface stay in the hull. The payload record crosses the enclosure boundary with its identity and quality context.

```sysml-view Page_science::vessel direction=LR
package Page_science {
    private import StandardViewDefinitions::*;
    view vessel : InterconnectionView {
        attribute depth = 1;
        expose BlueDogScience::vessel;
    }
}
```

## How can the boat update its own communications path?

SC-011 applies to every fitted image that supports replacement and all project firmware. The following interface study includes extra equipment for IC-01. Its camera and independent recovery entries are outside SC-01. Only the first six interactions apply to the single-controller proposal.

The [bank supervisor](../cad/power/PS1/README.md) can power the vessel controller with its drive outputs inhibited. Its own update must survive loss of that controller. Stage locally, update only one supervisor at a time and retain a known-good boot path. The [primary and recovery links](../models/vehicle/architecture/power-supervisor.sysml) carry expiring requests and independent voltage feedback. Reset invalidates the previous authority.

I selected the [SARA-R510S-01B LTE-M module](../models/configurations/installation-shared.sysml) for the combined mast carrier. The gateway owns its local 1.8 V serial interface, with hardware flow control and wake signals. The proposed two-contact rotary link multiplexes traffic between the gateway and the hull. A report from the N1 travels over a local serial port and through the gateway to the vessel controller. The [service model](../models/vehicle/architecture/firmware-service.sysml) defines logical sessions over those links. The detailed electrical routing, timing, storage capacity and fault containment still need proof.

| Boundary | Data and authority | Consequence of loss |
|---|---|---|
| Shore to gateway | Signed release manifest, byte ranges and separate activation authority | Resume against the same digest after reconnecting. Keep the running image available. |
| Gateway to hull | Target identity, verified offset, ordered blocks and health receipts | Unconfirmed state stays pending. Never infer permission from a reconnect. |
| Controller to each target | Compatibility, local readiness, one-use grant and trial result | An independent local mechanism must restore a working image without LTE. |
| Primary to recovery on IC-01 | Exclusive hardware ownership and a fresh authority epoch | A stale owner cannot resume an interrupted installation. |

A **target** is one image on one physical device. The [inventory groups](../models/vehicle/architecture/firmware-service.sysml) are a starting point for a serial-numbered manifest. The eight cameras on a carrier need individual reconciliation, as do the four recovery speed controllers. The installed software includes boot and recovery stages, operating systems, radio stacks and vendor firmware. All project images and field-updatable vendor images require a remote route. A vendor tool that only runs locally still counts as update support.

The [MAX-M10S production notice](https://content.u-blox.com/sites/default/files/documents/u-blox_M10_portfolio_MP_IN_UBXDOC-963802114-12186.pdf) identifies ROM firmware. I can keep that receiver. For each matching unit, record the revision and the supplier evidence for the exemption. Check other images on the same assembly separately. Unknown support remains open.

The [SARA integration guide](https://content.u-blox.com/sites/default/files/SARA-R5_SysIntegrManual_UBX-19041356.pdf) describes host-driven firmware transfer. I still need to prove recovery when the modem itself stops responding. For the optional [ExpressLRS receiver](https://www.expresslrs.org/quick-start/receivers/updating/), the gateway needs access to boot entry and power even after a failed flash. The current N1 four-pin plug carries no independent reset or boot selection.

The [W1 Rev B bench candidate](../models/configurations/ultrasonic-wind-w1b.sysml) uses an STM32G431 instead of the W1 Rev A STM32L432. If fitted, register it as a separate hardware and image identity, reject the other revision’s image and repeat the recovery test. Classify vendor support before deciding whether a hardware change is necessary.

These seven sequences describe proposed interactions. The [acceptance plan](../models/vehicle/verification/requirements.sysml) requires an installed test for each applicable image. Neither a sequence nor a successful download establishes that the boat can recover.

<details>
<summary>1. Live telemetry and log batches</summary>

The gateway yields between chunks for current status. The journal remains authoritative. The final batch message stands for the remaining exchange, with the same priority at each boundary.

```sysml-view BlueDogFirmwareService::RoutineAndBatchView direction=auto
```

</details>

<details>
<summary>2. Inventory and staging</summary>

Reconcile every device and image with the build before accepting a release. Only verified durable bytes advance the checkpoint. Repeat the block exchange until the entire signed image is available.

```sysml-view BlueDogFirmwareService::InventoryAndStageView direction=auto
```

</details>

<details>
<summary>3. Trial boot and confirmation</summary>

Installation requires a fresh, separate grant. The supervisor checks whether interruption is permitted. A trial version must run, pass its own tests and restore dependent services before confirmation.

```sysml-view BlueDogFirmwareService::TrialAndCommitView direction=auto
```

</details>

<details>
<summary>4. Interrupted transfer and rejection</summary>

After reconnecting, send current telemetry first. Resume only against the same manifest. This example then fails final validation, so the current image remains selected.

```sysml-view BlueDogFirmwareService::InterruptedAndRejectedView direction=auto
```

</details>

<details>
<summary>5. Failed trial and local recovery</summary>

A separate boot mechanism restores the authorized working image without waiting for shore. Timeout and reset must preserve safety latches. The coordinator reports the result when the link returns.

```sysml-view BlueDogFirmwareService::FailedTrialView direction=auto
```

</details>

<details>
<summary>6. Updating the update path</summary>

Apply this sequence to one modem, gateway, coordinator or boot stage at a time. Stage a recovery copy and a verifier outside that component’s failure domain. A missing round trip invokes the failed-trial path. Power must be qualified for the target and its recovery path before activation. A [supply trip](energy.md#how-does-the-boat-recover-from-a-voltage-dip) invalidates the grant. After power returns, inspect the journal and recover locally before accepting a new grant.

```sysml-view BlueDogFirmwareService::UpdateTransportView direction=auto
```

</details>

<details>
<summary>7. Recovery controller takeover</summary>

IC-01 only. The arbiter isolates the previous owner before the independent controller takes over. Reconcile the pending attempt before accepting a new grant. NR-01 has no backup control MCU.

```sysml-view BlueDogFirmwareService::RecoveryHandoverView direction=auto
```

</details>

## Archived passage study

<details>
<summary>Historical configurations, calculations and engineering references</summary>

The [Gorge baseline](archive.md) below retains its original study assumptions. References to a current candidate, required voyage or qualification apply within that historical context only. Use the [SC-01 register](requirements.md) for the active mission.

![Map of the Gorge challenge corridor along the Columbia River, from Bingen to buoy 16 near Stevenson and back.](figures/gorge-course-map.svg)

*Bingen → Stevenson → Bingen. Water extent and course references: NOAA electronic navigational charts.*

### Start, finish and turnaround in shore context

The scored course starts and finishes at the proposed gate south of **Buoy 39 near Bingen**. Launch and retrieval at Bingen Point lie outside the scored circuit. The reference paths retain their geographic coordinates; solid orange and dashed cyan strokes distinguish coincident legs without moving either track away from the river.

![Satellite and aerial view of Bingen's start/finish gate, Buoy 39 and both river shores.](figures/course-bingen-satellite.svg)

The western end is a **port rounding of Buoy 16 near Stevenson**, passing the north, west and south checkpoints in order before returning upstream. It is a turnaround, not a separate finish or a shore landing.

![Satellite and aerial view of Buoy 16 near Stevenson, the port-rounding checkpoints and surrounding shoreline.](figures/course-stevenson-satellite.svg)

Imagery: [Esri World Imagery](https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer), with provider credits on each image. These close-ups show shore context; mosaic acquisition dates vary and the imagery is not a current navigation chart. The model's gate offsets remain proposed and require field confirmation. The images show reference paths, not a simulated voyage or an approved launch/recovery approach.

The return leg has to make progress over the ground, not just through the water. The representative westerly puts that return downwind against the current, while the outbound leg is windward with it. Easterlies reverse those roles. I will choose a favorable weather window for the challenge and use a separate seasonal profile for winter testing; the [weather analysis](operating-constraints.md#gorge-weather-and-launch-windows) explains the distinction. The challenge is sail-only and unassisted; I want live observation without making a shore connection necessary for control. Future sampling campaigns need their own operating duration, observation coverage and payload requirements. For this boat, I want to explore how speed and shorter exposure affect the [chance of completing the round trip](reliability.md#can-a-faster-boat-be-more-likely-to-finish).

![Vessel concept with wing, hull, rudder, keel, ballast, solar collection and electronics.](figures/boat-concept.svg)

The hull and rig turn wind into motion; the rudder steers; onboard sensing and control choose where to go. Batteries supply those functions and a separate recovery system. I use the model to assign each responsibility before selecting hardware.

In [IC-01](../models/configurations/ic01.sysml), the main sensing and control system sails the mission. A separately powered recovery system must observe hazards, navigate and propel the boat after a primary failure, including while inverted. The practical question is whether those backup functions can survive the fault that disabled sailing. Shared water damage could still defeat both systems; isolation needs testing.

The [integration study](validation-plan.md#exercise-decisions-before-physical-integration) checks those responsibilities together using one boat's mass, sailing performance and energy budget. The [named IC-01 configuration](../models/configurations/ic01.sysml) owns its complete design and integration assumptions. The next step is to turn the allocated capabilities into compatible hardware and test their interfaces.

The no-solar IC-01 reference and [solar IC-03 comparison](../models/vehicle/architecture/solar.sysml) share the primary and independent recovery architecture. IC-03 adds a panel and charging installation connected only to the main bank, with explicit support mass and demand. Zero sunlight changes the environmental case without removing equipment. Charge voltage, protection, isolation and installed fit remain open interface work. [Energy accounting](energy.md) distinguishes these configurations and their evidence.

**Heave** measures how far a point on the hull moves up or down about its local mean height. The [navigation contract](../models/vehicle/architecture/logical.sysml) gives heave its own timestamp and validity. Horizontal navigation can remain usable when heave is unknown. The architecture assigns estimation to the primary controller and, for IC-01, independently to the recovery controller.

In the [NR-01 navigation trial](../models/verification-system/mems-navigation.sysml), the primary Rust estimator combines three-axis gyroscope, accelerometer and magnetometer readings with satellite position and velocity. An extended Kalman filter tracks orientation, motion and sensor bias. It uses the mounting offset and estimated orientation to recover upward acceleration at the boat’s centre of gravity. A [separate filter](../models/verification-system/heave-estimation.sysml) estimates heave. The [motion comparison](simulation-studies.md#how-well-can-the-controller-estimate-heave) also exercises a simplified sensor interface. Sensor mounting, alignment, timing and accuracy still need independent measurements.

Three [independent comparisons](../models/verification-system/estimator-effects.sysml) use the same sensor interfaces. A [motion model](../models/verification-system/wave-estimation.sysml) estimates heave and predicts the hull’s height half a second after the reading. I can monitor that estimate while retaining the original input to sail trim, then test the effect of actually using it. A [traffic tracker](../models/verification-system/contact-estimation.sysml) uses the boat’s estimated motion at detection time to follow nearby vessels. An optional [confidence check](../models/verification-system/tracking-confidence.sysml) limits when uncertain tracks can sustain a diversion.

A [current estimate](../models/verification-system/current-estimation.sysml) needs several headings to separate downstream motion from sideways slip. It and the heave forecast remain diagnostic. The separate [water-speed study](simulation-studies.md#does-a-water-speed-log-justify-a-service-visit) replays a recorded trajectory to ask how much an additional measurement would help. It leaves the onboard sensor interfaces and recovery allocation unchanged.

The [ship control power model](../models/verification-system/state-power.sysml) follows work through those interfaces. A delayed satellite fix can cause several earlier inertial updates to run again. The controller counts those operations separately from planning and feedback. I can then compare estimated processor demand with the [energy required to move the wing and rudder](simulation-studies.md#what-does-it-cost-to-sample-a-strip) without confusing vessel control with the perception computer.

The [experimental wing drive](../models/verification-system/worm-assembly.sysml) receives a permitted angle request and regulates speed and current locally. The vessel controller still checks shaft position. That check alone can miss a seizure when only a small adjustment is due.

In the [monitored drive trial](../models/verification-system/wing-health.sysml), the local controller also sends a health report every 100 ms. The pilot waits for a valid report before arming. Once armed, it requests retrieval if the drive reports a stall or overheating, the report fails its integrity check or the last valid report is more than 250 ms old. Healthy reports cannot clear a latched shutdown or grant permission to turn. The simulator exercises the interface and the STM32 test build includes it. Wiring and physical fault containment remain open.

The [Rust firmware architecture](mission-simulation.md#one-rust-firmware-two-platform-targets) shares Rust control and perception source between simulation and physical hardware, with separate device deployments. Platform adapters isolate sensor/actuator drivers, clocks, scheduling, storage and communications; the hardware RTOS remains TBD. The simulator uses a React operator frontend, a Rust backend and physical models, and C++ only for rendering. These software boundaries do not establish installed timing, power or reliability.

## Logical responsibilities and the candidate boat

Navigation estimates position, attitude and heave; wind estimation supplies the sailing condition; traffic observation and collision assessment identify conflicts. Guidance separates reach planning, tactical maneuver planning and feedback control. Mission supervision decides whether commands may be used, whether a gate crossing can count, and whether an abort has ended the attempt. Energy management supplies the reserve assessment. Recovery management plans and commands shore recovery; recovery actuation executes permitted propulsion commands. Recording and communications preserve and expose those decisions.

These are responsibilities, independent of processor or software boundaries. The [logical architecture](../models/vehicle/architecture/logical.sysml) connects them with typed observations, permissions, commands and records. A navigation estimate includes validity and time; a safety observation explicitly confirms which required capabilities remain available.

```sysml-view Page_architecture_logical::responsibilities direction=TB
package Page_architecture_logical {
    private import StandardViewDefinitions::*;
    view responsibilities : InterconnectionView {
        expose BlueDogArchitectureLogical::LogicalVessel;
    }
}
```

The IC-01 physical assembly allocates those responsibilities to a primary sailing path and a recovery path with its own battery, navigation, observation, controller and propulsor. Wired wind sensing is a provisional equipment choice. The assembly identifies power and data interfaces; connectors, bus timing, equipment ratings and common-cause isolation remain open engineering questions. The selected service loads are charged to the active bank; IC-01 adds isolated takeover hardware, with no cross-bank energy credit. The circuit and fault-survival behavior remain to be demonstrated.

The recovery components reference their [selected mass accounts](../models/configurations/equipment.sysml).
Propulsion and independent backup electronics have separate installed scopes;
primary navigation, telemetry, signaling and power housekeeping remain
accounted for in NR-01's team-retrieval configuration. Component mass locations and
sealing details remain open, so the numerical mass model still uses a common
fixed-equipment location rather than claiming a resolved installation layout.

The separate [NR-01 sizing configuration](../models/configurations/nr01.sysml)
references an explicit equipment fit containing primary equipment and retained
services only. Recovery-only equipment is tagged in the model and excluded by a
native objective, including dedicated installation hardware and storage. It is a
team-recovery candidate under the challenge rules. Its [recovery allocation](../models/configurations/recovery-allocation.sysml) assigns retrieval to [team members with a kayak](../models/missions/team-recovery.sysml), outside the vessel mass and power boundary. Safety abort enters a nonqualifying retrieval wait and attempts or queues an alert. Passive righting, sailing control and available safety functions remain. Team response, interception and physical retrieval are not yet demonstrated.

The [primary observation study](reference/sensing-configurations.md) includes
multi-node alternatives; the selected C6490 installation uses one primary
perception companion that hosts detection, tracking and selective classification.
The vessel-control MCU owns collision assessment, mission state and guidance. The complete compute rail has a provisional 5 W target; cameras
and support loads are counted separately. This allocation does not
establish execution deadlines or physical detection performance. Companion loss
invalidates its observation contribution while the MCU retains control authority
and applies the existing safety policy. The separate recovery path must establish
its own observation, power and control capability.

The [firmware deployment model](../models/vehicle/architecture/control-deployment.sysml) assigns navigation/heave, wind processing, collision and boundary assessment, safety and energy management, mission state, sailing control, records, communications and equipment/power services to a capable low-power MCU. The N1 mast node decodes both AIS channels. The primary STM32 checks serial reports, time continuity and node health, then associates valid reports with optical tracks. I prefer the U5 family. The exact MCU and real-time operating system remain open. C6490 perception supplies optical tracks and health without actuator authority. Independent watchdog and output-inhibit circuitry remains a separate implementation responsibility.

NR-01 uses one control MCU and one required Gorge perception companion. IC-01 adds an independent recovery MCU and perception companion. The following electronics view omits external sensors, power wiring and mechanical equipment; it is not a complete installation diagram.

```sysml-view Page_control_nr01::electronics direction=TB
package Page_control_nr01 {
    private import StandardViewDefinitions::*;
    view electronics : InterconnectionView {
        attribute depth = 1;
        expose BlueDogControlDeployment::NR01Electronics;
    }
}
```

An inactive ocean-study concept omits the perception companion and retains MCU navigation and sailing control. Its economical-passage assumption allows scheduled services and CPU sleep between control deadlines, not unobserved long-duration sailing. Deep standby underway is not authorized. Entry conditions, observation age, wake/reconvergence times, radio receive windows and energy per transition still need allocation and simulation. The current Gorge profile requires perception and receives no camera shutdown credit. It supplies no observation exemption or energy credit to a future Columbia River sampling configuration.

The context description, logical responsibilities and candidate assembly answer different questions. The context's `Boat` groups responsibilities and places the vessel among external actors. The logical model defines their exchanges. IC-01 proposes equipment to implement them. [Named correspondences](../models/vehicle/architecture/correspondence.sysml) explain how these descriptions connect, including the portion assigned to each element and the candidate configuration it concerns.

A responsibility can need several implementation contributions. Navigation needs an estimate source and controller-side validation. Recording needs storage and controller-side scheduling. Recovery needs route assessment, commands and a propulsor, supported by its power and sensing interfaces. Assigning several responsibilities to one controller also creates internal interactions whose software timing and fault behavior I still need to establish.

<details>
<summary>Logical responsibilities and their IC-01 contributions</summary>

The table follows the model's allocation links. Each named allocation records its scope in the [correspondence model](../models/vehicle/architecture/correspondence.sysml). Primary and recovery identify implementation paths; shared equipment has a proposed isolated supply/takeover path whose fault survival remains unverified. These links describe the candidate, not accepted equipment or a demonstrated software deployment.

```sysml-report BlueDogArchitectureDocuments::ResponsibilityRegister
```

</details>

<details>
<summary>How logical exchanges reach candidate interfaces</summary>

Each logical transfer maps to one or more candidate transfers or to an internal interaction within a controller. One navigation transfer can serve several logical consumers. Internal mappings identify work the controller implementation must perform; they do not establish an implemented software call, scheduling guarantee or accepted latency.

```sysml-report BlueDogArchitectureDocuments::ExchangeRegister
```

The payload definitions preserve quantities, observation timestamps and validity where those features are defined. Installed encoding, freshness limits, arbitration and fault handling still need interface decisions and tests. Navigation signaling has a context responsibility and requirements, but its detailed logical interface and IC-01 equipment allocation remain open. The optional observation payload and future harvesting need separate configuration decisions.

</details>

```sysml-view Page_architecture_physical::candidate direction=TB
package Page_architecture_physical {
    private import StandardViewDefinitions::*;
    view candidate : InterconnectionView {
        expose BlueDogArchitecturePhysical::IC01Candidate;
    }
}
```

IC-01 is a working integration candidate, not a qualified assembly or a universally selected design. Its wing geometry supports the current sizing calculations; soft sail, tail-controlled rigid wing and directly rotated fixed-camber wing retain equal development standing. Owner decisions such as the finite mission, one-person handling and print volume govern the concept. Proposed equipment and interface assignments remain choices to test.

## Planning reaches and executing maneuvers

I separate two decisions: which sequence of sailing legs makes the best progress, and how to execute the next maneuver in the conditions actually observed. The [planning architecture](../models/vehicle/architecture/planning.sysml) puts both responsibilities inside guidance, with feedback control beneath them. A sailing leg can be a close-hauled beat as well as a reach.

The **reach planner** proposes an ordered sequence over a moving horizon: predict several legs, commit only the next transition, and replan as conditions or execution change. It accounts for wind/current uncertainty, tack costs, traffic, boundaries and remaining energy. The objective, risk criterion, horizon and computational budget still need to be selected; “optimal” refers to that declared problem, not a guaranteed best passage.

The **tactical planner** chooses the maneuver procedure and initiation time within the proposed corridor and time window. It may build speed or wait for a favorable estimated wave encounter, then coordinate the turn and sail adjustment. Waiting consumes maneuvering room, time and energy. Readiness, delay, failure and achieved completion return to reach planning; a new plan cannot silently restart a committed tack. **Feedback control** tracks the resulting targets and reports achieved motion and tracking limits.

<details>
<summary>Planner contracts and feedback paths</summary>

```sysml-view Page_planning::hierarchy direction=TB
package Page_planning {
    private import StandardViewDefinitions::*;
    view hierarchy : InterconnectionView {
        attribute depth = 1;
        expose BlueDogArchitectureLogical::Guidance;
    }
}
```

</details>

Both planning levels remain subject to current supervisory permissions and the final actuator gate. Missing wave information is not calm water. Conventional execution requires its own supported maneuver capability; wave timing receives no credit without a usable prediction. The [partial arbitration action](../models/vehicle/behavior/planning.sysml) distinguishes initiation and completion deadlines, interruption, replacement and restart. It is not a route optimizer or an implemented tack controller.

Navigation supplies INS motion and optional wave-encounter estimates. The uncertainty contract permits covariance, ensembles or discrete beliefs with identified schemas, units, frames and provenance. Heave alone does not identify the arrival of the next wave. Simulation must feed the same onboard estimators with sensor observations and retain exact wave phase separately for assessment.

The hierarchy has direct [layered-sailing precedent](https://cas.ee.ic.ac.uk/people/cmwitk/TAROS_2007_proceedings_active.pdf#page=163). Dedicated tack control has [boat-trial evidence](https://marco-tranzatto.github.io/publications/iee_2015_debut_of_aeolus.pdf), and [adaptive procedure selection](https://ceur-ws.org/Vol-2331/paper10.pdf) has been demonstrated on a small sailing robot. Those results do not qualify a swell-timed controller for Blue Dog.

### Candidate algorithms

The [NR-01 experiment](simulation-studies.md#can-sailing-control-preserve-sampling-coverage) implements line tracking and a small two-leg search in the same vessel controller. Both submit a proposed heading. Tactics retains a committed maneuver until achieved completion, timeout or interruption. The supervisor can withhold dispatch regardless of the planner's score. The [implementation contract](../models/verification-system/sailing-loop.sysml) limits this comparison to an instrumented synthetic reach and team recovery.

The [candidate register](../models/vehicle/decisions/planning.sysml) separates the chosen hierarchy from open algorithm choices. A Markov decision process (MDP) represents state-dependent outcomes and future cost; a partially observable MDP (POMDP) also represents uncertainty about the current state. Model predictive control (MPC) repeatedly optimizes a finite future sequence. Nonlinear MPC (NMPC) retains nonlinear dynamics. Proportional-integral-derivative (PID) and linear-quadratic regulator (LQR) controllers are feedback-control candidates.

```sysml-report BlueDogPlanningDocuments::AlgorithmCandidates
```

The [planned comparison](../models/analyses/planning-study.sysml) uses separately identified IC-01 and NR-01 primary-sailing configurations. One primary MCU remains the baseline; shared Rust modules do not imply one task per function. INS, planning, control and background services must fit measured CPU, memory and timing budgets together. Independent powered recovery and team kayak retrieval retain their existing allocations. No algorithm or wave-timing capability is qualified by this decomposition.

## What counts as an attempt

The boat must complete the scored circuit under sail, unattached and without outside assistance. Safe waiting is allowed. Refuge, grounding, anchoring, intervention or recovery propulsion ends qualification; a later attempt starts again at the departure gate. A component failure does not by itself end the attempt if a demonstrated backup preserves the required function.

I monitor position, mode and health from shore. The boat makes its own navigation and weather decisions. It may poll weather services autonomously; manual data pushes are intervention. Communications loss alone does not end a safe attempt, and critical alerts can wait in a queue while autonomous decisions continue.

I also want to build and handle the boat myself. Printed parts must fit a 250 × 250 × 250 mm build volume, while joined assemblies can be larger. Removable components and simple handling aids must make transport, launch and retrieval practical for one person. These owner constraints sit alongside the mission obligations in the [requirements](requirements.md).

The context view places the boat among the people and conditions it must respond to.

```sysml-view Page_architecture_0::context direction=TB
package Page_architecture_0 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view context : InterconnectionView {
        attribute depth = 1;
        expose BlueDogArchitecture::MissionContext;
    }
}
```

## From use cases to allocated behavior

I use OOSEM to work from what the mission needs to what each part of the boat must do. The scenarios below describe interactions that the boat must support. OpenSysML renders these views from the shared model.

The [mission supervisor](mission-simulation.md#executable-supervisory-logic) implements part of these scenarios: it responds to events, permits or inhibits sailing, and keeps an abort in effect for the rest of the attempt. Sensor processing, steering decisions and physical actuation need their own implementations and tests.

### Normal sailing

Each sailing cycle starts with a wind estimate carrying its value, timestamp and validity. Guidance receives navigation and supervisor permission as well as wind, then chooses a command. Actuation receives the permission explicitly and must check that both command and permission remain applicable. If wind observations disappear, the supervisor inhibits sailing; when they return, sailing can resume unless the attempt has already been aborted.

```sysml-view Page_architecture_normal::scenario direction=LR
package Page_architecture_normal {
    private import OOSEM::*;
    view scenario : LogicalScenarioView {
        expose BlueDogMethod::Scenarios::NormalSailing;
    }
}
```

### Traffic encounter

Observe, assess, maneuver and reassess. The Automatic Identification System (AIS) broadcasts information from equipped vessels, but Blue Dog must also detect traffic that does not transmit. The [receiver comparison](reference/sensing-configurations.md#how-little-power-can-ais-use) explains why I selected local decoding on N1 and kept the dual Si4362 as a benchmark. In the simulator, a predicted conflict triggers traffic-avoidance mode; the guidance calculation then chooses a maneuver. The [encounter study](encounter-feasibility.md) asks how early an observation must arrive for that response to work.

```sysml-view Page_architecture_traffic::scenario direction=LR
package Page_architecture_traffic {
    private import OOSEM::*;
    view scenario : LogicalScenarioView {
        expose BlueDogMethod::Scenarios::TrafficEncounter;
    }
}
```

### Abort and recover

Capsize alone need not end qualification: the boat may recover unassisted and continue if it retains the required safety capabilities and uses no recovery motor. Motor use, outside intervention or loss of a required safety capability ends qualification. IC-01’s inverted powered-recovery hypothesis is therefore an abort path.

An abort ends qualification and initiates the configuration's safety response without waiting for an operator acknowledgment. IC-01 selects a reachable shore destination and requests its onboard recovery path, which may use motor propulsion. NR-01 enters team retrieval and attempts or queues an alert; no powered station keeping is credited. Both require an assessed response through completed retrieval, including traffic and boundary exposure when control or sensing is impaired.

The [operating-plan supervisor](../models/vehicle/behavior/operations.sysml) combines observed limits, forecast applicability, personnel and recovery availability with the existing persistent supervisor. [Team responsibilities](../models/missions/operations.sysml) cover admission, monitoring/handover, recovery coordination and emergency contact. Their allocation is explicit; installed estimators, command security, achieved safe response and personnel readiness remain to be demonstrated.

The recovery cycle explicitly supplies navigation, traffic, boundary and reserve assessments to shore planning, then durably records disqualification before passing an acknowledged authorization to recovery actuation. The actuator produces a separate execution-disposition record; sending a command does not establish the achieved response. The candidate implements these exchanges through the recovery sensors, controller and propulsor. Shore capture and one-person pickup remain physical and operator tasks; a propulsion command or simulated approach does not establish retrieval.

```sysml-view Page_architecture_recovery::scenario direction=LR
package Page_architecture_recovery {
    private import OOSEM::*;
    view scenario : LogicalScenarioView {
        expose BlueDogMethod::Scenarios::AbortAndRecover;
    }
}
```

### Capsize, safety and unassisted righting

An inversion suspends sailing and gate scoring. The supervisor needs explicit confirmation that required safety capability remains available while the boat is inverted. It can then wait for an observed unassisted return to upright control. A later upright observation cannot clear an earlier safety abort, motor use or intervention.

```sysml-view Page_architecture_capsize::scenario direction=LR
package Page_architecture_capsize {
    private import OOSEM::*;
    view scenario : LogicalScenarioView {
        expose BlueDogMethod::Scenarios::CapsizeAndResume;
    }
}
```

The scenario carries a safety observation into a permission decision, applies that permission and retains its record. The native supervisor executes this decision policy in the simulator; it does not predict whether the hull will right itself. Low reserve or lost safety capability can interrupt the wait for righting, including during a communications outage. Physical inverted sensing, righting, restored control and recovery thrust remain tests to perform on an identified boat.

These responsibilities put estimation and decisions onboard. The wired wind sensor is a concrete starting point, while processor choice, software boundaries and backup equipment remain open. I need timing, power and fault tests to select compatible implementations. The [method model](../models/vehicle/architecture/operational-scenarios.sysml) records the assignments; the [current assessment](current-assessment.md) identifies the next investigations.

### Navigation, outages, reserve, launch and maintenance

Navigation passes a time-stamped estimate through validity assessment before guidance can use it. A communications outage preserves records onboard and queues alerts for later delivery; losing the shore link does not itself remove autonomous control. Energy management assesses the protected recovery reserve and can request an abort before it is exhausted.

Before launch, the scenario combines an identified configuration, evidence readiness and the admitted operating conditions into a release decision. Maintenance records the configuration and work performed before a new release. These [typed scenarios](../models/vehicle/architecture/operational-scenarios.sysml) describe the necessary exchanges and responsible functions. Their presence does not implement a launcher, maintenance system, sensor estimator or communications protocol. The supervisor and numerical demonstrations execute the bounded decisions identified in the [runtime reference](reference/model-runtime.md#run-the-named-integration-candidate).

The [mission simulator](mission-simulation.md#executable-supervisory-logic) records the resulting decisions and motion, including the time between sending a command and completing a maneuver. That connection lets a scenario expose a missing capability rather than merely describe an intended sequence.

<details>
<summary>Subsystem responsibilities and supporting use cases</summary>

## Sailing hardware

Hull and rig provide the physical platform; actuation trims and steers it. The diagram names the responsibilities before I choose equipment.

```sysml-view Page_architecture_1::sailing direction=TB
package Page_architecture_1 {
    private import StandardViewDefinitions::*;
    view sailing : GeneralView {
        expose BlueDogArchitecture::HullAndRig;
        expose BlueDogArchitecture::SailAndSteeringActuation;
        expose BlueDogArchitecture::EnergySubsystem;
        filter @SysML::PartDefinition;
    }
}
```

## Autonomy and observation

Sensing feeds autonomous decisions; communications let me observe them. Losing a link must not turn shore support into the boat’s controller.

```sysml-view Page_architecture_5::autonomy direction=TB
package Page_architecture_5 {
    private import StandardViewDefinitions::*;
    view autonomy : GeneralView {
        expose BlueDogArchitecture::NavigationAndSensing;
        expose BlueDogArchitecture::GuidanceAndControl;
        expose BlueDogArchitecture::Communications;
        filter @SysML::PartDefinition;
    }
}
```

## Recovery and records

Health and recovery address failures, signaling makes the boat observable to traffic, and recording preserves what happened. The optional observation payload remains a later increment.

```sysml-view Page_architecture_6::support direction=TB
package Page_architecture_6 {
    private import StandardViewDefinitions::*;
    view support : GeneralView {
        expose BlueDogArchitecture::HealthAndRecovery;
        expose BlueDogArchitecture::NavigationSignaling;
        expose BlueDogArchitecture::DataRecording;
        filter @SysML::PartDefinition;
    }
}
```

Use cases connect operator and environmental interactions to the requirements they serve.

## Sail among other vessels

Traffic is an actor in the operating context, not just an environmental number. The sailing and avoidance cases connect that interaction to mission and safety obligations.

```sysml-view Page_architecture_2::operations direction=TB
package Page_architecture_2 {
    private import StandardViewDefinitions::*;
    view operations : GeneralView {
        expose BlueDogMission::UseCases::sailGorge;
        expose BlueDogMission::UseCases::avoidTraffic;
        filter @SysML::UseCaseUsage;
    }
}
```

## Observe and recover

Monitoring supports live observation; recovery is a separate operation that can end a qualifying attempt.

```sysml-view Page_architecture_7::supportOperations direction=TB
package Page_architecture_7 {
    private import StandardViewDefinitions::*;
    view supportOperations : GeneralView {
        expose BlueDogMission::UseCases::monitor;
        expose BlueDogMission::UseCases::recover;
        filter @SysML::UseCaseUsage;
    }
}
```

Launch, service and navigation signaling remain in the [complete use-case model](../models/archive/gorge/mission.sysml). The same model describes the candidate future ecological sampling scenario; its payload and scientific performance remain unallocated.

</details>

## Interface meaning and applicability

A connected port needs a shared interpretation of its payload. Observations identify their source, configuration, clock and producer restart epoch; navigation and traffic values also identify their coordinate or angular references. Commands carry authority, configuration, issuance and expiry context. These are candidate interface definitions; transport encoding and installed equipment support remain open.

The [interface contract model](../models/vehicle/architecture/interfaces.sysml) separates producer validity from consumer usability. Its native predicates check a supplied age bound, an established time basis and applicable context. Command applicability also requires accepted authority and ordering. A valid link-down observation differs from missing link data; an empty traffic list does not establish detection coverage. Numerical refresh cadence does not establish a safe freshness limit.

The [executable consumer contracts](../models/vehicle/behavior/mission-policy.sysml) reuse those predicates and separate sailing permission from recovery enable. Sailing checks current command and permission applicability, navigation, wind, safety and persistent restrictions. Motor enable requires known nonqualifying state, durable disqualification, established recovery authorization, an available path and no active inhibit. These partial logical actions are tested through native execution; the scalar mission simulator does not yet implement the message/storage protocol or hardware interlocks.

I use [NASA interface management guidance](https://www.nasa.gov/reference/6-3-interface-management/) to connect these definitions to integration checks and change control. The [historical NASA interface design guidance](https://swehb.nasa.gov/spaces/7150/pages/16450621/SWE-112%2B-%2BInterface%2BDesign%2BDescription) supplies the detailed review topics. Freshness allocations, clock uncertainty, reference transformations, controller arbitration and physical compatibility need engineering decisions and evidence before these contracts can support deployment. The conceptual simulator does not yet consume these message envelopes.

## From mission to verification

Read this view from the challenge obligation to its vehicle refinement and planned verification. A satisfy link states the design's intended satisfaction claim; that claim still needs evidence. Allocation separately maps logical responsibilities to physical elements.

```sysml-view Page_architecture_3::MissionSemantics direction=BT
package Page_architecture_3 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view MissionSemantics : GeneralView {
        filter @SysML::RequirementUsage;
        expose GorgeChallenge::transGorgeChallenge;
        expose GorgeChallenge::courseCompletion;
        expose BlueDogRequirements::roundTrip;
        expose BlueDogVerificationRequirements::RoundTripVerification;
        expose BlueDogArchitecture::missionContext::boat;
        metadata Layout about GorgeChallenge::transGorgeChallenge { x = 0; y = 0; }
        metadata Layout about GorgeChallenge::courseCompletion { x = 360; y = 0; }
        metadata Layout about BlueDogRequirements::roundTrip { x = 0; y = 200; }
        metadata Layout about BlueDogVerificationRequirements::RoundTripVerification { x = 360; y = 200; }
        metadata Layout about BlueDogArchitecture::missionContext::boat { x = 0; y = 400; }
    }
}
```

[Focused requirements](requirements.md) keep each derivation small enough to read. I distinguish mission obligations from independent owner constraints such as transport and manufacture.

```sysml-view Page_architecture_4::ManufacturingSemantics direction=BT
package Page_architecture_4 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view ManufacturingSemantics : GeneralView {
        filter @SysML::RequirementUsage;
        expose BlueDogRequirements::desktopManufacture;
        expose BlueDogArchitecture::missionContext::boat::hullAndRig::printedHull;
        expose BlueDogVerificationRequirements::DesktopManufactureVerification;
        metadata Layout about BlueDogRequirements::desktopManufacture { x = 0; y = 0; }
        metadata Layout about BlueDogArchitecture::missionContext::boat::hullAndRig::printedHull { x = 360; y = 0; }
        metadata Layout about BlueDogVerificationRequirements::DesktopManufactureVerification { x = 0; y = 200; }
    }
}
```

## Identify the study and the installation

A candidate name does not identify a built boat. IC-01 owns the working design
and integration allowances. The retained 440 Wh replay, the earlier Bingen design,
recorded sizing explorations and synthetic examples answer different questions.
Search brackets bound a calculation; they are not selected dimensions or vessel
requirements. Shared parameter assumptions also need their own revision context.

For example, [NR-01-W105](../models/verification-system/wing-feedback.sysml)
identifies a reversible wing experiment. It inherits NR-01's hull, electrical
services and team recovery. I specify the wing geometry, mass distribution
and loaded shaft speed separately so I can compare two controllers on the
same boat. The [paired runs](simulation-studies.md#how-does-a-wing-trial-change-the-budget)
identify the model, software and conditions used. The trial leaves NR-01
unchanged.

<details>
<summary>Configuration contexts and the planned IC-01 installation</summary>

```sysml-report BlueDogConfigurationDocuments::ConfigurationRegister
```

</details>

The intended installation references IC-01's design and candidate assembly.
Actual article, hardware, software/data, procedure and reconciliation records
remain unset. I need those identities to compare a test with the boat it is meant
to support. The archived numerical origin is useful provenance; it is not the
current hardware revision. A source fingerprint identifies the model used by a
calculation, while configuration reconciliation checks what was actually built.

This approach follows [NASA configuration management](https://www.nasa.gov/reference/6-5-configuration-management/)
and the [defense SE guidebook, section 6.1.6](https://www.cto.mil/wp-content/uploads/2026/09/SE-Guidebook-2026.pdf),
with project-specific scope rather than acquisition review gates. A hardware or
software change needs its affected interfaces, safety, budgets, analyses and
verification evidence reconciled together.

**Next:** [Establishing operating constraints](operating-constraints.md) · [Series guide](index.md)

</details>
