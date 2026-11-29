# Native package layout

Engineering question: can Blue Dog retain executable policy, analysis and
verification while its maintained sources remain readable, independent native
packages? The configuration is the current IC-01 model and its existing synthetic
regression cases. No equipment, mission rule, feasibility criterion or evidence
acceptance decision is changed by this source-ownership work.

The pinned runtime is OpenSysML v0.13.0,
`df402e904b2d227aef4718b908adcf3630241706`. The desktop MCP server reported
`develop-62b904178`; migration and validation therefore use the pinned private
MCP and Python service in the existing WSL validation mirror.

## Source organization

- OOSEM folders retain mission, requirements, architecture, behavior, decisions,
  analyses, configurations, verification and evidence responsibilities.
- Every model source declares one distinct root package. There is no source
  assembly step, reopened root package or compatibility-alias hierarchy.
- The largest source is 899 lines; the median is 118. The former project source
  was 17,667 lines.
- Shared numerical kernels are separate reusable library packages.
- Generated evidence has seven independent source files and generators preserve
  marker-external authored content. Historical run directories and the retained
  stock-runtime receipt keep their original identities and hashes.

[manifest.json](manifest.json) records the old owning scopes, new packages and
source paths. `migrate.py` is the one-time extraction scaffold: native
`document_symbols` supplies ownership and source ranges; text operations do not
infer a SysML parse tree. The final source also includes the reviewed imports,
query scope, generator and consumer updates. Do not rerun extraction on an
already migrated checkout.

## Integration boundaries

The native case query takes the package identities from the loaded model and
selects `BlueDogRegression::Case` annotations. It continues to own case selection
and expectations. A new independent source can contribute a case without a
Python dispatch entry. Requirement and analysis-use queries cover the separated
owners, and OOSEM annotations cover the requirement subject packages.

Source consumers include the native numerical export configuration, study YAML,
Python adapters, publication scopes and source links, generated-evidence paths,
and CI freshness checks. Native edit controls operate on source snapshots and
must report the actual affected documents. The pinned Python editor targets the
first parsed document; the test helper selects that document from native package
ownership and preserves the original snapshot order when returning edited sources.

## Validation

The [completion receipt](validation.json) records the pinned runtime, source
fingerprints and individual validation runs. Native validation found no errors
and the same seven reviewed weather warnings. All 404 baseline case identities
matched after namespace mapping, and all 404 cases executed successfully. The six
runner controls and the independent-file discovery/execution checks pass.

Across the focused runs, 591 distinct non-publication checks pass, including the
404 native cases. Final preparation passed; all seven generated projections
reproduce exactly. The 22 final numerical and projection-boundary checks pass.
Pinned Ruff formatting and lint checks pass for the 130 maintained tools files.

All 19 scoped publication assertions pass against current authored pages and
native views. The full site build remains blocked by the previously recorded
archived-geometry hash mismatch for `tools/boat_analysis/geometry/laminate.py`.
Neither the geometry sources nor historical evidence was changed. The scoped
build excludes global archived geometry assets and redirect checks and is not
full publication acceptance.

The initial combined integration run was interrupted under memory pressure;
completed results were retained and remaining checks ran in isolated processes.
Earlier namespace-control failures and stale working-result failures remain in
their original receipts and are resolved by the subsequent focused runs. Full
acceptance was not run. Model consistency and synthetic execution are distinct
from accepted physical evidence; this work adds no physical qualification.
