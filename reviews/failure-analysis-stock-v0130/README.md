# FailureAnalysis on stock OpenSysML v0.13.0

The executable FailureAnalysis library and its review-table query can run on
stock OpenSysML. Its custom fault-tree rendering cannot currently be installed
as a native renderer plugin. These are separate compatibility boundaries.

This design experiment does not change active dependencies or model semantics.
The compiler rebase is a separate review branch.

## Source and evidence

- Official engine: `df402e904b2d227aef4718b908adcf3630241706` (`v0.13.0`).
- FailureAnalysis files: extensions `38097bbc0198767590c58f89796a436678319924`.
- Blue Dog source: `dd20ce2f75ebe4223bf360410b9f38c44b0ade53`, unchanged eight inputs.
- Control compiler: the separately rebased compatibility branch. Each receipt
  records the exact binary version and checksum rather than assuming its head.

The existing `FailureAnalysis::DesignFailureReview` against
`BlueDog::Analyses::Safety::DFMEA::starter` gives the same five outputs on stock
and the fork: modeCount 15, safetyCriticalCount 13, unresolvedCriticalCount 13,
openActionCount 15, reviewReady false. The native objective is satisfied;
reviewReady remains false. Execution success does not establish accepted safeguards.

The isolated `review_rows.sysml` contains only `FailureAnalysisViews::ReviewRows`,
without the adjacent fork-only `FaultTreeView` or `OpenSysMLRenderings` imports.
The Python client returns identical cells and row identities for all 17
rows of `BlueDogAvoidanceDocuments::functionalRows`. A second fixture verifies
two local row subtypes and the referenced cause/effect descriptions. Stock browser WASM loads
the external source documents and renders the existing functional review table.
The stock WASM checks ran under Node 22.14.0 with its matching `wasm_exec.js`;
they are module checks, not SysPresent's Chromium acceptance run.

Rendering parity fails: `BlueDogFailureViews::SystemTreeView` is a six-node,
seven-edge `fault-tree` on the fork, but a 55-node, 42-edge generic `tree` on
stock. Do not treat stock's successful rendering call as equivalent behavior.

Stock also executes its existing external-tool thermal example through an
installed manifest and Python process, returning 306 K and a 94 K margin.
This verifies executable tool composition, independently of the FailureAnalysis
library, which needs no external executable for its current calculations.

## Supported extension mechanisms at the pinned source

| Mechanism | What v0.13.0 supports | Boundary |
|---|---|---|
| Model libraries | Explicit `.sysml`/`.kerml` inputs, `.kpar` project interchange and installed project dependencies | Native CLI supports project/library loading; Python/gRPC `ParseSources` and public Go `ParseDocuments` can supply files explicitly. Browser WASM accepts inline `documents`; the host must fetch and supply external libraries. No automatic browser Git/package installation is implied. |
| Document queries | Compose existing `DocumentQueries` operators and ordinary cell expressions | `FailureAnalysisViews::ReviewRows` needs no new query operation. New native operators would require compiler support. |
| Declarative validation rules | `-self-check-package` and gRPC `SelfCheck` apply external constraint definitions over reflective metaclasses | A stock CLI and Python-client probe applied an external documentation rule to two part definitions and reported exactly the undocumented declaration. This could host some domain checks; it does not establish that all fault-tree topology checks can be expressed. The combined browser dispatcher does not serve `SelfCheck`. |
| Rendering | User views specialize supported views/renderings and configure native options | Native renderer kinds are static tables in `internal/ir/view/view.go`; no public renderer registration/loading API was found. A named rendering does not install executable renderer code. |
| Public Go client | `client/opensysml.New`, remote clients, parsing, execution, queries and rendering | This is an operation API. `New` exposes cache configuration, not custom engine or renderer injection. The compiler's registries live under Go `internal/` and are not a supported external-module plugin API. |
| External analysis engines | Executables registered by JSON manifests through `OPENSYSML_ENGINES`; JSON-RPC stdio protocol 1; `-engine`, `ListEngines` | Real plugin composition for analysis questions. gRPC must explicitly grant `-serve-external-engines`. It does not install native renderers or arbitrary builtins. |
| External tools | `OPENSYSML_TOOLS` manifests and ToolExecution bindings | Native command execution and result mapping; not a metamodel or renderer extension. |
| Deferred engine transports | Engine manifests can describe a WASM module or gRPC transport | Listed as not served in v0.13.0. Manifest fields do not prove executable support. |
| MCP | Stock `sysml-mcp` exposes native tools; a host can run another tool server alongside it | Out-of-process composition, not an in-process compiler plugin. A separate failure-analysis tool can load packages and produce presentation artifacts through native facts. |
| Browser execution | Supplied model libraries, ordinary evaluation and document rendering | Browser/WASI cannot spawn external native engines/tools. The combined browser dispatcher serves a subset of gRPC; do not assume gRPC extension execution is available there. |

Pinned primary sources:
[external engines](https://github.com/Open-MBEE/OpenSysML/blob/df402e904b2d227aef4718b908adcf3630241706/docs/reference/external-engines.md),
[environment/library/tool settings](https://github.com/Open-MBEE/OpenSysML/blob/df402e904b2d227aef4718b908adcf3630241706/docs/reference/environment.md),
[public Go construction](https://github.com/Open-MBEE/OpenSysML/blob/df402e904b2d227aef4718b908adcf3630241706/client/opensysml/inprocess.go),
[renderer dispatch](https://github.com/Open-MBEE/OpenSysML/blob/df402e904b2d227aef4718b908adcf3630241706/internal/ir/view/view.go),
[declarative self-check rules](https://github.com/Open-MBEE/OpenSysML/blob/df402e904b2d227aef4718b908adcf3630241706/docs/reference/cli.md#writing-self-check-rules),
[WASM contracts](https://github.com/Open-MBEE/OpenSysML/blob/df402e904b2d227aef4718b908adcf3630241706/docs/reference/wasm.md),
[MCP composition](https://github.com/Open-MBEE/OpenSysML/blob/df402e904b2d227aef4718b908adcf3630241706/docs/reference/sysml-mcp.md).

## Failure-analysis patch inventory

| Retained hunk | Ownership and extraction consequence |
|---|---|
| `libraries/FailureAnalysis.sysml` | Pure SysML event/gate definitions, review records and analysis cases. Existing Boolean/sequence functions execute it. Load as an independent external package; no native failure-analysis engine is necessary for current behavior. |
| `libraries/FailureAnalysisViews.sysml:ReviewRows` | Pure native-query composition; independently loadable. Separate it from the custom `FaultTreeView` alias before packaging a stock-only library. |
| `OpenSysMLRenderings.sysml:asFaultTree,FaultTreeView` | Library declarations select the fork's renderer; declarations alone do not provide it on stock. |
| `internal/ir/view/fault_tree.go` | Native topology extraction, gate symbols, cause/effect direction, gate-input agreement, malformed/duplicate/unsupported ends, cycles and bounded causal traversal. Preserve these checks if a separate presentation adapter replaces it. |
| `internal/ir/view/view.go`, `mermaid.go`, `direction.go` | Kind registration/dispatch and fault-tree output. Stock has no supported dynamic registration to move these unchanged into a plugin. |
| Vendored library pin/manifests/snapshot and engine-contract additions | Build integration rather than model semantics. External package distribution can remove FailureAnalysis-specific vendoring, while the browser's RequirementContext entries remain a separate product dependency. |
| `internal/doc/queryexec/navigate.go:declaredConnectorEnds` | General connector-end correction used by downstream query contracts; not an analysis-library implementation. Must retain until the exact stock API path demonstrates declared-end parity. |
| Scalar `DesignFailureReview::reviewReady [1]` | Public scalar result contract in the library. Keep it when extracting the file. |
| Runtime/query/render fixtures, guide and conformance entries | Move applicable library tests and examples with the package; do not delete tests merely to remove native code. |

`RequirementContext` is a separate browser scoping feature. It is not required
to execute the FailureAnalysis review, and extracting that review does not
remove the bounded requirement-rendering patch.

## Smallest architecture to review

1. Distribute FailureAnalysis as a small standalone SysML project/library at an
   immutable revision, including the portable review query. Initially vendor
   those files through the existing downstream dependency setup; no new service
   or repository is required to demonstrate this boundary.
2. Keep native parsing, evaluation, identities, references and query results in
   stock OpenSysML. Keep native AnalysisRecords and provenance; do not create a
   parallel result ontology or introduce failure probabilities.
3. Implement fault-tree presentation outside the compiler only after approving
   its contract. Blue Dog publishing and SysPresent can share a small adapter
   over native API facts. It must preserve gate checks, exact selections and
   directed causal relationships; a generic-tree fallback is insufficient.
4. Use an external engine/tool only if a later algorithm needs it. Current
   qualitative review and gate calculations already execute as ordinary SysML.
   A native executable alone would not meet standalone browser requirements.

The tradeoff is a smaller compiler patch stack versus owning a tested diagram
adapter and a stable native-data boundary. Replacing the compiler renderer
without those checks would remove behavior, not maintenance cost.

Even after FailureAnalysis extraction, standalone Python dataclasses, canonical
browser rendering identities, declaration export/index, exact model release,
memory observability/allocation bounds, bounded requirement context and other
notation/projection fixes still require their current compatibility layer.
This experiment therefore does not establish that either entire downstream can
switch to the stock engine.

## Reproduce the isolated execution check

Build `cmd/sysml` from the exact official tag and from the compatibility review
source. Use the matching Go 1.27.4 toolchain, then run:

```sh
python3 reviews/failure-analysis-stock-v0130/run.py \
  --stock /path/to/stock-v0.13.0/sysml \
  --fork /path/to/rebased/sysml \
  --extensions /path/to/opensysml-extensions \
  --output build/failure-analysis-stock-v0130
```

The output directory must be new. The harness retains commands, binary versions,
checksums, model hashes, complete native reports and diagnostics. It checks the
existing review's actual outputs; it changes no model or active pin.

## Public causal facts and a companion diagram

`probe_public_graph.py` tests the existing compiler fixture against stock public
API JSON plus gRPC properties. It matches the fork's exact selected node identities
and directed edge pairs for shared cause (6 nodes/6 edges), partial view (1/0),
reordered explicit connector ends (2/1) and aliased event (2/1).

The reordered fixture is decisive: exported generic `source`/`target` follow
connector order and point from effect to cause. The probe follows declared end
`ownedRedefinition.redefinedFeature` to the canonical `theCause`/`theEffect`
roles, then `ownedReferenceSubsetting.referencedFeature` to the endpoint. Export
alone omits the declared end redefinitions; public gRPC supplies them. Stock's
special connector-end query navigation synthesizes ends, so successful query rows
are not proof of direction parity. A stock DocumentQueries projection of the
explicit declared ends can also return these role/attachment facts; this is a
possible browser data boundary, not a demonstrated general selector yet.

The probe reads native MembershipExpose/NamespaceExpose facts and preserves
aliases and omitted outside endpoints for these fixtures. It is intentionally
not a production renderer: recursive/filter/inherited selections, malformed ends,
cycle and gate checks, and layout still need the renderer's broader contract.

Blue Dog's native document library supports `DocumentQueries::Image.location`.
Its publishing `page_link` validates repository-relative assets and rewrites image
URLs to the exact Git revision on raw.githubusercontent.com. The builder copies
its fixed publishing assets, not arbitrary newly generated figures. An external
diagram therefore needs an explicit Image/Markdown asset with publication/staging
support; switching the existing native Diagram rendering name would not install
it. No active report or renderer was migrated.

Reproduce the additional fixture checks with the installed Python dependencies
and the exact stock and fork service executables:

```sh
python reviews/failure-analysis-stock-v0130/probe_review_rows.py \
  --client-source /path/to/stock/client/python \
  --stock-service /path/to/stock/sysml-grpc \
  --fork-service /path/to/fork/sysml-grpc \
  --extensions /path/to/opensysml-extensions --output build/portable-rows
python reviews/failure-analysis-stock-v0130/probe_public_graph.py \
  --client-source /path/to/stock/client/python --stock /path/to/stock/sysml \
  --stock-service /path/to/stock/sysml-grpc \
  --fork-service /path/to/fork/sysml-grpc \
  --fixture /path/to/fork/internal/ir/view/testdata/fault-tree.sysml \
  --extensions /path/to/opensysml-extensions --output build/public-graph
```

The execution, isolated-row/subtype and public-graph probes were rerun against
final rebase compiler `12863d72ccbd54a585b405fd10f9c58cbf0f5585`; all pass.
`evidence.json:finalRebaseControl` retains its versions and binary hashes. Earlier
WASM/table-render receipts retain their original separately identified control.

Each output directory must be new. These checks use native parser and property
APIs; they introduce no SysML parser or second semantic engine.
