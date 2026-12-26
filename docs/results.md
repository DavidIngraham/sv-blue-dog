# What goes aboard Blue Dog?

[Series guide](index.md) · Previous · [From a survey plan to a water sample](architecture.md)

I use two installations to answer different questions. The [compact boat](../projects/vessel/assembly/candidates/compact/README.md) is the design study for a new vessel. The [longer reference](../projects/vessel/assembly/candidates/reference/cad/README.md) supplies part envelopes, mass properties and interchangeable rig studies. The reference exceeds SC-038. I need to repeat the fit and loading checks on the compact boat.

## What fits in SC-01?

For a first survey I want to be able to change the battery at the landing without opening the main electronics enclosure. Back in the workshop I want to take out the entire instrument package without disturbing the ballast or breaking the keel seal.

The SC-01 design uses a rigid wing, two sailing actuators, a sealed core, a removable battery and one wet laboratory. A single propulsion channel is optional. The first comparison holds the scientific workload constant to see what assistance costs before crediting it with extra visits.

| Planning case | Equipment | Before skin | Loaded estimate | Daily energy | Time to reserve |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sail | 4.865 kg | 16.745 kg | 19.99 kg | 59.71 Wh | 4.70 days |
| Optional motor, 30 minutes daily | 5.615 kg | 17.495 kg | 20.74 kg | 79.71 Wh | 3.52 days |

These are [model estimates](../models/science/budget.sysml). Equipment includes the trial pack, control and distribution allowance, navigation, communications, journal, AIS, instrument and optional drive kit. The before-skin account adds the [C1 chassis and drives](sizing.md), wing and ballast. The H1 surface adds an estimated 3.241 kg of skin and deck to either case. The optional motor case holds the hull fixed and has no separate trim or performance result. Neither boat carries a bilge pump. The empty shelf is included. Adding the 250 g future pump allowance would bring the sail estimate to 20.24 kg before any adjustment to ballast. Actual displacement and passive self-righting remain unmeasured.

The example schedules four visits a day for 14 days. Both versions need service or replenishment before the fifth day ends.

The [separate keel and reusable ballast shoe](sizing.md#how-heavy-are-two-keel-joints) have a separate mass comparison. The table uses the original integral hull. The estimates assume the [removable fairing](structures-and-recovery.md#where-does-the-science-payload-go) fits the mass allowances. A solid version of its fixed parts [exceeds the remaining print budget](sizing.md#can-i-afford-a-removable-panel). Until I weigh a finished assembly, the table is a target for comparing installations. I would measure the motor’s effect on missed upstream visits and return capability before deciding whether the added mass and energy are worthwhile. [Follow the energy account](energy.md).

## Which wet lab goes on the boat?

I want one boat to support several research questions. For each deployment I would fit **one complete wet laboratory**. It carries the probes, controller and any plumbing required by that method. The [common carrier](architecture.md#how-do-i-change-laboratories) stays with the boat. The options below are alternatives. Each needs its own acceptance limits and reference measurements.

```sysml-report BlueDogWetLabs::Catalogue
```

## Can I fit the bloom sensors?

**The current pocket is too small for either commercial option I checked.** HAB-01A calls for two pigment fluorescence measurements, turbidity, water temperature and depth. The [Chelsea TriLux](https://chelsea.co.uk/product/trilux/) combines the three optical measurements in a 140 × 26.5 mm probe. One [Turner C-FLUOR](https://docs.turnerdesigns.com/t2/doc/brochures/S-0244.pdf) is 132.4 mm long and I would need three. The entire diagonal inside the 100 × 22 × 42 mm instrument space is only 111 mm. Temperature and pressure still need wetted ports.

![H1 keel in profile with a side window, a deeper trial position and a downward-looking probe behind the keel.](figures/hab-positions.png)

The [installation trade](../projects/vessel/assembly/cad/F1/README.md#which-installation-deserves-a-prototype) compares six ways to get the measurement. The [two keel assemblies](structures-and-recovery.md#would-i-take-the-entire-keel-off) reserve space for a **downward-looking probe on the centreline behind the keel**. I would compare it alongside an independent reference. Its [immersion changes equally on both tacks](simulation-studies.md#will-the-optics-stay-underwater). The trial cylinder would need a smooth tail around it. If bubbles in the wake spoil the measurements, I would try a lower side fairing with custom optics. The smaller existing panel is still useful for testing workshop exchange and seals with a dummy head and a water-filled sampler.

If the investigator needs a tighter depth range than a fixed probe can hold, I would compare stopping to sample with lowering a probe at each station. Pumping water to a shaded cell on the dry tray could simplify packaging. I would have to show that the water arriving there still represents the intake location and time, and agree on the change from direct measurement.

I would keep the gas instruments separate until measured response, mass and power justify combining them. The [ecological study](ecological-sampling.md) explains the distinction between concentration and emissions. A chamber team or a fixed instrument can supply the flux reference.

---

Continue with [Sizing the hull and keel](sizing.md).
