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
| Collect the observation | Workshop-fitted wet lab on a protected supply | Keep the raw record and rejection reason. Never substitute an old reading. |
| Sail or assist | Wing and rudder drives with an optional electronic speed controller (ESC) | Keep motor power inhibited without authority. Retain independent retrieval. |
| Validate and service | Investigator, reference partner and retrieval team | Record missed visits, failed sorties and actual labour. |

The [C1 bonded frame](structures-and-recovery.md#what-stays-bonded) stays inside the glassed H1 hull. I can remove each sealed equipment assembly on its own external feet. The two actuators and navigation module have independent enclosures. A fixed mast tube and an isolated rudder compartment separate shaft leakage from the main bay. The forward wall sits 275 mm ahead of mid-length. A permanent lid isolates the lower keel from the sump. Removing the wet lab leaves that lid intact. The wing carries its own protected electronics.

One sealed enclosure holds the control and power boards. The battery stays removable without opening it. The optional ESC has a separately protected branch. Compare CAN and low-power differential serial on the same actuator workload before choosing a bus. There is no onboard vision processor or camera array. A proposed [power and firmware service](#how-can-the-boat-update-its-own-communications-path) is retained for interface review. The firmware study assumes one controller with an independent local recovery path.

A leak monitor watches the central sump. The powered response to confirmed ingress is to suspend sampling, record the gap and request recovery. The design reserves space for a future pump. It has no discharge fitting, active pump branch or pumping credit. The current energy allowance includes the leak watch in the control load pending measurement.

[Read the system requirements](requirements.md).

The [ecological sampling study](ecological-sampling.md) places the boat within a scientific observation system: remote imagery, fixed stations, mobile samples, a benthic field team, laboratory assays and data curation. The methane extension adds mobile gas mapping, chamber flux observations and fixed event references, with separate typed concentration and flux records. The [candidate labs](results.md#which-wet-lab-goes-on-the-boat) share a vessel interface. The instrument models and detailed connectors are still open.

The [persistent river mission](../models/missions/persistent-monitoring.sysml) adds scheduling, mobile control, fixed-station retention, measurement quality and shore service responsibilities. Its two- and four-week comparison includes sail-only, hybrid, solar-electric and moored concepts. Station-area retention and ordered repeat transects are different services: a fixed station supplies a time reference, while a mobile platform supplies spatial coverage. Their combination is an observing-system candidate, not an installed Blue Dog configuration.

The [dock-supported concept](../models/missions/dock-monitoring.sysml) allocates scheduling, return guidance, capture confirmation, charging, fixed reference observations and human servicing to distinct roles. A sheltered floating dock receives shore power; the mobile craft performs sorties and returns with energy for retries. Electric and motor-sailing boats share that arrangement. Localization, mechanical capture, electrical connection and sensor servicing remain unselected interfaces. The simulator exercises a conceptual cycle, not these physical interfaces.

The [wave-monitoring allocation](../models/missions/wave-monitoring.sysml) asks guidance to resolve motion relative to air and water. The payload must decide whether motion permits an observation. The campaign study supplies environmental conditions directly. In the [sailing experiment](archive/simulation-studies.md#what-can-the-boat-infer-while-turning), the controller instead estimates its own vertical motion from delayed measurements. Testing either responsibility on the river would need synchronized attitude, apparent wind, water-relative speed, position, propulsion and instrument status.

## How do I change laboratories?

I would change labs on a workshop bench between campaigns. That lets me use fasteners, replace seals and run a leak test before launch. The separate battery service target still applies to the battery. A lab change has no turnaround target.

In the [H1 swept keel](structures-and-recovery.md) I would lower the lab into the keel root through a deck opening. A replaceable window or blank would sit flush with the fixed outer skin. The following sketch shows the generic service boundaries. Its external mounting example is a bench fixture. H1 moves the retainer inside the fairing.

![Bench fixture showing the bolted lab and dry cable connection separated from the sealed electronics.](figures/workshop-lab.svg)

| What stays on the boat | What travels with the lab |
| --- | --- |
| Mounting seat with a defined alignment surface and bolted retainer | Matching foot, fairing, measured sensor offset and a known installed mass |
| Dry connector compartment behind a service cover, separate from the sealed electronics core | Cable tail, replaceable cable seal and strain relief |
| PD1 protected power output under PS1 supervision | Local conversion, instrument controller and any pumps or wipers |
| VC1 controller, position, time, attitude and observation journal | Sensor serials, channel definitions, calibration history and raw readings |
| Dry boundary around the hull electronics | All tubing, membranes, sample vessels and surfaces that contact the sample |

For a change I first secure the specimens and close the observation log. I verify that motion is inhibited and that the lab supply is isolated. I can then open the dry compartment, disconnect the cable, unbolt the lab and clean the mounting surfaces. Once the replacement is secured, I check the seal and use limited power to read its identity before enabling equipment that can move or pump.

The [wet-lab model](../models/science/wet-labs.sysml) separates the power feed, identification and scheduling messages, and observation records. VC1 checks the reported hardware, firmware, calibration and load profile against the campaign plan. It issues a new installation number after a change, restart or disconnect. A late record keeps the original number for review. It cannot earn credit under the replacement. Reset recovery can recheck an unchanged fit without physically exchanging it.

The next mechanical decisions are seat location, clear water flow, cable routing, loading and fastener pattern. The general carrier allows different fairings. On H1 I would hold the outer shape fixed and change the internal adapter. I would compare an isolated serial link and CAN using measured load and actual cable lengths before choosing the electrical connector.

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

SC-011 applies to every fitted image that supports replacement and all project firmware. The gateway, vessel controller and power supervisor must each be recoverable when their normal communication partner is unavailable.

The [bank supervisor](../cad/power/PS1/README.md) can power the vessel controller with its drive outputs inhibited. Its own update must survive loss of that controller. Stage locally, update only one supervisor at a time and retain a known-good boot path. The [primary and recovery links](../models/vehicle/architecture/power-supervisor.sysml) carry expiring requests and independent voltage feedback. Reset invalidates the previous authority.

I selected the [SARA-R510S-01B LTE-M module](../models/configurations/installation-shared.sysml) for the combined mast carrier. The gateway owns its local 1.8 V serial interface, with hardware flow control and wake signals. The proposed two-contact rotary link multiplexes traffic between the gateway and the hull. A report from the N1 travels over a local serial port and through the gateway to the vessel controller. The [service model](../models/science/updates.sysml) defines logical sessions over those links. The detailed electrical routing, timing, storage capacity and fault containment still need proof.

| Boundary | Data and authority | Consequence of loss |
|---|---|---|
| Shore to gateway | Signed release manifest, byte ranges and separate activation authority | Resume against the same digest after reconnecting. Keep the running image available. |
| Gateway to hull | Target identity, verified offset, ordered blocks and health receipts | Unconfirmed state stays pending. Never infer permission from a reconnect. |
| Controller to each target | Compatibility, local readiness, one-use grant and trial result | An independent local mechanism must restore a working image without LTE. |

A **target** is one image on one physical device. Reconcile each controller, sensor, gateway and fitted lab by serial number and hardware revision, including replacement units. The installed software includes boot and recovery stages, operating systems, radio stacks and vendor firmware. All project images and field-updatable vendor images require a remote route. A vendor tool that only runs locally still counts as update support.

The [MAX-M10S production notice](https://content.u-blox.com/sites/default/files/documents/u-blox_M10_portfolio_MP_IN_UBXDOC-963802114-12186.pdf) identifies ROM firmware. I can keep that receiver. For each matching unit, record the revision and the supplier evidence for the exemption. Check other images on the same assembly separately. Unknown support remains open.

The [SARA integration guide](https://content.u-blox.com/sites/default/files/SARA-R5_SysIntegrManual_UBX-19041356.pdf) describes host-driven firmware transfer. I still need to prove recovery when the modem itself stops responding. For the optional [ExpressLRS receiver](https://www.expresslrs.org/quick-start/receivers/updating/), the gateway needs access to boot entry and power even after a failed flash. The current N1 four-pin plug carries no independent reset or boot selection.

The [W1 Rev B bench candidate](../models/configurations/ultrasonic-wind-w1b.sysml) uses an STM32G431 instead of the W1 Rev A STM32L432. If fitted, register it as a separate hardware and image identity, reject the other revision’s image and repeat the recovery test. Classify vendor support before deciding whether a hardware change is necessary.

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
