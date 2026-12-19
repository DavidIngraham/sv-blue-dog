# Failure-analysis tooling and evidence

**Historical study** · [Scope](../archive.md) · [Current science mission](../index.md)

[Modeling method](methods/modeling.md) · [Reliability analysis](reliability.md)

Failure analysis connects loss of a safety function to the events and common causes that could produce it. The model owns the events, gate logic, causal relationships, review records and actions. A diagram displays that argument; it does not establish failure rates or prove that the safeguards work.

## Model and runtime responsibilities

The [Failure Analysis library](../../libraries/failure-analysis/README.md) is an explicit SysML dependency under `libraries/failure-analysis`. It defines events, executable AND/OR gates, review readiness and the `FailureAnalysisViews::ReviewRows` query. The project loader includes its sources with the Blue Dog model, and standalone snapshots retain dependency sources and hashes.

Blue Dog uses the pinned stock OpenSysML runtime identified in [opensysml.json](../../tools/boat_analysis/model/opensysml.json). Native execution evaluates the model logic and tables. The [Python companion](../../tools/failure_analysis) reads public native model facts, validates the supported fault-tree structure and renders Mermaid. Ordinary model views use OpenSysML's renderer. The generic record extension is a separate package in `libraries/opensysml-python-extensions`; it does not own Blue Dog failure logic.

The MCP workspace and runtime revision must match the CLI/client configuration before their results are combined. The [runtime reference](reference/model-runtime.md) explains the native and compiled numerical execution paths.

## Rendering a tree

```sh
uv run python -m tools.failure_analysis.cli tests/tooling/fixtures/failure-analysis/valid.sysml --view PowerSupply::tree
```

The command accepts model source files and an authored view. It validates the native facts before writing Mermaid; `--format json` returns identities and notices with the drawing. An invalid graph exits nonzero. Shared causes retain one identity even when they feed more than one response path.

Failure documents include standard `DocumentQueries::Image` entries with `failure-analysis:` URIs naming portable `FailureAnalysisDiagrams::FaultTreeView` usages. The publisher resolves those entries through the companion. Native document queries supply the failure tables, independently of the diagram vocabulary.

## Supported scope and interpretation

The companion preserves event and causal-connection identities, AND/OR types, native cause/effect roles and executable input bindings. Missing exposed connections produce partial-view notices. It rejects unsupported or ambiguous structures, including cycles, duplicate causal inputs, contradictory gate inputs, unresolved aliases and unsupported inherited/filtered exposures.

This is qualitative analysis. No probability, independence assumption, accepted safeguard or engineering conclusion is inferred from a rendered tree. Review-readiness predicates assess supplied model records; an accepted physical control needs evidence for its installation, operating conditions and failure mechanism. The [verification plan](validation-plan.md) connects these questions to tests and measurements.

## Reproduction and provenance

Install the pinned environment as described in the [contributor guide](reference/authoring.md). Run `uv run python -m tools.failure_analysis` for the project's report and `uv run python -m tools.publishing.build` to render the articles. Publication does not accept mitigation actions or close risk.

Historical runtime acceptance receipts remain in [the stock receipt](../failure-analysis-stock-receipt.json) and [the compatibility receipt](../failure-analysis-migration-acceptance.json). They identify the software and outputs actually checked; they are not current vessel qualification or a prescribed count of model events, actions or tests.
