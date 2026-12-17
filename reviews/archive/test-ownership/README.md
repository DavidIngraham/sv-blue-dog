# Historical ownership review

Superseded for current test ownership by [the separation pass](../test-separation/README.md).
The manifests, scripts and execution receipts below record earlier work. Do not
rerun migration recipes to restore deleted snapshots or interpret prior passing
results as validation of the current source tree.

# Python test ownership review

28 November 2026. **In progress; not a completed migration or acceptance receipt.**

The replacement goal asks whether each check has a justified engineering or
software purpose, then whether OpenSysML can execute it natively. Delete snapshots
of current model text, identities, topology, counts and status rather than moving
them into SysML. Review all previously added SysML cases as well as retained Python
tests and execution adapters. Prior migration dispositions are historical work
records, not evidence that this purpose review is complete.

Use `inventory.py --purpose --check --collection <receipt>` for the replacement
review. Unreviewed Python definitions and native cases remain explicit gaps.
`native-dispositions.json` accounts for cases discovered by the native query;
deletion requires a reason and no invented replacement. Current configurations,
synthetic fixtures, immutable historical records and physical evidence remain distinct.

The pinned client's `Model.run_analysis`, `verify_requirement`, and
`verify_satisfaction` already execute objectives and return native verdicts.
`verify_satisfaction` can evaluate the model's asserted satisfaction relationships
against their declared subjects. Native `query`/`run_document_query`, action
execution, sweeps and scheduling methods are the starting point for orchestration;
custom Python machinery requires a demonstrated missing capability.

Work in coherent batches. Preflight native edits and representative missing-data
cases before a single preparation, then run focused checks with shared immutable
loads. Keep preparation and execution timings separate, preserve live process
handles, and repeat only after a relevant change or diagnosed failure. Full
acceptance remains a separate authorized gate.

Three purpose-review batches have deleted 111 native snapshot or redundant cases.
The latest batch removed 19 cases and added one synthetic missing-evidence case.
Accounting consistency now executes the configured model analysis objective;
eleven constraints that recopied account equations were removed. Trade eligibility
uses the declared criterion registry, positions and classifications instead of a
fixed seven-entry vector and a first-six mandatory rule. Synthetic evidence cases
consume that registry without prescribing the current candidates' status.
Verification definitions execute through native discovery and `run_analysis`;
executing a declared plan does not establish physical verification evidence.

One preparation and 82 focused/preflight checks passed for this batch: eight
preflight checks in 74.765 seconds and 74 post-preparation checks in 228.347 seconds.
Preparation took approximately 416 seconds, measured from log creation to final
write. The fresh collection contains 1,941 instances, including 1,232 native cases;
none of the 111 deleted cases is collected. All 260 model/dependency and 129 driver
fingerprints, plus 359 collection fingerprints, match the checkout. Three changed
documents render with valid local links. See `build/analysis/query-validation.json`
and `purposeReview` in `validation.json`. No full acceptance was run.

The purpose gate remains incomplete: 510 current Python definitions and 1,217
native cases still require review, along with fixture assets and execution
adapters. Remaining canonical queries include namespace-derived decision state
and verification-method completeness. Synthetic requirement cases repeat limits
such as 250 mm, 30 s and 1.2 m; review their purpose and production bindings.
The appendage torque-arm case repeats a production expression. A check that
missing evidence prevents acceptance is useful; requiring evidence to remain
absent is not. Previous migration receipts do not close these gaps.

Pinned API inspection distinguishes native service-backed generated `TypedObject`
views from the local standalone frozen-dataclass boundary. The latter's software
contract checks remain justified. The compiler adapter still rewrites exported
API JSON to override defaults; a bounded native wrapper or authoring probe is
needed before treating that custom semantic transform as necessary. Native
document-query cells do not support every analysis expression; the criterion
position checks now execute in the actual analysis objective instead. Desktop
external-tool registration remains an open integration item.

The previous pass missed the challenge baseline because it selected test families
instead of accounting for every test. Passing those checks established behavior,
not correct ownership. That completion claim was too broad. This review uses an
explicit ledger and source fingerprints to prevent that omission from recurring.

`baseline.json` records the starting Python AST inventory: 551 test functions,
42 fixtures, 59 helper functions and 24 groups of module-level values. It includes
package, example, experiment and review tests outside the default pytest paths.
Decorators retain parameterized scenario definitions. `recollect.py <receipt.json>`
dynamically collects every current test source found by this inventory, including
sources outside the default pytest paths. The ledger check reconciles actual
parameterized cases and native discovery with these definitions.
The current scan also fingerprints class-level fixture values and automatically
detects unreviewed assets in fixture directories. Adding a fixture cannot silently
escape the ledger merely because its consuming test function did not change.

Run `python reviews/test-ownership/inventory.py --check --collection <receipt.json>`
to reject unreviewed, changed, unresolved or uncollected definitions, stale collection
receipts, and native replacement identities absent from collection. The collection
plugin records parameterized nodes and fixture dependencies. `dispositions.json` records individual reasons;
`pending-migration` is unfinished work. A justified migration records its native
replacement; deletion of a duplicate or purposeless check records its rationale
without inventing a replacement.
The inventory does not itself prove behavior, adequate coverage or physical validity.

Completion requires all of the following:

- Inspect every test, fixture, helper and module-level input group, including mixed
  numerical/integration tests and inline SysML strings.
- Define justified engineering scenarios and objectives in cohesive OOSEM packages; retain
  external numerical algorithms, geometry, transport, provenance and publication
  boundaries with explicit reasons. Retained boundary fixtures must obtain current
  engineering values from the model.
- Account for every removed parameterized case through a deletion rationale or native replacement, retaining
  negative, missing-input, boundary, state-persistence and event-order coverage.
- Reconcile collected pytest identities, native case discovery and execution, and
  execute appropriate isolated checks after shared preparation. Passing an empty
  or partially evaluated objective is never success.
- Verify the connected desktop MCP, not merely its configured command, reports the
  pinned runtime and the intended workspace.

The Windows CLI, gRPC service, language server and MCP were built from pinned
OpenSysML v0.13.0 commit `df402e904b2d227aef4718b908adcf3630241706` with Go 1.27.4.
The restarted desktop connection now reports v0.13.0 and this checkout's `models`
workspace. Running process paths and the executable's version output confirm the
exact pinned commit; `mcp-alignment.json` records that verification. A complete
strict model parse also succeeded through the desktop MCP, with the three pinned
failure-analysis dependency documents supplied inline because they live outside
the MCP workspace root. WSL validation uses the same pinned native client/service.
The clean Windows environment at
`C:/Users/davin/.cache/bluedog/native-env-df402e904` was installed with
`uv sync --locked` and copy mode. Its client reports 0.13.0 and its private service
passes the runtime alignment guard. The original Windows `.venv` has incomplete
package metadata and OneDrive access errors, so native validation uses the clean
environment or WSL.

The first authored batch covers challenge length, weather probability, equipment
accounting, course/survival exposure, location traffic, avoidance failures and
hazard disposition. Its 469 native cases and seven runner controls passed; 23
superseded Python test/helper definitions were removed with replacement mappings.
This is focused model-validation evidence, not full acceptance or physical evidence.

The second batch adds timing, virtual closure, surface/wave references, historical
screens, weather classification, mission-outcome precedence and a model-owned
synthetic mission fixture. Weather classification executes one native policy through
the interpreter or compiled archive adapter. The twenty-year archived weather
projection remained unchanged. Integrated recorded-outcome, energy and whole-trace
timing screens now execute native predicates; archived integration acceptance parity
passed after correcting a scalar Boolean binding in the bulk timing predicate.

The fourth preparation and focused run passed **828 checks**, including all 248
navigation scenarios migrated from the two experiment catalogs. Multi-step cases
bind native memory directly. They occupy separate packages under the existing
verification folder, with bounded fixture files. The Python experiment
now obtains transport fixtures from the model and delegates scenario execution to
the shared native-case runner. The nine cross-domain composition cases passed in
the eighth focused run, alongside intended-use coverage, package organization and
recovery adapter parity (12 checks). The seventh run passed 877 checks, including
new operation, route and recovery references; its seven composition failures were
resolved with explicit analysis-input bindings. The old Python composition and six
engineering test functions are retired. All 18 remaining navigation transport
checks passed after that removal.
The ninth preparation and focused run passed nine native mass/force-balance
cases. A separate compiled mass adapter check passed against all seven model-owned
mass scenarios. The tenth run passed 12 checks, including three native structural
cases, two failure-readiness cases, fresh-geometry and compiled-structure parity,
risk publication, intended-use coverage and package organization. Its eight
failures exposed incorrect metadata access and enum-display expectations. Typed
native metadata reflection corrected those bindings; all eight checks passed
after the eleventh preparation. Original failed receipts remain visible.
The three structural Python engineering tests and two failure-readiness tests are
retired or reduced to transport checks. Seven native risk cases replace the
Python qualitative assessment expectations. Independent tetrahedral and coordinate
geometry oracles remain Python-owned, with individual ownership rationales.

`python reviews/test-ownership/check_inventory.py` checks class-only fixture edits,
new fixture assets, stale asset hashes and a fully reviewed synthetic baseline.
Those controls passed. The fixture ledger keeps byte-identical originals for
retired input catalogs and the empty-evidence example.
The source-identified JUnit receipts remain under `build/analysis`; `validation.json`
records results without relabeling earlier failures as success.

The mixed-simulation migration uses the pin's stock `AnalysisTooling::ToolExecution`
boundary. Thirty-nine native cases own vessel and scene inputs, disturbance timing,
state/trace observations and objectives. Python constructs geometry and integrates
motion, returning raw scalar and sequence observations. The five scenario packages
cover ordinary mission completion and interruptions, conflicting faults, and temporal
wind/capsize/righting/reserve behavior, geometry, integration sensitivity and recovery. Thirty-three superseded Python engineering test
functions are retired. The shared Python fixture now reads its geometry from SysML;
complete-trace serialization remains a distinct external boundary check.

The pinned manual `docs/manual/running-external-programs.md`, environment reference
and `internal/exec/analysis/tool.go` define the manifest and wire format. Sequence
responses contain flat arrays under `value`; the native decoder rejects wrapped
element objects. Initial argument-binding and sequence-encoding failures remain in
the receipts. The caller's exact source snapshot and runtime revision are checked
before and after integration. Unsaved or stale snapshots cannot silently execute a
different prepared disk configuration. The private tool registry is generated outside
the workspace when the pinned Python client starts its native service. A separately
started MCP needs its own registry configuration at startup. The desktop
configuration now supplies that private registry. A fresh stock MCP process using
the exact configured executable, workspace and environment passed the composed
`BlueDogRegressionRecoveryExecution::dynamicReserve` case on Windows. Its parse
hash matched the native Python client's exact inline source snapshot. This proof
initially used the prepared 171-document snapshot before the traffic additions.
After the third Windows preparation, a fresh configured MCP passed both composed
recovery and traffic geometry on the then-current 173-document snapshot, retaining source,
driver and runtime identities. The connected strict parse also covers all 173
documents with no diagnostics. Codex's
older connection still needs a reconnect to inherit the updated environment.

Windows execution exposed three platform boundaries: filtered home/toolchain
environment variables, GNU C syntax unsupported by MSVC, and missing CRT
`strndup`. The private [w64devkit release](https://github.com/skeeto/w64devkit/releases/tag/v2.10.0)
was checked against its published asset SHA-256 before extraction; see
`windows-toolchain.json`. The local compiled adapter supplies only the allocation
compatibility function, preserving the exported equations. Explicit `CC` takes
precedence over the private compiler fallback. No global PATH change or upstream
PR was made. Native Windows string bounds/allocation, build-cache isolation and
compiler-diagnostic checks pass. The first allocation test fixture omitted C ABI
headers; the corrected fixture passed its focused rerun.

`desktop_context.py` writes the exact prepared native source inputs and execution
snapshot. `mcp_execution_probe.py`, run with official `mcp==2.3.0`, launches the
configured server, checks its revision and workspace, requires the same parse hash,
and checks the native objective verdict. Its receipt is
`build/analysis/test-ownership-desktop-execution-current.json`; it does not restart the
desktop's existing connection. The pinned exporter still assumes GNU C/POSIX;
broader upstream Windows portability has not been changed or claimed.

The sixteenth prepared run passed all **896 native regression cases**. Its obsolete
warning-baseline helper caused one audit failure and nine setup errors; the helper
now requires clean native diagnostics. All 13 affected boundary/audit checks passed
in the seventeenth run. Trace serialization and native CLI validation passed in the
eighteenth run. Earlier combined checks also passed the remaining mission-execution
and mission-logic integration checks. These are model and software validation,
not full acceptance or physical evidence.

The seventeenth preparation and nineteenth focused run passed all 64 selected checks:
28 native mission cases, 15 external-tool boundary cases, 20 original/remaining mission
checks, and package organization. The five new native cases preserve blocked traffic,
intervention timing, maneuver energy charging, port rounding and integration-step
sensitivity. Three malformed scene-array controls reject incomplete tracks, mismatched
traffic columns and exclusion triples. The five superseded Python functions are retired.
All 16 post-retirement mission and intended-use checks passed in the twentieth run.

The eighteenth preparation passed. Focused21 passed all 32 recovery checks: eleven
native replacements, their original Python scenarios, external-boundary failures,
intended-use coverage and package organization. Focused22 passed all 66 post-retirement
checks, including the 28 earlier mission cases and the shared adapters. The native
recovery package composes a route reserve into mission stored energy, compares
positions/currents and inverted capability, and evaluates interruptions and collisions.
The eleven engineering functions are retired; the segment adapter retains only
native-result parity and absence translation. Malformed-data controls derive values
from native fixtures and alter their shape, without keeping a second set of numbers.

Native authoring initially rejected late input redefinitions in the mission action.
Moving output declarations after all input parameters through the native editor
resolved the direction-conformance errors; strict parsing and execution now pass.
The JUnit timings retain the external-call cost: the four-plan comparison took
77.61 seconds, the weather comparison 44.00 seconds, and reserve-to-mission composition
38.89 seconds. Warm original Python recovery calls took 0.03â€“0.28 seconds after fixture
setup. These timings include different initialization and source-validation work;
the cold external-process cost has not been separately profiled. No workers were added.

The previous desktop MCP check indexed 173 model files at the exact pinned revision. Strict
conformance parsing with all three dependency documents passes, and the appendage
reference case executes successfully through the connected MCP. A native rename of
the weather analysis subject from `result` to `scenario` removed the inherited-name
conflict. `check_weather_subject.py` compared both source snapshots through native
execution: all six configured weather analyses preserve every output.

The ownership audit permits obsolete infrastructure module constants to collapse
into an explicitly reviewed boundary helper. It still requires native replacement
cases for retired test definitions. Controls demonstrate that a removed test cannot
use this exception and that a changed replacement helper reopens the review.

The nineteenth preparation passed. Focused23 passed **26 checks**, including all
eight native traffic cases and all eight original Python instances, seven adapter
failure controls, C allocation compatibility, intended-use coverage and package
organization. Five Python engineering functions are retired. Focused24 passed eight
post-retirement checks for the shared mission fixture and composed recovery/tool
registry. Traffic tracks, full tow footprints, timing, reversals, overtaking and
stationary duration now have independent native objectives; continuous geometry
remains external. The two new source packages have 52 and 218 lines.

Focused25 passed 28 restoration checks: the ten native truth/sequence cases,
the original Python scenarios, eight model-fed adapter parity instances and the
related contract/mission boundary checks. Two more duplicate Python engineering
functions are retired. Their complete restart fallback and new-attempt sequences
already existed in SysML. Python now obtains restoration inputs from those native
fixtures and compares only state/trace transport against native action results.

The twentieth WSL preparation passed. Focused26 passed **35 checks**, including
all ten native perception cases, all nine original Python engineering instances,
four original API validity controls, ten new transport/provenance controls and
the intended-use/package audits. Eight Python engineering functions and their
hand-built actor helper are retired. Sensor configurations, observation schedules,
latency/expiry expectations, acquisition comparisons, repeatability, error bounds
and unseen-obstacle/common-cause mission outcomes are now native. External sampling
and geometry supply raw contacts and traces, without deciding the objectives.
The three source packages have 99, 136 and 234 lines.

Focused27 passed **20 checks** after retirement. The invalid-envelope controls use
a native baseline; the article publication check obtains ranges and its equipment
label directly from native elements and uses the existing rendering/materialization
pipeline. The shared mission-tool provenance, malformed columns, missing context
and interleaving checks also pass. The changed current assessment renders and all
76 source/image links resolve. Full acceptance and full publication were not run.

The fourth Windows preparation passed. A fresh stock MCP process using the actual
desktop configuration parsed the 176-document snapshot preceding the drift additions without diagnostics;
the complete inline snapshot includes the three pinned dependency documents. Its
hash matches the native Python client's exact snapshot. Both
`BlueDogRegressionPerception::nightRangeAndPositionError` and
`BlueDogRegressionPerceptionMission::totalMisses` pass their native objectives.
`build/analysis/test-ownership-desktop-execution-perception.json` retains the
workspace/runtime identity, source/driver fingerprints and raw results. Five private
tool registrations are configured. This does not restart Codex's older connection;
that connection still needs a reconnect to inherit the repaired environment.

The twenty-first WSL preparation passed. Focused28 passed **27 checks**: five new
native drift/consequence cases, two existing native recovery planning/integration
cases, all eight original encounter-continuation instances, ten recovery/drift
boundary controls and the intended-use/package audits. Three Python engineering
functions are retired. The recovery-completion scenario and its engineering
expectations are native; its Python test checks strict JSON payload transport only.
Focused29 passed all four remaining encounter-continuation checks after retirement.
The new source packages have 67 and 145 lines. The changed assessment renders and
all 77 source/image links resolve; scoped Ruff and diff checks pass after adding
missing docstrings to the remaining functions. No full acceptance/publication run
is claimed. The current 178-document model is prepared and checked in WSL; the
latest Windows/MCP execution receipt remains the earlier 176-document snapshot.

Command delivery, lockout, completion, cancellation and future-boundary decisions
now execute through `BlueDogCommandScheduling::Evaluate`. Python retains pending
commands, trace serialization and achieved-heading observations. Twenty-five native
cases cover timing, tolerance boundaries and cancellation persistence in three
regression packages. The behavior, fixture, timing and state files have 86, 25, 276
and 465 lines. Two Python engineering functions are retired. The twelve maneuver
definitions remaining at that point received explicit migration plans; their mixed integration and
provider checks are not accepted as permanently owning engineering scenarios.

WSL preparations 22 through 25 passed. Focused30 exposed singleton normalization,
a quantified predicate's sequence return and NumPy Boolean transport. Focused31
passed 71 checks but exposed three static reads of later-step execution values.
Exporting those native analysis outputs resolved all 53 checks in focused32.
Focused33 passed 19 post-retirement maneuver, ingestion and organization checks.
Active MCP diagnostics then exposed an implicit action ordering choice. Explicit
native successions resolved it: focused34 passes all **56 checks**, including both
scheduler orders, required-input and mutation controls, fresh observation binding,
all native scenarios, intended-use coverage and package organization. Remaining
maneuver function bodies are AST-equivalent after separate formatting/docstring
cleanup. The failed runs remain in `validation.json` and their raw receipts.

The pinned compiler exports calc definitions, not action definitions. The typed
native action remains practical in the measured Linux mirror: 100 seven-call
command cycles added about 0.90 seconds. One warmed native-configured recovery
mission produced identical complete results and traces with the previous clock
and the native clock, taking roughly 47 ms versus 49â€“56 ms in alternating runs.
`build/analysis/test-ownership-command-profile-final.json` records the model and
driver identities. The later change only orders regression-case actions; production
clock code is unchanged. These measurements do not establish general throughput
or a physical command deadline.

The active desktop MCP parses the current 182-document workspace plus three inline
dependencies without diagnostics and matches the pinned client's strict parse hash.
Three scheduling cases pass without ordering diagnostics. The receipt is
`build/analysis/test-ownership-desktop-command-final.json`. A registry-only dry run
still reports `BlueDogObservations` unregistered, so the existing connection needs
to reconnect to inherit the repaired configuration. This native-only proof does
not replace the earlier 176-document Windows external-execution receipt. The two
changed articles render, and all 78 assessment and 23 mission source/image links
resolve. Full acceptance and publication were not run.

The synthetic measurement cohort remains an explicit migration. CSV transport and
quadrature may stay external; cohort inputs, replacement allocation and statistical
and accounting expectations must move into native fixtures and objectives.

The maneuver component now owns classification, coefficient/step admission,
retention, heading normalization, achieved completion and repeated state execution.
The new execution and sequence packages compose the existing bounded dynamics;
they do not copy its equations. Forty native cases cover classification, invalid
domains, speed retention, steering authority, time refinement and a composed
delivery/unfinished-turn scenario. All seven new source files are below 500 lines.
Four Python engineering functions are retired; eight mixed geometry and mission
definitions remained at that stage. The subsequent mission cohort below resolves
four of them.

WSL preparation 26 passed. Focused35 passed the native objectives and organization/
intended-use audits but exposed positional calculation RPC binding in the adapter.
Native parameter declarations now supply the positional order. Missing numeric
observations error; an absent kind explicitly rejects admission without motion.
Focused36 passes all 43 original maneuver and adapter checks. Focused37 passes
all 36 post-retirement checks, including observation interleaving, guard mutation,
missing inputs and declared/reverse action ordering. The component benchmark
preserves final state within 1e-12: sixteen steps take 25â€“28 ms in the retained old
adapter, 40â€“46 ms in the new mutable adapter and 25â€“39 ms in one native sequence.
The last timing omits external velocity geometry; no whole-mission or physical
deadline claim follows. See the maneuver records in `validation.json`.

The active desktop MCP and pinned Python client match on all 189 workspace
documents and three inline dependencies. Four native maneuver cases pass without
diagnostics. Workspace buffer operations require the exact lowercase-drive path
returned by the workspace inventory; runtime parsing canonicalizes the drive.
Using those paths allowed native open/format/close operations to save both production
packages. External execution still requires the previously requested reconnect;
this native proof does not replace the older fresh-process external receipts.

Native maneuver mission fixtures now supply complete initial allocations and
coefficient bindings. Four external mission cases own the latency/legacy comparison,
calm-current consequence and capsize/righting interruption persistence. Five native
provider controls reject missing observations, commanded-heading substitution and
wrong speed response; the retained Python instrumentation submits raw observations
to that native contract. The mission boundary exports step histories and sparse
actual command events with one-based indices. Scheduled completion is not recorded
as achieved completion.

WSL preparation 27 passed. Focused38 passes all 35 native, original, provider,
protocol and organization/intended-use checks. Four more Python engineering
functions are retired; focused39 passes all five post-retirement checks. New model
files have 44, 88 and 60 lines; the extended mission interface has 262. Three
affected articles render and their 86, 27 and 8 local links resolve. The desktop
mission-interface index was refreshed through native open/close operations with
zero diagnostics. No model buffer remains open. The source, scenario and audit
receipts are recorded in `validation.json`.

The fifth Windows preparation passed. A fresh stock MCP process using the actual
desktop configuration and official `mcp==2.3.0` client passes all four current
maneuver mission cases with zero diagnostics. Its 192-document source snapshot and
pinned runtime match the Python client. The first probe invocation used the
native-only Python environment, which lacks the MCP SDK; the established separate
SDK environment resolved that setup error. The active connection's registry-only
dry run still reports `BlueDogMissionSimulator` unregistered. No provider was
invoked by that dry run; reconnect remains necessary for the active connection.
See `test-ownership-desktop-execution-maneuver-mission.json` and
`test-ownership-desktop-maneuver-mission-registry.json` under `build/analysis`.

All remaining maneuver geometry definitions are now migrated. Native Trace owns
motion history; the external boundary integrates position and continuous contact.
Four native cases preserve current advection, time refinement and late-contact
expectations. The three packages contain 87, 220 and 105 lines. The former
maneuver test file is removed, with every definition mapped to native replacements.
Focused43 passes 23 affected checks; focused44 passes all 29 command transport
checks. The original three geometry tests passed before retirement. Failed initial
composition and protocol attempts are recorded honestly in `validation.json`.

Windows preparation 6 passed. A fresh configured MCP passes all four geometry
cases plus the existing dynamic mission on the exact 195-document source snapshot.
The active connection still requires the previously requested reconnect to inherit
its external registry. Three affected articles render with 87, 9 and 25 local links
resolved. No full acceptance or publication was run.

The maneuver geometry collection finds **1,707 instances across 86 test files**,
including **1,013 native cases**. Every migration mapping resolves and collection
fingerprints match. **89 ownership definitions remain unresolved**: 38 unreviewed
or changed and 51 explicit pending migrations. Thirteen navigation and eight
requirements/publication definitions now have specific migration plans; those
plans do not count as completed migrations. Navigation work after this receipt
requires renewed collection and ownership reconciliation.

Seven observed-navigation integration scenarios now have native fixtures and
objectives: unknown status, track loss, unknown clearance, channel duty, stale
approval, drift arrival and candidate segment conflict. The external boundary
constructs geometry and calls the production navigation adapter; its rule
assessments execute natively. The three packages contain 100, 103 and 127 lines.
WSL preparation 31 and all 36 focused45 checks passed, including all 12 original
navigation tests, seven replacements, 15 boundary checks and two model audits.
Seven original test bodies (86 lines) were then removed. At that stage, five tests
remained in the mixed file, with four engineering migrations and two helpers pending.

That collection found **1,722 instances across 87 files**, including **1,020
native cases**. Every collected mapping and source fingerprint reconciles. All 38
previously unreviewed definitions received specific dispositions: 35 migration
plans and three retained external or source-mutation boundaries. Adjacent sea-history
and roll-incidence engineering cases were also reconsidered and remain explicit
migrations. The completion check fails only on **79 pending migrations**; no
unreviewed definitions remain. This is an inventory milestone, not completion.

The fresh configured stock desktop MCP passes all seven new navigation cases on
the exact 198-document inline snapshot and pinned runtime. The active connection
indexes that workspace but its registry-only dry run still reports the new tool
unregistered; it needs the previously requested reconnect. No provider was invoked
by that dry run. See the navigation integration records in `validation.json` and
the desktop alignment receipt. No full acceptance, publication or deployment was
run. At that stage, remaining legacy navigation tests had missing docstrings and
passed scoped Ruff with only D100/D103 excluded; new code passed all scoped checks.

The four remaining navigation engineering tests and both helpers are now replaced
by native observation and mission cases. Delayed explicit facts, unknown default
facts, undisclosed future tracks, unseen-target consequences and complete empty-scene
history/accounting parity are model-owned. The original test file now contains only
its source-provenance boundary. Missing-provider, fresh sampling state, schema
completeness and optional-null/zero transport checks remain in the boundary files.
WSL preparation 32 and all 60 focused46 checks passed, including the original five
remaining tests, 14 native cases, 39 boundary instances and two model audits.

Review then corrected an inherited fixture timing flaw: the old helper assessed
at zero after sampling at one second. Both native future-track scenarios now
sample and decide at one second, following their zero-second warmup. This changes
no mission policy or acceptance criterion. The current fixtures contain 79 lines;
the observation and mission case packages contain 60 and 84. Windows preparation
and focused execution of this final clock alignment are tracked separately.

Windows preparation 7 and all three focused47 checks passed on the corrected
snapshot. The fresh configured stock MCP passes all four new observation/mission
cases, with exact source identity and pinned runtime. The active connection still
requires reconnecting to inherit its repaired external registry; a current
registry-only dry run confirms this without invoking a provider. All seven changed
Python files pass scoped formatting and lint checks without exclusions.

Final collection finds **1,730 instances across 87 files**, including **1,024 native
cases**. Every source fingerprint and replacement mapping reconciles. The completion
check fails only on **73 explicit pending migrations**, with no unreviewed definitions.
Three affected articles render, including four native views; their 90, 23 and 28
local links resolve. Full acceptance and publication were not run. The next cohort
is measurement ingestion: model-owned synchronized samples, replacement admission
and summary expectations, with CSV transport and numerical quadrature external.

### Measurement accounting and synchronized records

The measurement cohort now owns typed synchronized power/observation samples,
metadata, independent summary expectations and rejection conditions in three
regression packages. The production accounting package owns replacement allowance,
scope admission, miss fraction and the limits of the historical candidate screen.
Its configuration is explicitly the retained 440 Wh candidate, not a current
installed-system budget. Ingestion records the native model hash and runtime
alongside exact input-file hashes. The four new files contain 25â€“117 lines each.

Nine native cases cover nominal statistics, absent detection latency, replacement
at zero and at its allocation boundary, negative/excess replacement and missing
replacement scope. The stock tool transports native records through the production
CSV/JSON ingestion path; Python retains record integrity, numerical quadrature and
quantiles. Thirteen boundary instances check column alignment, absent decision
cells, nonfinite/missing external values, hashes and strict JSON. The two original
Python measurement tests and their fixture helper are retired with explicit native
mappings; their original source and hashes remain in the review artifacts.

WSL preparations 33 and 34 passed. Focused48 passed 26 checks and exposed one new
objective with an omitted `Near` relative tolerance. Correcting that objective
through the native editor produced **26 passing checks in focused49**, including
all nine native cases, all 13 boundary instances, both original measurement tests
and the package/intended-use audits. The unchanged recovery JSON test also passed
in focused48. An initial wrapper invocation rejected pytest-specific flags before
running anything; its separate log is retained. These are focused checks, not full
acceptance.

A fresh configured stock MCP passes the nominal and absent-latency cases on the
exact 205-document snapshot with zero parse diagnostics. It uses native APIs and
CSV/NumPy, so it does not exercise the compiled batch adapter. Windows preparation7
still belongs to the earlier 201-document snapshot; regenerate it before later
compiled mission checks. The active desktop connection still awaits the previously
requested reconnect; fresh-process success is not evidence of an active reload.

Final collection finds **1,750 instances across 88 files**, including **1,033 native
cases**. Ownership reconciliation has only **70 explicit pending migrations**, with
no unreviewed definitions or stale mappings. The three affected articles render
with four native views and all local links resolved. The next cohort is the
integrated candidate's independent recovery bank, standby accounting, backup
observations and guidance. Its synthetic 20 Wh bank must remain distinct from the
current IC-01 allocation. Extend existing native tool observations rather than
recreating expected recovery or navigation decisions in Python.

### Integrated candidate, backup observations and independent storage

Thirteen native cases now own the integrated candidate's synthetic configuration,
fault schedule and objectives: three initiating faults with an independent bank,
common-cause refusal, empty storage, standby withdrawal, fast guidance, backup
activation/reuse, clearance allowances, blockage and alternative approaches.
The four cohesive source files under `regression/integrated/` contain 81â€“203 lines.
Their 20 Wh bank is explicitly a synthetic fixture, distinct from IC-01.

Nine Python engineering tests and their fixture helper are retired with original
hashes and native replacement identities. This removes 161 definition lines and
reduces `tests/test_integrated_candidate.py` from 271 to 84 lines. Its remaining
three tests check record binding, worker isolation and archived-record parity.
Five new boundary definitions check fresh observation providers, aligned site
columns, unambiguous record forms, activation call shape and timestamp projection.
The existing strict JSON check also covers an independent-bank result using the
native configuration. No engineering outcomes are asserted in those boundaries.

WSL preparations 35â€“37 passed. Focused50 passed 143 checks and exposed an
unevaluated fast-guidance objective. Review also found a trace projection that
assumed all commands had fixed planned timestamps; cancelled/dynamic commands now
retain explicit incomplete-schedule rows. Focused51 passed 42 checks, including
the other 12 new native cases, four existing maneuver cases, all 21 mission-tool
boundary checks, both JSON cases, original guidance and both model audits. The
guidance objective still failed because its quantified expression could not resolve
the action reference. Direct native action execution produced qualified completion
and four crossings. Binding its timing columns as analysis outputs resolved that
evaluation: focused52 passed guidance and both audits. Focused53 passed all three
post-retirement Python boundaries. The independent timing criterion is unchanged.

Final collection finds **1,761 instances across 88 files**, including **1,046 native
cases**. Every collected replacement and source fingerprint reconciles. The
completion check fails only on **60 explicit pending migrations**, with no
unreviewed definitions or stale mappings. Three affected articles render with all
95, 13 and 31 local links resolved; these articles contain no native view blocks.

The fresh configured stock desktop MCP passes backup activation and clearance
allowance on the exact 209-document snapshot, with zero diagnostics and the pinned
revision. This proves native observation execution, not compiled mission execution:
Windows preparation 7 still belongs to the earlier 201-document snapshot. The
active connection's current registry-only probe still reports `BlueDogObservations`
unregistered, without invoking a provider; the previously requested reconnect is
still necessary. No full acceptance, publication or deployment was run.

### Mission energy accounting

The typed library's `StorageRate` and the chronological mission now call one
unit-typed `MarineEnergy::StoragePowerRate` equation. The production mission package
owns candidate net-bus accounting, the distinct conceptual harvest convention,
charging caps, self-discharge, interval withdrawals, maneuver withdrawals,
essential casualty demand and control-interval reserve triggers. Python supplies
fresh observations and intervals and retains the numerical trajectory state.
Main storage can expose a deficit; independent-bank withdrawal stops at zero.

Twenty-six native cases cover these boundaries and the original candidate-storage
mission with missing performance coverage. The original Python engineering test
passed alongside its native replacement before its 30-line definition was retired.
Four new Python definitions check record alignment, response completeness and
fresh/interleaved invocation, using model-owned inputs. The independent convex-hull
interpolation oracle remains external. Native source sizes are 111, 252 and 51
lines in the analysis and regression OOSEM folders.

WSL preparation 38 passed. Focused54 passed 76 checks; its one failure was a
scalar-versus-singleton assertion in the new scheduling boundary. All 26 new
native cases, the original test, existing energy cases and both model audits
passed. Focused55 passed all 35 selected checks after correcting the boundary:
32 native mission/recovery/drift cases, scheduling/interleaving and two JSON cases.
JUnit timings are retained. Fast guidance took 14.4 seconds versus 10.219 in the
earlier run; these separate runs are not a controlled performance benchmark.

The pinned runtime could not bind dynamically supplied outer inputs into
calc-local typed parts. The retained probes document this limitation. Shared
unit-typed primitives avoid duplicating the storage equation while preserving the
existing typed wrapper. No secondary parser or result ontology was introduced.

Instantaneous reserve/backup-availability observations and the remaining wave and
surface mission fixtures still need review. These software checks do not qualify
installed batteries or complete the exhaustive audit.

The final energy collection contains 1,793 instances from 89 test source files,
including 1,072 native cases. The reconciled inventory has 479 test definitions,
44 fixtures, 57 helpers, 31 module-value groups and one class-value group. Its
only 59 gaps are explicitly unresolved migrations; no source, hash, collection
or replacement gap is hidden. `test-ownership-energy-final-collection.json` and
`test-ownership-energy-final-inventory.log` retain the receipts under `build/analysis`.

Windows preparation 8 passed. The fresh configured desktop MCP passes
`candidateInterval` and `missingCoverage` with exact commit and content identity
on 212 model documents. The first probe incorrectly supplied external-context
inputs to the pure native case; the corrected helper distinguishes the two call
contracts. The active desktop connection still awaits the previously requested
reconnect. The energy, mission, assessment and model-organization articles render
successfully, including five native views and 184 checked local links.

### Native sea memory and wake lifecycle

`BlueDogSurfaceExecution` now executes the complete hourly directional sea
recurrence and one-shot wake lifecycle used by the production providers.
Sea components persist internally below the reporting threshold. Wake eligibility
uses the declared actor classes, inclusive activity/range boundaries and strict
expiry; remembered encounters do not respawn. Python supplies weather columns,
geometric ranges and radial directions and unpacks the native state. It retains
the numerical wave and strip integrations.

Nineteen native cases cover reversal, steady/calm/empty weather, hidden components,
invalid/misaligned inputs, actor activity and radius boundaries, one-shot expiry
and no actors. The original sea-history test passed before its eight-line definition
was retired. The remaining wake geometry/speed test stays explicitly pending;
native state checks alone do not replace its numerical observations.

WSL preparation 39 passed. Focused56 passed all 19 native cases and both model
audits, with eight Python boundary failures among 31 checks. The application scalar
normalizer mistook inherited array inputs for scalars; direct native execution is
used for configured-action API parity. An empty wake run also exposed unused,
unset internal temporaries. Production adapters now convert only their declared
result columns, without supplying a missing output. Focused57 passed all ten
boundary and original scenario checks; focused58 passed the fresh-input boundary
expanded to empty weather. Eight remaining surface test bodies were verified
unchanged after adding missing docstrings.

The final collection reconciles 1,818 instances from 90 test source files,
including 1,091 native cases. The only 58 gaps are explicitly unresolved migrations.
Production and regression sources contain 125 and 453 lines. Three affected
articles render successfully with valid local links. Fresh configured MCP passes
native reversal and exact expiry on the current 214-document snapshot and exact
pin. This is pure native execution; external mission proof remains the previous
212-document prepared Windows receipt. Active MCP indexes 214 documents but still
needs the previously requested reconnect for its repaired external registry.

Next, move the remaining synthetic strip/wave operating fixtures, cache nodes,
motion-response assumptions and mission observations into native cases. Preserve
external quadrature, polar lookup, geometry and complex hydrodynamic solvers;
expose their unjudged observations through the stock tool interface. Do not count
the new state cases as substitutes for those still-pending acceptance objectives.

### Surface numerical fixtures and objectives

Seven native cases now own uniform-flow parity, strip refinement, zero-motion
parity, heave/roll effects, wave-following clearance and the vanishing-wave limit.
The separate tool, fixture and objective packages contain 63, 115 and 198 lines.
They explicitly identify synthetic mass/hydro data alongside referenced current
design dimensions. Fixed zero-pose samples are a prescribed numerical response,
not a hydrodynamic solution or physical qualification.

The stock external interface returns existing provider fields and raw point
heights. Python retains polar interpolation, strip/cycle quadrature, geometry and
record conversion. SysML owns the input configurations, phase expressions,
requested observations and acceptance tolerances. Four Python boundary definitions
(eight instances) preserve typed/array parity, complete response columns, fresh
pose arrays and malformed-protocol rejection.

WSL preparations 40 and 41 passed. Focused59 passed all seven original instances
and six native cases. Binary `max`/`min` had incorrectly been called with a
collection; their diagnostics failed one native case, the intended-use audit and
seven shared-fixture setups. Native reduction fixes the collection calculation.
Relative tolerances now scale against the original baseline, preserving pytest's
orientation. Focused60 passed the four changed native cases, both audits and seven
adapter checks. Its one isolation-test failure attempted NaN assignment to an
integer array; a dtype-safe consumer mutation passed in focused61. No warning or
engineering failure was suppressed.

Six original Python definitions, totaling 173 lines, were retired after parity.
The ten remaining surface/wave function bodies are unchanged apart from adding
six missing docstrings. Scoped Ruff passes. The final collection reconciles
**1,826 instances from 91 test source files, including 1,098 native cases**. The
only **52 gaps** are explicit unresolved migrations, with no stale fingerprints,
unreviewed definitions or missing native replacements. Three affected articles
render with all 155 local links valid; they contain no native view blocks.

This cohort improves ownership, not overall line count or runtime. It adds a
235-line provider and 70-line boundary-test module; native comparisons initially
took 45â€“69 seconds, including separate provider invocations and provenance checks.
These are observed JUnit call times, not a controlled benchmark. Request batching
may reduce startup overhead while retaining immutable model loads and fresh inputs.

The cache-node catalog, unsupported wind brackets, wake geometry/speed and
wave-aware mission objectives remain pending. The existing state-only wake cases
do not replace them. Coverage, evidence, decision and instantaneous energy checks
also remain in the explicit ownership inventory. Full acceptance and publication
have not been run.

Windows preparation 9 passed. The fresh configured desktop MCP passes exact wake
expiry and the external small-wave limit on the 217-document snapshot, with zero
diagnostics and the exact pinned executable revision. Current source and driver
fingerprints still match its context after execution. Ten external tools are
registered in the repaired configuration. The active connection indexes all 217
documents, but its external registry reload remains unconfirmed; no reconnect or
active-server reload is claimed.

### Cache, wake observations and wave-aware missions

Six native environmental cases own supported/unsupported wind brackets, wave-cache
interpolation limits, wake speed observations and two short missions. Their fixture
and objective packages contain 178 and 100 lines. Cache node speeds are native
expressions, and the unsupported-node fixture references the same node geometry.
Each numerical query sequence uses one fresh provider, preserving state between
its queries without sharing mutable providers across runs.

The mission boundary binds surface settings, wave performance and prescribed
observations through separate native configuration identities. A deliberately
fixed provider reports zero speed retention to expose a second-penalty error;
its hypothesis is explicit in SysML. Ordinary missions retain the production wave
provider. Sparse clearance columns preserve absence and one-based sample identity.
Python retains numerical interpolation, convex hulls, geometry and integration;
native objectives own acceptance. No physical wave-model validation is implied.

WSL preparation 42 and all 32 focused62 checks pass. The selection includes all
six native replacements, all five original scenario tests, nine new Python
boundary instances, three existing native mission/numerical cases, shared scene
transport guards and both package/intended-use audits. Five original tests and
their cache helper, totaling 172 lines, were retired afterward. The four remaining
surface/wave function bodies are unchanged independent numerical oracles. Scoped
Ruff passes.

Final collection reconciles **1,836 instances from 92 test source files**, including
**1,104 native cases**. Its only **46 gaps** are explicit unresolved migrations;
there are no unreviewed definitions, stale fingerprints or missing replacements.
The remaining inventory is concentrated in requirements, evidence, coverage,
decision, event-persistence and energy-observation checks. No full acceptance,
publication or deployment was run.

Windows preparation 10 passed. Fresh configured MCP executes the cached-wave
mission and wake numerical history on the exact 219-document snapshot and pinned
runtime, with zero diagnostics. Source, driver and collection fingerprints remain
current after execution. The four affected articles render with 191 valid local
links and no native view blocks. The active connection indexes 219 documents;
its external registry reload remains unconfirmed.

### Native requirement and closure queries

Thirteen `BlueDogRegressionRequirementQueries` cases own nine direct verification
or satisfaction relationships, the reviewed allocation/process/decision catalog
sizes, closure content and explicit unaccepted status. The 109-line package stays
in the OOSEM verification folder. The generic runner invokes upstream
`run_document_query`; every row must have one Boolean true per declared column.
Empty rows/columns, missing or non-Boolean cells, multiple values and calculations
that do not specialize `DocumentQueries::Query` cannot pass. Python owns no
relationship traversal or engineering catalog in this path.

The pinned native query API supports Boolean column expressions, collection
size through arrow syntax, relationship queries and `WhereFeature`. Ordinary
expression evaluation cannot execute document-query operations. Metadata feature
values must be read through native feature evaluation: a query meta-property such
as `row.accepted` can be absent even when `Column(path="accepted")` evaluates a
declared false value. Comparing an absent property is not an adequate feature
check. The cases use `WhereFeature`, with mutation controls for blank rationale,
changed acceptance and deleted records. A separate control deletes the real
capsize verification objective and requires the unchanged relationship case to fail.

Windows preparations 11 and 12 passed. Focused63 passed 31 checks and exposed
the metadata-access issue plus a multi-value control rejected during native query
compilation. Focused64 passes all 21 selected checks after correction, including
all 13 native replacements, both original Python tests, the corrected multi-value
control, three metadata mutations and both package/intended-use audits. Other
runner controls passed focused63. The failed receipts are retained. No acceptance
criterion was weakened. Observed native query calls take 0.04â€“0.06 seconds each,
excluding load and mutation construction; this is not a controlled benchmark.

The original requirement-quality module (two tests and one fixture, 61 definition
lines) is retired, with its native query fixture archived as provenance. Final
collection reconciles **1,859 instances from 91 test source files**, including
**1,117 native cases**. All **44 gaps** are explicit unresolved migrations; there
are no stale fingerprints, unreviewed definitions or missing replacements. The
current assessment and model guide render with 145 valid local links.

Fresh configured desktop MCP passes allocation closure, catalog completeness and
the external cached-wave mission on the exact 220-document model plus three
dependency sources, with zero diagnostics. Its probe accepts the standard empty
`elementType` field alongside a Boolean value; the initial overly strict wire
comparison is preserved in the first receipt. Source and driver fingerprints were
rechecked afterward. The active connection indexes the new package and reports
the correct workspace/release; its external registry reload remains unconfirmed.
Full acceptance and publication were not run. Remaining work includes requirement
coverage, relationship semantics, evidence/decision policy, event persistence and
instantaneous energy observations.

### Shared structural and verification-plan execution

`BlueDogAudit` now lives in the OOSEM verification folder. Its native queries own
governing scope, current/future applicability, study classification, requirement
IDs, derivation-end validity and configured impact examples. The report adapter
serializes these results. `BlueDogVerificationQueries` owns planned methods,
objectives, subjects and declared verdicts. Publication queries delegate to the
same model definitions. The four packages are 80, 28, 237 and 126 lines; source
organization remains split by responsibility.

Sixty native cases cover these structural expectations and planned verification
results. Six superseded Python functions are retired (119 definition lines), and
three mixed tests retain only report/rendering parity. Three isolated derivation
mutants cover self-links, non-requirement endpoints and a missing derived-end tag.
Discovery controls compare before/after identity sets instead of fixed catalog
counts. Retirement fingerprints and mappings are in
`build/analysis/structure-test-retirement.json` and `dispositions.json`.

Focused65 passed 93 checks and exposed repeated whole-model traversal exhausting
the native query visit budget, plus an ambiguous bare `communications` lookup.
Per-requirement native feature queries remove the repeated traversal; the
relationship expectation names the authoritative requirement explicitly.
Preparation14 and all 46 focused66 checks then passed. All 11 focused67 checks
pass for the simplified reports, publication aliases and derivation rendering.
The failed receipts remain available; no engineering criterion was weakened.

An additional execution check matters: evaluating a nested verification usage's
declared verdict does not itself produce a native verification execution verdict.
The model owns the eight configured usages and their expected verdicts. One
generic adapter test discovers those definitions through a native query, invokes
each directly, and compares both the execution verdict and typed output with the
model. Focused68 passes all eight calls in that single test. Python maintains no
verification-case catalog or expected engineering verdict.

Final collection reconciles **1,916 instances from 91 test source files**, including
**1,177 native cases**. All **35 remaining gaps** are explicit unresolved migrations;
there are no stale fingerprints, unreviewed definitions or missing replacements.
Pinned Ruff passes changed Python modules. A separate documentation pass adds
34 interface docstrings with identical executable ASTs. The current assessment,
model guide and verification article render with 167 valid local links and two
native views. Full acceptance and publication were not run.

Both active and fresh MCP processes parse the exact 227-source snapshot with zero
diagnostics and the pinned revision. Parse options affect model identity:
`strictConformance=true` produces a different hash from the prepared client's
parse options. The fresh configured process passes the cached-wave external
mission and both query checks. The active connection passes native queries but
explicitly rejects the external mission because `BlueDogMissionSimulator` is not
registered. Its registry is now confirmed stale; reconnecting the desktop server
is still required. The prepared model hash is
`b6a8155fc18b5f0c2018dc897773432ded699c7ae38d2cdc48713dc6447ccd70`.
All 227 source and 133 driver fingerprints, plus collection fingerprints, were
rechecked after execution. See `validation.json`, `mcp-alignment.json` and
`build/analysis/test-ownership-active-structure-execution.json`.

## Configuration and hazard ownership

The canonical configuration and hazard query packages now live in
`models/vehicle/verification/`; their native identities remain unchanged for
publication. Configuration subject checks, accounting context/quantity checks,
hazard support classification and current critical-mode coverage execute through
native queries. Python serializes their results and diagnostic messages. Native
set intersections restrict hazard/failure support to the declared current scope.

Sixteen cases in `BlueDogRegressionManagement` own independent catalog,
historical-subject, missing-evidence and readiness expectations. Accounting,
hazard and failure reviews execute directly with explicit subjects and objective
constraints. One historical Python oracle is removed; two mixed tests retain
report/API parity. Isolated source mutations remain Python integration checks.
The disposition receipt records original fingerprints and native replacements.

Windows preparation15 passed. Focused69 passed all 44 selected checks, including
the sixteen native cases and source-mutation controls. Focused70 passed package
size/uniqueness and intended-use discovery. Final collection contains 1,931
instances from 91 source files, including 1,193 native cases. The 32 remaining
gaps are explicit pending migrations; no stale fingerprints, unreviewed
definitions or missing replacement identities remain. This is focused
validation, not full acceptance.

All five affected articles render in Linux with 32 native views and 216 valid
local links (`build/analysis/management-linux-final-articles.json`). The Windows
run rendered four articles before the reliability fault-tree renderer encountered
the existing `select.select` pipe limitation, WinError10038. Its failed log is
retained; no Windows fault-tree rendering success is claimed. The review helper
now records completed articles incrementally, separately from a successful final
receipt. The active desktop MCP registry still requires reconnection; fresh
configured execution is recorded separately in `validation.json`.

## Historical archive execution

Fourteen provenance-tagged observation packages supply raw retained sizing,
recovery, continuation, navigation, aerodynamic convergence and SRR records.
Eleven cohesive verification packages execute 108 native cases for their
coverage, residuals, bounds, coefficient differences, energy arithmetic and
recorded scope. The shared diagnostic correspondence calculation has positive,
missing, unexpected, wrong-coordinate/state and misaligned-input cases; the two
actual pitch-diagnostic archives are empty. Historical feasibility remains
separate from reassessing those designs under current geometry policy.

Eight Python engineering tests are removed and six retain only archive,
checkpoint or projection transport. The source review also reopened wing
reference arithmetic, heel-sweep projection and the mass record's qualification
expectation; those remain explicitly pending. Other numerical geometry and
optimizer algorithm controls retain independent Python oracles where they test
the external algorithm itself.

Both WSL preparations passed. The first focused run exposed one incorrectly
generalized all-season route objective on the Bingen challenge search. Its
original test required the challenge profile, so the corrected objective keeps
the appropriate route scope. The failed receipt remains available. The final
run passes all 132 selected native, concept-energy and observation-transport
checks in 8.74 seconds. Fifteen remaining Python boundary/layout checks and the
native intended-use inventory check also pass. Native authoring now accepts
`--verify-prefix` to execute candidate cases before writing, avoiding a full
preparation cycle before discovering a case-scope error.

Final collection contains **2,053 instances across 91 test source files**, with
**1,301 native cases**. All **24 remaining gaps** are unresolved migrations; no
stale fingerprints, unreviewed definitions or absent native replacements remain.
The final source review matches 255 model/dependency, 129 driver and 355
collection fingerprints. The assessment and model guide render with 157 valid
local links. See `build/analysis/archive-final-validation.json`,
`build/analysis/archive-disposition-review.json` and `validation.json`.
This is focused validation, not full acceptance. The active desktop external
registry still requires reconnection; no new active-connection execution claim
is made for this batch.

For the remaining historical-design reassessments, use the physical `design`
values in the retained continuation stages. They are present in all three
archives. Avoid silently decoding an old normalized vector against new bounds.
The existing structural-sensitivity boundary already demonstrates supplying
fresh external geometry to native objectives; reuse that pattern or its native
tool equivalent instead of duplicating geometry algorithms.

## Requirement registers and scenario presentation â€” 28 November 2026

Five requirement/scenario test functions now compare rendering with native
results. Their engineering expectations execute in 22 native query cases:
register scope/status, statement and qualification context, use-case objectives,
satisfaction subjects, participants, action typings and succession order. Ten
publication query bodies are aliases to the shared model queries; every original
column and row matched before replacement. The satisfaction inventory includes
231 rows, including unnamed structural usages.

Authoring preflight passed before preparation. The first focused run exposed
Markdown line-break/escaping differences and a scenario catalog that included its
definition as well as its usages. Native usage filtering and Markdown token text
resolved these findings. The final preparation and **32 focused checks passed**;
the focused run took 36.65 seconds. This is not full acceptance. The assessment
and model guide render with 162 valid local links.

Fresh collection contains **2,075 instances across 91 source files**, including
**1,323 native cases**. The inventory has **19 unresolved migrations**, with no
stale fingerprints, unreviewed definitions or absent native replacements.
All 258 model/dependency, 129 driver and 358 collection fingerprints match.
Native hashes include source paths: parsing the Windows text with the recorded
WSL paths and order reproduces the WSL JUnit hash exactly. See
`build/analysis/requirement-presentation-final-validation.json`,
`build/analysis/requirement-presentation-review.json` and `validation.json`.
The active desktop external-tool registry still needs reconnection; this batch
does not claim that connection is repaired.

The next decision migration must include `decision_audit.py`, whose Python still
checks mandatory/study classification, requirement basis, record state and
acceptance identity completeness. Its native query tables already expose the
needed facts. Keep report serialization and isolated source-corruption probes in
Python. Move the trade example's supplied alternatives and expected selections
into model cases while preserving native tie and missing-input diagnostics.
