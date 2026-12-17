# Reading the design through the model

**Historical study** · [Scope](../../archive.md) · [Current science mission](../../index.md)

**OOSEM:** Methods · [Maturity assessment](../current-assessment.md)

I want to be able to follow a design decision back to the mission that caused it. This is how I use SysML to keep requirements, rationale, architecture and verification connected in the [current assessment](../current-assessment.md). It starts with mission intent and ends with links that make later design decisions and test results easier to interpret.

For SC-01 I begin with a question about the river. If the boat visits a station but the reference instrument is offline, can I still compare the two sites? The [requirements](../requirements.md) keep the observation and its missing reference visible. The [verification plan](../validation-plan.md) identifies how I intend to check that behavior. A planned check tells me what evidence I still need.

The [archived passage](../../archive.md) gives a compact example of requirement refinement. Ordered gate crossings refine the challenge's course-completion obligation. The publisher reads the statement and relationship below from that model.

```sysml-view Page_methods_modeling_0::course direction=BT statements=true
package Page_methods_modeling_0 {
    private import StandardViewDefinitions::*;
    private import DiagramLayout::*;
    view course : GeneralView {
        filter @SysML::RequirementUsage;
        expose GorgeChallenge::courseCompletion;
        expose BlueDogRequirements::roundTrip;
        metadata Layout about GorgeChallenge::courseCompletion { x = 0; y = 0; }
        metadata Layout about BlueDogRequirements::roundTrip { x = 0; y = 200; }
    }
}
```

Derivation, refinement and design motivation answer different questions. A requirement derivation asserts that satisfaction of the original requirement implies satisfaction of its derived requirements under the stated conditions; passing the children alone does not prove the parent. A refinement makes a referenced obligation more precise. A dependency with rationale records a design motivation without claiming that satisfying it proves the originating requirement.

Architecture satisfaction links assert that their subject satisfies the referenced requirement. At this stage they record an intended design claim that still needs evidence. Allocations separately map logical responsibilities to candidate equipment. Verification cases identify the evidence needed to establish compliance. An optimizer's converged candidate is analysis evidence under its assumptions; it is not a completed physical verification.

The Markdown source owns this explanation and the scope of each view. The imported SysML owns the requirements, relationships and rationale. The publisher validates temporary view definitions and generates the completed page without editing this source.

Read the normative conditions and supporting metadata in the [vehicle requirements](../../../models/vehicle/requirements/mission.sysml), [independent challenge](../../../models/archive/gorge/gorge-challenge.sysml), and [verification plans](../../../models/vehicle/verification/planning.sysml). The [design decisions](../../../models/vehicle/decisions/design.sysml) and [source evidence](../../../models/evidence/sources.sysml) preserve the rationale behind the analysis choices.


## Requirements versus design assumptions

A challenge obligation motivates a function; it does not uniquely determine a material modulus, laminate thickness or sensor accuracy. I keep explicit owner constraints, functional acceptance, provisional performance allocations and selected strategies distinct with [requirement-basis metadata](../../../models/vehicle/requirements/basis.sysml). Each numerical allocation has an attached review annotation identifying its source, applicability, owner, needed measurements, margin basis and closure action. An unrecorded value-selection justification remains open; retaining a limit does not accept it. Assessment and release obligations identify the responsible role and work product. The two provisional reliability objectives are explicitly marked as studies, so their numerical comparisons cannot silently become binding mission obligations. A dependency records a selected design basis; a derivation records an implied obligation under explicit conditions.

Engineering decision records use a shared [item definition](../../../models/libraries/decision-records.sysml). SysML items can represent identifiable information acted on over time; parts represent systems or components that can perform actions. The decision register includes working policies, baselines, preferences, mixed design-basis statements and unresolved questions. Its record states describe existing content without claiming approval or implementation. Value-allocation and procedure-choice reviews remain metadata on the requirements and procedures they concern. The element choice follows [SysML 2.0 Part 1, §7.10](https://www.omg.org/spec/SysML/2.0/Language/PDF); the record content is project tailoring.

The material and geometric constants used in preliminary sizing live in the [structural analysis basis](../../../models/analyses/structural-basis.sysml). They let me explore a candidate before measurements exist. Qualification instead checks supported material bounds and applicable load, functional and site limits. Missing evidence cannot produce a passing executable requirement. Lower measured stiffness or strength means revisiting the geometry or reinforcement, not rejecting a material for missing an assumed property.

```sysml-report BlueDogRequirementBasisDocuments::Summary
```

<details>
<summary>Current allocation justification, process responsibilities and closure plans</summary>

```sysml-report BlueDogRequirementBasisDocuments::ClosurePlans
```

</details>

Archived runs retain their original inputs and claims. A passing numerical screen supports a candidate under those assumptions; measured stiffness, strength and operating loads are needed to establish physical compliance.

## Following executable decisions

The [mission supervisor](../mission-simulation.md#executable-supervisory-logic) connects logical scenarios to decisions during a simulated voyage. Its actions govern event responses, sailing permission and abort latching. The resulting trace records the input facts and decisions, so a trajectory can be read alongside the behavior that produced it. Scenario dependencies and the logical-supervision allocation identify the architectural responsibility being exercised.

For example, a loss of communications can coexist with continued autonomous sailing, while a safety abort queues its alert and proceeds toward recovery. Regression scenarios check these distinctions, including the persistence of an abort after observations recover. A separate model calculation classifies the observed mission outcome. Behavioral execution and outcome assessment answer different questions, and neither supplies the physical evidence for an installed controller.

The [simulation studies and their limits](../simulation-studies.md) describe the vessel, environment and behavior assumptions used in each assessment.

## Running and reading the model

OpenSysML parses and executes the model, supplies document queries and renders
its native diagrams. A companion validates and draws failure trees from those
native model facts. Python coordinates geometry, external evidence and the
numerical search. The equations and acceptance criteria stay in SysML.

That separation lets me ask the same engineering question from a script, a
modeling tool or an agent. The result still depends on the declared inputs and
on whether the model represents the behavior that matters. A successful software
check establishes implementation consistency; physical evidence establishes
whether the boat behaves as predicted.

The [contributor guide](../reference/authoring.md) explains how to reproduce the
site. The [runtime reference](../reference/model-runtime.md) covers calculation
records, generated interfaces and numerical execution.

## From the model to a design decision

The model is the source for engineering definitions and configured assumptions. External measurements and simulations are evidence with their own provenance; importing them does not make them physical truth or an accepted requirement result.

```mermaid
flowchart TB
    accTitle: Model execution, numerical search and external evidence
    accDescr: SysML defines the engineering question and policy. OpenSysML executes native analyses and exports selected numerical calculations. Python performs search and geometry using those calculations. External aerodynamic evidence feeds the numerical analysis. Recorded results and measurements inform a reviewed model or configuration change.
    subgraph model["Authored SysML model"]
      config["Requirements, configurations, equations and analysis objectives"]
    end
    subgraph native["OpenSysML runtime"]
      api["Queries, analyses, actions and verification"]
      export["Export selected numerical calculations"]
    end
    subgraph numerical["Numerical tooling"]
      compiled["Generated C + host compiler: shared libraries"]
      search["Python: SciPy search, geometry and integration"]
    end
    subgraph external["External evidence"]
      aero["OpenVSP / VSPAERO"]
      measured["Component and vessel measurements"]
    end
    config --> api
    config --> export --> compiled
    compiled <--> search
    api -->|"Configuration, admission and objectives"| search
    config -.->|"Some sweep settings; grid coverage remains partly Python-owned"| aero
    aero -->|"Aerodynamic data with provenance"| search
    search --> results["Recorded results, domain limits and candidate comparisons"]
    api --> results
    measured --> review["Engineering review of assumptions and decisions"]
    results --> review
    review -->|"Explicit configuration or model change"| config
```

OpenSysML does not need a generated C library to run an ordinary calculation or analysis. Compilation serves repeated numerical evaluations in optimization and simulation. Python owns the numerical search and geometry algorithms; it obtains the engineering equations and applicable criteria from the model. The current external aerodynamic loop is partial: heel/convergence settings are model-owned, while the main polar-grid ranges remain in the Python driver.

Constraint enforcement occurs at several boundaries. Native model checks resolve definitions and relationships. Fixed-equipment admission checks the selected configuration before search. Numerical input checks and feasibility margins constrain each evaluated design. A native verification objective assesses its supplied subject and evidence. Passing an earlier boundary does not imply passing the later ones, and none alone qualifies the physical boat.

Recovery illustrates why allocation matters. The challenge requires a team recovery means, not autonomous shore travel. IC-01 assigns recovery to onboard equipment; NR-01 assigns retrieval to team members with a kayak. Their onboard energy obligations therefore differ, while safety abort and persistent disqualification remain common. The [recovery allocation](../../../models/archive/gorge/recovery-allocation.sysml) and native responses express that distinction without another Python rule set.

## Native OOSEM roles

The architecture uses the pinned [OpenSysML OOSEM library](https://github.com/Open-MBEE/OpenSysML/blob/df402e904b2d227aef4718b908adcf3630241706/docs/project/oosem-library.md) for system context, actors, logical responsibilities, hardware, nodes and logical scenarios. This is an OpenSysML method library expressed in SysML, not a separate Blue Dog workflow engine. The [method model](../../../models/vehicle/architecture/operational-scenarios.sysml) holds package classifications, scenario refinements and allocations; diagrams import that model through native `LogicalScenarioView` definitions.

I connect each function's use case to a logical scenario, allocate its actions to responsibilities, then describe the candidate physical realization and its verification evidence. Typed items describe information crossing action boundaries. Model links identify intended scope; the executable subset is described separately from behavior awaiting implementation.

Requirements packages carry OOSEM roles. Individual requirements express derivation, refinement and independent owner constraints through their relationships. I classify requirements at package level because the pinned library's direct parent-level derivation checks do not cover every same-level decomposition or independent owner constraint used here.


## Reusing failure-analysis views

The [reliability analysis](../reliability.md#how-avoidance-can-fail) uses library
event and gate types, standard causal connections and review records. A new
failure tree declares its inputs and connections, then exposes the relevant
events in a `FaultTreeView`. A new DFMEA review owns its rows; the reusable
`ReviewRows` query selects those rows by type. Neither needs project-specific
Python diagram or table code.

The [redundant-power example](../../../tests/tooling/fixtures/failure-analysis/review-example.sysml)
shows the same definitions applied outside Blue Dog. The
[library guide](../../../libraries/failure-analysis/README.md)
describes the supported qualitative subset and rendering limits. The reusable
view controls presentation; it does not establish that the causal argument is
complete or that its safeguards work on the boat.
