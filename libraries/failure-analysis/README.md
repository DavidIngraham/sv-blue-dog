# Failure Analysis 0.1.0

An explicit SysML library project, independent of compiler registration:

- `FailureAnalysis.sysml`: qualitative events, executable AND/OR gates and failure reviews.
- `ReviewRows.sysml`: the independent `FailureAnalysisViews::ReviewRows` document query.
- `FailureViews.sysml`: view vocabulary whose scope is rendered by the companion.

The model and query originate at DavidIngraham/OpenSysML-Extensions-Library
`38097bbc0198767590c58f89796a436678319924` (Apache-2.0). The executable
FailureAnalysis file is unchanged. The query has no renderer import. This
project is versioned with Blue Dog; it is not an official Open-MBEE release.

`.meta.json` records every unit checksum and namespace. The loader verifies
these before supplying files to native parsing. `tools.failure_analysis.library.archive`
builds a deterministic KerML project archive. Stock OpenSysML v0.13.0 accepts
both the explicit source files and that archive alongside the eight model inputs.

A view declares exposure and identity. It does not register an executable
renderer. The companion uses native public facts and rejects ambiguous or
unsupported causal structures; it does not parse SysML or infer probabilities,
independence, accepted safeguards or missing connections.

`DocumentQueries` is supplied by the pinned stock v0.13.0 runtime. Its explicit
project dependency uses `urn:opensysml:library:DocumentQueries:v0.13.0`; this is a
runtime capability identifier, not a download URL. The application installer
provides that dependency.
