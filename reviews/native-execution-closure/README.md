# Native execution closure

This review continues the [test separation](../test-separation/README.md).
Its question is whether the retained execution path uses native capabilities
where practical and executes the justified engineering objectives left after
removing duplicate expectations. The current configuration is IC-01; synthetic
tool benchmarks remain software evidence, and physical qualification stays open.

## Completion status

1. Adapter dispositions and changes are recorded below, including the demonstrated
   compiler limitation and retained native type/value boundaries.
2. The [coverage argument](coverage-dispositions.md) accounts for the native
   production inventory. Rig execution, IC-02 appendage execution and energy
   verification links repair identified omissions without copied expectations.
3. **Open:** connected desktop MCP external execution after process refresh.
4. Invocation improvement and the same 112-benchmark comparison are measured;
   navigation/surface profiles identify the remaining cold-process costs.
5. Final integrated acceptance passed after the candidate, links and publication
   encoding corrections: 743 passed, one Windows platform skip, zero failures.
   Separate release checks and their platform limits are recorded below.

This review is in progress. The preceding suite validation does not establish
these five completion claims.

## Native capability probes, 2026-11-28

`python -m reviews.native-execution-closure.probe compiler` retains results in
`build/analysis/native-execution-closure/compiler.json`. The stock pinned
OpenSysML revision is `df402e904b2d227aef4718b908adcf3630241706`.

The compiler refuses a calculation with an input default. A native specialization
that redeclares the inputs is refused because inherited parameter redefinitions
are not compiled. A delegating calculation is also refused because its called
calculation still has a default. Native authoring rejects an empty `set_value`
and does not expose the anonymous FeatureValue relationship as a deletable target.
The current API-JSON projection is therefore retained pending a supported native
compiler/authoring capability; these are measured limits, not assumed ones.
`compiler-defaults.sysml` is a small tooling probe, not an engineering model case.

The connected desktop MCP reports v0.13.0, its process executable reports the
exact pinned commit, and its workspace is this checkout's `models` directory.
Parsing the exact Python snapshot inline gives the same native hash,
`cce49946e5dcb99f11093a8086182aebf4b1728cbeac734fcc74ba2bd5219c77`.
File-based parsing gives a different hash; that representation must not be
substituted for the captured snapshot. A desktop dry run of
`BlueDogRegressionTrafficGeometry::fastCrossing` is refused because the tool is
not registered. The desktop's engine catalog lists no Blue Dog tools, although
its saved configuration names the generated registry. This integration is open.

The fresh MCP protocol probe passed: all ten Blue Dog tool engines are registered
and served, and the external geometry analysis returned an evaluated, holding
objective with the matching snapshot hash. Its receipt is
`build/analysis/native-execution-closure/mcp.json`. Although MCP does not pass the
gRPC external-engine serving option, that restriction does not prevent these
tool engines from running. The earlier source-code concern is resolved by this
end-to-end result; no dependency change is needed for this path. The connected
desktop process still needs refreshing to pick up its saved registry environment.

## Invocation profile and first correction

`python -m reviews.native-execution-closure.probe invocation` measures loading,
snapshot binding, a real native external geometry case, and a warm direct call.
It preserves a cProfile file as well as the JSON timings. Initial observations:

| Measurement | Before | After removing redundant shape discovery |
| --- | ---: | ---: |
| External geometry invocation | 5.915 s | 2.865 s |
| Warm geometry adapter, cProfile total | 4.253 s | 0.306 s |

These are individual observations on the same model and runtime, not a repeated
statistical benchmark or a whole-suite speedup claim. The baseline files have
`-before` suffixes under the output directory.

The pinned runtime's `internal/exec/analysis/tool.go` starts each tool invocation
with `exec.CommandContext`, supplies one stdin request, and calls `cmd.Run()`.
Its tool-engine boundary therefore does not retain a Python worker between
invocations. Immutable native loads can be shared inside an invocation and by
the pytest host, but process-local caches cannot remove the next tool process's
startup and model load. A new resident service would be an additional integration
boundary, not use of an existing native tool-worker cache. That limit is distinct
from the redundant discovery cost removed here.

The scenario-input adapter previously fetched the symbol and all parameter
shapes to reinterpret native outputs. The profile attributed almost four seconds
to this discovery. `RunAnalysis` already checks the case kind and returns scalar,
singleton-vector and empty-vector values distinctly. The adapter now consumes
those outputs directly and converts rational numbers only at the numerical
boundary. A focused software check covers the shape and wrong-kind contract;
existing source-identity guards remain in place.

Preparation passed using the pinned active environment. The focused validation
run `build/test-results/20261128-170741-1qpsqr_e/summary.json` completed all 40
mission-boundary, geometry-boundary and surface-numerics checks in 133.2 seconds.
The first two attempts exposed an incorrectly authored synthetic shape fixture:
generic output features and fixed `[1]` attributes are not variable-length
collections. The final fixture explicitly distinguishes scalar/fixed-one values,
one-element `[*]` collections, empty collections and false. No production model
criterion was changed. The later integrated benchmark and acceptance results
are recorded below.

## Coverage finding

The retained 18 annotated model cases primarily execute structural completeness
queries; one screens the configured hull length. The production analysis
`BlueDogAnalysisAppendages::ic01` already binds the current design and declares
five geometry objectives, but has no annotation selecting it for the model
suite. Its execution belongs in the coverage review, using those existing
objectives without copying their thresholds or expected values. Other configured
production analyses need the same objective-by-objective disposition.

Direct native execution of `BlueDogAnalysisAppendages::ic01` found a failed
objective: `keelAspectMargin = -2.2091217743991365e-12`; the other four margins
are positive. The stored keel span is slightly below 0.2 m. The existing search
predicate `BlueDogAnalysisSizing::NumericalScreens::CoarseFeasible`
permits a numerical tolerance, whereas this geometry
assessment tests exact nonnegative margins. The observed failure is retained in
`build/analysis/native-execution-closure/appendages.json`. Resolve this discrepancy
from the authoritative design and numerical policy before adding the case to
acceptance; do not hide it with a copied expected-failure flag or an invented
epsilon. The coverage gap is now demonstrated, not merely suspected.

## Consistency adapter changes

The architecture audit now reports four native query results in
`models/vehicle/verification/architecture-queries.sysml`. Ownership, candidate
allocation targets, mapping scope and configuration agreement are model-owned
predicates. The former Python assertions freezing the assembly to a particular
configuration identity were removed. Candidate mappings instead check agreement
with the assembly's configuration; changing the design consistently does not
require editing a Python expectation. The existing missing-allocation, wrong-end,
empty-scope and archived-configuration mutation controls remain tooling tests.

`BlueDogConfigurationDocuments::IndependentDesigns` now selects package-owned
design/parameter instances at any namespace depth. `ContextCoverage` evaluates
their configuration-register coverage. Python no longer joins owner identities
and represented subjects to decide that engineering rule.

`BlueDogAnalysisQueries` owns the intended-use inventory and text completeness
checks in `models/vehicle/verification/analysis-queries.sysml`; the publishing
document delegates to it. Missing metadata requires native projected text
filtering: direct feature filtering on unannotated rows raised an unknown-property
error even with tolerance enabled. A bounded negative preflight now reports the
injected nested design and unannotated analysis as false findings, with no other
failures (`build/analysis/native-execution-closure/consistency-preflight.json`).
This preflight is not the integrated test gate.

The verification adapter no longer compares two independently retrieved copies
of the same definition inventory. Native `Plans` and `PlanChecks` both select
`Definitions`; the latter owns method/objective completeness. The adapter keeps
report serialization and rejects empty or unevaluated check results.

| Remaining boundary | Disposition and evidence |
| --- | --- |
| Requirement, safety and decision audits | Retain native query/analysis invocation and report serialization. The inspected verdict paths consume native Boolean cells or analysis verdicts; counts and missing-evidence lists describe results rather than determine engineering acceptance. |
| Runtime load cache and exact snapshots | Retain immutable parsed-model reuse and native hashes. No custom parser or relationship traversal is introduced. |
| Runtime scalar/enum/rational conversion | Retain explicit application boundaries over native collection-valued action/calculation replies and exact rational/enum values; they do not calculate engineering equations. Native analysis output attributes can be consumed directly, as the scenario-input correction demonstrates. The candidate receipt also shows native scalar Boolean return features arriving as one-element collections. Navigation's only input-type caller retains native subject/type discovery and caches its immutable result; its measured cold cost is reported below. |
| External-tool registry and snapshot validation | Retain process integration and rejection of stale or different prepared inputs. Native execution supplies the scenario and objective verdict. |
| Compiler default-input projection | Retain the narrowly scoped workaround, supported by the failed native alternatives recorded above. |
| Navigation input typing and evaluation | Native input types and analysis execution are used. The namespace-derived subject binding has been removed: the five native analyses now own their default context binding. A bounded preflight confirmed the default and explicit subject give the same native Policy outputs; the integrated navigation checks passed in the final gate. |

Preparation passed (`build/analysis/native-execution-closure/prepare-consistency.log`).
The integrated focused run completed **41 checks in 251.6 seconds**, with no
failures or skips: model consistency, architecture mutations, configuration
mutations, analysis-use/provenance checks and verification-plan mutations.
The retained JUnit timings and summary are under
`build/test-results/20261128-173538-61gcwd8p/`.

The coverage review, benchmark profile and final acceptance results are recorded
in their respective sections. `coverage.py` records native use annotations,
production case metamodel properties and requirement links supporting the
coverage dispositions. No test total closes those items by itself.

The existing pre-change 112-benchmark run took 990.85 seconds
(`build/test-results/20261128-160046-lxqxal73/summary.json`); its JUnit file retains
per-case timings. This baseline can be reused rather than rerunning unchanged
old code. The later integrated comparison must disclose its changed source hash.

The 112 benchmarks in the acceptance run
`build/test-results/20261128-174834-7kblcez3/` passed in **825.60 seconds**, saving
165.25 seconds (16.68%) in this observation. Their identities match the baseline
exactly; none were added or removed from the comparison. `timings.py` retains
every per-case comparison, both model/runtime identities and the changed source
and driver paths in `build/analysis/native-execution-closure/benchmark-timings-first.json`.
Six drivers and eight model documents changed. Some individual cases became
slower, so the aggregate improvement is not a claim of a uniform speedup or a
controlled estimate of one edit's effect.

The full acceptance invocation completed all 86 modules / 743 selected tests in
3129.68 seconds: 741 passed, one failed, one skipped. The failure
was a Windows text-decoding error in the rendered-link check; the site itself
built. The skip is the POSIX process-group termination regression, which cannot
exercise that platform contract on Windows. That checker now reads its declared
UTF-8 HTML explicitly. Its unrelated
fixed expectation of six requirement articles was also removed; actual index
links are still checked against the available articles. The failed receipt is
preserved and does not count as a passed gate. All three documentation checks
then passed in 1.13 seconds using the same run's verified site, without rebuilding
it (`documentation-recheck.xml`). The subsequent integrated gate passed as
recorded in the final release results below.

The authorized IC-02 candidate now references IC-01's unchanged dimensions and
uses a nominal 0.2 m keel span. Native specialization cannot override IC-01's
fixed `=` bindings; the initial preflight correctly rejected that approach.
The separate design therefore binds its unchanged properties to IC-01 through
native references, without copying their numerical values. `candidate.py`
records both production assessment results: IC-01 remains false and IC-02 true.
IC-01's source SHA-256 remains
`47e6fe3c0724065b28d115f1d1f4d7f05f42c01ba34739c3d73d7306b5a7c8d2`.
IC-02 is at the nominal aspect-ratio boundary, not a manufacturing-margin claim.
Its native case annotation selects the existing production objective. Existing
integration/campaign configurations and historical evidence still identify IC-01.

The navigation/surface profile (`probe workloads`, `workloads.json` and four
cProfile receipts) separates first-call initialization from warm calls with fresh
simulation state. Navigation result memoization was cleared before both trials.
Native model loading took 1.002 s and snapshot binding 0.017 s. The navigation
external case took 24.534 s; its direct first/warm calls took 10.886/0.324 s.
Cold input-type discovery accounted for 10.39 s, including 7.03 s of native
metamodel-property RPC time. Surface external execution took 18.628 s, with
direct first/warm calls of 4.723/0.599 s; the first call included native compiled
kernel loading/preparation. Warm calls still validate the exact snapshots.
These direct fixtures are representative constituent workloads, not the same
number of invocations as the enclosing multi-performance cases, so subtracting
their times would not isolate process overhead. Profiles measure Python wall
time including RPC waits, not native server CPU time. Immutable context caching
already removes most repeated setup inside a process; no resident-worker service
was added to bypass the pinned runtime's one-process-per-tool contract.

## Production objective inventory

The native inventory separates 112 production analyses (39 definitions and 73
usages) from the regression/adapter fixtures. This is a different population
from the 112 external benchmarks. The `objectiveRequirement` metamodel property
is supported for all inspected cases and identifies inherited objectives without
reconstructing them in Python. Raw property results, intended-use annotations and
requirement-coverage links are retained in `coverage-inventory.json` under the
review's build output directory.

The three current rig contenders already declare a criterion-consistency
objective through `TradeAssessment`. `BlueDogCurrentExecution` now annotates
those configured analyses for model execution, adding no copied criterion values
or expected rig decisions. Native preflight executed all three objectives. Their
success means criterion/evidence-vector consistency, not that any rig is qualified.
The configured accounting objective is already executed by the configuration
audit. The appendage objective has the unresolved failure described above.

Other objective-bearing usages in the inventory include nested calculations in
unbound verification definitions and explicit illustrative sailing/reliability
examples. They must not be relabeled current IC-01 validation. Analysis definitions
that require a subject likewise need an identified engineering configuration;
adding an arbitrary binding merely to increase a test count is not coverage.
The [coverage dispositions](coverage-dispositions.md) account for every category
in this inventory and distinguish configured objectives, unbound definitions,
input/report analyses, illustrations and historical evidence. The native
requirement table identifies seven missing direct verification links, all in
future scope. Two already have explicit criteria evaluated by the sustained
energy verification; their direct links and the authorized appendage candidate
are now implemented and confirmed in the refreshed inventory.

Applicable V&V checklist concerns are V01/V02/V05/V16 for the meaning and coverage
of objectives, V09–V11 for execution/provenance, V14 for diagnosed failures, and
V17 for missing or mismatched inputs. No physical evidence is created by this work.

## Release checks for the revised snapshot

Preparation passed (`prepare-ic02.log`). The refreshed native inventory contains
113 production analyses, including the new IC-02 usage, and confirms its model
case selection and both energy verification links. The only five requirements
without direct verification links are the future scopes discussed in the coverage
dispositions. The existing current configuration remains IC-01.

All ten non-deployment artifact-generation commands from `model-pages.yml`
completed (`release-generate.json`). An initial invocation correctly refused the
stale pre-IC-02 compiled inputs; generation proceeded only after preparation.
Windows exposed UTF-8/LF normalization defects in five SVG generators. Explicit
encoding and LF output fix the corrupted punctuation and cross-platform line
endings. Their focused rerun (`release-text-figures.json`) reproduces every
original checked projection hash. The two satellite SVGs initially differed
only in embedded lossless PNG encoding: decoded RGBA dimensions and pixel hashes
match exactly (`artifact-platform.json`). Their original bytes were restored
after also comparing the non-image SVG content. Windows byte generation is not
claimed equivalent to Linux PNG compression; the Linux CI diff gate remains
authoritative for that platform.

The evidence check verified all **2,262 archived source hashes**. The initial
package invocation omitted `OPENSYSML_BINARY`, causing 32 native-test skips; it
does not count as native validation. With the exact pinned compiler selected,
the complete package run passed **54 tests**, with one Windows symbolic-link
privilege skip, in 123.17 seconds (`packages-native.xml`).

Both runtime wheels were built and installed with the pinned OpenSysML client
into a fresh Python 3.12 environment. `module-paths.txt` under the recorded
`installed-thermal-path.txt` location proves all three packages import from its
site-packages. The independent thermal project passed **four tests in 8.24 s**
(`thermal-independent.xml`). A first attempt under the long OneDrive review
directory exceeded GCC's Windows dependency-file path limit; its failure log is
retained there. The successful project uses the short external cache directory
recorded in `thermal-project-path.txt`; the user's checkout was not moved.

Ruff 0.17.6 formatting and lint checks passed for all 149 maintained tool/review
Python files. The four-case seeded campaign completed in 117.41 seconds, with
all four simulations reporting qualified completion through ordered gates
without intervention (`release-campaign.json`). These are virtual simulation
outcomes, not physical challenge qualification. Final integrated project
acceptance passed. Nothing has been deployed or submitted upstream.

The final invocation is `build/test-results/20261128-190449-la6tedfo`, selecting
744 tests in 86 modules. It completed in **3019.207 seconds (50.32 minutes)**:
**743 passed, one skipped, zero failures or errors**, with
`selectionComplete = true` and one completed publication build. The skip is the
POSIX process-group termination check on Windows. All 39 model checks passed,
including the 22 native case executions and the new IC-02 objective. The JUnit
model hash is `a9565c11377200c75ce752cf9a8aa10f59fc9af34fcdf868068933c3132f5576`,
matching both the candidate receipt and the refreshed coverage inventory; its
runtime revision matches the pin. IC-01's source hash remains unchanged.
The integrated publication build and all three documentation checks also passed
(205.294 s for their module), including the corrected UTF-8 link checker.
Its 112 external benchmarks have now passed in **861.936 seconds**, 128.914 s
(13.01%) below the original 990.85 s baseline. The earlier post-change observation
was 825.60 s; both observations are retained rather than choosing only the faster
one. `benchmark-timings.json` now compares the baseline with the final snapshot;
`benchmark-timings-first.json` preserves the first comparison. Case identities
remain unchanged. This is observed improvement with run-to-run variation, not
a statistical estimate of a uniform speedup.
The regenerated wave PNGs also match their committed RGBA pixels exactly despite
different compressed bytes (`wave-artifact-platform.json`); their current
generated bytes are included in this final run's publication input identity.

A fresh connected-desktop check after the candidate edits reports the correct
200-document workspace and v0.13.0 but still no Blue Dog external-tool engines.
The saved registry and fresh standalone MCP probe are not a substitute for that
missing connected execution. Acceptance is now finished; a full desktop process
refresh can proceed without interrupting a check. `desktop-request-context.json`
records the exact 203-source prepared snapshot and its pinned runtime revision.
It is explicitly a request context, not an execution receipt. Connected external
execution is the only remaining completion item.
