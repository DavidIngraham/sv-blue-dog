# SV Blue Dog: designing a small autonomous sailboat

Blue Dog is my attempt to build a small boat that can sail a Columbia River Gorge round trip on its own. It is named after my blue heeler, Ozzy. The longer-term purpose is to develop affordable environmental sampling technologies for measurements that cannot be conducted remotely, and help understand Columbia River system ecology, especially harmful algal blooms. The Gorge Challenge is a first demonstration of the autonomous sailing platform that could support that work.

**Start with [the story](restarting-sv-blue-dog.md).** The series assumes basic systems engineering knowledge, but no familiarity with this project or SysML. IC-01 carries an independent onboard recovery installation; NR-01 relies on team retrieval by kayak; IC-03 compares solar on the IC-01 installation. The [current assessment](current-assessment.md) summarizes their budgets, evidence and open decisions.

## Read the engineering story

For the science behind the long-term goal, read [which ecological measurements the challenge should enable](ecological-sampling.md). It connects peer-reviewed HAB and methane research to missing observations, compares mobile mapping, chambers and fixed stations, and examines weeks of station keeping and repeat transects using sail-only, hybrid, solar-electric and moored platforms. The [persistent-monitoring study](simulation-studies.md#persistent-river-monitoring) separates modeled observation opportunities from accepted scientific data.

The [dock-supported comparison](simulation-studies.md#waves-apparent-wind-and-the-assistance-envelope) asks whether shore-powered recharge cycles make a simpler electric sampler competitive with motor-sailing. Its wave-coupled extension separates energy savings, progress against current and sampling-motion limits, including apparent wind during combined propulsion. Capture limits, charging and full operating cost remain part of the observing-system decision.

| Order | Article | Question |
| --- | --- | --- |
| 1 | [Why Blue Dog?](restarting-sv-blue-dog.md) | What led me to this project and this boat? |
| 2 | [Mission and architecture](architecture.md) | What must the boat do, and which functions make it possible? |
| 3 | [Operating conditions](operating-constraints.md) | What does the Gorge demand of it? |
| 4 | [Requirements](requirements.md) | Which obligations govern the design and a qualifying attempt? |
| 5 | [Candidate results](results.md) | How do equipment and recovery allocations change the candidates? |
| 6 | [Sizing method](sizing.md) | How do geometry, performance and energy constrain each other? |
| 7 | [Rig comparison](sail-trade.md) | How should I compare soft sail and rigid-wing alternatives? |
| 8 | [Construction and recovery](structures-and-recovery.md) | Can I build it and retain its safety functions after an upset? |
| 9 | [Recovery propulsion](recovery-propulsion.md) | What does optional onboard recovery require? |
| 10 | [Sensing and encounters](encounter-feasibility.md) | Can it detect a hazard early enough to act? |
| 11 | [Power and energy](energy.md) | Can the installed functions operate for the whole voyage? |
| 12 | [Mission simulation](mission-simulation.md) | What happens when those functions operate together? |
| 13 | [Reliability](reliability.md) | How do duration and failures affect completion? |
| 14 | [Measurements and water trials](validation-plan.md) | What should I measure next, and which decision could it change? |

## Follow the evidence

- [Current assessment](current-assessment.md): evidence, open risks and next investigations.
- [Simulation studies](simulation-studies.md): the questions, configurations, assumptions and limits behind the results.
- [Site and environment evidence](site-and-environment-evidence.md): course, bridge, recovery approaches and environmental assumptions.
- [Reading the model](methods/modeling.md): how requirements, native execution, numerical optimization and external simulations connect.
- [Contributor guide](reference/authoring.md): build the articles and reproduce their model views.

Detailed reproduction notes and archived studies are linked from the relevant articles. The six topic pages under [requirements](requirements.md) provide the authoritative model statements without interrupting the main reading path.
