# Model organization

The model owns requirements, assumptions, rationale and analysis contracts. [Documentation](../docs/index.md) explains methods and presents native views of these definitions.

[AGENTS.md](../AGENTS.md) governs how agents work. This README defines modeling conventions and locates authoritative definitions; it does not impose additional mission rules or select designs. Read the linked SysML definitions before changing engineering behavior or applicability. Resolve conflicting definitions explicitly, with rationale, rather than treating a prose summary as a new source of policy.

## Current science baseline

Start with [SC-01](science/mission.sysml), the [system requirements and verification cases](science/requirements.sysml) and the [resource comparison](science/budget.sysml). The [source manifest](science/sources.json) loads independently of passage rules with `uv run python -m tools.boat_analysis.cli science`. Query `BlueDogScienceRequirements::Coverage` for the current campaign. Its planned verification links provide no installed evidence.

The project retains a combined analysis workspace for numerical studies. The [archived scope](../docs/archive.md) includes the historical design identifiers, audits and analysis settings described below. Archived names such as current sizing refer to their study dates.

## Historical challenge and shared study conventions

The independent challenge is defined in [gorge-challenge.sysml](archive/gorge/gorge-challenge.sysml)
under `GorgeChallenge`. Its rules do not depend on a boat design. Blue Dog adopts
those rules through native references, while its course proposal, mission choice,
allocated requirements, studies and verification cases remain project-owned.

The challenge requires a team recovery means, with onboard autonomous recovery
optional. [Recovery allocations](configurations/recovery-allocation.sysml) bind
IC-01/IC-02/IC-03 to their onboard strategy and NR-01 to
[team-member kayak retrieval](missions/team-recovery.sysml). C-013/C-018/C-023
remain shared; R-005/R-001/R-002 apply to onboard recovery. A declared allocation
or passed native policy case is not accepted physical recovery evidence.

The project uses separate native packages in cohesive source files. Each root
package is declared once. The folders follow OOSEM engineering responsibilities;
imports and explicit references connect the packages without an assembly step.
The small [project description](project.sysml) records the project and owner intent.

| Source folder | Responsibility and representative package |
| --- | --- |
| `missions/` | Mission context, course, scenarios and goals: `BlueDogMission`, `BlueDogGoals` |
| `vehicle/requirements/` | Requirements by subject, their basis and allocations: `BlueDogRequirementsEnvironment` |
| `vehicle/architecture/` | Composition, logical/physical architecture, interfaces and correspondences: `BlueDogArchitectureLogical` |
| `vehicle/behavior/` | Executable mission and consumer policy: `BlueDogBehavior` |
| `vehicle/decisions/` | Working choices, open questions and trade criteria: `BlueDogDecisions` |
| `analyses/` | One engineering study per package: `BlueDogAnalysisAppendages` |
| `configurations/` | Candidate, equipment and illustrative inputs: `BlueDogConfigurationIC01` |
| `vehicle/verification/` | Verification plans, definitions and satisfaction assertions |
| `vehicle/verification/regression/` | Model-owned executable scenarios: `BlueDogRegressionMissionTool` |
| `verification-system/` | Simulation-system requirements, logical responsibilities and qualification plans; separate from vessel obligations |
| `evidence/` | Source evidence and separately generated recorded-result projections |
| `libraries/` | Reusable calculations and domain schemas independent of Blue Dog |

The HAB research study separates [scientific context and observation roles](missions/hab-science.sysml),
[literature evidence](evidence/hab-literature.sysml), the [review configuration](configurations/hab-study.sysml),
and [scoped data gaps and challenge recommendations](analyses/hab-data-gaps.sysml).
[Native queries](vehicle/verification/hab-queries.sysml) check evidence/product/response links.
These conceptual science roles are not installed vessel equipment or new challenge rules.

The [methane extension configuration](configurations/methane-study.sysml) adds
[scientific products and roles](missions/methane-science.sysml), [peer-reviewed evidence](evidence/methane-literature.sysml)
and a [qualitative observation-concept comparison](analyses/methane-monitoring.sysml).
[Native methane queries](vehicle/verification/methane-queries.sysml) check its evidence,
product and allocated-response links. Dissolved concentration, diffusive flux and
bubble flux remain distinct products; fixed deployment and chamber method can be combined.
Costs, installed resources and scientific acceptance remain unmeasured.

The [persistent river mission](missions/persistent-monitoring.sysml) extends this
study to weeks of station-area observation and repeat transects. Its [configuration](configurations/persistent-monitoring.sysml)
owns four modalities and provisional study inputs; [native calculations and assessment](analyses/persistent-monitoring.sysml)
reuse mission energy and distinguish measurement opportunities from accepted data.
Python extends the existing sailing simulation components for powered and moored
execution. [Boundary objectives](vehicle/verification/regression/monitoring-cases.sysml)
and external numerical checks cover reserve, dwell, drift and retention behavior.

The [dock-supported mission](missions/dock-monitoring.sysml) allocates sortie scheduling,
return, capture, charging and reference observations. Its [configuration](configurations/dock-monitoring.sysml)
compares electric and simultaneous motor-sailing with directional waves and shore charging.
[Native calculations](analyses/dock-monitoring.sysml) own combined thrust, reserve allowance,
capture admission and energy; [queries and boundaries](vehicle/verification/dock-monitoring.sysml)
support numerical checks. [Transfer evidence](evidence/dock-monitoring.sysml) does not calibrate
the provisional force or docking limits. Earlier undocked evidence retains its original scope.

The [wave-monitoring configuration](configurations/wave-monitoring.sysml) extends that comparison
with apparent wind under motor assistance and a provisional heave/pitch/roll response family.
[Native force and dispersion calculations](analyses/wave-monitoring.sysml) support paired
operating maps and the same dock-cycle engine. [Verification objectives](vehicle/verification/wave-monitoring.sysml)
separate motion-domain coverage, instrument eligibility and physical tests; [literature](evidence/wave-monitoring.sysml)
supports the mechanisms without supplying calibrated craft coefficients.

The [simulator trade](analyses/simulator-trade.sysml) retains the Rust simulation,
React frontend and C++ rendering direction. Its criteria, uncertainty intervals
and noncompensable gates are native model elements. The [environment contract](verification-system/environment.sysml)
and [proposed slice](configurations/simulation-study.sysml) identify the shared
field and next evidence. Renderer candidates and defined qualification objectives
do not establish implementations, accepted scores or physical validity.

The [W1 Rev B configuration](configurations/ultrasonic-wind-w1b.sysml) owns the
adjacent-path schedule, shared transmit selector and dual acquisition assumptions.
Its [analysis](analyses/ultrasonic-wind-w1b.sysml) reuses the reflected-path
calculations and compares four concurrent shots with eight sequential shots.
The [Rev B fixture](../cad/wind/W1B/README.md) remains experimental.

The [Rev C configuration](configurations/ultrasonic-wind-w1c.sysml) keeps the adjacent paths and specifies the hybrid receiver and 470 Ω drive arms. Its [analysis](analyses/ultrasonic-wind-w1c.sysml) supplies timing, cost and power estimates for the [bench board](../cad/wind/W1C/README.md).

The [Rev A W1 masthead prototype configuration](configurations/ultrasonic-wind-w1.sysml)
owns the reflected geometry, electronics, procurement allowances and power inputs.
Its [native study](analyses/ultrasonic-wind-w1.sysml) checks conditional timing,
cost and energy arithmetic. The [bench plan](../reviews/ultrasonic_wind/README.md)
separates those calculations from unexecuted acoustic and installed qualification.

Keep source files below 1,000 lines, usually below 500. Split a growing package
by engineering responsibility, not by arbitrary line count. New files declare
new root packages; do not reopen an existing root across files. Preserve model
relationships when moving definitions and update their consumers together.
See [namespace ownership and source maintenance](../docs/reference/namespace-structure.md).

## Conventions

Keep requirement documentation to one concise obligation. Put normative qualification context in named `comment conditions` and explanation in `comment notes`. Use standard `ModelingMetadata::Rationale`, `Issue` and `StatusInfo` metadata for justification, unresolved decisions and maturity; maturity is not a verification verdict.

Review readability separately from relationship correctness. A requirement's main
sentence must tell the reader what the boat must do; a list of requirement IDs
belongs in its qualification conditions. Describe architecture elements by the
work they perform and the information or power they exchange. Give each link a
specific engineering reason. State missing evidence as the measurement or test
still needed. Keep explanations of SysML relationship semantics in this guide
instead of repeating them in every element description.

Use `#derivation` only for justified obligations under the original requirement's conditions. The OMG Requirement Derivation library states **original satisfaction implies every derived requirement**; satisfying the children alone does not prove their parent. A new numerical allocation is not logically entailed by a qualitative mission need. Record its provisional basis and validation need. Owner constraints need not be derived from mission success.

Use `verify` for verification objectives and `satisfy` for design satisfaction assertions about an identified subject. A satisfaction assertion is an engineering claim to establish, not an allocation or an accepted verdict. Use `allocate` to map logical responsibilities to candidate physical elements. Planned procedures and unaccepted evidence must remain inconclusive. Executable predicates reuse model calculations; numerical search is orchestrated by SciPy. External geometry and aerodynamic data retain provenance.

Reusable library interfaces expose named design properties. Numerical adapters currently use documented SI scalar conventions and vector conversion calculations; this is not full dimensional type checking.

View definitions belong in the [authored Markdown](../docs/reference/authoring.md).
Shared engineering inventories and checks live with the verification model;
publication-specific formatting queries live under `tools/publishing/`.
The [requirement document queries](vehicle/verification/requirement-document-queries.sysml)
provide shared register, context and traceability rows. Publication checks compare
rendered tables and diagrams with native results. They do not prescribe a second
catalog of requirement identities, relationship endpoints or scenario action order.
The [decision queries](vehicle/verification/decision-queries.sysml) and
[checks](vehicle/verification/decision-checks.sysml) own register membership,
context completeness, criterion applicability and acceptance-record identity.
The indexed native API supplies the complete record inventory, including records
outside the published scopes. The [trade assessment](analyses/sail-trade.sysml)
executes the criterion register's classifications and positions.
Supplied evidence and the declared criterion register determine the native trade result; tests do not prescribe a second evidence-eligibility truth table.
Generated diagrams and pages are build outputs, not hand-maintained copies of the model.

Executable regression scenarios live in separate `BlueDogRegression…` packages.
Shared case metadata and the native discovery query live in
[regression/contracts.sysml](vehicle/verification/regression/contracts.sysml).
Annotate justified engineering objectives with `Case` (the default `suite = "model"`).
Annotate external implementation benchmarks with `Case` and `suite = "tooling"`.
The native `Cases` query routes them to separate Python entry points. Input variants
used only to compare adapters with fresh native results carry `Fixture` metadata
and are discovered by `Fixtures`; they contain no copied expected outputs.
The model owns its inputs,
production assessment bindings, justified criteria and expected failure.
Analysis cases need explicit, nonempty objectives. A deliberate missing-input
case must declare the expected native error; an unrelated failure cannot pass it.
Structural cases specialize `DocumentQueries::Query` and return named Boolean
columns. Every selected row must contain one evaluated `true` value per column;
empty rows, empty columns, missing values and non-Boolean values fail. Use a
native completeness relationship when required by an engineering objective;
do not freeze the current catalog size as a substitute for that objective. These
queries check model structure, not physical verification. The
[requirement queries](vehicle/verification/regression/requirement-queries.sysml)
check allocation and process closure information. The authoritative model defines
verification objectives and their relationships; tests must not duplicate those
declarations as expected identities or require evidence status to remain unchanged.
Use native `WhereFeature` for modeled feature values, including metadata values;
query meta-properties such as `declaredName` describe the model element itself.
An absent meta-property is not a substitute for an evaluated feature value.
Shared [structural queries](vehicle/verification/structure-queries.sysml) own
governing scope, current/future and study classification, derivation checks and
configured impact requests. [Planning queries](vehicle/verification/planning-queries.sysml)
own verification-method and objective checks and report declared plan subjects. Audit reports and
publication reuse these model queries. Native relationship kinds distinguish
formal refinement from a supporting dependency. Verification definitions are
discovered through the plan query and executed directly with OpenSysML; there is
no separate catalog of wrappers prescribing their verdicts. An impact query's
literal default inputs are its configuration; the audit
reads those inputs natively rather than maintaining a second example catalog.
Shared [configuration queries](vehicle/verification/configuration-queries.sysml)
and [safety queries](vehicle/verification/safety-queries.sysml) own subject
identity, context completeness, hazard support and current critical-mode coverage.
Reports and publication use the same queries. The
[management cases](vehicle/verification/regression/management-cases.sysml)
check structural consistency. Native accounting, hazard and failure analyses
report the supplied configuration and evidence; tests do not require missing
records or unresolved dispositions to stay unchanged. Historical sizing subjects
remain separate from IC-01.

Historical solver observations are stored in separate provenance-tagged packages
under `evidence/validation/`. Their source JSON, outcomes and hashes remain immutable.
Python checks lossless transport and source integrity. Current equations must not
be forced to reproduce historical outcomes, and historical feasibility does not
establish feasibility of the current design.

Use independent typed fixture instances, rather than subsetting one example
instance to represent alternative configurations. State sequences execute native
actions and explicitly bind each step's observations and prior state.

Keep numerical reference expectations independent of the production expression.
The maneuver component separates its existing bounded dynamics from
[input admission and heading decisions](analyses/maneuver-execution.sysml) and
[native repeated execution](analyses/maneuver-sequence.sysml). Repeated actions
bind fresh state inside the loop and explicitly order computation before recording.
An absent completion is an empty optional sequence. External trajectory integration
must preserve this absence rather than invent a completion time.
The [maneuver geometry interface](vehicle/verification/regression/maneuver-geometry-tool.sysml)
identifies a configured native history analysis by name because the pinned tool
bridge accepts only scalar inputs. The adapter invokes that analysis through the
native API, integrates its returned histories and calls the established contact
algorithm. Each history analysis directly owns its production sequence action.
Position arrays include the initial sample; velocity and motion arrays contain
one row per step. Contact indices are one-based. An empty contact
array means no query was requested, whereas `(false)` is an observed no-contact
result. Native cases own currents, actor geometry, timing and acceptance bounds.
These external implementation benchmarks belong to the tooling suite; synthetic
evidence flags do not qualify a boat or accept an installation. Python retains numerical solvers, independent
numerical algorithms, transport, provenance, persistence and simulator integration
checks where they exercise a distinct boundary. It discovers and reports native
cases without recreating their engineering criteria.

The [integrated candidate fixtures](vehicle/verification/regression/integrated/fixtures.sysml)
retain a separate synthetic bank, backup sensing and recovery approaches. Mission
and recovery tools bind fresh providers by native configuration identity. Ordered
alternative sites carry parallel names, coordinates and access/approach references;
the external planner returns its selected destination. Scheduled command timestamps
remain separate from achieved completion events. The model owns the independent
bank, standby, blockage, alternate-route and guidance objectives; Python performs
the continuous simulation and transports its observations.

The [mission energy package](analyses/mission-energy.sysml) owns interval storage,
reserve triggers, essential casualty demand and discrete maneuver withdrawals.
Its configured-candidate rate calls the same typed `MarineEnergy::StoragePowerRate`
used by the library's `StorageRate` interface. Conceptual-vessel harvest retains
its distinct declared convention. The [accounting cases](vehicle/verification/regression/energy-accounting-cases.sysml)
own numerical boundaries and absent-bank behavior; the [mission energy case](vehicle/verification/regression/mission-energy-cases.sysml)
binds storage and performance configurations by identity. Python integrates motion
and supplies intervals and observations, without reproducing the energy equations.

The [environmental execution package](analyses/surface-execution.sysml) owns hourly
sea recurrence, retained component state and wake creation/expiry. Its
[state cases](vehicle/verification/regression/surface-state-cases.sysml) own the
synthetic weather and actor boundaries. Hourly row counts partition the reported
height, period and direction columns; an empty hour remains covered. Python
retains geometric ranges, radial directions and numerical wave/strip integration.

The [surface numerical fixtures](vehicle/verification/regression/surface-numerics-fixtures.sysml)
own synthetic operating states, quadrature settings and prescribed response rows.
Their [native objectives](vehicle/verification/regression/surface-numerics-cases.sysml)
compare unjudged provider observations through a separate stock tool interface.
Keep requested field names and tolerances in those cases. The response fixture is
explicitly prescribed; it must not masquerade as a hydrodynamic solution. Python
retains record conversion, polar interpolation, numerical integration and geometry.

[Environmental fixtures](vehicle/verification/regression/environment-fixtures.sysml)
own cache nodes, support flags, weather/actor observations and query sequences.
[Environmental objectives](vehicle/verification/regression/environment-cases.sysml)
judge raw numerical cache/wake results and short mission results. Optional mission
configuration identities bind surface settings, wave performance and a prescribed
observation provider separately. A prescribed provider is an explicit hypothesis,
not a replacement claim for hydrodynamic physics. Sparse clearance indices preserve
missing observations; an absent surface summary never becomes measured zero.

The [measurement accounting package](analyses/measurement-accounting.sysml)
owns replacement admission and the explicit historical screening configuration.
[Synthetic measurement cohorts](vehicle/verification/regression/measurement-fixtures.sysml)
use typed power and observation columns; decision times contain detected frames
only. The external boundary writes CSV/JSON, validates record integrity and
calculates trapezoidal averages and quantiles. Native cases own expected statistics
and rejection conditions. Missing latency remains an empty sequence. Ingestion
does not select hardware or establish physical qualification.

The [observed-navigation session cases](vehicle/verification/regression/navigation/integration-cases.sysml)
bind ordered contact observations, unknown facts, candidate trajectories and
independent permission/memory objectives. The external boundary constructs geometry
and exercises the production navigation adapter, whose rule assessments execute
natively. Session arrays preserve event order even when timestamps repeat; allowed
outputs are ordered by event, then candidate. Candidate selection indices are
one-based. Explicit memory injection tests stale approval and does not define a
clearance rule. Missing contact, unknown facts and absent piecewise forecasts remain
distinct inputs. Each external call starts a fresh session.
The [navigation observation cases](vehicle/verification/regression/navigation/observation-cases.sysml)
also separate sampling time from assessment time. Warmup samples initialize the
provider; delivered fact counts partition lexically ordered name/value columns.
Absent facts stay unknown. The [navigation mission cases](vehicle/verification/regression/navigation/mission-cases.sysml)
compare every history and energy-summary field between independently configured
missions. Empty optional energy columns retain absence, distinct from measured zero.
The external boundary rejects an energy-summary schema change so comparisons
cannot silently omit a new accounting field.

Short-course simulation cases use the stock `AnalysisTooling::ToolExecution`
boundary in [mission-tool.sysml](vehicle/verification/regression/mission-tool.sysml).
SysML supplies vessel inputs, route and gate coordinates, disturbance schedules
and objectives. Python constructs geometry and integrates motion, then returns
unjudged observations. `Case.requiresExecutionContext` asks the generic runner for
the calling model's source hash and a complete source snapshot; it supplies no
engineering defaults. The external adapter rejects a different runtime revision,
stale sources or an unsaved model mutation. Save and prepare a changed scenario
before external numerical execution. The pinned Python client configures an
owner-controlled tool registry outside the model workspace when it starts its
native service. A separately started MCP or CLI service needs that registry at
startup to execute these external performances.
Mission fixtures may identify a native maneuver configuration by name. Its analysis
exports initial heading, speed, rudder fraction and hypothesis coefficients. The
simulator returns raw maneuver histories and sparse command status/event columns;
one-based record indices preserve which command each actual event describes.
An absent actual completion has no event row. A legacy scheduled completion never
becomes an achieved completion merely by passing through the external boundary.
[Recovery performances](vehicle/verification/regression/recovery-tool.sysml) use the
same protocol for route planning and numerical recovery integration. Their native
cases compose returned reserves into mission energy inputs and compare results;
the adapter supplies no acceptance bounds. An unavailable route returns an explicit
absence flag and empty measurement sequences, never a zero-energy reserve.
[Continuous traffic encounters](vehicle/verification/regression/traffic-geometry-cases.sysml)
own actor tracks, footprints, observation times and collision expectations. Their
[geometry tool](vehicle/verification/regression/traffic-tool.sysml) returns physical
intersection and clearance observations from the external geometry algorithm;
native objectives compare them. Encounter rows are ordered by observation time,
then actor, then candidate endpoint.
[Perception schedules](vehicle/verification/regression/perception-observation-cases.sysml)
own sensor hypotheses, outages, acquisition times, truth configurations and independent
objectives. Their [tool contract](vehicle/verification/regression/perception-tool.sysml)
returns sampled contacts and trace columns; random sampling and geometric projection
remain external. Contact counts partition the returned rows by observation. Mission
fixtures select the same named sensor configurations through `observationConfiguration`;
an empty identity explicitly selects the legacy truth-observation baseline.
[Drift consequences](vehicle/verification/regression/drift-consequence-cases.sysml)
own post-abort horizons, initial energy, current observations, contact scenarios and
time-step comparisons. Their [integration contract](vehicle/verification/regression/drift-tool.sysml)
returns termination, contact and energy observations without assigning a verdict.
Mission results expose consequence termination separately from qualification and
recovery outcomes; an absent consequence summary remains an empty sequence.

### OOSEM

Use native OOSEM roles and views for context, logical responsibilities, physical elements and scenarios. `BlueDogMethod` records package roles, scenario-to-use-case refinements and allocations. Keep logical sequences distinct from executable controllers and physical test evidence. Requirement package classification does not require inventing direct parent derivations for every requirement. The running OOSEM maturity assessment distinguishes model coverage from supporting virtual and physical evidence.

### Engineering layers and ownership

| Layer | Authoritative model | Meaning |
| --- | --- | --- |
| Mission and external context | `GorgeChallenge`, `BlueDogMission`, `BlueDogArchitecture::MissionContext` | Independent challenge rules, boat mission choice, external actors and current/future applicability |
| System obligations and design basis | `BlueDogRequirements`, `BlueDogDecisions` | Obligations, owner constraints, provisional allocations and selected strategies remain distinct |
| Operational interactions | `BlueDogMission::UseCases`, `BlueDogMethod::Scenarios` | Actor objectives and typed observations, commands, permissions and records |
| Logical architecture | `BlueDogArchitectureLogical` | Responsibilities independent of processors, products and buses |
| Candidate physical architecture | `BlueDogArchitecturePhysical` | Proposed realization and interfaces; separate parts do not prove fault independence |
| Executable policy | `BlueDogBehavior::MissionLogic`, `BlueDogAnalysisMissionSimulation` | Explicit observations drive decisions, latches and assessment; no physical autopilot claim |
| Configuration and analysis | `BlueDogConfigurationIC01`, `BlueDogAnalysis…`, independent libraries | Complete named candidate inputs, project bindings and reusable domain calculations |
| Evidence | `BlueDogEvidence…`, `evidence/runs/` | Configuration-specific recorded outcomes and immutable source provenance |

The subsystem tree directly in `BlueDogArchitecture` is the system responsibility/context boundary. It includes useful hardware concepts; it is not the deployed assembly. The `BlueDogArchitectureLogical` and `BlueDogArchitecturePhysical` packages carry the more precise interfaces and allocations. Package containment does not replace component composition or an allocation relationship.

Keep abstraction, component decomposition and configuration separate. A logical responsibility may span several candidate elements; several responsibilities may share a controller. [Architecture correspondences](vehicle/architecture/correspondence.sysml) map the context responsibilities into logical responsibilities and record each IC-01 implementation contribution, path and named configuration. Primary/recovery labels distinguish implementation paths; they do not select a mode, settle conflicting authority or demonstrate fault independence.

Logical flows have stable names so candidate exchange allocations can identify their implementation transfers. Use a scoped internal-exchange allocation when coallocated responsibilities interact inside one controller; this records an implementation obligation without asserting an executed software call or measured latency. Preserve payload meaning through any transformation and identify unresolved timing, encoding, freshness, supply and fault contracts. Recovery management plans and commands; recovery actuation executes permitted propulsion. Physical shore capture and human pickup remain separate obligations.

Use native ports, connections and flows for interactions. A dependency means change impact or supporting basis, not transport of an item. A refinement points from the detailed representation to the element it clarifies. A constraint states a restriction; a decision records the chosen strategy and why. Review relationship meaning and endpoint types, not relationship counts.

For an engineering change, follow the affected path from mission need and operational interaction through logical responsibility, candidate realization, configuration, analysis and verification. Use native queries to inspect relationship endpoints and applicability. Record unresolved interfaces or assumptions where they belong; a missing engineering decision cannot be repaired by adding a generic dependency. Introduce a new abstraction when it clarifies a responsibility, supports reuse or enables a concrete analysis or verification question.

### Configuration, execution and evidence

Named configurations own design values and capability assumptions. For the IC-01 candidate, [BlueDogConfigurationIC01](configurations/ic01.sysml) defines `design` and `integration`; [design decisions](vehicle/decisions/design.sysml) record candidate and trade status. Project analyses bind a named subject and its assumptions to reusable calculations. An analysis must identify its subject, applicability and input provenance, and reject unsupported subjects rather than silently mixing configurations. Archived solutions can supply numerical initial guesses, but cannot silently supply current design values. Preserve exact recorded design values when establishing a baseline; extra decimal places do not imply measurement precision.

Maintain the distinction between descriptive scenarios, executed supervisory decisions, conditional numerical feasibility and accepted physical evidence. Required observations that are missing must not silently become confirmed capability. Qualification and recovery obligations belong in the [mission](archive/gorge/mission.sysml) and [vehicle requirements](vehicle/requirements/mission.sysml); [mission logic](vehicle/behavior/mission-policy.sysml) implements supervisory policy. State transitions, persistence and reset conditions must agree with those obligations. Test both fault entry and restoration, including interacting faults and event ordering where relevant, rather than inferring policy from a successful nominal run.

Report native pass, fail, inconclusive and error outcomes without collapsing missing input into success. Not-applicable is a separate scope decision (for example, inactive ocean-study requirements during a Gorge review), not a fabricated fifth native verdict. Analysis completion with a `reserveFits=false` output means the calculation ran; it does not mean the recovery route passed.

Existing immutable evidence retains its source revision, original policy and configuration. New outputs record the actual source hashes, model hash, runtime revision and named subject; a Git commit alone is insufficient when the source tree is modified. Never rewrite historical projections to make them describe the current boat.

For each applicable governing requirement, identify a credible verification strategy and its subject, conditions and method. Coverage links identify defined objectives; execution records identify what ran; accepted evidence and verdicts require an explicit assessment of applicability and limitations. Keep these distinctions visible in reports. Scope exclusions need an explicit model basis, and unexplained missing coverage remains an open issue. See the [runtime instructions](../docs/reference/model-runtime.md) for native requirement and architecture audits and named-configuration demonstrations.

### Standards and implementation limits

The language reference is [OMG SysML 2.0, Part 1, formal/2026-03-02](https://www.omg.org/spec/SysML/2.0/Language/PDF), particularly §§7.14–7.17 for interfaces, allocation, flows and actions, requirements, verification and §9.6 Requirement Derivation. The official [derivation library source](https://github.com/Systems-Modeling/SysML-v2-Release/blob/master/sysml.library/Domain%20Libraries/Requirement%20Derivation/DerivationConnections.sysml) provides the implication and distinct-end constraints. OOSEM supplies the iterative engineering progression from needs through logical/allocated architecture and V&V; it is not itself a SysML metamodel. See the [INCOSE method survey, §3.2](https://www.omg.org/sysml/MBSE_Methodology_Survey_RevB.pdf) (2008 historical guidance) and the [current OOSEM working group](https://www.incose.org/group/object-oriented-se-method-working-group/). [NASA logical decomposition](https://www.nasa.gov/reference/4-3-logical-decomposition/), [interface management](https://www.nasa.gov/reference/6-3-interface-management/) and the [2026 defense SE guidebook, §6.2.3](https://www.cto.mil/wp-content/uploads/2026/09/SE-Guidebook-2026.pdf) inform the project conventions for behavior, structure, exchanges and configuration. These conventions are local synthesis rather than a claim of full standards compliance.

The audit uses the accessible [INCOSE Guide to Writing Requirements v4 summary](https://www.incose.org/docs/default-source/working-groups/requirements-wg/guidetowritingrequirements/incose_rwg_gtwr_v4_summary_sheet.pdf): singular obligations, explicit conditions, appropriate abstraction and separate requirement/system verification. The [SE Handbook fifth-edition overview](https://www.incose.org/resources-publications/technical-publications/se-handbook/) establishes lifecycle coverage. The complete paid guide and handbook were not available in this run; no full-text compliance certification is claimed.

Keep OpenSysML pinned at the revision in the installer, lockfile and README. Its OOSEM and DocumentQueries packages are implementation libraries written in SysML, not OMG normative domain libraries. Native parsing and queries establish supported semantics; descriptive scenario actions do not acquire executable bodies from a diagram. Marine/structural adapters still expose some documented SI scalar vectors; these do not provide universal dimensional checking. The model uses typed quantities at architecture and energy interfaces where supported. The runtime's native missing-input errors can be opaque; preserve failure rather than infer a value.

Before relying on an MCP result, confirm the server's workspace and runtime revision match the checkout under review. Use the matching pinned CLI/client if they differ, and record the mismatch with the validation result. A successful check against a different checkout or runtime is not a regression result for this model.

Candidate interface payload context and parameterized applicability predicates live in `BlueDogArchitectureInterfaces`. They preserve the distinction between producer validity, consumer freshness, configuration/frame applicability and current command authority. No default freshness bound, synchronized clock or controller arbitration is implied. IF-01 through IF-05 record the outstanding engineering decisions; schema completion is not transport implementation or integration acceptance.

`BlueDogBehavior::Contracts` holds partial executable consumer and qualification-restoration actions. Keep producer validity separate from consumer usability, and command applicability separate from current operational permission. Recovery enable respects known nonqualifying state and a durable disqualification acknowledgment; the outcome record follows actual actuation disposition. Required timing, storage atomicity, scheduling and physical implementation remain explicit open issues, not consequences of an allocation. New-attempt initialization and watchdog restoration are different operations.

`BlueDogPlanningArchitecture` decomposes primary sailing guidance into situation
estimation, receding-horizon reach planning, tactical maneuver planning and
feedback control. Typed intent/plan/directive/feedback and uncertainty contracts
live in `vehicle/architecture/planning.sysml`; candidate algorithms live in
`vehicle/decisions/planning.sysml`. `BlueDogPlanningBehavior` contains only partial
executable arbitration, with model-owned boundary/fault cases. It does not
implement those algorithms or supersede existing supervisory permissions.
`BlueDogPlanningConfiguration` identifies IC-01 and NR-01 primary study contexts;
`BlueDogPlanningStudy` and `BlueDogPlanningVerification` separate planned
comparisons, native checks and missing physical evidence. Wave truth remains
outside operational planner inputs. Existing conceptual guidance and historical
results retain their original scope.

`BlueDogCommandScheduling` owns conceptual delivery, maneuver lockout, achieved
completion and cancellation decisions. Its typed action consumes explicit state
and presence flags; Python stores pending commands and trace records and supplies
dynamic observations. Numerical clock tolerance is distinct from physical timing
allowance. Native boundary and persistence cases reside in separate command
fixture, timing and state packages under `vehicle/verification/regression`.
This guidance allocation does not implement actuation permission, hardware
arbitration, synchronized clocks or durable command storage.

Verification methods use native `VerificationCases::VerificationMethod` metadata. They describe planned assessment work; they do not execute it or accept evidence. `BlueDogVerificationPlanning` separates intended IC-01 test configuration from actual article/procedure/instrument identity and records interface/durability integration plus recovery-use validation. Eligibility for an affirmative evidence claim is distinct from an acceptance decision. Numerical verification definitions require bound subjects and retain their native verdict logic; do not invent default inputs to populate a report.

`BlueDogAnalysisSafety` owns the initial Gorge hazard/control argument. Hazard
records identify configuration, modes, mishap, ownership and proposed controls;
native dependencies identify contributors, controlling requirements and planned
verification. Closure requires implementation/effectiveness and residual-risk
assessments plus actual disposition record identities. Review flags are supplied
assertions, not physical evidence or actual risk acceptance. Keep unassessed risk
explicit and do not import a military risk matrix as project policy. Reliability
rate aggregation also requires an explicit function partition, dependence treatment
and common-cause coverage basis.

`BlueDogConfigurationManagement` identifies study/input contexts, the intended
IC-01 installation and resource-accounting scopes. Native references preserve the
difference between current candidate, archived projection, numerical bracket,
shared assumptions and synthetic example. Source/model hashes identify a run;
archived geometry origin does not identify the current hardware revision. Budget
rows bind existing owners and declare boundary, mode, exclusions and closure work.
Do not add parents and children, replaced equipment, capacity states or main/recovery
accounts without their declared aggregation rules. Missing quantities stay unset,
and required peaks/identity records cannot be replaced with zero or review flags.

`BlueDogAnalysisAnalysisCredibility` attaches intended-use/domain/limitation metadata to
analysis definitions and configured/nested usages without changing archived results.
Its proposed-use precondition accepts supplied review assertions only. Review effort
and validation adequacy depend on the intended use; an infeasible design can be the
valid conclusion of a credible calculation. Never use tag coverage as validation.

Engineering decision information uses the project-defined
`EngineeringDecisions::DecisionRecord` item definition in
`libraries/decision-records.sysml`, following SysML 2.0 Part 1 §7.10. A record is
information acted on over time, not a physical component or an executable decision
node. The U01–U06 identifiers identify the retained open questions under
`BlueDogDecisions::OpenQuestions`. Record state
distinguishes retained working dispositions from open questions; it does not assert
formal approval, implementation or evidence acceptance. Preserve mixed constraints,
assumptions and strategy statements until their content is separately reviewed.
The native register includes eight design dispositions, six requirement-basis
records and six open questions.

Requirement-value and procedure-choice reviews remain metadata attached to their
subjects. `BlueDogRequirementsBasis::AllocationDecision` specializes the shared
`EngineeringDecisions::AllocationReview` metadata definition; its 80 existing
annotations retain their content, subject identities and acceptance flags. They
are review obligations, not 80 newly accepted decisions or executable branches.

`BlueDogDecisions::Context` adds scope, decision kind, responsibility,
criterion/comparison basis and reopening conditions to existing dispositions and
open questions. Actual record/authority/date/implementation identities stay absent
until known. Preserve the original question and owner on open-question items;
metadata context does not accept evidence. `BlueDogDecisions::TradeCriteria` distinguishes
six declared mandatory rig evidence groups from the provisional reliability study.
These groups are not exhaustive system acceptance. Native trade selection, an
engineering recommendation and an authorized actual decision are different records.

IC-01 is the no-solar integration reference. IC-03 is the solar-equipped comparison
with the same storage, explicit support allocations and separate illuminated and
zero-harvest conditions. IC-02 retains its older pack/PV geometry-screen identity.
`configurations/equipment.sysml` owns disjoint equipment allowances;
`configurations/energy-policy.sysml` identifies the retained main contingency and
resource scenarios. `analyses/configuration-mass.sysml` binds current values to
fingerprinted external shape metrics and rejects a mismatched shape. Its result
uses selected fixed-equipment/pack estimates with conditional structure/rig/drive inputs, not weighed hardware or new sailing evidence.
`analyses/installation-closure.sysml` separately requires paired mass and mode-power
estimates for selected active equipment, including support, coverage and peak limits.
Explicit passive applicability permits mass-only brackets and storage; it cannot hide active demand.
The selected component inventories live in `configurations/installation-shared.sysml`,
`installation-recovery.sysml` and `installation-storage.sysml`; native mass uses
selected estimates rather than allocation ceilings.
`analyses/configuration-energy.sysml` owns the bounded chronological comparison;
its assumptions and results cannot be silently used as accepted route/weather
credit. Integrated simulation records carry the synthetic sensing scenario ID.
