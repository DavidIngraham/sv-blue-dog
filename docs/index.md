# An autonomous sailboat for the Columbia River

I started Blue Dog because I wanted to know if I could build a little boat that would sail down the Gorge, turn around and get itself home. Then I went to a Sense of Place talk about harmful algal blooms. Now I’m wondering what the boat could tell me about the river if it kept coming back to the same stretch of water.

[How Blue Dog found a job on the Columbia](restarting-sv-blue-dog.md)

My plan is to sail a short survey line several times a day and compare those readings with measurements at a fixed station. Can I afford to do that for weeks? What would I miss when the boat comes ashore to charge? The [working design, SC-01](results.md), is my first attempt to answer those questions.

**[Watch a fleet](https://davidingraham.github.io/sv-blue-dog/fleet/?view=watch)** to replay three simulated boats moving through the Columbia River Gorge. Compare their reported tracks and wind estimates.

**[Sail a fleet](https://davidingraham.github.io/sv-blue-dog/fleet/?boats=3)** to run those models yourself. Pick a boat, give it a destination, then interrupt the radio link. Watch what happens to the boat and what the operator can still see. To practice a first outing without the sampling equipment, [sail without the lab](https://davidingraham.github.io/sv-blue-dog/fleet/?boats=3&profile=platform).

[Simulation guide](mission-simulation.md#what-can-the-simulator-exercise) · [Solar and swell experiment](https://davidingraham.github.io/sv-blue-dog/fleet/?experiment=solar) · [H1 reference](https://davidingraham.github.io/sv-blue-dog/fleet/?experiment=h1)

## Follow the engineering decisions

| Question | Where I address it |
| --- | --- |
| How do the calculations work? | [Explore the hull](restarting-sv-blue-dog.md#try-fitting-the-lab-into-the-boat) · [Try a passage](mission-simulation.md#how-does-the-boat-reach-the-first-station) |
| Which measurement would help a researcher? | [Ecological sampling](ecological-sampling.md) |
| Where could I sample? | [Selecting a reach](site-and-environment-evidence.md) · [Operating limits](operating-constraints.md) |
| How should a campaign work? | [Mission and architecture](architecture.md) · [Following a decision in SysML](methods/modeling.md) |
| What must the system deliver? | [SC-01 requirements](requirements.md) |
| Can I reuse the boat for different measurements? | [Wet-lab options](results.md#which-wet-lab-goes-on-the-boat) · [Workshop exchange](architecture.md#how-do-i-change-laboratories) |
| What goes in the boat and what stays ashore? | [Configuration](results.md) · [Structure and recovery](structures-and-recovery.md) |
| Can the boat sail to the science reach and still get back? | [Self-deployment passage](simulation-studies.md#can-the-boat-get-to-the-reach-and-back) · [Site measurements](site-and-environment-evidence.md) |
| How often must I service it? | [Power and energy](energy.md) · [Sizing](sizing.md) · [Reliability](reliability.md) |
| Where could a motor or dock earn its cost? | [Sailing trade](sail-trade.md) · [Propulsion](recovery-propulsion.md) · [Mission simulation](mission-simulation.md) |
| How do I account for traffic without an onboard camera? | [Encounter limits](encounter-feasibility.md) |
| What can I demonstrate today? | [Current assessment](current-assessment.md) · [Simulation studies](simulation-studies.md) · [Verification and water trials](validation-plan.md) |

## Reproduce the work

The [science model](../models/science/mission.sysml), [requirements](../models/science/requirements.sysml) and [budget](../models/science/budget.sysml) define the active configuration. See [model organization](../models/README.md), [engineering methods](methods/modeling.md) and the [authoring guide](reference/authoring.md).

The [study and evidence guide](../studies/README.md) lists the experiments behind each decision. The [Gorge archive](archive.md) preserves the original sailing challenge and its engineering studies.
