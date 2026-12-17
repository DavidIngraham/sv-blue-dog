# SV Blue Dog · An autonomous river observatory

I want to learn where and when conditions change in the Columbia River system, especially around harmful algal blooms. Some observations require an instrument in the water. Blue Dog is my attempt to make repeat visits affordable with a small autonomous sailboat named after my blue heeler, Ozzy.

**SC-01 is the working design.** The first question is whether I can pair repeated observations along a short river transect with a fixed reference, including the hours when the boat is charging, being serviced or unable to sail. A skipped visit stays visible in the record.

[Start with the personal story](restarting-sv-blue-dog.md) · [Read the current assessment](current-assessment.md)

## Follow the engineering decisions

| Question | Where I address it |
| --- | --- |
| Which measurement would help a researcher? | [Ecological sampling](ecological-sampling.md) |
| How should a campaign work? | [Mission and architecture](architecture.md) · [Operating envelope](operating-constraints.md) |
| What must the system deliver? | [SC-01 requirements](requirements.md) |
| Can I reuse the boat for different measurements? | [Wet-lab options](results.md#which-wet-lab-goes-on-the-boat) · [Workshop exchange](architecture.md#how-do-i-change-laboratories) |
| What goes in the boat and what stays ashore? | [Configuration](results.md) · [Structure and recovery](structures-and-recovery.md) |
| Can the boat sail to the science reach and still get back? | [Self-deployment passage](simulation-studies.md#can-the-boat-get-to-the-reach-and-back) · [Site measurements](site-and-environment-evidence.md) |
| How often must I service it? | [Power and energy](energy.md) · [Sizing](sizing.md) · [Reliability](reliability.md) |
| Where could a motor or dock earn its cost? | [Sailing trade](sail-trade.md) · [Propulsion](recovery-propulsion.md) · [Mission simulation](mission-simulation.md) |
| How do I account for traffic without an onboard camera? | [Encounter limits](encounter-feasibility.md) |
| What can I demonstrate today? | [Simulation studies](simulation-studies.md) · [Verification and water trials](validation-plan.md) |

## Reproduce the work

The [science model](../models/science/mission.sysml), [requirements](../models/science/requirements.sysml) and [budget](../models/science/budget.sysml) define the active configuration. See [model organization](../models/README.md), [engineering methods](methods/modeling.md) and the [authoring guide](reference/authoring.md).

The [study and evidence guide](../reviews/README.md) distinguishes science results from engineering trials. The [Gorge archive](archive.md) preserves the earlier competition, its rules, equipment studies and results. Those results describe the boats that produced them. No camera, independent propulsion bank or sail-only scoring condition carries into SC-01 by default.
