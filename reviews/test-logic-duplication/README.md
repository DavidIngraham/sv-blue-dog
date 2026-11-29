# Test logic duplication audit and migration plan

27 November 2026. Audited Blue Dog revision `fed3dfe934e40aabf6e0f75f087990619a686a0b`.

## Recommendation

Reduce the copied inventories, text decoding, configuration formulas and repeated
test setup first. Keep independent numerical checks, explicit policy examples,
mutation controls and Python integration tests. The existing pinned OpenSysML
release supports most of this work; a dependency upgrade is not a prerequisite.

The engineering question is whether tests can exercise the authoritative model
without maintaining another implementation of its rules, while still detecting
wrong equations, missing observations, incorrect bindings and unsafe behavior.
The configuration is the current checkout, its eight model documents, the three
verified FailureAnalysis library units, and OpenSysML v0.13.0. This audit establishes
software migration options, not vessel feasibility or physical qualification.

There is real duplication, but it is not uniform. Many apparently hand-built tests
already execute native SysML and specify a small, independent expected outcome.
Replacing those expectations with the output of the same calculation would remove
their ability to find a modeling error.

## Scope and evidence

- Inventoried **89 test modules, 636 test functions and 8,654 lines** across `tests/`,
  package tests, the navigation experiment and the thermal example. These are
  source counts, not parameter-expanded pytest results. The application testpaths
  contain 84 modules; the other five are package/example modules.
- The [complete per-module disposition](inventory.md) and [machine-readable
  census](inventory.json) cover every module. Review depth was risk-directed:
  detailed comparisons concentrated on copied formulas, semantic inventories,
  native wrappers and the production helpers those tests exercise. File-level
  triage is not a claim that every assertion received an independent engineering review.
- Inspected the shared fixtures, `atomic_requirements.json`, native edit and
  diagnostic helpers, model audit drivers, study runner, runtime adapters,
  publication relationship adapter, failure-tree companion and authoritative
  declarations associated with the findings below.
- Source indicators identify 22 modules calling the CLI helpers directly and
  nine using the selected regex APIs. These counts include legitimate CLI and
  presentation tests; they are not counts of defective tests.
- Researched the **pinned** Python client, protobuf RPC definitions, CLI manual,
  query library documentation and examples. Ran 20 API probes with explicit
  outcome assertions. [Validation receipt](validation.json) records their scope,
  runtime and source fingerprints. The reproducible driver is [probe_api.py](probe_api.py).

The connected MCP server indexes this checkout's `models` directory but reports
`develop-62b904178`, not the pinned `df402e904b2d227aef4718b908adcf3630241706`.
It was used only to establish this mismatch. Windows lacks the stock toolchain
bootstrap. Probes used the existing WSL stock executable and Python environment
in `/home/david/repos/sv-blue-dog-gorge-challenge`, reading **this Windows checkout's
sources** inline. The executable reports the exact pin and Go 1.27.4. Its cached
archive matches the pin's SHA-256; all 38 installed client Python files match that
archive. No other checkout's boat model was substituted.

The current model parsed with seven existing inherited-member warnings. Probes
are not a full regression run, performance benchmark or completed acceptance
gate. The baseline audit changed no production model, test module, dependency pin
or published article. The implementation below is measured separately.

## Findings

### F1 — A second requirement inventory is maintained in tests

[`tests/atomic_requirements.json`](../../tests/atomic_requirements.json) contains
1,321 lines: 134 leaves, 67 aggregate derivations, five predicate moves and 25
shared contexts. [`test_requirements.py`](../../tests/test_requirements.py) adds
separate ID sets and compares the rendered graph with that manifest. Several
audit tests also freeze whole-project totals: 257 requirements, 100 verification
definitions, 80 allocation/procedure rows and other counts.

This is principally duplicated model structure, not duplicated physics. A valid
model change requires edits in several inventories. Counts can also remain equal
when one intended member is replaced by an unintended one.

**Change:** use native queries for complete inventories, exact qualified
identities and relationship kinds. Compare native inventories with the registered
or rendered projection being tested. Keep a small set of deliberately selected
engineering obligations and forbidden relationships as independent sentinels;
retain missing-link and newly-added-element mutation controls. Remove the JSON
manifest only after every consumer is replaced. Exact counts remain appropriate
for a fixed synthetic fixture or an immutable historical record.

Existing `BlueDogAudit::Coverage`, `Derivations` and `Impact` are a starting point.
The live probe returned **264 coverage rows: 257 RequirementUsage and seven
SatisfyRequirementUsage**, plus 67 derivations. Preserve the exact-kind filter;
`WhereType` includes conforming subtypes. Also avoid comparing two projections
that omit the same elements: inventory discovery and projection completeness need
distinct paths plus an injected new/missing element.

### F2 — Semantic assertions are coupled to presentation parsing

`published_model()` in `test_requirements.py` reconstructs derivation/refinement
edges from DOT regex matches and drops namespace prefixes. `test_wind_sensing.py`
rebuilds ancestry from DOT/Markdown. `test_relationship_semantics.py` uses rendered
tables to decide refinement versus dependency. This makes typography and label
elision part of an engineering semantics check and introduces identity ambiguity.

**Change:** query relationships and metadata with native `run_document_query`,
`Symbol.property`, or `render_view(...).nodes/edges`. Use `RelatedElements` for
native traversals. Keep presentation-specific tests that verify the actual
published diagram/table, using native identities as their expected projection.
Do not delete link, rendering, compact-label, accessibility or missing-node checks.

The same issue appears in `tools/publishing/relationships.py::basis_links`, which
reads a rendered relationship table. Feed it typed dependency rows instead. The
adapter that adds omitted plain dependencies may still be needed: verify the
pinned renderer's actual behavior before removing that workaround.

### F3 — Native execution is wrapped in repeated source generation and display decoding

Energy, reliability, sailing, recovery and several smaller modules construct a
temporary package, launch `sysml`, find `checks[0]`, unwrap brackets and parse a
display value. Examples include `test_energy.py::numbers`,
`test_sailing_performance.py::number`, repeated `check_values`,
`tests/native_cases.py::scalar_display`, and `runtime.py::native_value` consumers.

The model already owns the calculations. This duplication is transport and value
handling, not a reason to rewrite the calculations again. Quantity strings,
rationals, enum literals and scalar-versus-sequence cardinality are unnecessarily
fragile here. `native_cases.native()` also extracts and writes every Markdown view
on every call, even for calls that only need calculation results.

**Change:** use the existing `load_model()` and public typed methods. Call
`run_analysis(case, subject=...)`, `calc(name, arguments=...)`, `eval`, and native
verification directly. Reuse the current scalar normalization boundary where
needed; do not unwrap every singleton collection indiscriminately. Keep raw native
verdicts and diagnostics available to assertions. Separate publication sources
from ordinary model fixtures. Keep a small, explicit CLI parity/exit-code suite.

A case definition's ordinary subject attributes cannot be overridden by supplying
arbitrary analysis arguments. Use declared `in` parameters, a small specializing
fixture, or an isolated native edit. This prevents a superficially simpler harness
from silently changing the test's subject or assumptions.

### F4 — Configuration audit strings repeat model-owned bindings

[`configuration_audit.py::owner_bindings`](../../tools/boat_analysis/model/configuration_audit.py)
contains eleven hand-maintained feature/expression pairs. For example it repeats
the main-bank Wh-to-J conversion and departure-energy expression already declared
on `BlueDog::Configurations::Management::ic01::mainStorage` (model lines
10151–10152). Asking `m.eval` to evaluate the copied expression keeps one evaluator,
but still maintains the equation in two places.

**Change:** distinguish the requirement to bind to the correct owner from the
equation calculating that owner's value. Express enduring configuration contracts
in SysML and inspect resolved owner/binding identities natively. Reuse the native
accounting analysis for numerical criteria. Retain perturbation tests showing
that changing the main bank changes only its accounts, and that substitution of
an archived design or double-counted bank is rejected. Do not replace this check
with a comparison of a feature to itself.

Other audit drivers contain project conventions in Python, such as required
metadata, allowed mapping targets and planned configuration identities. These are
not all reimplementations of existing SysML rules. Migrate them only after deciding
which are durable model policies, which are report-integrity checks, and which
are merely incidental expectations of today's inventory.

### F5 — Current evidence checks repeat native screening policy

`test_current_sizing.py::test_current_replay_has_all_scenarios_and_native_reviews_match_evidence`
recomputes `operatingScreensPass` with Python Boolean/minimum tests and `-1e-4`
thresholds. The native `BlueDog::Analyses::Sizing::Evidence::Scenario`
already defines that predicate over the operating, structural and accepted route
margins (model lines 8967–8970). The Python expectation additionally fixes a
`westerlyRoute[:3]` selection.

**Change:** split evidence-projection integrity from criterion correctness.
Verify raw observations, selected route scope, configuration and fingerprints
against the retained record; evaluate the identified native review for the
criterion. Test the criterion separately with small explicit boundary cases and
a mutation control. Historical results keep their original criterion/configuration;
never re-sign their old hashes against current policy.

`coarseFeasible` recomputation in the same module is a separate solver-contract
check involving Python-owned convergence policy. Inventory its actual owner
before moving it: not every tolerance belongs in SysML. Do not delete independent
reduction checks of archived aerodynamic coefficients or incomplete recovery samples.

### F6 — A Boolean expected-result expression mirrors its requirement

`test_executable_requirements.py::test_challenge_motor_invariant` computes
`not motor or (known and not qualifying)`, identical to
`BlueDog::Requirements::MotorQualificationInvariant` (model line 2569).

**Change:** retain the eight-case truth table, but make the expected outcomes
explicit, with scenario labels explaining the policy. For broader combinations,
check the native controller against this independent native requirement instead
of creating a second Python predicate. Keep a few owner-policy regression
examples so a coordinated mistake in controller and requirement remains detectable.
Do not generate expected outcomes by calling the requirement under test.

The shared acceptance wrappers are **not copied constraints**. They specialize
the production requirements and expose observation attributes as `in` parameters.
Probes confirmed that direct arguments to the ordinary production attributes
return an unknown-parameter error, while the wrapper preserves pass, missing,
fail and repeat-pass outcomes. Keep these wrappers unless the production interface
is deliberately redesigned; their deletion is not a prerequisite for this plan.

### F7 — Numerical oracles need explicit roles, not blanket deletion

Retain `test_hydrostatics.py::oracle`: it uses SciPy convex-hull decomposition to
challenge the native wet-tetrahedron calculation. Retain finite-section analytic
solutions, geometry invariance, oscillator limits, current compensation,
quadrature/time refinement and compiled/interpreted parity. These address
different failure mechanisms and cannot be replaced by calling the same native
calculation twice.

`test_hull_resistance.py` identifies an external equation/table row, which is useful
independent substitution evidence. Similar formulas in surface/wave/sailing/SRR
tests should be reviewed individually. Keep a small, documented benchmark per
equation family with its source, units, tolerance and valid domain; eliminate
multiple incidental re-derivations after that coverage exists.

The energy test's long correction expressions and SRR acquisition arrays are
especially expensive to maintain as configurations evolve. Give them a fixed,
named synthetic benchmark or derive their fixture inputs from an identified
configuration. Never obtain the expected answer from the same model calculation.
Historical fixture values are legitimate when explicitly historical.

The FailureAnalysis companion is another deliberate boundary: its shared graph
validator/rendering code consumes native property facts and supports the portable
library's view contract. This audit did not establish a stock API that replaces
that entire contract. Retain its malformed-tree, alias, shared-cause and missing
fact tests; do not remove them merely because `self_check` exists.

### F8 — Source-string edits and source scraping should use native facts where possible

Some mutations use broad `str.replace` in mission, configuration and trade tests;
`test_weather.py` splits generated SysML source to read projected attributes.
Most of the repository already has a better pattern in `tests/native_edits.py`.

**Change:** use `set_value`, `delete`, metadata edits and returned document
snapshots for semantic mutations, and instantiate/query the projection for value
checks. Keep literal source assertions only when exact generated notation is the
contract. A deliberate malformed-source/parser test still needs raw text. Where
the native editor cannot express a required mutation, keep a single-site,
count-checked substitution and reparse it; do not write a parser in the helper.

### F9 — Run recording can use the native RPC; transport simplification needs a pilot

`runtime.py::record_analyses` already emits native AnalysisRecords, but constructs
REPL command strings and validates the saved snapshot with additional discovery.
The pin has `Model.record_run`, returning native results, record identities,
documents, skipped rows and reasons. A probe recorded and reloaded a native record.

**Change:** pilot the RPC as a replacement for command-string orchestration,
keeping existing source/driver/runtime fingerprints and atomic output handling.
Do not create another result schema or assume `Recording.content` holds the full
model: the probe returned an empty `content` and a new `ProbeRecords.sysml` in
`documents`. Original sources must be retained/merged correctly. Prove multi-file,
multiple-case, failed-objective and partial-record behavior before replacing the
existing recorder. Its prior roundtrip-fidelity workaround remains until then.

### F10 — Broad failure checks can conceal the wrong failure

Some tests accept any nonzero exit, `except Exception`, or any unevaluated result.
For example the trade missing-metric test returns on any exception. The acceptance
fixture collapses native error details into `(2, 'unevaluated')`.

**Change:** retain the native result and assert the expected error class/reason or
criterion identity when the test is about a particular failure. A missing runtime,
unknown symbol or malformed request must not count as a successful missing-evidence
test. Native `Verdict.error`, `evaluated`, `holds`, verification outcomes and partial
`AnalysisRunError` results provide the distinction. Keep useful convenience
assertions thin; do not introduce a parallel verdict vocabulary.

## Pinned API research and fit

These recommendations are based on commit `df402e904`, not the moving website or
the connected MCP tool list. Primary references:
[verification](https://github.com/Open-MBEE/OpenSysML/blob/df402e904b2d227aef4718b908adcf3630241706/docs/clients/python/verification.md),
[queries](https://github.com/Open-MBEE/OpenSysML/blob/df402e904b2d227aef4718b908adcf3630241706/docs/clients/python/queries.md),
[values and behavior](https://github.com/Open-MBEE/OpenSysML/blob/df402e904b2d227aef4718b908adcf3630241706/docs/clients/python/instances.md),
[editing](https://github.com/Open-MBEE/OpenSysML/blob/df402e904b2d227aef4718b908adcf3630241706/docs/clients/python/editing-and-saving.md),
[Python implementation](https://github.com/Open-MBEE/OpenSysML/blob/df402e904b2d227aef4718b908adcf3630241706/client/python/opensysml/model.py),
[wire contract](https://github.com/Open-MBEE/OpenSysML/blob/df402e904b2d227aef4718b908adcf3630241706/api/proto/sysml.proto),
[reflective rule authoring](https://github.com/Open-MBEE/OpenSysML/blob/df402e904b2d227aef4718b908adcf3630241706/docs/reference/cli.md#writing-self-check-rules).

| API | Appropriate use in Blue Dog | Limit or migration condition |
| --- | --- | --- |
| `parse_sources`, `load_model` | One content-addressed snapshot per model/fixture scope | Preserve isolated mutations and complete dependency sources; bounded server cache can evict models. |
| `query(scope, select, where)` | Discover elements by native kind, owner, typing and specialization | Standard query has no transitive traversal; do not invent one in Python. |
| `run_document_query`, inline query, `RelatedElements` | Coverage, allocations, traces, filtered registers | Preserve native qualified identities, empty/unsupported distinctions and subtype behavior. |
| `Symbol.members(inherited=True)`, `attribute_facts`, `type_facts`, `property`, `annotating_metadata` | Input discovery, inherited constraints, types and external annotations | Parameter names/directions do not define engineering meaning; unsupported properties must remain errors/unknowns. |
| `instantiate`, `eval` | Configuration values and projection checks | Read defaults from the identified subject; no fallback to an archive or unset value. |
| `calc(symbol, arguments=...)` | Pure native calculations | This pinned high-level method accepts positional arguments, not arbitrary named calculation inputs. Use native parameter discovery for thin ordering adapters. |
| `run_analysis(subject=..., named_arguments=...)` | Analysis and verification cases; native trade evaluations | Preserve outputs, objective verdicts, verification verdicts, partial errors and standing separately. No `run_verification` convenience method is needed. |
| `verify_requirement`, `verify_constraint` | Direct parameterized native criteria and object-bound checks | Named arguments bind `in` parameters only. Solver questions have different binding/support limits. |
| `verify_satisfaction`, `validate_instance` | Declared satisfaction assertions and concrete object assertions | Empty satisfaction sets can make `satisfied()` vacuously true. Whole-object validation does not invent missing assertions or evaluate every standalone constraint. |
| `edit().apply()` | Isolated parameter/configuration/link mutations | Multi-document edits return document identities; support for a specific edit must be established. |
| `execute_action/state`, traces, `explore_*` | Behavior examples and possible schedule outcomes | Fresh calls do not automatically model Python adapter persistence; cross-call latches and simulator event ordering still need integration tests. |
| `check_action`, `check_state_machine` | Bounded invariant and schedule-sensitivity checks | Needs modeled properties and meaningful bounds. No-bound-hit is not physical validation; symbolic checks require supported constructs and a solver. |
| `self_check(packages=[...])` | Reusable reflective modeling rules replacing selected Python structural policy | Native language constraints do not know Blue Dog's policy automatically. Inspect unevaluated/skipped rules, not just exit status. |
| `run_sweep`, `run_runs` | Native parameter grids and model-owned repeated simulations | Not a replacement for SciPy optimization, geometry, quadrature, or the compiled batch ABI. Preserve failure rows and sample scope. |
| `record_run` | Native AnalysisRecords and returned record identities | Merge returned documents with source snapshots; verify partial/multi-case semantics before adopting. |
| `compare_results` | Comparing configurations/actions described by an external-tool results sidecar | Not a generic equality API for arbitrary archived Blue Dog JSON. Integration remains unproven here. |
| `render_view`, `export_graphs`, `render_document` | Typed view identities, lowered control graphs, publication rendering | Lowered graph order alone does not establish runtime safety; keep behavioral checks and narrow output tests. |

Live probes confirmed typed energy outputs, requirement isolation, inherited
members, native query inventories, planned inconclusive verification, source
edits, run recording/readback and the above capability advertisement. A tiny
whole-object validation passed. A bounded action check explored two states with
no bound hit; it was an API smoke test with no Blue Dog safety property, not a
mission proof. Built-in reflective checking made 174 checks over 17 elements;
a custom documentation rule correctly produced one violation.

The engine list reports `run`, `check`, `explore`, `smt`, `solve` and `sweep` ready;
Z3 was found in this WSL environment. FMI was unavailable. Solver readiness is
not a successful proof of Blue Dog behavior. Full Blue Dog reflective checking,
symbolic behavior coverage, arbitrary archived-result comparison and multi-case
RPC recording remain unproven.

Two useful API traps were directly tested: `property('objective')` on a verification
definition is unsupported, whereas `subjectParameter` on an analysis definition
is supported. Use the existing native verification queries or the correct
metamodel properties; do not turn an unsupported answer into an empty objective.
Also, planned verification returned an objective that held alongside an
**inconclusive verification verdict**. Checking only objective `holds` would lose
the engineering distinction.

## Implementation plan

Implement as small, reviewable changes with this order. The first three phases
provide the largest immediate benefit; later pilots should earn their adoption.

| Phase | Concrete work | Completion evidence |
| --- | --- | --- |
| 0. Establish execution identity | Bootstrap Windows when needed, or explicitly use the matching WSL runtime over current snapshots. Require relevant capabilities and retain actual version/source identity. | Runtime/client pin checks; source fingerprints; no mismatched MCP results. |
| 1. Replace display decoding | Start with energy and reliability, then sailing/recovery and the remaining CLI-heavy modules. Reuse `runtime.load_model`, typed results, isolated edits, and shared fixtures. Separate publication source loading. | Same scenario/negative-control coverage; pass/fail/inconclusive/error and units preserved; retained CLI parity cases; no duplicate number parsers in migrated modules. |
| 2. Replace duplicated inventories | Migrate requirements/relationship/wind semantic checks to native queries; make rendering checks compare to their native projection; retire `atomic_requirements.json` consumers. Replace incidental project counts with coverage conditions. | Added nested elements are discovered; missing objectives/links fail; namespace collisions remain distinguishable; targeted rendered-page checks pass. |
| 3. Consolidate policy ownership | Address F4/F5/F6. Move durable audit rules into the appropriate model contracts or a native reflective rule package; keep report validation in Python. Make the motor truth table explicit. Keep acceptance wrappers. | Every removed predicate has a named owner and a retained independent boundary/mutation check; wrong configuration and missing evidence still fail for the intended reason. |
| 4. Pilot behavior exploration | Select recovery permission/durable authorization as a bounded native behavior pilot. Bind existing requirements to outputs/state; keep Python event/latch tests. | Report property, domain, bounds and witness replay. Preserve simultaneous faults, missing observations, reset/persistence and interrupted action cases. Do not remove integration tests on a small smoke-test result. |
| 5. Simplify records and remaining adapters | Pilot `record_run`; reduce supported source substitutions; consolidate parameter discovery; review individual numerical benchmark roles. | Multi-file and partial-record readback; unchanged historical evidence; exact type/error handling; no second result model. |

For phase 1, use a shared immutable native model fixture and per-test inputs. Do
not build a new generic test framework or copy the study runner. The existing
declarative study runner already handles native analysis selection and provenance;
reuse it for study execution where appropriate, not as the oracle for tests of
that same runner. Test data may state the subject, native case, supplied values
and explicit expected observation; it should not contain executable business rules.

For phase 3, trace substantive changes through their actual engineering owners:

| Concern | Affected model/evidence |
| --- | --- |
| Motor permission | `GorgeChallenge` qualification, `BlueDog::Requirements::MotorQualificationInvariant`, `Behavior::Contracts::RecoveryActuationGate`, recovery scenario and logical/physical recovery allocation |
| Resource bindings | `Configurations::IC01`, `Configurations::Management`, physical `ic01`, native accounting review and its installation/evidence gaps |
| Numerical screens | `Analyses::Sizing::Evidence::Scenario`, identified recorded configuration/margins, native review, separate acceptance disposition |
| Structural coverage | Native requirement/verification/scenario/allocation relationships and existing OOSEM audit queries |

Do not manufacture new links merely to fill these layers. Keep owner-approved
mission rules unchanged. If implementation changes the coverage, applicability or
interpretation of evidence, update `docs/current-assessment.md` and affected method
articles with the actual remaining gap. This audit alone changes no engineering
coverage and therefore does not revise the project maturity claims.

## Validation and stopping criteria for implementation

1. Record which old assertions each change preserves or replaces. Keep failure
   examples for missing inputs, incorrect units/types, wrong subject, stale data,
   unexpected native errors and false/undecided criteria.
2. After model/runtime/dependency changes run `uv run python -m tools.boat_analysis.cli prepare`,
   then focused checks through `tools.testing`. Test shared-fixture interleaving
   and native CLI parity. Do not run the full acceptance suite for each edit.
3. For semantics/publication separation, run the affected model checks and the
   shared publication suite serially; inspect changed rendered pages and links.
   Run the publishing build before publishing. CI is the full acceptance gate.
4. If investigating speed, retain JUnit and `--durations=30`; compare the same
   revision/environment and separate model loads, native calls and rendering.
   No speedup is claimed from this audit and no parallel workers are proposed.
5. Completion means duplicated policy/transport code is removed **and** the old
   meaningful negative controls still detect the intended faults. Fewer lines or
   a green aggregate result alone is insufficient.

Keep numerical implementation verification, model validation, planned physical
verification and accepted physical evidence separate throughout. This follows
the applied skill checks A07/A11/A16/A17 and V05/V10/V11/V16/V17 without imposing
new project acceptance rules.

## Implementation status — 2026-11-27

The migration and conditional API pilots are complete against the audit baseline
`fed3dfe934e40aabf6e0f75f087990619a686a0b`. The original inventory and validation
receipt remain the pre-change audit; they are not current-tree test receipts.

- The private Python service now checks its executable's full pinned commit and
  release, and the Python client's release, before connecting. The mismatched
  desktop MCP has not supplied validation results.
- Energy, reliability, sailing and recovery regressions use native values and
  verdicts. Missing timelines and arithmetic-domain failures have explicit
  `AnalysisRunError` expectations. Independent numerical examples remain.
  Selected CLI parity checks retain explicit CLI instantiation.
- The copied requirement manifest is removed. Native document queries supply
  IDs, derivations, refinements, deferred scope and dependency endpoints.
  Counts, independent policy examples and rendered-output comparisons remain.
  Plain-dependency publication consumes qualified native endpoints directly.
- IC-01 ownership contracts now live under
  `BlueDog::Configurations::Management::OwnershipConstraints`; the Python audit
  evaluates them. Each of the eleven bindings has a detached-account negative
  control. Sizing projection checks compare raw recorded inputs, while separate
  native boundary cases exercise screening tolerance and evidence disposition.
- The recorder uses `record_run`, merges original and returned documents, reloads
  the complete snapshot, checks selected native record identities and retains
  atomic replacement and provenance. The executable fingerprint now names the
  actual `sysml-grpc` service. Multifile, failed-objective, repeated-case and
  partial-batch preservation checks have passed.
- Native edits replace ordinary configuration/trade source substitutions.
  A conditional-expression mutation remains a count-checked single-site control.
  Weather projection assertions read native instances. Anonymous trade-subject
  pools still require count-checked text edits: this pin reports their identity
  but cannot target the property with its editor. Existing native parameter
  discovery and scalar normalization remain centralized in `runtime.py`.
- The behavior pilot is complete, but does not justify replacing execution or
  persistence tests. With depth 8, 32 states and a 5-second timeout, the native
  checker evaluates the bound requirement before `motorEnable` exists (one state,
  zero moves). This is an unevaluable initial property, not an unsafe execution
  witness or a bounded safety proof. Direct action execution followed by the
  existing requirement evaluation accepts the production gate and rejects the
  deliberately removed qualification guard. A future exploration needs an
  initialized state/performer and replayable behavioral witness before adoption.
- Independent hydrostatic, resistance and other numerical benchmarks remain.
  Existing scenario counts are retained as explicit regression sentinels; native
  discovery supplies the inventory and a new nested, same-named requirement
  mutation demonstrates that enumeration is not a fixed Python list. No original
  named test function was removed; the hydrostatic oracle and seven numerical
  tests retain their original ASTs.

Validation runs use an isolated Linux copy at
`/home/david/bluedog-validation-native`, populated from this Windows checkout.
It has its own locked environment and the checksum-verified pinned runtime cache.
The original checkout has not been moved. Preparation completed after the model
and runtime changes. The [implementation receipt](implementation.json) retains
run summaries, source fingerprints and the limits below. Original failed runs
remain identified as failed; corrected checks have separate receipts.

### Regression checks

- Integrated model selection: **164 passed** (energy, reliability, sailing,
  recovery, sail trade, inventory, relationship/wind semantics, behavior contracts,
  structural acceptance and OOSEM audit).
- Final focused selection: **36 passed**, including 17 recorder/identity/parity
  checks, course, recorded evidence, hydrostatics and nested inventory discovery.
- Configuration and sizing: **29 and 13 passed**. Adapter selections cover named
  configurations, mission logic, weather, appendage/SRR/passage evidence and
  decision management. Three trade expectation failures were corrected and
  rerun individually; the initial run is not described as passing.
- Ruff 0.17.6 formatting and lint passed on changed Python. Existing test-function
  docstrings are outside this behavior refactor; test lint excludes D103. Changed
  production modules pass the complete configured rule set. `git diff --check`
  passed. Historical evidence, dependency pins and numerical package sources are
  unchanged. Full acceptance was not run.

### Publication checks

The full publication suite was attempted serially and **did not pass**. Its shared
build stops at `Archived geometry source changed: tools/boat_analysis/geometry/laminate.py`.
The current file and baseline HEAD have the same normalized SHA-256
`d5ae891950109dd5c0ec8f0d772a3f7b854c9e4efc120f1eb55a9c0ada0930c2`;
the historical sizing continuation expects
`994a8fe663fdc9911292b987f1f69d29080ff257cf972e72065a2d4524c5527c`.
The migration neither changes that file nor rewrites the historical fingerprint.
Resolving that existing provenance conflict is required for a complete site build.

The publisher's supported custom-source build rendered a copy of the current docs
and native views. **All 14 affected publication assertions passed**, imported
unchanged by [the scoped check](test_native_publication.py). This validates native
derivations, diagram semantics, upstream context, configuration/decision registers
and authored view materialization. It excludes global archived geometry assets
and redirects and is not full publication acceptance. No deployment or physical
acceptance is claimed.

### Measured LOC change

[Per-file counts](implementation-loc.json) compare tracked changes with the audit
baseline; untracked review artifacts and generated outputs are excluded.

| Scope | Raw net change | Net change with baseline Python formatted identically |
| --- | ---: | ---: |
| Python | +1,454 | +35 |
| SysML ownership contracts | +38 | +38 |
| Copied requirement JSON | -1,321 | -1,321 |
| Source and tests combined | **+171** | **-1,248** |
| Published documentation | +11 | +11 |

The same-format reduction is 1,248 lines; raw LOC grows by 171. Required formatting
expands previously compact Python by 1,419 lines. Additional negative controls and
provenance checks offset much of the removed adapter code, so the net reduction is
principally the deleted inventory. The original roughly 2,000-line estimate was
too optimistic. Reproduce with `python reviews/test-logic-duplication/measure_loc.py`.

## Reproducing the baseline audit

`python reviews/test-logic-duplication/inventory.py` regenerates the source census
without loading a model or collecting pytest. The API probe requires a matching
installed client and takes explicit `--root`, `--binary` (sysml-grpc) and `--output`
arguments. It compares the executable's reported commit with the checkout pin,
verifies library inputs through the project's loader, and supplies current model
text directly to the service. Use `build/analysis/test-logic-duplication/` for its
full generated output. The retained receipt summarizes the actual run; rerunning
does not automatically replace that reviewed receipt.
