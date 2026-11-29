# Test ownership

The model defines engineering facts, policy, constraints and acceptance objectives.
OpenSysML executes those definitions. Python tests do not maintain another set of
design values, expected relationship catalogs or permanent engineering verdicts.

| Location | Purpose |
| --- | --- |
| `model/` | Load the current model, check native consistency and source organization, and execute model-defined analysis and verification objectives. |
| `tooling/runtime/` | Native client/CLI integration, generated interfaces, transport, fresh input binding, error propagation and orchestration. |
| `tooling/analysis/` | External geometry, numerical integration, interpolation, optimization and solver behavior. Synthetic mathematical fixtures are appropriate here. |
| `tooling/evidence/` | Source integrity, provenance, record serialization and reproducible projections. Archived results retain their original configuration. |
| `tooling/publishing/` | Rendering, links, exports and faithful presentation of native results. No copied catalog of engineering prose or topology. |
| `tooling/fixtures/` | Synthetic input and rendering assets used by tooling tests. |
| `native_*.py`, `conftest.py` | Shared test support, not an additional engineering model. |

The tests inside `packages/*/tests` exercise reusable tooling packages. The thermal
example tests exercise installation and generated-code integration in an independent
project. Navigation experiment tests exercise its adapter, while production navigation policy stays in SysML. These are not separate sources of vessel policy.

Use `python -m tools.testing --suite model` for model checks and `--suite tooling`
for tooling. `--suite publication` selects all publisher checks; `--suite fast` is a bounded tooling subset. Acceptance combines the repository
suites and remains a separate CI/release gate. Package portability and standalone
installation gates remain explicit CI steps.

Native `Case.suite` selects `model` or `tooling`. External simulator and numerical
benchmarks can remain authored in SysML while belonging to the tooling suite.
`Fixture` annotations identify input variants used for native-versus-adapter
comparisons; they have no copied expected outputs and never count as passed
engineering objectives. The native queries discover both inventories.

A numeric expected value is appropriate for an independent external algorithm
benchmark or a deliberately synthetic software protocol fixture. It is not
appropriate merely because the current model produces that value. Model changes
must flow through native execution without updating a second expected design.

David approved validation on 2026-11-28. Do not infer passing tests from file
placement or the disposition manifest: execution records under `build/test-results/`
identify the checked scope and any failures or incomplete runs.
