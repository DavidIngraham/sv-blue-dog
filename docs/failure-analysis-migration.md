# Failure Analysis on OpenSysML 0.13.0

Failure Analysis 0.1.0 is an explicit SysML project under `libraries/failure-analysis`.
It owns events, executable AND/OR gate logic, review readiness and the independent
`FailureAnalysisViews::ReviewRows` query. Its model is byte-identical to the
previous extension-library model. The companion in `tools/failure_analysis`
extracts and validates trees from public native facts and renders Mermaid.
There is no failure-analysis renderer or type-name registration in the compiler candidate.

Blue Dog's eight `model_files()` inputs retain their identity. The project loader
adds the three library units; Python generation names them explicitly in its
source configuration. A saved standalone analysis snapshot includes its dependency
sources. Dependency hashes are included in provenance.

## Two explicit runtime profiles

`tools/failure_analysis/opensysml.json` identifies unmodified upstream v0.13.0 at
`df402e904b2d227aef4718b908adcf3630241706`. All failure-review tests, tables and tree
publication use this stock profile. The native LSP supplies authored reference-prefix
facts because semantic `isReference` does not distinguish an ordinary occurrence
from an explicitly written reference.

The main `tools/boat_analysis/model/opensysml.json` identifies the v0.13.0-based
compatibility candidate. Generic Python record generation and the broader native
publication/identity contracts still require that fork. SysPresent additionally
needs generic browser identities, declaration export, bounded requirement context,
model release/memory controls, element properties and declaration-prefix facts.
Removing Failure Analysis does **not** make the complete applications stock-only.
The connected MCP server is not the acceptance runtime; it reported another revision.

The current compatibility pins are unpublished local review commits. Their
`localOnly` flag prevents a misleading remote bootstrap. Use the existing compiler
checkout; no clone, worktree or backup directory is needed:

```sh
python3 tools/boat_analysis/model/install.py --source ../opensysml-syspresent-wasm
python3 tools/boat_analysis/model/install.py --profile failure-analysis --source ../opensysml-syspresent-wasm
uv sync --locked
uv run python -m tools.boat_analysis.cli prepare
uv run python -m tools.failure_analysis
uv run python -m tools.testing
uv run python -m tools.publishing.build
```

Node.js 22 and Go 1.27.4 are used for acceptance. `build/failure-analysis-stock`
contains the actual review receipt, source/binary hashes, three trees and the DFMEA,
functional and concept reports. The expected DFMEA result is 15 modes, 13 critical/unresolved modes, 15 open
actions and `reviewReady=false`; software migration does not accept those actions.

## Companion command

The generic command accepts project source files and an authored view. It uses
stock native facts, validates before emitting output, and writes Mermaid to
stdout (partial-view notices go to stderr). `--format json` includes the native
identities and notices in a structured drawing. Invalid graphs exit nonzero.

```sh
uv run python -m tools.failure_analysis.cli tests/fixtures/failure-analysis/valid.sysml --view PowerSupply::tree
```

## Publication boundary

Failure documents use standard `DocumentQueries::Image` entries with explicit
`failure-analysis:` URIs naming portable `FailureAnalysisDiagrams::FaultTreeView`
usages. Publishing resolves those entries through the companion. Ordinary diagrams
continue through the native renderer. Failure tables execute on stock 0.13.0.
The standalone query has no dependency on the rendering vocabulary.

The companion preserves shared event identities, causal connection identities,
AND/OR types, native cause/effect roles and executable input bindings. Missing
exposed connections produce visible partial-view notices, never invented edges.
It refuses cycles, duplicate causal inputs, contradictory gate inputs, ambiguous
gates, unresolved aliases, inherited failure members, filtered or inherited view
exposures and unsupported namespace re-exports. No probabilities, independence,
accepted safeguards or engineering conclusions are inferred.

## Release boundary

No remote push, PR or deployment is part of this migration. Before publication,
authorize publication of the local compiler and extension-library commits, verify
their remote archive hashes, remove `localOnly` and rerun acceptance against the
published pins. Preserve the existing compiler size and browser-memory budgets.
The dirty editorial and six-demo checkouts are outside this work and remain untouched.

## Final local acceptance (26 November 2026)

The final compatibility pin is `ab22834a649c7341e9461ceecffc28b0efd01b21`, with
extension-library pin `73160493b505fdf22dbe2f8259a1ed4cb154de9b`. The eight model
files and study equations remain unchanged. The takeover branch already contains
all commits from remote review head `3b8b94c83ee5bad5aa480b78db891dc05d29588b`;
no remote-only work remains to recover into this checkout.

The [stock receipt](failure-analysis-stock-receipt.json) records the actual
three reviews, three reports and three trees, with source, library, companion,
binary and rendered-file hashes. The functional report remains byte-identical
at `cc610521a1af2674328a2cbd70ba0cdab7f0b010e9dacd879b7c0d3e4feca3d4`.
The deterministic package archive is 7,194 bytes with SHA-256
`ffd60b0cf2049520c0b0b9c56149195928298cb2606aa76e63bc0626e048f914`.

The full application run executed 1,200 tests in 83 isolated modules. It initially
found two dependency-ownership failures and one missing authored-view provenance
comment. Those defects were corrected; both complete affected modules passed
all 46 tests on the final pin. The original failed run remains recorded, rather
than being relabeled as a single clean invocation. See the
[validation receipt](failure-analysis-migration-acceptance.json) for final checks.
The full run's 89320c47 runtime sources and Python client are identical to final
ab22834; the intervening compiler commit updates tests, baselines and documentation.

Compiler build, vet, native behavior and reference comparisons passed after their
recorded corrections. Its Go gzip size gate remains red: the measured build was
12,712,355 bytes against an unchanged 12,600,000-byte limit. SysPresent's final
build measures 12,712,423 bytes with Go gzip and 12,591,386 with Python/zlib; these
are different compression measurements, not interchangeable passing results.
No compiler budget was relaxed. SysPresent separately passed its seven-cycle
browser memory policy and final native/WASM companion parity.

Final-pin checks also passed 12 native/client smoke tests, 33 reusable runtime
tests and four thermal-example tests. Preparation and the 39-page local
publication build passed. No remote publication was performed.
