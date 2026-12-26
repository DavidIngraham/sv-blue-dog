# What must the observing system deliver?

[Series guide](index.md) · Previous · [Who can the boat see?](encounter-feasibility.md)

## What counts as success?

Imagine the boat makes all 56 visits in a two-week trial. One upload arrives twice, three samples have no depth record and the fixed station goes offline for two other visits. Even if every other check passes, at most 51 visits give me a matched record. That is the difference I want the requirements to capture.

I want a usable observation at the agreed place, depth and time. A radio report proves that the boat communicated. Scientific credit requires an identified instrument, traceable context and an accepted match to the intended reference. A missed appointment remains in the schedule even if the boat is under repair.

The [science register](../models/science/requirements.sysml) defines the active system requirements. These are proposed engineering obligations. Product tolerances, campaign duration and cost targets still require agreement with the data user. The [verification plan](validation-plan.md) describes how to challenge each one.

## Three checks on a single visit

| When | What I need to know | Where I would look |
| --- | --- | --- |
| Before leaving | Can I cover traffic and still recover the boat with energy in hand? | [Reach and return limits](operating-constraints.md) |
| At the sample | Was the right instrument in the right place with a current calibration? | [Installed laboratory](architecture.md#how-do-i-change-laboratories) |
| After recovery | Can I match the record to its reference exactly once, even after a reset? | [Observation gaps](reliability.md) |

A station may lie inside the approved reach and still be inaccessible. I need to know the chart covers the outward passage, the turn and the return, with enough depth at the lowest expected water level. If a weed bed closes the route, the operator needs a record of the missed visit. The [geographic navigation design](architecture.md#how-does-the-boat-know-where-it-can-sail) assigns these checks to the shore service and the onboard controller.

One visit can involve four independent decisions on shore. Can I receive a record while the cellular service is down? May this operator change this boat’s assignment? Has the vessel checked the approved chart? Does this observation qualify for publication? SC-029 through SC-032 separate those decisions. A [local gateway](architecture.md#what-if-the-cellular-link-disappears) can carry a signed water-level correction. A complete map or firmware package waits for cellular service or the dock.

I want the public to see where a boat went and what it measured. Those records have different release conditions. A valid position can appear as soon as the station accepts it. A measurement needs credit against its instrument, calibration and scheduled window. Once credited, the approved fields appear automatically. A withdrawal must survive a retry, even if the boat sends the original observation again after a restart.

## How long can the boat work between service calls?

I want to know how long a commissioned boat can keep collecting useful observations **before someone has to touch it**. A pack swap, cleaning an optical window or recovering a stranded boat all end that interval. A boat that can still transmit but has lost valid science or a safe way home also stops the clock. I record when the need arose even if the technician arrives later.

The [service targets](../models/science/endurance.sysml) start at 72 hours. A week is the minimum useful campaign. I want at least 90% of declared science deployments to reach 14 days, with 30 days as the design aim and 90 days as a stretch. That two-week target requires at least **54 of 56** scheduled visits to earn credit under the four-per-day example. Two consecutive misses fail even with 54 credited visits.

I also want at most one unplanned intervention per 30 vessel-days and at most one person-hour per routine visit. Those limits answer different questions. A planned battery change can satisfy the labor target while ending the service interval early. Keep all planned windows, failed trips, time out of service, remote work and relaunch effort in the comparison with conventional monitoring. A [platform-only passage](../studies/steering/physical-baseline.md) can test retrieval and energy without earning a single science visit.

## How big can the vessel be?

Every new SC-01 vessel must fit a 1.20 m overall envelope through the full rudder sweep. The 1.32 m [reference assembly](../projects/vessel/assembly/candidates/reference/cad/README.md) is useful for comparing installations. It cannot satisfy SC-038. I need the extremes of the installed hardware, steering travel and dimensional uncertainty before I can credit a compact design.

## The SC-01 requirements

```sysml-report BlueDogScienceRequirements::Obligations
```

The [lab change procedure](architecture.md#how-do-i-change-laboratories) separates workshop exchange and fresh instrument identification from the battery service target. [Compare the SC-01 configurations](results.md).

---

Continue with [Following a decision in SysML](methods/modeling.md).
