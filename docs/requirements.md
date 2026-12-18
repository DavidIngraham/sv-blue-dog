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

## The SC-01 requirements

```sysml-report BlueDogScienceRequirements::Obligations
```

The [lab change procedure](architecture.md#how-do-i-change-laboratories) separates workshop exchange and fresh instrument identification from the battery service target. [Compare the SC-01 configurations](results.md).

---

Continue with [Following a decision in SysML](methods/modeling.md).
