# Model organization

The model owns requirements, assumptions, rationale and analysis contracts. [Documentation](../docs/index.md) explains methods and presents native views of these definitions.

[AGENTS.md](../AGENTS.md) governs how agents work. This README defines modeling conventions and locates authoritative definitions; it does not impose additional mission rules or select designs. Read the linked SysML definitions before changing engineering behavior or applicability. Resolve conflicting definitions explicitly, with rationale, rather than treating a prose summary as a new source of policy.

## Current science baseline

The [power-loss and recapture study](../projects/vessel/assembly/analysis/integrated.md#power-loss-and-recapture) uses the correction and power-cut inputs on `BlueDogScienceHull::beatTrade`. Its alignment diagnostic is a virtual comparison. The [bench procedure](../projects/vessel/actuation/servo/analysis/backdrive.md) has no physical results.

`BlueDogScienceHull::beatTrade` supplies the [wing trade](../projects/vessel/assembly/analysis/integrated.md#compare-upwind-drives-and-control) inputs, including [S1 gearbox, brake and housing assumptions](../projects/vessel/assembly/analysis/integrated.md#compare-s1-gearbox-architectures). The alternative profiles are conditional sensitivities on the original I1 mass allowance. The candidate recommendation leaves the S1 hardware selection and SC-006 release rules intact.

The [I1 encounter experiment](../projects/vessel/assembly/analysis/integrated.md) reads `BlueDogScienceHull::integratedTrial` from [the hull model](science/hull.sysml). The trial extends the H1 loading for virtual studies and leaves the selected campaign and its verification status unchanged.

Start with [SC-01](science/mission.sysml), the [system requirements and verification cases](science/requirements.sysml) and the [resource comparison](science/budget.sysml). The [wet laboratories](science/wet-labs.sysml) define the alternatives for one installed instrument, workshop exchange, power and data interfaces and per-fit checks. Query `BlueDogWetLabs::Options` for the catalogue and use `CreditLabWindow` for live observations. The [source manifest](science/sources.json) loads independently of passage rules with `uv run python -m tools.boat_analysis.cli science`. The [C1 chassis](science/chassis.sysml) defines the fixed frame, detachable sealed pods, compartment boundaries, pump reservation and mechanical mass allocation. See the [frame build](../projects/vessel/assembly/cad/C1/README.md) for the geometric checks. The [F1 installation](science/fairing.sysml) separates the port-side sensor head and closed receiver from the structural keel and dry tray. See the [attachment comparison](../projects/vessel/assembly/cad/F1/README.md) for open strength and mass issues. The [H1 parent](science/hull.sysml) defines the trial vessel geometry, wet-lab reserve, loading and grid increments. [Regenerate the loft and full tick experiment](../projects/vessel/assembly/cad/H1/README.md) from the same selected point. Query `BlueDogScienceRequirements::Coverage` for the current campaign. Its planned verification links provide no installed evidence.


The [keel trade](science/keels.sysml) compares the integral K0 against the independently sealed K1 and defines the K2 interchange check. [CAD and righting results](../projects/vessel/assembly/cad/K1/README.md) use the same H1 reference loading and account for the new joints separately. The F1 fit fixture remains an independent configuration.

## Access to the reach

[Self-deployment](science/passage.sysml) is a branch of the survey. Read the native `BlueDogSciencePassage::Trials` query for the two directions, headway and energy counterexamples and first-slot test. The trip includes a day of observations and a protected return. Its assumptions are separate from the fourteen-day endurance comparison. [Update sequences](science/updates.sysml) cover data service and remote recovery of fitted images. [Research tables](science/research.sysml) present the source and measurement queries.

## Who can command a boat?

The [command boundary](science/command-boundary.sysml) describes the field station, hosted exercise and browser exercise. Start with `BlueDogCommandBoundary::ControlPath` for the operator, station, vessel and public reader. Only `SimulatedPath` adds a virtual environment. Inspect the native `Channels` and `Responsibilities` queries for the interfaces and allocations, then `Coverage` and `Procedures` for the scoped obligations and their checks. The SC-01 report nests these under the existing `verification_plan` entries.

The [software and evidence review](../studies/fleet/implementation.md#who-can-authorize-a-command) links each scope to a test and its limits. The [negative controls](../tests/tooling/runtime/test_command_boundary.py) challenge the owners, endpoint directions, clock boundary and procedure mappings. A resolved path identifies the intended check. Its result requires a separate execution.

## Model scope and authority

| Question | Authority |
| --- | --- |
| Why collect an observation, for whom, with which reference? | [Science mission](science/mission.sysml), [HAB questions](missions/hab-science.sysml) and [optional methane](missions/methane-science.sysml) |
| When does a window count, who can command, when must the boat return? | [Requirements and planned checks](science/requirements.sysml), [command authority](science/command-boundary.sysml), [service intervals](science/endurance.sysml) and [updates](science/updates.sysml) |
| Which design, allowance or trial did the calculation use? | [Budget](science/budget.sysml), [hull](science/hull.sysml), [vehicle architecture](vehicle/architecture), [virtual trials](configurations/gorge-waves.sysml) and [river assumptions](verification-system/river.sysml) |
| What is the simulator required to demonstrate? | [Simulator requirements](verification-system/requirements.sysml) and [qualification objectives](verification-system/verification.sysml) |

The [source manifest](science/sources.json) defines a standalone campaign model. The science report, native coverage and articles use that scope. `prepare` validates it independently and validates the larger study set, including wind electronics, monitoring comparisons and verification infrastructure. The study set must load without a second mission. Native `BlueDogScienceRequirements::Coverage` gives planned accountability. Inspect `Register` and `Procedures` for the two distinct sets of statements. A satisfaction allocation or defined verification is never a measured result.

Use the platform contract for a decision shared across designs, especially a safety boundary, an interface, a resource budget or a measurable acceptance condition. Keep implementation choices local to a configuration. The [physical H1 reference](science/hull.sysml) can exercise a study even though it exceeds the maximum overall length. The compact study reads `maximumOverallLengthM` from SC-038. `FitsEnvelope` needs a complete upper bound. A missing sweep cannot be inferred from the hull dimensions.

Keep the [software bindings](../tools/boat_analysis/implementations.json) outside SysML. The keys follow native verification identities and target roles. Circuit nets, print splits, tuning sweeps, software directories and build commands belong to the project that owns them. Use a model value for an input shared by a calculation or an interface across teams. Keep fixture parameters scoped to the study, preserve units, and express assumptions separately from requirements. Keep measured evidence, model validation and numerical execution distinct.

Read the [study index](../studies/README.md) for applicability and the [assessment](../docs/current-assessment.md) for unresolved engineering questions.
