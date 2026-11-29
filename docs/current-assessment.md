# What the evidence supports, and what I need to learn next

**Assessment: 29 November 2026** · [Candidate results](results.md) · [Simulation studies](simulation-studies.md)

Blue Dog has a defined Gorge mission, executable engineering analyses and several design candidates. I use IC-01 as the integration reference for a first physical boat and NR-01 to examine what changes when the team supplies recovery. Neither is a qualified installation. The immediate design questions are whether the equipment fits with acceptable mass distribution, whether the observation pipeline works at its power allocation, and whether each recovery plan can work in the admitted conditions.

## Current assessment

The challenge is an unassisted sailing round trip from Bingen around buoy 16 near Stevenson and back. Every team must provide a recovery means. An onboard recovery system is optional when a separate team plan is provided; autonomous recovery is not required. Safety abort, capsize retrieval, flotation, retention, signaling and protected onboard energy apply to both recovery approaches. Intervention during the scored passage ends qualification.

| Configuration | Recovery and energy choice | Current evidence |
| --- | --- | --- |
| **IC-01** | Independent onboard shore recovery; no solar; 2,004.48 Wh main and 250.56 Wh recovery packs | **25.61 kg** conditional whole-vessel estimate; fixed-equipment budgets and declared 55-hour energy cases pass |
| **NR-01** | Team members retrieve the boat with a kayak; no onboard recovery system or solar; the same main pack | **20.62 kg** conditional estimate; no recovery-only mass, storage or standby load; primary safety-hold reserve retained |
| **IC-03** | IC-01 equipment and recovery with 0.20 m² solar and its installation support | **26.21 kg** conditional estimate; separate illuminated and zero-harvest energy cases, with no battery-reduction claim |
| **IC-02** | A geometry comparison with a nominal 0.2 m keel span and onboard recovery allocation | Passes its native appendage screen; retains a separate 1,300 Wh battery configuration and has no transferred mission or physical qualification |

The [configuration sources](../models/configurations/management.sysml) distinguish these designs from archived studies and synthetic examples. Their names identify maintained configurations, not immutable experimental specimens. Results need the source fingerprint as well as the name.

The [shared equipment](energy.md#shared-equipment-and-its-demand) uses one C6490 primary application processor, four active camera sectors in opposite-orientation banks, navigation, AIS, cellular telemetry, signals, retained records and protected distribution. Sailing electronics are estimated at **13.71 W in suitable daylight / 17.05 W with sailing lamps on**. The main pack weighs **10.16 kg** including support. IC-01's independent recovery adds **4.990 kg**, including its battery. Manufacturer specifications and project assembly estimates have separate entries in the [source register](../evidence/sensing/2026-11-29-installation/sources.json).

Fixed-equipment accounting is complete at the engineering-estimate level. It does not demonstrate physical placement, center of gravity, wiring, thermal behavior or installed performance. The custom carrier and camera drivers need development; complete-pipeline power, signal performance and recovery thrust need measurement. Rig and sailing-actuator selections remain open. I have no current coupled sailing result establishing feasibility at these equipment masses.

The [NR-01 team plan](../models/missions/team-recovery.sysml) assigns retrieval to team members with a kayak. Personnel, kayak capacity, access points, communications-loss localization, weather/night limits and response time need evidence. Its two-hour primary safety hold is a provisional energy allocation, not a demonstrated kayak arrival time. IC-01 instead needs evidence for independent startup, observation, steering, usable backup capacity and upright/inverted thrust.

IC-01 also has a strict [appendage-screen](../models/analyses/appendages.sysml) failure: its recorded keel aspect-ratio margin is approximately −2.2 × 10⁻¹². Numerical search tolerance does not turn that into a passed requirement. IC-02 uses the nominal boundary dimension but supplies no manufacturing margin or physical clearance evidence.

| OOSEM area | Available basis | Evidence still needed |
| --- | --- | --- |
| Mission and requirements | Independent challenge rules, course proposal, configuration-specific recovery allocations and planned verification objectives | Accepted course/access conditions and configuration-specific operating criteria |
| Logical architecture | Responsibilities, exchanges and descriptive scenarios; native supervisory permissions, abort and qualification persistence | Estimators, timing, message validity, scheduling and achieved control behavior |
| Physical architecture | Selected IC-01/NR-01 equipment estimates and IC-01 controller/supply allocations | Packaging, detailed interfaces, fault isolation, thermal behavior and installed center of gravity |
| Trades and analysis | Native calculations, numerical search, bounded mission studies and three rig concepts | Comparable evidence for the current candidates, measured aerodynamic/hydrodynamic and structural inputs |
| Verification and validation | Defined methods, subjects and objectives; executable model and tooling checks | Identified test articles, procedures, instruments and accepted physical results |

## Integrated simulation evidence

The [study guide](simulation-studies.md) identifies the configuration behind each result. The archived 15 October IC-01 integration uses a 1,300 Wh main pack and supplied observation/recovery capabilities. Its local course, encounter and casualty results support those assumptions, not the current selected installation or full Gorge qualification. The 1,450 Wh PV-equipped sizing replay is another distinct record. A completed calculation is not evidence that their margins survive a different mass, power budget or recovery allocation.

Current native analyses establish equipment accounting, the declared energy profiles, and the NR-01/IC-01 split in abort response. NR-01 enters a nonqualifying team-retrieval wait; IC-01 requests onboard recovery. Restored observations do not clear the abort. The continuous recovery simulator models onboard motion and drift; it does not predict kayak localization or interception.

The [encounter studies](encounter-feasibility.md) distinguish received observations from independent simulated truth and keep missed targets, incomplete trajectories and unsupported maneuvers visible. Navigation-rule assessments use declared vessel and context facts. The bounded replay does not establish installed detection accuracy, full navigation compliance, safe impaired-sensing recovery or a calibrated mission-success probability.

The [failure analysis](reliability.md#how-avoidance-can-fail) identifies common causes across power, sensing and control. Its mitigation actions remain open. Modeled redundancy and successful fault-tree execution do not demonstrate physical independence or measured failure rates.

## How the tooling supports the assessment

SysML owns requirements, configurations, engineering equations, executable policy and analysis objectives. OpenSysML resolves the model, executes native analyses/actions and supplies semantic queries. Python handles numerical geometry, quadrature, SciPy search and external-tool integration. Repeated numerical evaluations use compiled exports of selected SysML calculations; ordinary model operations use the native API. [The modeling method](methods/modeling.md) and [runtime reference](reference/model-runtime.md) explain these boundaries.

Search checks the selected fixed-equipment accounting and parameter bindings before optimization. Conditional allocation studies are reported separately from installation-screened results. Numerical screens, model consistency and physical qualification are distinct conclusions. OpenVSP/VSPAERO supplies external aerodynamic evidence; parts of its study definition remain in Python, so the aerodynamic evidence loop is not entirely model-driven.

<a id="review-gates-scaled-to-one-project"></a>
## Choosing the next work

1. **Package the current candidates:** establish equipment locations, complete swept envelope, wiring/access and mass distribution, then reassess resistance-domain applicability and sailing performance.
2. **Measure observation and power together:** validate the four-stream C6490 pipeline, target detection/ranging, delivered-track age, thermal state and whole-installation demand.
3. **Demonstrate the selected recovery means:** establish the kayak team's retrieval envelope for NR-01, and independent startup, thrust, steering and approach performance for IC-01.
4. **Resolve rig and structure:** compare the rig alternatives on the same mission cases, measure material/joint/actuator behavior, and use the supported inputs in bounded replay and physical trials.

## Let risk select the next investigation

The [risk inventory](../models/analyses/development-risks.sysml) connects each concern to requirements, analyses and decisions. It complements the design failure modes and effects analysis (DFMEA), which examines how components and functions can fail. Traffic sensing and casualty recovery lead because they can determine the architecture; structural, wing, energy and model-coverage uncertainty also remain open.

### Technical risk cube

The explorer links each risk to its evidence and next investigation. The [native risk inventory](../models/analyses/development-risks.sysml) is also available as a reference.

```risk-explorer
{"src":"https://davidingraham.github.io/sv-blue-dog/assets/risk/risks.json"}
```

All six current entries are **technical risks**, including uncertainty in model credibility. Safety consequences inform their technical severity; they do not make these entries a separate operational-safety assessment. Cost, schedule and operational risks belong in separate inventories and cubes, with criteria appropriate to each kind. No assessments of those kinds are recorded yet.

**Risk ratings: 15 October 2026.** The cube supports concept selection and integrated-test planning. Its vertical axis expresses the prospect that an identified limitation forces redesign or a narrower operating envelope. Its horizontal axis expresses the credible consequence if the issue remains unresolved. These are qualitative engineering judgments, separate from measured probabilities of an accident during a voyage.

<details>
<summary>Rating definitions and evidence needed to resolve a risk</summary>

Likelihood classes are **Remote** (strong evidence against a material change), **Unlikely** (supported margins with limited outstanding concerns), **Possible** (a plausible challenge with insufficient evidence either way), **Likely** (specific evidence points toward a material change or restriction), and **Demonstrated** (a current limitation already restricts the conclusion). Missing evidence alone does not automatically make a risk likely.

Consequences are **Negligible** (no meaningful effect on the decision), **Minor** (local adjustment), **Moderate** (subsystem redesign or bounded loss of capability), **Major** (concept-level rework, mission noncompletion or an unsupported operating envelope), and **Critical** (credible loss of safety, flotation or recovery functions, including exposure of other river users). These classes have no numerical probability meaning and are not multiplied into a risk score. Green, yellow and red cells show low, moderate and high qualitative risk bands, increasing toward the upper-right corner. The color is an assessment aid, not a residual-risk acceptance decision.

I use these provisional judgments to choose investigations. All six risks remain open. Confidence describes the support for the development judgment, not confidence that a physical failure will occur: low for largely unmeasured assumptions, medium for specific but indirect analytical evidence, and high where the limitation is directly demonstrated.

Traffic sensing and casualty recovery lead the safety investigations. IC-01 has nominal energy headroom, but simultaneous sensing performance, installed demand and power isolation still warrant early measured-load work. Structural and wing evidence constrain the design alternatives; scenario coverage constrains every mission conclusion. The bounded simulations do not resolve these physical evidence gaps.

### Risk reduction and closure

I have no measured probabilities for these risks. An unknown probability is not a low probability, and successful software checks alone do not justify reducing a physical risk rating. I need evidence that addresses the failure mechanism and operating conditions before deciding whether the remaining risk is acceptable.

For each investigation, I will identify the configuration, predicted observable, uncertainty and decision it could change. I will use the result to reassess the risk and choose the next action. A risk remains open until evidence supports an explicit disposition; that may require a narrower operating envelope or a different architecture. I will add risks when analysis or experiments reveal omissions. The inventory complements the failure analysis; it does not authorize field trials.


</details>

<a id="engineering-record"></a>
## Reading the evidence

For each result I need the engineering question, configuration, conditions, observable, uncertainty and decision it could change. The [study guide](simulation-studies.md) supplies those boundaries for the available simulations.

| Evidence | What it establishes |
| --- | --- |
| Model and software checks | Consistency and implemented behavior for supplied inputs |
| Sizing and mission simulations | Conditional predictions within the stated model domain |
| Physical verification | Whether an identified tested installation meets its criterion |
| Model validation | Agreement with independent measurements and the limits of useful prediction |

A component result transfers to a candidate only when its installation and conditions support that inference. Missing, failed and inconclusive evidence remains visible.

<details>
<summary>Method references by engineering layer</summary>

<a id="mission-definition"></a>
### Mission and requirements

[Story](restarting-sv-blue-dog.md), [operating conditions](operating-constraints.md), [architecture](architecture.md) and [requirements](requirements.md).

<a id="virtual-design"></a>
### Architectures and analysis

[Candidate results](results.md), [sizing method](sizing.md), [rig comparison](sail-trade.md), [energy](energy.md), [recovery propulsion](recovery-propulsion.md) and [reliability](reliability.md).

<a id="detailed-design"></a>
### Physical realization

[Structure and recovery](structures-and-recovery.md) connects the candidate to construction, interfaces and measurements needed for the first build.

<a id="physical-validation"></a>
### Verification and validation

[The evidence plan](validation-plan.md) connects component and integrated experiments to their questions and operating conditions.

<a id="model-credibility"></a>
### Model credibility

[Modeling methods](methods/modeling.md) explain how requirements, assumptions, calculations and evidence stay connected. Dedicated stakeholder views and detailed physical interface definitions remain unfinished; drawing them does not substitute for the missing engineering evidence.

</details>
