# Simulating a monitoring campaign

[Science mission](index.md) · [Gorge archive](archive.md)

## How should a campaign be simulated?

Begin with the schedule and retain it through every sortie. The [active model](../models/science/mission.sysml) checks admission, optional assistance, confirmed dock charging and matched-window acceptance. A favorable instant is insufficient without the agreed time, dwell, depth, position and reference.

The [monitoring simulations](simulation-studies.md#persistent-river-monitoring) exercise propulsion and station retention under comparable synthetic histories. They are separate from the SC-01 energy calculation. Connecting a measured payload and return model to repeated sorties and service interruptions remains open.

## Persistent observation execution

The [monitoring mission](../models/missions/persistent-monitoring.sysml) asks whether an observing system can remain useful within a river reach for weeks. The [monitoring execution mode](../tools/boat_analysis/mission/monitoring.py) shares the passage simulator's hourly weather histories, sailing-performance providers, route-current direction and native mission energy arithmetic. It adds bounded electric movement, hybrid assistance, fixed mooring and observation schedules. Its completion measures are independent of sailing qualification, so a permitted motor maneuver in a research scenario does not alter the passage rules.

The controller tracks either a station area or an ordered out-and-back transect within each revisit window. Motor power depends on speed through the water, including when ground speed is zero. Mooring retention has an explicit current envelope and latched failure; no relocation is credited. Missing sensor intervals reset continuous dwell. Reaching the protected reserve or leaving the analysis reach ends the deployment, with the remaining time retained as missing coverage. No restart, towing or recovery is silently inserted.

The first [configuration](../models/configurations/persistent-monitoring.sysml) uses the existing conceptual polar and a synthetic two-dimensional reach. Battery, solar, motor and payload assumptions belong to that configuration, not IC-01 or NR-01. Common resource allowances isolate mechanisms; they do not establish equal installed mass or cost. Instantaneous steering, idealized depowering and the cubic motor-power hypothesis need replacement with measured behavior. Waves, traffic, mooring dynamics, fouling and scientific sensor validity remain outside these runs.

The [campaign runner](../tools/boat_analysis/mission/monitoring_study.py) preserves paired weather histories, raw trajectories, the exact model snapshot and native AnalysisRecords. The [study guide](simulation-studies.md#persistent-river-monitoring) states what the executed comparison supports. Temporal resolution is refined separately from field validation.

### Dock-supported sorties

The [wave-coupled extension](../models/configurations/wave-monitoring.sysml) tests a more specific question: does assistance remain useful when the motor changes apparent wind and waves move the sail, hull and propeller? Its [numerical adapter](../tools/boat_analysis/mission/wave_monitoring.py) solves mean longitudinal force balance at the requested speed, or a lower speed when thrust saturates. Earth-relative wind is combined with ground velocity, including river current, and the rigid-body velocity at the sail's center. Sail trim stays fixed across each sampled wave cycle. The force law uses the sail-frame horizontal airflow components; vertical airflow is retained in diagnostics, without a three-dimensional aerodynamic solution. Attached-lift and broadside-drag hypotheses compete with furling; provisional keel and heel authority limit side force, and the associated induced drag is charged.

Local wave height and earth-frame period feed a deep-water dispersion calculation with current. A declared family of linear heave, pitch and roll responses supplies phase-dependent point velocities and clearances. The study reuses the existing response impedance and rigid-body geometry, but does not transfer coefficients from the separate 1.4 m boat's boundary-element analysis. Natural periods and damping are sensitivity inputs. Propeller thrust is reduced by a geometric immersed-disk hypothesis while motor power is charged on commanded thrust. This does not model ventilation onset or recovery, nonlinear slamming, surge oscillations or coupled sail-induced roll damping.

The same dock-cycle state machine accepts this force provider. Motion beyond the declared model guards stops the screen without implying a physical vessel failure. Instrument tilt and acceleration limits separately remove observation credit while navigation may continue. Those instrument limits remain provisional: a concentration sensor, a water sampler and a floating flux chamber need different motion and intake tests. The [paired operating map and cycle results](simulation-studies.md#waves-apparent-wind-and-the-assistance-envelope) retain this distinction.

The following mean-force version remains available as a simpler comparison with its own retained evidence.

The [dock configuration](../models/configurations/dock-monitoring.sysml) compares electric propulsion with simultaneous motor-sailing on the same observation schedule. The [execution adapter](../tools/boat_analysis/mission/dock_monitoring.py) reuses the hourly weather, conceptual sailing polar, persistent directional sea history, native wave-resistance screen and storage equations. Its local frame has east along positive x and westward river current; this is an explicit configuration difference from the original undocked fixture.

Sail force is inferred from the unassisted polar and a quadratic resistance hypothesis. Motor thrust supplies the remaining longitudinal demand, bounded by a declared thrust limit. Both forces can act together. This avoids adding independent sail and motor speeds, but it does not solve apparent wind and lateral equilibrium again under motor assistance. Finite heading slew replaces instantaneous turns; acceleration, propeller ventilation, rig actuator demand and six-degree-of-freedom motion remain unresolved. Directional waves add resistance without surfing credit. The locally generated sea does not receive an invented current-transition amplification; ground motion still includes current.

One sortie may launch in each scheduled window. Transects visit start, end and start again; station sorties have a configured maximum duration. The boat returns at completion, the deadline or its return-energy allowance. Near the dock it furls the sail and approaches under motor. Capture requires continuous position, speed, weather and latch availability. Failed attempts consume time and energy; exhausting retries requires recovery. Charging requires confirmed capture, and a shore-power outage does not reset storage or release the latch. Dock waiting, charging and return passages earn no mobile observation credit. A fixed reference sensor is an architectural role, with no simulated scientific coverage credited to it.

The [dock campaign runner](../tools/boat_analysis/mission/dock_study.py) pairs baseline, no-wave, adverse upriver-wave and capture/charger-outage histories. Native assessments and exact source snapshots distinguish this mean-force sensitivity study from a qualified vessel, docking controller or gas instrument.

## Archived passage study

<details>
<summary>Historical configurations, calculations and engineering references</summary>

The [Gorge baseline](archive.md) below retains its original study assumptions. References to a current candidate, required voyage or qualification apply within that historical context only. Use the [SC-01 register](requirements.md) for the active mission.

**OOSEM:** System requirements and scenarios · [Current assessment](current-assessment.md)

What happens when the boat meets changing wind, traffic or a fault? The simulation combines the challenge course, a candidate boat, weather histories and traffic scenarios. The executable supervisor governs event responses, sailing permission and abort decisions as that voyage unfolds. The simulation records a voyage history: where the boat went, what it encountered, how its battery changed, and why the attempt finished or stopped. I use it to discover missing requirements and compare design choices before committing to hardware.

The simulator supports conceptual configurations and named sizing candidates. The integration candidate IC-01 supplies its own solved sailing states, electrical demand, battery capacity and swept dimensions. Its sensing load and recovery equipment mass enter that same sizing calculation. Keeping the course and scenario logic separate lets me increase vessel fidelity while rerunning the same seeds.

The [simulation studies and their limits](simulation-studies.md) identify the configuration, assumptions and engineering questions covered by each study.

## What happens between two commands?

In the [reversible crescent trial](simulation-studies.md#can-the-crescent-exchange-leading-edges), the two ends of the wing trade places as the wind changes sides. The controller uses measured apparent wind and yaw rate to start rotating the wing before the bow passes through the wind. Across the stern both commands approach the same angle. The simulation and browser show the angle the shaft reached.

In the [loaded speed test](simulation-studies.md#how-fast-must-the-wing-turn), I count a tack only once the boat has settled on its new heading and is moving forward over the ground. A boat can swing through that heading while sliding backwards. The controller checks progress at the wing shaft independently of rudder error. A stopped drive can escape that check when the requested change is small.

In the [worm drive experiment](simulation-studies.md#can-a-worm-drive-hold-the-wing-between-corrections), the wing angle actually reached changes the next aerodynamic force, heading and trim request. The simulated motor uses rotor position to direct winding current, a technique called field-oriented control. I advance that drive in smaller steps than the hull. The drive can sleep, wake, lose motion in gear play or shut itself down. Replaying a recorded load is useful for comparing many motors quickly, but only a fresh voyage shows how the changed motion affects sampling.

To simulate a jam I stop the shaft in the plant. The local controller has to infer lost motion from a request and the measured response. The [health message](../models/verification-system/wing-health.sysml) tells the pilot when the local controller has tripped. Only the scoring code sees the injection time. Comparing that time with the first demand for motion, shutdown, message arrival and retrieval request distinguishes a slow detector from a fault that nobody has had a chance to observe.

When a boat approaches from behind, a turn can carry Blue Dog into its path. The [predictive controller](simulation-studies.md#can-the-boat-pass-traffic-and-resume-sampling) estimates the passing side from delayed range, bearing and relative motion reports. It tries a short list of headings and predicts separation for 28 seconds, including the turn back toward the sampling route. It checks again as new reports arrive. The independent boundary forecast can still stop the maneuver. I check which parts of the sampling strip the boat actually visited after the diversion.

The [actuator comparison](energy.md#what-does-a-turn-cost) holds that planner and the electrical model fixed. Small steering and trim corrections can wait when the boat is steady. A change of course for traffic takes effect immediately. Even with the same avoidance logic, the starting position for an encounter can change. I compare closest approaches and the locations sampled on each paired run.

The [ship control energy study](simulation-studies.md#what-does-it-cost-to-sample-a-strip) also compares different electrical assumptions for the same motion. It counts incoming measurements, corrections repeated after a delayed fix, planning and feedback. A motor model uses shaft torque and speed to estimate current. When current or voltage is insufficient I flag the result. A different motor would need its own motion and load tests before I could rely on that trajectory.

The controller uses changes in [estimated heave](simulation-studies.md#how-well-can-the-controller-estimate-heave) to detect vertical motion. It keeps ordinary steering and trim while the estimate is unavailable or repeated. The simulator saves hull height when the inertial sensor takes a reading. When the estimate arrives, I compare it with that earlier height. A comparison with the boat’s current position would mix the motion during delivery with the filter’s own error.

The [estimation trial](simulation-studies.md#what-can-the-boat-infer-while-turning) adds two checks on timing. For a prediction, I wait until the stated future time and compare the hull’s height with both the forecast and the original estimate held unchanged. Predictions beyond the end of the run remain unscored. For a passing vessel, the simulator remembers which vessel generated each return. The controller must associate delayed returns without that identity. This lets me count cases where a track switches to the wrong vessel.

I can [vary the estimates separately](../reviews/sailing_loop/estimator_effects.md) to see which changes actually affect the commands. Monitoring a second heave estimate should leave the route unchanged. Letting it affect trim may change the observations that arrive later. For a [possible water-speed instrument](simulation-studies.md#does-a-water-speed-log-justify-a-service-visit), I instead keep motion fixed and replay delayed readings. That comparison asks what the boat could infer before departure. It gives the sailing controller neither a new observation nor a motor.

The [wing section trial](simulation-studies.md#can-the-wing-drive-on-both-tacks) lets me choose a curved profile and inspect a cross-section at full proportions. The simulator follows which edge actually meets the wind and looks up the corresponding force and torque. I can see when the boat leaves the tested range of angles and the estimate falls back on a simpler approximation. The earlier layout experiment uses that approximation throughout.

Moving the mast changes how strongly a side force turns the hull. Even with the mast fixed, turning the wing moves the point where its air load effectively acts. I use a [thin-plate experiment](https://doi.org/10.1017/jfm.2022.89) to estimate that movement and vary the estimate in the [rig comparison](simulation-studies.md#where-should-the-wing-turn). An informative test is to watch the first two seconds with the rudder centred and steering disabled, then repeat the reach under control. That separates an initial turning tendency from the controller's ability to compensate for it.

I use a separate [sail-only experiment](../models/configurations/sailing-loop.sysml) for the seconds when a control decision can succeed or fail. NR-01 carries the sailing geometry of IC-01 and relies on team retrieval. The reference adds an illustrative instrument load and gives the boat no propulsion motor, solar generation or dock. In a [separate electrical test](energy.md#what-does-a-turn-cost), I can switch on two deck panels and watch the moving wing shade them. The longer campaign model still supplies the schedule and the question of how long observations go missing.

Imagine turning the bow through the wind. The sail feels the wind relative to its own moving centre. As its lift falls, the boat spends momentum turning. The keel resists sideways motion, called leeway. The rudder needs water flowing past it to keep turning the boat. At low speed a correctly issued command may leave the boat pointing into the wind. This is why I record achieved motion, elapsed time and remaining room alongside every requested angle.

The [Rust plant](../packages/sailing/src/river/plant.rs) integrates translation and rotation about all three axes. Six patches of displaced water create restoring moments as the boat heels or pitches. One set of travelling waves changes the submerged volume and the water velocity at each foil. The [live browser trial](../packages/sailing/README.md) runs that same Rust code locally through WebAssembly. I can pause during a turn, inspect the orders, forces and measured motion and rerun that seed in a graphics-free batch. The 3D scene draws the boat and waves at the returned simulation time. The [force and calibration notes](../packages/sailing/README.md) explain how to inspect a turn and which measurements could disprove the assumptions.

The wave spectrum describes how much variance sits at each frequency. A [JONSWAP spectrum](https://airsea.ucsd.edu/wp-content/uploads/sites/10/2019/10/Jonswap-Hasselmann1973.pdf) concentrates more of it near a chosen peak as I increase the enhancement factor. I can combine a short local sea with a longer swell coming from another direction. When crests coincide, the boat can pitch enough to lose an observation even if the route looks good. Heights and directions are trial inputs. The synthetic banks and unmeasured deep-water assumptions limit what this can say about the Gorge.

The controller sees delayed, imperfect sensor reports. A simulated observation service may miss a crossing boat or report a false track. The same onboard logic predicts closest approach, changes course and watches for continued risk. A second copy of the river geometry never enters that decision. The evaluator independently checks swept clearances, position and motion at sample times. The [paired results](simulation-studies.md#can-sailing-control-preserve-sampling-coverage) include a deliberately blind encounter.

The [encounter-feasibility study](encounter-feasibility.md) supplies explicit detection range, misses, latency, position error, track expiry and dropout behavior to guidance, while independent truth scores collisions and clearance. It compares sensing hypotheses with energy and casualty outcomes. Perfect observations remain an explicit baseline for older campaigns. These virtual results do not qualify a camera, AIS, acoustic or radar implementation.

## Firmware and full-mission validation

I need the simulator to exercise the firmware that will operate the boat: perception, estimation, decisions, avoidance, control and safety response in a closed loop. The [simulation-system requirements](../models/verification-system/requirements.sysml) define that capability separately from vessel requirements. The existing mission simulator supplies useful policy and integration studies; it is not yet a production-firmware or rendered-camera validation environment.

The intended loop is firmware commands, achieved vessel motion and resource use, evolving scene, sensor observations, then the next firmware decision. Scene truth belongs to the independent evaluator. The [logical responsibilities](../models/verification-system/architecture.sysml) separate campaign control, world/plant evolution, sensor emulation, firmware execution, native model assessment and evidence recording. External numerical and rendering engines supply their specialist behavior; SysML remains the source for configuration, policy and applicable criteria.

Two fidelity modes serve different questions. Fast sensor-message campaigns explore full missions and uncertain conditions. Rendered-sensor campaigns feed images through the actual detector, classifier and tracker, including night, glare, occlusion and degraded optics. A perfect-track or abstract-sensor run cannot validate perception. Host firmware execution supports accelerated studies; target-hardware runs are needed for claims about actual processor latency and power.

Monte Carlo campaigns sample complete histories with declared distributions, correlations and reproducible random streams. They include both route legs, waits, encounters, deterioration and the response after abort. IC candidates use their selected onboard recovery; NR-01 uses modeled team kayak response without credited motor capability. Results distinguish qualification, safety, recovery and operational burden, retaining rejected departures, aborted and censored runs, model-domain violations and simulator failures. Statistical confidence requires justified sampling and exposure; more synthetic missions alone do not establish field reliability.

The [qualification plan](../models/verification-system/verification.sysml) covers firmware interfaces, scene/plant fidelity, full-mission recovery, campaign statistics and evidence credibility. Rendering engine, detailed platform adapters, calibrated distributions, numerical fidelity tolerances and campaign throughput targets remain open implementation decisions. No renderer or firmware-in-the-loop capability is credited by defining these requirements.

The [marine simulator trade](reference/simulator-technology.md) evaluates controls and camera-based avoidance separately. It retains one Rust simulation core, the React interface and C++ rendering boundary while comparing Three.js, Unreal, custom native graphics and staged combinations. No renderer has demonstrated the required campaign or sensor fidelity. Current benefit ranges overlap completely; missing hard-constraint evidence prevents a downselect.

The [shared environmental contract](../models/verification-system/environment.sysml) gives the plant and renderer the same identified wave realization, position/frame conventions and simulation clock. It distinguishes deep-water screens from proposed phase-resolved finite-depth behavior. Geographic data, optical labels and dynamics fidelity each need their own validity evidence. A [small vertical slice](../models/configurations/simulation-study.sysml) can test those boundaries before building a complete simulator.

<details>
<summary>Simulation-system requirement register</summary>

```sysml-report BlueDogSimulationDocuments::RequirementsRegister
```

</details>

## Simulator parts and interfaces

The operator interface is a React frontend backed by Rust. I will build the simulation services in Rust, using C++ only for the rendering backend. Rust owns scene and traffic generation, dynamics, resource accounting, time, sensor/service emulation, campaign control and evidence handling. The existing pinned OpenSysML service supplies model queries and assessment. I have not selected a rendering engine or transport framework.

The definition view shows software composition. A filled diamond means an owned part; the external OpenSysML service is referenced. These SysML v2 part definitions and usages serve the purpose of a block definition diagram (BDD).

```sysml-view Page_simulator_definitions::BDD direction=TB
package Page_simulator_definitions {
    private import StandardViewDefinitions::*;
    view BDD : GeneralView {
        filter @SysML::PartDefinition or @SysML::PartUsage;
        expose BlueDogSimulationArchitecture::Simulator;
        expose BlueDogSimulationArchitecture::SimulationRunRust;
        expose BlueDogSimulationComponents::OperatorFrontendReact;
        expose BlueDogSimulationComponents::OperatorBackendRust;
        expose BlueDogSimulationComponents::CampaignCoordinatorRust;
        expose BlueDogSimulationComponents::ScenarioGeneratorRust;
        expose BlueDogSimulationComponents::NativeAssessmentRust;
        expose BlueDogSimulationComponents::EvidenceRecorderRust;
        expose BlueDogSimulationComponents::OpenSysMLService;
        expose BlueDogSimulationComponents::SchedulerRust;
        expose BlueDogSimulationComponents::WorldAndPlantRust;
        expose BlueDogSimulationComponents::SensorServicesRust;
        expose BlueDogSimulationComponents::RendererCpp;
        expose BlueDogSimulationComponents::FirmwareHarnessRust;
    }
}
```

The campaign-level internal block diagram (IBD) follows configuration and evidence. React sends control and artifact requests through a versioned API to the Rust operator backend. The backend validates and authorizes requests, preserves identity across retries and reconnects, and serves authoritative status and replay artifacts. Closing the UI does not stop an unattended campaign. Browser transport, server framework and authentication mechanism remain implementation choices. The coordinator obtains native model values, asks the Rust generator for a reproducible scene, then launches an identified firmware/configuration run. Recorded observations return to native assessment before the campaign reports a result. This feedback informs comparisons; it does not silently change criteria.

```sysml-view Page_simulator_campaign::IBD direction=TB
package Page_simulator_campaign {
    private import StandardViewDefinitions::*;
    view IBD : InterconnectionView {
        attribute depth = 1;
        expose BlueDogSimulationArchitecture::Simulator;
    }
}
```

Inside a run, Rust schedules the world, sensors and firmware on one explicit time contract. World truth feeds the sensor services; sensor outputs feed the firmware; actuator commands affect the next achieved world state. C++ receives a render request and returns an image buffer. Clock completion records carry trace references to the evidence recorder. Each run is an isolated worker; a renderer or infrastructure crash remains a recorded failed/incomplete run.

```sysml-view Page_simulator_runtime::IBD direction=TB
package Page_simulator_runtime {
    private import StandardViewDefinitions::*;
    view IBD : InterconnectionView {
        attribute depth = 1;
        expose BlueDogSimulationArchitecture::SimulationRunRust;
    }
}
```

The [interface contracts](../models/verification-system/interfaces.sysml) define typed ports, bidirectional interface flows, identity, time, coordinate frames, validity, sequencing and error behavior. Rendering crosses a versioned C ABI with opaque buffers, explicit ownership/release and completed GPU fences. No Rust/C++ object layout, exception or panic crosses that boundary. Scene generation and physical state advancement stay in Rust. Exact buffer layouts, channel schemas, scheduling periods and queue bounds still need implementation-level specifications and measurements.

The environmental definition travels in the scenario/run initialization and each render request. Rust retains local field queries; rendering evaluates the identified coefficients at capture time. This definition view makes that shared input visible without placing evaluator truth on a firmware channel.

```sysml-view Page_simulator_environment::Definitions direction=TB
package Page_simulator_environment {
    private import StandardViewDefinitions::*;
    view Definitions : GeneralView {
        filter @SysML::ItemDefinition or @SysML::PartDefinition;
        expose BlueDogSimulationEnvironment::Definition;
        expose BlueDogSimulationEnvironment::WaveSystem;
        expose BlueDogSimulationEnvironment::Query;
        expose BlueDogSimulationEnvironment::Sample;
        expose BlueDogSimulationEnvironment::SharedFieldRust;
        expose BlueDogSimulationInterfaces::SceneManifest;
        expose BlueDogSimulationInterfaces::RenderRequest;
    }
}
```

## One Rust firmware, two platform targets

Shared Rust source is deployed as MCU vessel control, optional companion perception and, where fitted, independent recovery control. The [device allocation](architecture.md) keeps actuator authority on the MCU. Simulation must reproduce device boundaries, companion failures and startup, radio scheduling, sensor reacquisition and estimator convergence; a host process is not evidence of target timing. The future no-perception concept and current Gorge sensing duties use different model profiles.


The [firmware architecture](../models/vehicle/architecture/firmware.sysml) shares the application across simulation and hardware builds. Platform adapters supply sensor and actuator I/O, monotonic time, scheduling, communications, persistent storage and diagnostics. The simulation target maps these operations to virtual devices; the hardware target maps them to board support and an **RTOS/executor still to be selected**. Decision-making, avoidance and qualification logic stay in the common Rust application. Build flags, platform adapters and any inference backend remain explicit in provenance and parity checks.

```sysml-view Page_firmware_targets::BDD direction=TB
package Page_firmware_targets {
    private import StandardViewDefinitions::*;
    view BDD : GeneralView {
        filter @SysML::PartDefinition or @SysML::PartUsage;
        expose BlueDogFirmwareArchitecture::SimulationTargetRust;
        expose BlueDogFirmwareArchitecture::HardwareTargetRust;
        expose BlueDogFirmwareArchitecture::FirmwareApplicationRust;
        expose BlueDogFirmwareArchitecture::SimulationPlatformRust;
        expose BlueDogFirmwareArchitecture::HardwarePlatformRust;
    }
}
```

The platform contract contains operational observations, application requests and execution/deadline events. It does not expose actor truth or future environment state. The simulator harness delegates into the simulation platform through modeled ports; the platform owns the translation to production input types. Host/target parity, real-time deadlines and reset/persistence behavior remain planned verification work. These architecture diagrams do not establish a working firmware port or an accepted RTOS.

### Testing the planning hierarchy

The [sailing architecture](architecture.md#planning-reaches-and-executing-maneuvers) separates moving-horizon reach planning, tactical maneuver timing and feedback control. The simulator must exercise their two-way contract: proposed legs and maneuver windows go down; readiness, achieved motion, delay and failure come back. A full planner solve need not occur at every control refresh. Plan identity, authority epoch and current permissions must survive asynchronous delivery without replaying stale maneuvers.

The [planned study](../models/analyses/planning-study.sysml) compares candidate algorithms using one identified IC-01 or NR-01 configuration at a time. The existing local heading selector and bounded-rate maneuver model remain comparison baselines. They do not implement a hierarchical probabilistic planner. Synthetic weather probabilities, prescribed tack losses and averaged-tack sailing envelopes cannot establish real tack-success probabilities or the benefit of timing a turn to swell.

For wave-aware tactics, only estimated encounters derived from operational sensor inputs may reach the planner. Exact wave phase remains assessment truth. Tests must include late/missing wave predictions, crossing seas, unsuccessful tacks, missed windows, replacement during a turn, solver overruns and abort during waiting or execution. Target measurements must include concurrent INS, communications and storage load. [Verification objectives](validation-plan.md#planning-and-maneuver-evidence) separate native contract checks, simulated decision performance and physical maneuver evidence.

## Executable supervisory logic

The [mission supervisor](../models/vehicle/behavior/mission-policy.sysml) decides whether sailing is permitted, how events change the attempt, and whether an available recovery path can be used. I keep those decisions in the model so I can trace a simulated action back to the mission policy. Heading selection and motion remain simplified guidance calculations, rather than a complete autopilot.

A wind observation outage inhibits sailing while the vessel drifts with the current. Restoring the observation permits sailing again. Communications loss alone does not end the attempt. A safety abort latches: restoring inputs does not resume qualification. Capsize itself is not a disqualifying event. Unassisted righting may preserve the attempt if safety capabilities remain available while inverted and upright control returns; motor use, outside intervention or loss of those safety capabilities ends qualification. The archived IC-01 casualty case exercises inverted powered recovery, not an unassisted self-righting demonstration. Alert delivery does not block IC-01 autonomous recovery. NR-01 has a separate native team-retrieval response; these existing onboard-recovery simulations do not predict kayak arrival or interception. A held forecast remains usable during a service outage; a declared invalid forecast triggers abort and recovery.

The capsize case has two distinct observations: safety functions remain available while inverted, then unassisted righting restores upright control. In between, the boat drifts, consumes energy and remains exposed to chart and traffic hazards. It cannot sail, score gate crossings or collect solar energy. Missing safety evidence triggers abort. This exercises the qualification policy; the righting motion itself still needs a physical model and measurements.

A decision trace records the facts presented to the supervisor and what it decided. The [runtime reference](reference/model-runtime.md#mission-actions-and-records) explains how those records are generated.

The native policy owns sailing, gate-scoring and harvest permissions as well as persistent qualification loss. A navigation outage inhibits sailing; retaining qualification requires explicit confirmation that the required safety functions remain available. A reported loss of a required safety capability ends qualification for the attempt, even if another observation at the same time reports restored availability. Communications loss alone leaves safe autonomous operation available. Reaching the protected reserve threshold requests a safety abort in every simulation mode; choosing whether to continue the trajectory afterward changes the simulated exposure, not the qualification decision.

The [named IC-01 demonstration](reference/model-runtime.md#run-the-named-integration-candidate) exercises these combinations and passes native recovery-energy results into the recovery policy. The three illustrative routes distinguish enough reserve, a feasible route with insufficient inverted reserve, and current that removes upstream recovery authority. Their supplied observations and simplified propulsion assumptions are explicit; none establishes a measured recovery envelope.

The [energy model](../models/analyses/mission-energy.sysml) accounts for each elapsed
interval, maneuver withdrawal and reserve decision. Candidate accounting combines
solar and demand at the bus before conversion losses, charging limits and
self-discharge; the conceptual vessel retains its declared harvest convention.
Main and independent recovery banks remain separate. A negative main-bank result
exposes exhaustion, while independent-bank withdrawal stops at zero. These
simulation assumptions still need the [installed energy measurements](energy.md)
that would justify their use for the physical boat.

## A course tied to charted markers

The challenge stays in Bonneville Pool. Launch and retrieval use Bingen Point boat ramp outside the scored course. The start/finish gate references green Lighted Buoy 39. At Stevenson, the vessel rounds red Lighted Buoy 16 to port through north, west and south checkpoints in order, maintaining an 80 m nominal marker exclusion. Gate segments extend 80–220 m from each reference. The model owns the geometry and order; current notices and actual buoy positions must be checked before launch.

The course geometry comes from current NOAA electronic charts. The former raster chart 18532 was canceled in 2024. The [source record](../evidence/course/2026-10-11/sources.json) identifies the chart catalog, Light List, Coast Pilot and regulatory sources; the extracted features retain their chart-cell identities and attributes.

The reference-route planner uses charted depth areas, land, obstructions and exclusions. It finds a connected route with the model's planning clearances and checks every shortcut against that domain. The resulting line guides the simulation; sailing and traffic maneuvers produce a different track. The gates overlap the navigation fairway, so a crossing is a traffic decision. Chart clearance alone does not establish maneuvering room or launch readiness. Both legs use the selected closed Hood River lift span; unassessed adjacent spans are excluded. Actual air draft, motion, pool stage and notices still determine whether the modeled passage is applicable to a trial. The [course and recovery assessment](site-and-environment-evidence.md#course-and-recovery-decision) records that basis.

The October 7 navigation notice adds a stationary construction hazard near the White Salmon confluence: a derrick barge supporting railroad bridge work through December 2026. This scenario excludes an allocated 250 m buffer around the published location until the actual work footprint is confirmed. The same notice lists three discrepant aids elsewhere in Bonneville Pool. The chart and notice snapshot must travel with each experiment.

![The chart-based reference route and proposed marker gates between Bingen and Stevenson.](figures/gorge-course-map.svg)

The solid outbound and dashed return lines share their actual geographic coordinates. [Focused satellite views](architecture.md#start-finish-and-turnaround-in-shore-context) show the Bingen start/finish and Stevenson turnaround with both shorelines. These are reference paths; simulated tacking and avoidance can depart from them within the permitted water domain.

## One timeline connects the decisions

```mermaid
flowchart TD
    scenario["Course + boat + weather window + traffic"] --> observations["Observations, events and current mission state"]
    observations --> supervisor["Executable logical supervisor"]
    supervisor -->|sailing permission| guidance["Choose sailing heading or depower"]
    supervisor -->|latched abort| recovery["Plan and execute available recovery"]
    recovery -->|unavailable or failed| drift["Continue current-driven drift and energy use"]
    drift --> evidence
    recovery --> evidence
    guidance -->|no safe control| supervisor
    guidance --> motion["Advance vessel with current and maneuver delay"]
    motion --> checks["Check chart domain, traffic and ordered gates"]
    motion --> energy["Integrate load, maneuver energy and solar collection"]
    checks --> outcome["Complete, incomplete, disqualified, unsafe or censored"]
    energy --> outcome
    outcome -->|continue| observations
    outcome --> evidence["Versioned voyage history and requirement findings"]
```

The loop keeps the boat’s decisions and their consequences on the same timeline. A command changes motion only after its delivery delay; motion changes clearance and progress; electrical loads change the recovery options available at the next decision.

### A maneuver has several clocks

In the archived fixed-duration representation, consider a heading selected at time zero. With the allocated two-second command delay, the boat keeps its previous heading until second two. The 15-second maneuver then occupies the controller until second seventeen. That is an allocated release time, not a general prediction of when the boat achieves its heading. A one-second assessment period supplies more frequent checks, but it does not shorten either delay.

| Clock | What it controls |
| --- | --- |
| Assessment | When the controller reassesses the situation |
| Command delivery | When a selected command reaches actuation |
| Maneuver | How long the selected action occupies the controller |
| Numerical integration | How finely motion and energy are calculated |

**A new heading cannot pre-empt a pending command or active maneuver.** Margin checks can request abort during that interval, but the next heading selection waits. A hazard first observed then may therefore need more lead time than the fresh-response distance calculation allows. Passing the declared one-second/two-second schedule does not establish the complete avoidance deadline.

The [executable scheduling model](../models/vehicle/behavior/command-scheduling.sysml)
decides delivery, lockout, completion and cancellation from explicit current
observations. With maneuver dynamics enabled, the minimum interval must expire
and the achieved-heading observation must release the turn before another command
can be selected. Cancellation takes precedence over delivery when processed first
at the same instant; a cancelled or interrupted record cannot later become a
completed maneuver. The simulator retains pending commands and records and
integrates physical motion. This conceptual schedule still needs measured
transport, clock synchronization and controller arbitration evidence.

The optional [maneuver execution](../models/analyses/maneuver-execution.sysml)
model classifies wind-relative turns, admits coefficient and step inputs, selects
speed retention, advances the bounded dynamics and evaluates achieved heading.
A [native sequence](../models/analyses/maneuver-sequence.sysml) repeats those steps
with explicit state and records the first observed completion. Python converts the
resulting speed and midpoint heading into displacement and evaluates contact
geometry. These are synthetic component predictions: a completed modeled turn is
not a measured maneuver capability.

[Short mission cases](../models/vehicle/verification/regression/maneuver-mission-cases.sysml)
exercise those predictions with command latency, calm-water drift and capsize
followed by observed righting. They distinguish a scheduled finish from recorded
completion: righting can restore control while the interrupted command remains
interrupted. The [provider observation contract](../models/vehicle/verification/regression/maneuver-provider-cases.sysml)
checks that the external speed provider receives the achieved heading. These
checks do not correlate the maneuver coefficients or establish righting dynamics.

IC-01’s prediction horizon is fixed independently of the assessment clock. Guidance ranks forward progress and distance from the reference route, aims toward the next gate and rejects zero-speed sailing headings. Depowering remains an explicit option, but it allows current-driven drift rather than holding position.

The calculation ends motion steps at command delivery, maneuver completion, weather changes and other events. A finer step therefore tests the same controller rather than making it react faster. Both the drifting and sailing portions of a maneuver must remain inside the chart domain. The averaged sailing envelope still omits resolved tack excursions, which matter near hazards.

### Two batteries through the voyage

For the IC-01 onboard-recovery allocation, normal sailing draws from the main pack, while the independent recovery pack supplies its standby load. In IC-01’s abort hypothesis, primary sailing demand shuts down and recovery propulsion plus essential functions draw from the recovery pack. Energy remaining in the main pack cannot conceal an exhausted recovery bank.

The finite passage may finish with less energy than it started with. It must preserve its recovery option throughout the trip. There is no 72-hour challenge deadline: the simulation horizon is a computational limit, and reaching it leaves the outcome censored—unfinished within the recorded observation period.

NR-01 carries only the main pack and protects primary safety functions while awaiting team retrieval. Its native allocation and energy cases evaluate that hold; the chronological onboard-recovery cases described here do not simulate the kayak or establish its response time.

### Abort, recover or continue drifting

Recovery begins with the capabilities actually available after the fault. IC-01 allocates separate power, observation and control, including an inverted propulsion hypothesis. Backup observations start at activation and incur their own latency; they do not inherit tracks that were never observed. A 10 m relative-position allowance provides a handoff buffer in primary guidance.

The planner checks complete routes to candidate approaches against delivered observations and remaining energy. It retains a clear destination or selects another reachable one. Current compensation and powered speed determine transit time and energy. Upright and inverted propulsion capabilities are separate inputs. Recovery steering remains a point-mass approximation; finite turns, startup and actual thrust need measurements.

If no supported route remains, propulsion stops and drift continues. Essential loads consume the remaining energy, but battery exhaustion does not stop physical motion. Independent truth scores collision and clearance; it cannot secretly prevent a command. A clearance violation remains recorded while the trajectory continues. Contact ends modeled motion, and shore contact is an adverse outcome. If the horizon arrives first, the consequence remains unresolved.

The drift model includes current only, including when inverted. Windage and wave-driven drift remain missing. Reaching a synthetic water approach also does not establish capture, retention or retrieval at a real shore. The [integration evidence plan](validation-plan.md#exercise-decisions-before-physical-integration) identifies the site and casualty tests needed to extend those results.

## Executing a finite turn

An optional [maneuver model](reference/maneuver-dynamics.md) limits turn rate,
acceleration and speed through a tack or gybe. Steering authority falls with
water-relative speed. A command remains occupied until the allocated interval
and the actual heading change have both finished; an unfinished turn cannot be
replaced with an assumed completion time. This makes occupied-maneuver arrivals
an explicit input to the [encounter timing analysis](reference/encounter-envelope.md).

The coefficients are hypotheses, and the component study is separate from the
archived IC-01 campaign. Guidance forecasts kinematic motion and powered
recovery uses a point-mass model. The bounded maneuver calculation helps
identify which maneuver measurements matter; it does not establish safe paths
for an installed boat.

## Connecting a sizing candidate

The candidate provider forms an averaged-tack velocity envelope from the four solved operating states at each modeled wind speed. Intermediate directions represent time-sharing between those sailing states; they are not independently solved or measured polar points, and their small-scale tack excursions are not resolved by the point-mass track. Wind interpolation stays inside the solved interval. Outside that interval the simulation credits only drift and reports the unsupported time instead of extrapolating performance. Full polars and explicit tack dynamics are still needed before accepting navigation performance near hazards.

The electrical configuration uses candidate storage, usable fraction, departure charge, panel area and maximum solved operating bus load. It integrates net bus power with charge/discharge efficiency, charge-rate limitation and self-discharge. Maneuver energy remains an explicit additional scenario allowance. The no-harvest passage screen and a chronological replay answer different questions. Solar collection is configuration-specific; IC-01's integration record disables it.

An optional wave-aware cache supplies both speed and bus power for its supported
conditions. The simulator keeps resistance and clearance diagnostics visible but
does not apply a second speed reduction to that cached performance. The
[native environmental scenarios](../models/vehicle/verification/regression/environment-cases.sysml)
exercise unsupported nodes, short wave-inclusive missions and this separation of
diagnostics from applied performance. Their declared synthetic nodes and provider
hypotheses do not establish measured operating coverage.

## Navigation duties in the local replay

An opt-in rule assessment filters primary sailing candidates using delivered
observations. It retains overtaking duties when a track disappears and distinguishes
holding course, optional action and mandatory action. Missing applicable assessments
can request abort. The paired replay gives every mode the same heading choices and
checks command latency, drifting turns and sailing segments at their actual times.
It also checks the remaining trajectory while a maneuver occupies the controller.

This integration uses the archived kinematic maneuver representation. It cannot
yet be combined with the bounded maneuver model above. Its accepted context is
clear visibility outside an applicable narrow channel; other contexts fail an
explicit scope gate. Equipment, signal exchange and powered-recovery rule control
remain separate. The [paired IC-01 results](encounter-feasibility.md#navigation-assessments-in-the-ic-01-replay)
show earlier refusal under missing assessments, without a demonstrated change to
accepted steering choices or sizing.

## Weather and traffic ensembles

Each realization has reproducible weather and traffic random streams. Weather retains persistent regimes and correlated perturbations rather than drawing an independent wind at every step. Solar input follows a day/night cycle with a cloud factor. These are initial sensitivity hypotheses, not a forecast model or calibrated local probability distribution.

Commercial scenarios use charted recommended-track fragments and represent the complete tow footprint. Small-craft scenarios include local crossings and reversing tracks for fishing and powered recreation, alongside sailing traffic. Passenger vessels are included because the regional AIS-derived port record shows that traffic class too. The model owns the rates, dimensions, speeds and separation allocations.

VesselFinder's accessible record does not provide a complete traffic census or an accepted arrival-rate estimate. Small craft may not transmit AIS, and a tug position does not describe the entire tow. The perfect-truth baseline knows the scripted traffic; the encounter study supplies range-limited, delayed and uncertain observations instead. Occlusion, uncertain intent and measured detection performance still need additional cases before these results can support traffic-system acceptance. Geometric separation checks do not establish full Navigation Rules compliance.

The useful early outputs are failure mechanisms and sensitivity to assumptions. The fraction of synthetic scenarios completed must not be presented as the probability that the real boat will complete the Gorge challenge.

## Wind at wing height and waves along the route

A small boat's wing operates near the water, where wind speed changes with height. Waves also move the wing through the wind and change underwater inflow. The environmental model resolves height-dependent wind, wave direction and current, and checks deck and appendage clearance through sampled motion. Its parameters are provisional; a calculated clearance or resistance penalty is not an observed failure.

The [archived environmental studies](reference/environmental-replays.md) hold their 1.4 m and approximately 2 m hulls fixed to isolate these effects. They reduced predicted pointwise sailing progress and exposed conditions outside the available performance evidence. Those results motivate extending and checking IC-01's environmental model; they do not establish IC-01 passage times.

## Wave-averaged sailing performance

The wave solver calculates heave, roll and pitch response, then averages sailing forces over a wave cycle while solving for mean speed and controls. A response amplitude operator describes the magnitude and phase of a motion relative to the incident wave. Linear response, assumed damping and limited aerodynamic coverage restrict which states can be accepted.

The archived 1.4 m study accepted 32 operating cases in 0.04 m, 3 s regular waves. Its four voyage replays requested much larger waves and stopped at departure outside the saved coverage. No passage time was obtained for those cases. The [wave study and records](reference/environmental-replays.md#wave-averaged-sailing-performance) retain the solver assumptions, numerical checks and evidence needed to extend that calculation responsibly.

## Configuration-specific voyage results

The 32-run conceptual-vessel campaign completed 28 courses, with three numerical-horizon stops and one unresolved maneuver. Its load and sailing assumptions apply to that conceptual vessel. The [campaign record](reference/original-mission-campaign.md) preserves those counts and its 65.786 km course revision. The [simulation study guide](simulation-studies.md) identifies the scope of this and the IC-01 studies. Counts from different vessels and course revisions are separate evidence.

## Increasing fidelity without changing the question

| Current representation | Evidence or implementation that should replace it |
| --- | --- |
| Candidate averaged-tack envelope (or original conceptual polar) | Full candidate polars, explicit tack excursions and measured maneuver performance |
| Point-mass guidance | Control-software replay and maneuver dynamics |
| Synthetic weather regimes | Forecast-conditioned, correlated along-route weather/current histories |
| Scripted truth and hypothetical observation errors | Time-stamped sensor replay, calibrated detection and intent uncertainty |
| Allocated electrical budget | Measured installed loads and battery behavior |
| Chart planning clearances | Configuration-specific maneuver, draft, pool-stage and notice review |

The course and scenario contracts stay identifiable through these changes. Virtual results remain separate from physical verification. At the requirements layer, this simulation should expose unsuitable or missing mission criteria. At the architecture and analysis layers, its vessel models need enough credibility to support the design decisions being made.

Reproduction commands, source records and campaign settings are in the [runtime reference](reference/model-runtime.md#reproducing-mission-campaigns). I use the recorded failures and coverage gaps to decide which behavior needs better evidence next.

The [class-specific observation allocation](reference/encounter-envelope.md) separates response geometry from observation reliability and contact consequences. Archived mission campaigns use their recorded target grouping and acquisition assumptions; they do not validate the kayak, stand-up paddleboard, person-in-water and unoccupied-craft distinctions. Scenarios assessing those targets need to preserve their distinctions and uncertain occupancy when scoring misses and consequences.

**Next:** [Passage time, reliability and failure analysis](reliability.md) · [Series guide](index.md)

</details>
