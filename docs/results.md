# SC-01 configuration and resource estimates

[Science mission](index.md) · [Gorge archive](archive.md)

## What fits in SC-01?

The starting design uses a rigid wing, two sailing actuators, a central sealed enclosure, a removable battery and a workshop-swappable wet laboratory. A single propulsion channel is optional. The first comparison holds the scientific workload constant to see what assistance costs before crediting it with extra visits.

| Planning case | Equipment | Before skin | Loaded estimate | Daily energy | Time to reserve |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sail | 4.865 kg | 16.745 kg | 19.99 kg | 59.71 Wh | 4.70 days |
| Optional motor, 30 minutes daily | 5.615 kg | 17.495 kg | 20.74 kg | 79.71 Wh | 3.52 days |

These are [model estimates](../models/science/budget.sysml). Equipment includes the trial pack, control and distribution allowance, navigation, communications, journal, AIS, instrument and optional drive kit. The before-skin account adds the [C1 chassis and drives](sizing.md), wing and ballast. The H1 surface adds an estimated 3.241 kg of skin and deck to either case. The optional motor case holds the hull fixed and has no separate trim or performance result. Neither boat carries a bilge pump. The empty shelf is included. Adding the 250 g future pump allowance would bring the sail estimate to 20.24 kg before any adjustment to ballast. Actual displacement and passive self-righting remain unmeasured.

Both cases need service or replenishment during the 14-day example. I would measure the motor’s effect on missed upstream visits and return capability before deciding whether the added mass and energy are worthwhile. [Follow the energy account](energy.md).

## Which wet lab goes on the boat?

I want one boat to support several research questions. For each deployment I would fit **one complete wet laboratory**. It carries the probes, controller and any plumbing required by that method. The [common carrier](architecture.md#how-do-i-change-laboratories) stays with the boat. The options below are alternatives. Each needs its own acceptance limits and reference measurements.

```sysml-report BlueDogWetLabs::Catalogue
```

For a first comparison I would put a small optical head and a water-filled sampler mock-up on the same fixture. The optics need an unobstructed view of undisturbed water. The sampler changes mass and balance as containers fill. Those differences test whether a common carrier actually saves work.

I would keep the gas instruments separate until measured response, mass and power justify combining them. The [ecological study](ecological-sampling.md) explains the distinction between concentration and emissions. A chamber team or a fixed instrument can supply the flux reference.
