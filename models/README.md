# Model organization

The model owns requirements, assumptions, rationale and analysis contracts. [Documentation](../docs/index.md) explains methods and presents native views of these definitions.

[AGENTS.md](../AGENTS.md) governs how agents work. This README defines modeling conventions and locates authoritative definitions; it does not impose additional mission rules or select designs. Read the linked SysML definitions before changing engineering behavior or applicability. Resolve conflicting definitions explicitly, with rationale, rather than treating a prose summary as a new source of policy.

## Current science baseline

The [power-loss and recapture study](../projects/hull/analysis/integrated.md#power-loss-and-recapture) uses the correction and power-cut inputs on `BlueDogScienceHull::beatTrade`. Its alignment diagnostic is a virtual comparison. The [bench procedure](../projects/servo/analysis/backdrive.md) has no physical results.

`BlueDogScienceHull::beatTrade` supplies the [wing trade](../projects/hull/analysis/integrated.md#compare-upwind-drives-and-control) inputs, including [S1 gearbox, brake and housing assumptions](../projects/hull/analysis/integrated.md#compare-s1-gearbox-architectures). The alternative profiles are conditional sensitivities on the original I1 mass allowance. The candidate recommendation leaves the S1 hardware selection and SC-006 release rules intact.

The [I1 encounter experiment](../projects/hull/analysis/integrated.md) reads `BlueDogScienceHull::integratedTrial` from [the hull model](science/hull.sysml). The trial extends the H1 loading for virtual studies and leaves the selected campaign and its verification status unchanged.

Start with [SC-01](science/mission.sysml), the [system requirements and verification cases](science/requirements.sysml) and the [resource comparison](science/budget.sysml). The [wet laboratories](science/wet-labs.sysml) define the alternatives for one installed instrument, workshop exchange, power and data interfaces and per-fit checks. Query `BlueDogWetLabs::Options` for the catalogue and use `CreditLabWindow` for live observations. The [source manifest](science/sources.json) loads independently of passage rules with `uv run python -m tools.boat_analysis.cli science`. The [C1 chassis](science/chassis.sysml) defines the fixed frame, detachable sealed pods, compartment boundaries, pump reservation and mechanical mass allocation. See the [frame build](../projects/hull/cad/C1/README.md) for the geometric checks. The [F1 installation](science/fairing.sysml) separates the port-side sensor head and closed receiver from the structural keel and dry tray. See the [attachment comparison](../projects/hull/cad/F1/README.md) for open strength and mass issues. The [H1 parent](science/hull.sysml) defines the trial vessel geometry, wet-lab reserve, loading and grid increments. [Regenerate the loft and full tick experiment](../projects/hull/cad/H1/README.md) from the same selected point. Query `BlueDogScienceRequirements::Coverage` for the current campaign. Its planned verification links provide no installed evidence.


The [keel trade](science/keels.sysml) compares the integral K0 against the independently sealed K1 and defines the K2 interchange check. [CAD and righting results](../projects/hull/cad/K1/README.md) use the same H1 reference loading and account for the new joints separately. The F1 fit fixture remains an independent configuration.

## Access to the reach

[Self-deployment](science/passage.sysml) is a branch of the survey. Read the native `BlueDogSciencePassage::Trials` query for the two directions, headway and energy counterexamples and first-slot test. The trip includes a day of observations and a protected return. Its assumptions are separate from the fourteen-day endurance comparison. [Update sequences](science/updates.sysml) cover data service and remote recovery of fitted images. [Research tables](science/research.sysml) present the source and measurement queries.

## Who can command a boat?

The [command boundary](science/command-boundary.sysml) describes the field station, hosted exercise and browser exercise. Start with `BlueDogCommandBoundary::ControlPath` for the operator, station, vessel and public reader. Only `SimulatedPath` adds a virtual environment. Inspect the native `Channels` and `Responsibilities` queries for the interfaces and allocations, then `Coverage` and `Procedures` for the scoped obligations and their checks. The SC-01 report nests these under the existing `verification_plan` entries.

The [software and evidence review](../reviews/fleet_gcs/implementation.md#who-can-authorize-a-command) links each scope to a test and its limits. The [negative controls](../tests/tooling/runtime/test_command_boundary.py) challenge the owners, endpoint directions, clock boundary and procedure mappings. A resolved path identifies the intended check. Its result requires a separate execution.

## Model scope

`validate`, `prepare`, `audit`, `science`, `passage`, `hull` and the public articles use the [science source set](science/sources.json) with the stock library dependencies. Register new SC-01 files explicitly. Keep mission rules, configuration values and acceptance decisions in native definitions. Leave hardware evidence and planned verification distinct. Use the [study guide](../reviews/README.md) to check applicability before reusing an experiment.

The [archived challenge and combined workspace](archive/gorge/README.md) retain original study identities and library conventions. The numerical exporters, replay tools and historical tests need the combined workspace. Their unqualified internal model loader still reads all project sources. Choose `--scope combined` explicitly on the command line for those paths.
