# Model namespaces and source maintenance

**Historical study** · [Scope](../../archive.md) · [Current science mission](../../index.md)

The [model sources](../../../models/README.md) use independent native packages in
OOSEM folders. Every root package has one source file. OpenSysML loads the files
together and resolves their imports and qualified references directly; there is
no concatenation or namespace-merging build step.

Package ownership groups engineering definitions. It does not establish boat
composition, implementation allocation, satisfaction or verification. Those
relationships remain explicit in the model.

## Ownership and file size

| Engineering responsibility | Source | Native identity |
| --- | --- | --- |
| SC-01 campaign and vessel | [science/mission.sysml](../../../models/science/mission.sysml) | `BlueDogScience` |
| SC-01 obligations, allocations and planned checks | [science/requirements.sysml](../../../models/science/requirements.sysml) | `BlueDogScienceRequirements` |
| SC-01 campaign calculations | [science/budget.sysml](../../../models/science/budget.sysml) | `BlueDogScienceBudget` |
| Archived challenge | [gorge-challenge.sysml](../../../models/archive/gorge/gorge-challenge.sysml) | `GorgeChallenge` |
| Archived course | [archive/gorge/mission.sysml](../../../models/archive/gorge/mission.sysml) | `BlueDogMission` |
| Passage requirements | [vehicle/requirements/](../../../models/vehicle/requirements) | `BlueDogRequirements` and subject packages |
| System composition | [vehicle/architecture/system.sysml](../../../models/vehicle/architecture/system.sysml) | `BlueDogArchitecture` |
| Logical responsibilities | [vehicle/architecture/logical.sysml](../../../models/vehicle/architecture/logical.sysml) | `BlueDogArchitectureLogical` |
| Candidate implementation | [vehicle/architecture/physical.sysml](../../../models/vehicle/architecture/physical.sysml) | `BlueDogArchitecturePhysical` |
| Executable policy | [vehicle/behavior/mission-policy.sysml](../../../models/vehicle/behavior/mission-policy.sysml) | `BlueDogBehavior` |
| Project analysis | [analyses/appendages.sysml](../../../models/analyses/appendages.sysml), other study files | `BlueDogAnalysisAppendages`, other study packages |
| IC-01 configuration | [archive/gorge/ic01.sysml](../../../models/archive/gorge/ic01.sysml) | `BlueDogConfigurationIC01` |
| Verification | [vehicle/verification/](../../../models/vehicle/verification) | `BlueDogVerification…` |
| Executable regression | [vehicle/verification/regression/](../../../models/vehicle/verification/regression) | `BlueDogRegression…` |
| Reusable calculations | [libraries/](../../../models/libraries) | `MarineResistanceCalculations`, `MechanicsMassCalculations`, other domain packages |

Keep files below 1,000 lines, usually below 500. Keep a coherent calculation,
behavior or acceptance procedure together. Divide growing subjects by engineering
responsibility and update the references to moved elements. Do not repeat a root
package declaration across independent files or add aliases solely to imitate an
ownership hierarchy that the native model does not have.

The small `BlueDog` package in [project.sysml](../../../models/project.sysml) records
the project description and owner intent. It is not an umbrella owning the other
source packages. Folders provide the reading sequence; native relationships
provide engineering traceability.

`GorgeChallenge` remains independent of the boat. Boat course proposals remain
in `BlueDogMission::Course`, mission applicability in `BlueDogMission::Scope`,
and boat qualification cases in `BlueDogVerificationChallenge`.

Calculation-only packages remain independent of Blue Dog. Domain schemas such as
`MarineDesign`, `MarineEnergy`, `InlandExtended`, `InlandNavigationExperiment`
and `EngineeringDecisions` retain their own contracts. File organization does not determine their numerical or qualification limits.

## Discovery and editing

Use native model IDs, types and relationships in execution adapters and queries.
A study binds, for example, `BlueDogAnalysisSailTrade::TradeAssessment`; moving a
file does not change that identity unless its owning package changes.

The native `BlueDogRegression::Cases` query accepts `packageNames` and selects
cases annotated with `BlueDogRegression::Case`. The runner binds the package
identities from the loaded native documents, so a new separately owned source
can contribute cases without changing a Python dispatch table. Case bodies own
their inputs, acceptance objectives and expected errors.

Queries for requirement coverage include each requirement subject package.
Analysis-use audits bind the live workspace package set. Publication documents
state their intended engineering scope explicitly. Imports do not establish
traceability or engineering authority.

Native edits report the actual source document holding a declaration. Use the
pinned native editor and validate the complete source set after an edit. Keep
source mutation checks isolated from immutable numerical evaluation loads.

## Generated evidence

Each projection has its own file and an explicit `BEGIN GENERATED PROJECTION` /
`END GENERATED PROJECTION` marker pair. Its generator owns only the marked bytes;
authored text outside the pair is preserved.

| Section | Source in `models/evidence/` | Generator |
| --- | --- | --- |
| `coupled-2026-10-10` | `recorded-sizing.sysml` | `tools.boat_analysis.evidence.model` |
| `current-sizing` | `current-sizing.sysml` | `tools.boat_analysis.evidence.model --current` |
| `sizing-continuation` | `sizing-continuation.sysml` | `tools.boat_analysis.evidence.continuation 2026-10-12-continuation` |
| `finite-passage-sizing` | `finite-passage-sizing.sysml` | `tools.boat_analysis.evidence.continuation 2026-10-12-finite-passage --package BlueDogEvidenceFinitePassageSizing` |
| `srr-current` | `srrcurrent.sysml` | `tools.publishing.srr --run 2026-10-13-srr-readiness` |
| `srr-frontier` | `srrfrontier.sysml` | `tools.publishing.frontier --run 2026-10-13-srr-frontier` |
| `gorge-wind` | `wind-observations.sysml` | `tools.boat_analysis.environment.climatology` |

Run modules with `uv run python -m`. Add `--check` to compare against recorded or
frozen inputs without writing source or plots. Weather checks use frozen
observations and cannot combine `--check` with `--fetch`.

Historical `evidence/runs/` records retain their original source revisions,
identities and hashes. Current projections preserve those historical subjects;
they do not make archived results current physical evidence. New execution
records identify the actual source set and runtime revision.

After model changes, run preparation and relevant native checks as required by
[AGENTS.md](../../../AGENTS.md). Run the publishing build before publishing. Native
resolution and execution checks establish model consistency, not physical
qualification.
