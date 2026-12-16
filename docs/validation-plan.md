# From virtual evidence to water trials

[Science mission](index.md) · [Gorge archive](archive.md)

## What would establish a useful campaign?

First, agree on a single observation product and its acceptance limits. Bench-test timestamps, depth and position metadata against an independent record. Drop observations, reboot during storage, repeat an upload and check that one scheduled slot can earn at most one credit. A deployment without any accepted match has undefined cost per accepted match.

Before a supervised pilot I need evidence for traffic coverage, recovery access, energy reserve, pack isolation and the loaded boat’s stability. Compare the mobile record with an independent reference. Include invalid data, missed launches and all service effort in the campaign report. Expand the reach or duration only when the prior conditions remain supported.

```sysml-report BlueDogScienceRequirements::Checks
```

These procedures are planned. Software checks exercise model decisions. No physical or scientific acceptance follows from a software pass. [Review evidence status](current-assessment.md).

## Validating the sampling purpose

The [HAB and methane study](ecological-sampling.md) supplies scientific-system models and proposed observation tasks. Its native checks establish traceability. HAB validation needs independent reference collection, sample-integrity and preservation checks. Methane concentration mapping needs calibrated references, response/transport lag, speed/depth and fouling tests; flux instruments need separate leakage, disturbance, bubble partition and unattended-cycle tests. Both need synchronized context, explicit missing records and full campaign costs. These are planned investigations, not executed scientific validation procedures.

The [persistent-monitoring screen](simulation-studies.md#persistent-river-monitoring) adds virtual checks for current compensation, insufficient propulsion, reserve crossing, missing observations, dwell reset, ordered repeat circuits and persistent mooring loss. A smaller time step checks numerical sensitivity. These checks test the execution mechanism; physical validation still needs measured propulsion and full installed power, local multiweek environmental histories, mooring loads and sensor drift/fouling. The first water comparison should pair a fixed reference with repeated mobile transects, retain missed intervals, and measure servicing effort over the same campaign. Assess concentration accuracy separately from any inferred or directly measured flux.

The [dock study](../models/configurations/dock-monitoring.sysml) also needs independent force-addition, wave-direction, thrust-saturation, charging-interlock, retry, outage/recovery and event-order checks. Physical tests must measure both directions of travel, combined sail/motor thrust and power, capture success versus current/wind/waves, charger losses, failed-return reserve and repeated release. Test payload response and calibration separately: completing a circuit with a working sensor still does not accept its chemical measurements. An independent multiweek pilot should retain missed surveys, dock downtime and human interventions, and compare the mobile contribution with a fixed-only reference.

The [wave-coupled comparison](../models/vehicle/verification/wave-monitoring.sysml) needs three linked physical experiments before it can support a propulsion selection:

1. Measure each installed configuration's mass, center of gravity, drag and motor thrust/power over advance speed. Include the furled rig and actual appendages. Measure sail forces and actuator demand under steady apparent wind before attributing an energy benefit to combined propulsion.
2. Identify heave, pitch and roll amplitude and phase with free-decay and controlled-wave tests. Synchronize motion, mast apparent wind, speed through water, GNSS, rig loads, motor electrical power and propeller immersion. Test both directions and oblique waves, including ventilation and re-entry. Use separate calibration and validation cases; changing damping until one run agrees is not independent validation.
3. Pair mobile measurements with independent scientific references. Measure intake air entrainment, response lag, motion bias, fouling and calibration drift, then exercise sheltered capture/charge cycles and progressively longer river deployments with recovery support. Navigation speed, valid concentration measurements and flux accuracy need separate verdicts.

Published work supports these test mechanisms, not the study's numerical coefficients: [Akiyama et al.](https://doi.org/10.3390/jmse11061104) couple sailboat dynamics with environmental and control models, [Augier et al.](https://doi.org/10.1016/j.jweia.2011.11.006) measure unsteady apparent wind and rig loads, and [Huijgens et al.](https://doi.org/10.1080/20464177.2022.2138736) demonstrate ventilation/propulsion interactions. The [source register](../models/evidence/wave-monitoring.sysml) records access and transfer limits.

The longer-term [environmental sampling goal](../models/missions/goals.sysml) needs a separate validation argument: do the measurements answer a useful Columbia River ecological question at an affordable cost? I will compare a harmful-algal-bloom use case and the methane pilot with prospective data users. For methane, compare the incremental value of repeated mobile maps with fixed-only observations and conventional collection under the same spatial/event support. Local holdings, useful products and acceptance criteria remain to be agreed before choosing the first pilot.

Before a sampling demonstration, I need an identified payload and vessel configuration, a protocol, measurement and sample-handling quality criteria, calibration and location/time/depth records as applicable, an independent reference method, and a full cost basis covering deployment, retrieval, servicing and analysis. There is no selected payload or executed scientific validation procedure yet. A successful Gorge passage establishes neither ecological data quality nor affordability.

## Archived passage study

<details>
<summary>Historical configurations, calculations and engineering references</summary>

The [Gorge baseline](archive.md) below retains its original study assumptions. References to a current candidate, required voyage or qualification apply within that historical context only. Use the [SC-01 register](requirements.md) for the active mission.

**OOSEM:** Verification, validation and learning · [Current assessment](current-assessment.md)

Which measurements could change the boat I build? IC-01 gives me a specific geometry, load budget and recovery architecture to challenge. I will start with experiments that could force a different sensor, propulsion system, rig or structure, then integrate the supported choices into the first boat.

For the IC-01/IC-03 comparison, measure complete installed mass and bus demand, then establish route/season irradiance and sail/mast shadow histories. Exercise no-sun periods, charge saturation and support consumption before reducing battery capacity. Recheck resistance-domain applicability before expensive sailing solves. The synthetic sensing envelope is not a camera acceptance result, and the main-bank contingency is not a qualified backup power path.

NR-01 needs a different recovery demonstration: team members must locate, intercept, secure and retrieve the loaded boat using a kayak, including capsize and unavailable vessel communications. Review personnel, kayak capacity, launch/access points, weather and darkness limits, and measured response time against flotation and the onboard safety hold. The [planned kayak verification](../models/archive/gorge/challenge.sysml) remains inconclusive. IC-01 retains its separate onboard-recovery trials; a successful kayak retrieval does not qualify its motor path.

## What I need to establish

I organize verification around the [current Gorge obligations](requirements.md): mission qualification, safe autonomous operation, usable energy and recovery reserve, environmental survival, construction and handling. The model identifies current product and process requirements and provisional reliability study objectives, with configuration-specific applicability and verification objectives. Retained ocean-study statements are inactive; repeated-operation objectives remain separately scoped. They do not set acceptance criteria for the Gorge boat.

A defined objective says what must be assessed. A procedure says how to collect the evidence. An executable predicate evaluates supplied inputs; an analysis or simulation supplies evidence within its validity domain. Physical testing establishes what an identified installation actually does. I can accept a claim only when the evidence addresses its criterion and conditions. The planned cases remain inconclusive when that evidence is absent; a simulation pass does not establish physical qualification.

I check the model itself with executable reference scenarios. These cover appendage
geometry, structural limits, energy histories, sailing and recovery estimates,
encounter timing, evidence eligibility and supervisory state sequences. Each case
supplies observations to the production model and compares its result with an
explicit reference expectation. Boundary cases include missing observations,
expired commands, failed criteria and restored inputs after an abort. The
[model conventions](../models/README.md) describe how these cases remain separate
from vessel verification evidence.

The numerical solvers still need independent benchmarks, and the simulator still
needs integration checks for achieved motion and event ordering. A correct policy
decision does not establish that sensors, storage or actuators can carry it out.

## Qualifying the firmware simulation environment

The [firmware and full-mission simulation contract](mission-simulation.md#firmware-and-full-mission-validation) defines production-code execution, scene generation, operational sensor interfaces, achieved response and Monte Carlo evidence. Its [five planned verification objectives](../models/verification-system/verification.sysml) remain inconclusive. Before crediting firmware validation, I need interface parity and timing checks, independent dynamics/sensor benchmarks, replayable complete missions, correctly accounted statistical campaigns and an intended-use validity argument. Calibration scenes must remain separate from held-out validation scenes.

The next useful implementation demonstration is one identified firmware build receiving a rendered encounter through its real sensor interface and commanding the closed-loop plant, with synchronized truth, observations and commands retained. That establishes an integration boundary; full-mission sampling and configuration-specific recovery follow, with claim scope expanding only as supporting fidelity evidence becomes available.

For the [navigation and heave trial](simulation-studies.md#how-well-can-the-controller-estimate-heave), I would first measure the sensor’s mounting offset and its clock relative to a separate motion reference. Record raw packets while the boat rests, heels and turns, then repeat with the drives running to expose magnetic interference. Fit alignment and noise on one set of records. On another, compare height, amplitude, phase and unavailable time through startup, lost fixes, sensor interruption and recovery. Repeat on the controller under load to measure deadline misses and power demand.

For the [estimation trial](simulation-studies.md#what-can-the-boat-infer-while-turning), I would repeat a transect on both tacks with an independent current reference and synchronized water-relative velocity. Reserve complete passes for validation. Include weak flow, changing flow and long straight segments where a reliable estimate should disappear. Check how often the errors fall within the reported uncertainty, how long reacquisition takes and whether returns from two instrumented passing vessels keep their identities through occlusion. Check heave forecasts against measured hull motion at each promised time before testing any effect on sampling.

Before choosing a [water-speed instrument](simulation-studies.md#does-a-water-speed-log-justify-a-service-visit), I would tow a removable mount past an independent reference at low speeds and on both tacks. Measure conductivity, alignment to the hull, separation from the satellite antenna, timing, local flow and current draw. Log clean and fouled performance alongside fixed-station observations. Record the time and trips required for cleaning, including work that fits within a planned manual charging visit. A useful trial must distinguish a better estimate from a change in the number of accepted science visits.

## Planning and maneuver evidence

The [hierarchical-planning verification](../models/vehicle/verification/planning-guidance.sysml) covers primary sailing in separately identified IC-01 and NR-01 configurations. I need to establish that optimizing a sequence of legs improves the passage objective over local heading selection, and that tactical feedback keeps those plans feasible when a tack is delayed or fails. The [candidate comparison](../models/analyses/planning-study.sysml) has no executed performance result yet.

First, native checks exercise the partial arbitration contract: initiation/completion boundaries, missing observations, stale plan context, replacement while committed, interruption and restart. Then shared firmware must demonstrate actual delivery, state ownership, solver time limits and target execution with INS, modem and storage activity. These checks do not qualify a physical tack.

Wave-conditioned maneuver trials require an independent motion/wave reference, identified hull/rig/actuators and held-out conditions. Compare a supported conventional procedure with adaptive or predictive tactics across approach speed, wind, wave direction/phase, steepness and crossing seas. Feed the planner estimated encounters with realistic latency and uncertainty; retain exact simulation truth only for assessment. Count failed, interrupted and unsupported maneuvers alongside successful ones. Objective weights, permissible risk, horizon lengths and deadlines need an explicit basis before algorithm selection.

## Methods, configurations and acceptance

The native method register distinguishes inspection, analysis, demonstration and test. Its annotations describe planned work. The existing procedures retain their conditions; future missions and reliability study objectives keep separate applicability. No method tag supplies an execution record or an acceptance decision.

<details>
<summary>Planned methods and their verification objectives</summary>

```sysml-report BlueDogVerificationDocuments::MethodRegister
```

</details>

The [integration and recovery-use plans](../models/vehicle/verification/planning.sysml) identify the intended IC-01 design and assembly. Actual article, released procedure and instrument identities remain unset. The interface bench plan checks command/permission applicability, durable disqualification, restart and physical motor-enable timing. The recovery-use plan combines product criteria with the operator's complete approach, capture, retention and one-person pickup task.

<details>
<summary>Candidate configurations and missing execution details</summary>

```sysml-report BlueDogVerificationDocuments::IntegrationRegister
```

</details>

Before accepting a claim, I need evidence that was executed on an identified applicable subject, under controlled procedures and conditions, with adequate measurement, uncertainty and provenance. The native eligibility calculation makes those preconditions visible; its result does not decide acceptance. A failed test can be valid evidence even though it cannot support an affirmative claim. Unresolved anomalies and incomplete observations stay in the record.

This follows [NASA verification](https://www.nasa.gov/reference/5-3-product-verification/) and [validation guidance](https://www.nasa.gov/reference/5-4-product-validation/). Three numerical verification definitions in the energy and reliability models require bound subjects before execution; the method table does not evaluate them without inputs. Existing planned physical cases remain inconclusive, and historical sizing evidence retains its original configuration and unaccepted status.

## Navigation-rule entry review and adjudication

The challenge's C-007 requires the [U.S. Inland Navigation Rules](https://www.ecfr.gov/current/title-33/chapter-I/subchapter-E) and applicable local provisions. Before entry approval, the organizer reviews the identified boat, course, propulsion modes, operating conditions and current rule/notice baseline. The entrant supplies applicability decisions, justified exclusions, observation and maneuver limits, predeclared acceptance criteria and supporting demonstrations. Unsupported conditions cannot enter the admitted operating envelope.

The [Blue Dog verification cases](../models/vehicle/verification/requirements.sysml) each verify the independent `GorgeChallenge::navigationRules` and link to their legal sources:

| Model case | Source and review scope |
| --- | --- |
| `InlandApplicabilityVerification` | [Rules 1–3](https://www.ecfr.gov/current/title-33/chapter-I/subchapter-E/part-83/subpart-A): jurisdiction, definitions, responsibility and exceptions |
| `InlandLookoutAndAvoidanceVerification` | [Rules 5–8](https://www.ecfr.gov/current/title-33/chapter-I/subchapter-E/part-83/subpart-B): lookout, safe speed, risk and avoidance |
| `InlandEncounterConductVerification` | [Rules 11–18](https://www.ecfr.gov/current/title-33/chapter-I/subchapter-E/part-83/subpart-B): sailing, overtaking, other relevant encounters and give-way/stand-on duties |
| `InlandChannelAndVisibilityVerification` | [Rules 9, 10 and 19](https://www.ecfr.gov/current/title-33/chapter-I/subchapter-E/part-83/subpart-B): channels, applicable traffic separation and restricted visibility |
| `InlandSignalsVerification` | [Rules 20–37 and applicable annexes](https://www.ecfr.gov/current/title-33/chapter-I/subchapter-E): lights, shapes and sound signals across operating modes |
| `NavigationRulesEntryAndAdjudicationVerification` | C-007 and C-028–C-032: entry evidence, responsibilities and consistent qualification decisions |

All six cases remain **inconclusive**. They provide a structure for assessing compliance, not a finding that Blue Dog complies. The applicability review must account for provisions beyond these grouped cases where relevant. Physical demonstrations, simulation evidence and unresolved gaps remain distinct; passing a limited software rule subset cannot close C-007.

After an attempt, the organizer reviews retained observations, commands, motion history and independent evidence where available. A collision, established rule breach or unsafe conduct requiring intervention disqualifies the attempt. Operator intervention or motor use ends qualification even when it prevents a breach; compliant autonomous avoidance does not by itself do so. Insufficient evidence leaves qualification unconfirmed. Record the reason for each decision. Demonstrations must use controlled conditions without staging hazardous encounters with uninvolved users.

## Start with measurements that change a decision

For the [ship control budget](simulation-studies.md#what-does-it-cost-to-sample-a-strip), I would replay the same inertial, magnetic, satellite and wind reports through the controller on the intended board. Measure elapsed cycles and supply current through a delayed fix, a turn and a quiet reach. Measure idle and active draw at each converter, with the antenna and wired wind interface connected, then repeat with each load isolated. That separates processor demand from the rest of the installation.

For the [worm drive](simulation-studies.md#can-a-worm-drive-hold-the-wing-between-corrections), I would measure the complete assembly while it sleeps, including the position watch, power converters and inhibit circuit. Apply load in both directions, then repeat after heating, wear, vibration and lubricant changes. Measure how far the wing slips under load with power removed, and distinguish gear play from sustained backdriving.

Under power I would record motor and output angles, shaft speed, winding current, torque, battery-side draw and temperature together. Compare the motor’s independent capability with the governed assembly at the same external torque. Then remove power during a turn. A gear that holds a stationary wing can still let a moving wing run to a stop.

On a protected fixture, record the first requested movement after a seizure, the local trip, [fault report](../models/verification-system/wing-health.sysml) and retrieval request separately. Repeat with delayed, missing and corrupted messages. A seizure followed by no movement request may remain invisible to this detector. Before accepting an energy saving I also need a coupled trajectory comparison showing which sample locations the drive retained.

| First experiment | What I would measure | What could change |
| --- | --- | --- |
| Run an identified sensing pipeline against recorded targets | Detections, misses and latency synchronized with bus power and temperature | Sensor/processor choice, energy budget and usable conditions |
| Disconnect primary power, steering or observations on a recovery bench | Backup startup, isolation, observation continuity and demand | Whether the independent path can be credited after each fault |
| Test recovery propulsion and battery under load | Upright/inverted thrust, speed, peak demand and usable energy | Propulsor, battery capacity and spacing of recovery approaches |
| Load construction coupons and joints after wet exposure | Strength, stiffness, bond behavior and failure mode | Laminate, seams and structural mass |
| Compare rig and actuator fixtures | Forces across both tacks, trim torque and electrical demand | Soft-sail or rigid-wing choice and sailing predictions |
| Survey and trial a shore approach | Access, hazards, capture, retention and one-person pickup | Which recovery destinations can enter the mission plan |

Before each experiment I will record the configuration, predicted result, uncertainty and result that would change the decision. Coupons and fixtures can answer these questions before a complete boat exists. My first integrated vessel will be a refined IC-01-scale build.

For the [NR-01-W105 wing trial](simulation-studies.md#how-does-a-wing-trial-change-the-budget),
I would replay the same sequence of holds, small corrections, tacks and
diversions on an instrumented drive at 0.60 and 1.45 rad/s under load.
I need synchronized commands, measured shaft position, torque, bus voltage
and current on each drive. A controlled jam during small corrections tests
whether the controller notices the fault and requests retrieval. I would
fit moving and holding losses on one set of traces and check predicted
energy, response time and missed jams on separate traces. Before accepting
an energy case, [E-205](../models/vehicle/requirements/energy.sysml) also
requires evidence for all installed loads, available resources, battery
derating and the time resolution of the accounting.

## Exercise decisions before physical integration

IC-01 passes a [bounded set of local integration cases](encounter-feasibility.md#close-the-candidate-loop), using its own mass, sailing performance, electrical demand and independent recovery allocation. The [acceptance requirement](../models/analyses/integrated-candidate.sysml) requires those capabilities to work together. Safe abort remains distinct from course completion, and a modeled recovery approach remains distinct from physical shore retention.

<details>
<summary>Which integration assumptions each physical test must establish</summary>

| Critical assumption | Physical evidence needed | Decision affected |
| --- | --- | --- |
| Detection range, misses, latency and night performance are available simultaneously within the allocated power and mass | Synchronized target truth, detections, power, temperature and installation mass for an identified pipeline; held-out adverse conditions | Sensing architecture and admissible operating conditions |
| Solved sailing performance and allocated maneuver time represent the boat | Measured polars, current, heading and swept tracks, including tacks and command-to-motion delay | Course feasibility, separation and detection lead time |
| The independent recovery path survives primary sensing, steering or power loss | Fault-injection tests of isolation, startup, navigation and backup observations under load | Whether recovery can be credited after each casualty |
| Upright and inverted recovery authority fits the protected energy | Thrust/speed/power tests in representative current, with usable battery capacity and load transients | Recovery battery, propulsion and refuge spacing |
| A water approach is a usable retrieval destination | Surveyed access, approach hazards, landing/capture and retention trials | Permitted course and launch conditions |
| Static mass, structure and flotation predictions transfer to the build | Weighed assemblies, material/joint coupons, watertightness and flotation/righting measurements | Geometry, handling and casualty survivability |

</details>

I will also replay recorded observations and injected faults through the mission decisions, then measure the commanded response. That connects the logical policy to actual sensor and actuator delays. Capsize testing must distinguish safety capability while inverted, unassisted righting and restored upright control; powered recovery is a separate, disqualified path.

[Runtime instructions](reference/model-runtime.md#reproducing-the-ic-01-integration) reproduce the virtual campaign. Its results help target the experiments above; they do not replace them.

## Measure sensing and shared compute as an installation

The [selected C6490 installation and development alternatives](reference/sensing-configurations.md) use controlled
CSI-camera capture. Pi/Hailo and RUBIK layouts remain comparisons. I will first check whether each camera
can support detection and metric range/motion estimation against independent
target truth. Useful image resolution alone does not establish a usable track.
I will then measure the complete sensor and compute installation at the regulated bus,
including acquisition, processing and thermal behavior. I will record the hardware and
software revision, instruments, clock basis and operating conditions so the
electrical and observation results describe the same installation.

The bench priority is IC-01's shared perception/avoidance computer: establish
whether the complete workload fits the 5 W target, with all four camera inputs
and the required collision-assessment and command deadlines. A two-camera
Pi/Hailo bring-up can test interfaces but cannot validate that full workload.
I will compare 1, 2, 5 and
10 Hz detector schedules on the same source scenes, while separately recording
capture rate, exposure and delivered-track age. Tests must include simultaneous
streams, processing backlog, missed frames, glare/occlusion, rolling-shutter motion,
node loss and invalid attitude. I will compare full-image resizing, overlapping
high-resolution bands and tracked regions against independent target truth.
Band coverage and the assumed non-sampling delay must be demonstrated; a fast
NPU benchmark cannot supply them. The selected C6490 carrier needs four-stream wide-camera driver/ISP and control validation; development-board results do not establish that capability.

The [power comparison](../models/analyses/avionics-power.sysml) includes a stricter 3 W
whole-computer / 0.5 W per-camera target for comparison, without replacing the
current allocation or reducing capture coverage. I will measure camera rails and
whole-host incremental demand together so ISP and memory work are counted once.
Measurements must include logging, simultaneous targets, thermal steady state
and startup. I will separately measure GNSS acquisition/tracking, telemetry at
the 30-second delivery cadence with reconnection/backlog, lamp/sound modes and
housekeeping. Deep-sleep modem current and an NPU-only benchmark cannot establish
the installed average or peak budget. The selected Hella/Marinco signaling assembly needs measured mass and power, physical placement and a completed lighting-mode assessment.

Installation-budget closure uses the [native paired-account objectives](../models/analyses/installation-closure.sysml). Supply a named selection, source, mass, average and peak bus demand for the declared mode, including support and functional coverage. Unknowns stay absent. The native cases cover mass-only records, missing selection, missing support, wrong modes, exact limits, and mass, average-power and peak overruns. These boundary cases exercise this admission rule without prescribing vessel totals. The current selected fixed-equipment estimates pass those objectives; software checks do not turn them into accepted hardware. Explicit passive applicability covers brackets and storage without fictitious consumer loads. Next, measure the selected C6490/camera pipeline, signal/radio duty and peaks, protected pack behavior, takeover latency and T200 performance at the modeled cap.

I will pair detections and misses with independently observed targets and synchronized power and command timestamps. I will keep occupied kayaks, occupied stand-up paddleboards, people in the water and unoccupied craft separate, including uncertain occupancy. Results must distinguish range, target class, lighting and obscuration: an average can hide the conditions that determine whether the boat can operate. Held-out encounters will test the calibrated model independently.

I will measure whether a usable track arrives before the class-specific response distance is consumed, separately from how much maneuver distance is needed. I also need the complete avoidance response: reliable detection cannot compensate for unreliable steering or an obstructed escape path. Consequence studies must identify ownship mass and speed, relative motion, contact geometry and exposed people. A computed contact energy is not an injury model; neither a glancing-contact hypothesis nor a successful avoidance trial supplies an accepted severity or probability threshold.

Latency statistics cover delivered detections; missed targets must remain visible separately. An observed electrical peak is limited by instrument bandwidth and sampling. The [measurement reference](reference/sensing-measurements.md) defines the records and accounts for any base electronics load replaced by shared compute. No installed dataset has yet established these capabilities.

The [response envelope](reference/encounter-envelope.md) identifies the clock
boundaries to measure, including a target arriving during an occupied maneuver.
The [maneuver study](reference/maneuver-dynamics.md) identifies heading, speed
and swept path as separate observables. I will repeat the measurements across
tacks, gybes, low water-relative speeds and degraded steering, retaining
unfinished responses as failures to establish a bound. These measurements will replace the provisional
coefficients before they support a physical operating envelope.

## Integrate in bounded steps

I will establish individual sensors, actuators and electrical behavior on the bench, then exercise integrated state transitions and faults. Those cases include unavailable communications, loss of safety capability and the transition from a qualifying attempt to recovery. Controlled flotation and recovery trials will precede short local-water missions; I will extend the operating envelope only with supporting evidence.

Evidence transferred from a fixture must identify which geometry, hardware and conditions still apply to the assembled boat. Controlled capsize trials must measure both recovery and the safety functions needed during it.

## Compare predictions with measurements

Before each water trial, I will identify the verification objective, test article and instrumentation, and check conditions, boundaries, shore retrieval and emergency response. The trial must answer a bounded question with the available equipment and recovery arrangements.

I will compare measurements with predictions and retain failures and incomplete observations. The differences will define where the model is useful and whether I need another experiment, a different design or a wider trial.

See the [current assessment](current-assessment.md#reading-the-evidence) for the update method and the [modeling method](methods/modeling.md) for the evidence links.



## Wind-sport encounters and passage windows

The challenge's `WindSportEncounterVerification` exercises the
[wind-sport hazard cases](encounter-feasibility.md#wind-sports-change-both-motion-and-occupied-space),
including falls, separated equipment, kite lines, foils and absent rider response.
Independent observations must establish clearance and response; cooperative
passes alone cannot demonstrate the admitted capability.

`LocationTrafficAdmissionVerification` checks the
[sector and arrival-window assessment](site-and-environment-evidence.md#traffic-risk-by-location-and-arrival-window)
on both legs and recovery routes. I will test a quiet departure with a busy
delayed return, missing background coverage, wind/visibility changes and a
recovery approach that becomes occupied. Both cases remain inconclusive. Software tests
of the exposure arithmetic do not verify observed traffic or authorize launch.

**Next:** [Current assessment and next investigations](current-assessment.md) · [Series guide](index.md)

</details>
