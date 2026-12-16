package BlueDogSimulationRequirements {
    doc /* Owner-requested simulation capability for firmware, avoidance and full-
     * mission Monte Carlo validation. These are requirements on the verification
     * system, not new vessel/challenge obligations or implemented capabilities.
     * Numerical fidelity, throughput and statistical allocations must be declared
     * for each intended claim; no arbitrary reliability target is adopted here. */
    requirement def <'SIM-001'> ConfigurationAuthority {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The simulator shall obtain vessel capabilities and governing criteria from an identified SysML configuration. */
        comment conditions /* Bind candidate, recovery allocation, installed equipment, geometry, mass, power/energy, operating plan and applicable requirements. Record model and external dataset fingerprints and units. Reject missing required inputs or incompatible configurations; do not silently substitute historical candidates or duplicate model equations and criteria in the harness. */
    }
    requirement configurationAuthority : ConfigurationAuthority;
    requirement def <'SIM-002'> ProductionFirmware {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The simulator shall execute the identified production Rust firmware logic in the closed control loop. */
        comment conditions /* Exercise perception, estimation, decisions, avoidance, navigation, supervision, control and recovery logic as applicable to the claim. Support simulation and physical-hardware build targets sharing the Rust control and perception applications with device-specific deployment, with platform adapters for sensors, actuators, clocks, scheduling, communications and persistent storage. Hardware RTOS/executor remains TBD and shall not be assumed by shared application contracts. Record source, build, compiler/options, inference model and configuration identities. Reimplemented Python decision logic or substituted perception cannot be labeled firmware validation. Establish host/target behavioral parity; only measured target execution supports processor timing and power claims. */
    }
    requirement productionFirmware : ProductionFirmware;
    requirement def <'SIM-003'> InterfaceIsolation {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The simulator shall deliver observations and accept commands through the firmware's declared operational interfaces without exposing privileged truth. */
        comment conditions /* Preserve schemas, units, frames, timestamps, sequence/session identity, validity and transport behavior. Keep scene truth, actor intent, future weather and evaluator decisions unavailable to firmware except where the real operational interface provides information. Exercise malformed, missing, reordered and delayed messages. Record actual received observations and dispatched commands. */
    }
    requirement interfaceIsolation : InterfaceIsolation;
    requirement def <'SIM-004'> ExecutionTime {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The simulator shall preserve the declared timing and event-order contract across firmware, sensors, communications and plant updates. */
        comment conditions /* Support controlled virtual time for accelerated software runs and synchronized real time for hardware runs. Model independent sensor/control rates, inference/transport latency, jitter, deadline misses and clock faults. Retain restart/persistent-state behavior. Convergence studies shall show that step size and scheduling do not conceal the deadlines under evaluation; a coarse mission step cannot validate a faster avoidance deadline. */
    }
    requirement executionTime : ExecutionTime;
    requirement def <'SIM-005'> ClosedLoopPlant {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The simulator shall propagate achieved vessel motion and resource state in response to firmware commands and environmental loads. */
        comment conditions /* Couple sailing and applicable recovery propulsion, steering/actuator limits and delays, wind/current/waves, attitude, energy, power limits and relevant degradation. Return resulting observations to firmware. Preserve collision and exclusion-boundary geometry between integration samples. External dynamics, geometry, aero/hydro and renderer engines retain validity domains and source provenance; a commanded maneuver is not achieved motion. */
    }
    requirement closedLoopPlant : ClosedLoopPlant;
    requirement def <'SIM-006'> SceneGeneration {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The simulator shall generate time-consistent, georeferenced scenes for the declared mission route and operating conditions. */
        comment conditions /* Include shore, terrain, water surface, navigation marks, exclusion geometry, illumination/day-night transitions, visibility, precipitation, glare, reflections, occlusion and installed camera pose/rig masking where material. Parameterize geometry and environmental evolution using identified assets and scenario inputs. Record unsupported conditions and asset provenance; visual plausibility alone is not validated sensor realism. */
    }
    requirement sceneGeneration : SceneGeneration;
    requirement def <'SIM-007'> TrafficActors {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The simulator shall generate traffic encounters covering the modeled target classes and navigation contexts. */
        comment conditions /* Include occupied/unoccupied craft, people in water and relevant sailing, powered and wind-sport actors from the class allocation. Represent hull/body extent, motion, visibility and relevant lights/shapes. Support scripted reproducible encounters and reactive behavior with explicit compliance, noncompliance and uncertainty assumptions. Cover crossing, overtaking, meeting, constrained water, occlusion, multiple actors and no-feasible-maneuver situations. Do not assume another user avoids Blue Dog. */
    }
    requirement trafficActors : TrafficActors;
    requirement def <'SIM-008'> RenderedPerception {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The simulator shall supply rendered sensor data to the production perception pipeline for end-to-end sensing claims. */
        comment conditions /* For installed cameras, reproduce calibrated intrinsics/extrinsics, resolution, field of view, capture/exposure timing, motion effects, optical occlusion and relevant image artifacts. Run the actual detector, classifier and tracker rather than injecting perfect labels. Measure timely acquisition, classification uncertainty, false tracks, missed targets, continuity and end-to-end latency against synchronized truth. Fidelity must be justified against independent recorded or physical scenes across admitted conditions. */
    }
    requirement renderedPerception : RenderedPerception;
    requirement def <'SIM-009'> SensorAndServiceModels {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The simulator shall model the observations and external services used by the selected firmware configuration. */
        comment conditions /* Include applicable GNSS and inertial observations for position, attitude and heave estimation, wind, electrical/health sensors, communications and weather queries with correlated bias/noise, dropout, freshness, outages and erroneous observations. Forecasts have issue time, validity, uncertainty and errors; they are not future scene truth. Support local visibility deterioration despite a favorable forecast. Model authentication/authority at the declared interface boundary without claiming a synthetic flag validates cryptography. */
    }
    requirement sensorAndServiceModels : SensorAndServiceModels;
    requirement def <'SIM-010'> FidelityModes {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The simulator shall identify all substituted functions and fidelity modes in each result. */
        comment conditions /* Support economical sensor-message mission campaigns and rendered-sensor firmware campaigns with explicit claim scopes. Ideal observations may isolate guidance but cannot qualify perception. Any event-triggered fidelity switching must preserve continuous state, clocks, random streams and encounter exposure; document selection bias and compare overlapping cases before transferring conclusions between modes. */
    }
    requirement fidelityModes : FidelityModes;
    requirement def <'SIM-011'> CompleteMission {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The simulator shall execute complete mission histories from prelaunch admission through completion or abort and the subsequent safety response. */
        comment conditions /* Include both route legs, waiting, maneuvers, night transitions, weather deterioration, reserve use, faults and persistent qualification state. Continue aborted trials through retrieval or a recorded unsupported/censored endpoint. Model rejected departures separately from launched attempts. A simulation horizon is censoring unless an applicable requirement declares a deadline; do not restart state at encounters or remove failed routes from exposure. */
    }
    requirement completeMission : CompleteMission;
    requirement def <'SIM-012'> RecoveryAndTeam {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The simulator shall apply the selected configuration's onboard and team recovery responsibilities throughout the safety response. */
        comment conditions /* For NR-01 model drift, alert delivery, team availability, mobilization, search, kayak interception and retrieval with justified access/weather/night limits. Do not grant it motor or station-keeping capability. For IC configurations model the selected onboard path, shore pickup and failed-recovery contingency. Human response models and bounds require evidence; simulated arrival alone does not demonstrate physical capture. */
    }
    requirement recoveryAndTeam : RecoveryAndTeam;
    requirement def <'SIM-013'> FaultCampaigns {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The simulator shall inject configuration-applicable faults and interacting hazards with controlled occurrence, duration and restoration. */
        comment conditions /* Cover sensors, compute, power, actuation, communications, persistent storage, command authority and personnel, including shared causes and combinations identified by the model. Exercise boundary/event ordering, restarts and restored inputs after abort. Separate directed stress/fault tests from probability-weighted campaigns; unsupported occurrence rates remain sensitivity inputs, never measured reliability. */
    }
    requirement faultCampaigns : FaultCampaigns;
    requirement def <'SIM-014'> MonteCarloSampling {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The simulator shall execute reproducible Monte Carlo campaigns over complete mission scenarios. */
        comment conditions /* Declare sampled variables, distributions, bounds, dependence, spatial/temporal correlation and evidence provenance for weather, traffic, initial state, sensing, hardware and team response. Separate natural variability from uncertain model parameters. Preserve independent run/subsystem random streams and paired scenarios across alternatives. Retain sample weights and likelihood corrections for stratified or rare-event sampling. An arbitrary scenario sweep shall not be reported as an operational probability distribution. */
    }
    requirement monteCarloSampling : MonteCarloSampling;
    requirement def <'SIM-015'> ReproducibleEvidence {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The simulator shall retain sufficient immutable evidence to reproduce and diagnose each campaign result. */
        comment conditions /* Record scenario/seed streams, sampled values/weights, source/runtime/build/configuration and asset fingerprints, solver/renderer versions, hardware, clocks, fidelity, observations, commands, truth, outcomes and anomalies. Support deterministic replay within declared numerical tolerances, synchronized visual inspection and state-complete checkpoints. Account for nondeterministic inference/rendering explicitly. Retries retain their original run identity and cannot silently duplicate statistical samples or replace failures. */
    }
    requirement reproducibleEvidence : ReproducibleEvidence;
    requirement def <'SIM-016'> OutcomeAccounting {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The simulator shall report mission qualification, safety, recovery and operational burden as distinct outcomes. */
        comment conditions /* Retain completion, abort cause, intervention, observed contact/clearance, assessed rule breaches, exposure, energy, deadlines, recovery/retrieval and censored outcomes. Distinguish firmware failures, model-domain violations and infrastructure failures. Report attempted/admitted/launched/completed denominators and all exclusions. Absence of collision or a safe abort is not qualifying completion. Report inter-abort/assistance exposure where defined without inventing an accepted MTBA target. */
    }
    requirement outcomeAccounting : OutcomeAccounting;
    requirement def <'SIM-017'> NativeAssessment {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The simulator shall evaluate applicable model-owned criteria through pinned OpenSysML execution using recorded observations. */
        comment conditions /* Reuse native analysis/verification definitions and verdicts; external tools integrate dynamics, render scenes and orchestrate samples. A compiled adapter may serve repeated numerical evaluations with provenance and native parity. Do not use the firmware's own success flag as the sole oracle, duplicate its decision implementation, or equate executable rule coverage with complete navigation compliance. Keep missing criteria/evidence and unsupported domains inconclusive. */
    }
    requirement nativeAssessment : NativeAssessment;
    requirement def <'SIM-018'> StatisticalClaims {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* Each simulation campaign shall declare its statistical decision and report uncertainty appropriate to its sampling and outcome definitions. */
        comment conditions /* Before execution identify target metric, operating population, confidence/precision, sample-size or sequential stopping rule, weighting, censoring and failure treatment. Report confidence bounds, effective evidence and convergence; zero observed failures is not zero risk. Separate qualifying completion, unsafe events and recovery reliability. Do not treat frames, correlated encounters or repeated seeds as independent missions. L-101/L-102 remain provisional unless separately adopted; unsupported distributions prevent field-reliability claims. */
    }
    requirement statisticalClaims : StatisticalClaims;
    requirement def <'SIM-019'> SimulatorCredibility {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The simulation system shall establish evidence of numerical correctness and intended-use validity for each credited capability. */
        comment conditions /* Independently benchmark integration/contact/timing and stochastic sampling, perform sensitivity/convergence studies, and compare dynamics and sensors with applicable physical/recorded observations. Separate calibration from held-out validation; track uncertainty, unsupported regimes and discrepancy. Review configuration transfer and model changes. Simulation can support firmware validation within the established domain; it does not alone qualify the installed vessel or accept residual risk. */
    }
    requirement simulatorCredibility : SimulatorCredibility;
    requirement def <'SIM-020'> CampaignExecution {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The simulator shall support unattended, resumable execution of the declared full-mission campaign within a measured resource budget. */
        comment conditions /* Provide headless execution, isolated parallel run state, failure containment and checkpoint/restart without altering statistical identity. Measure simulated-hours per wall-hour, CPU/GPU/memory/storage and per-fidelity cost on identified hardware. Establish the required campaign size and turnaround before choosing a numeric throughput target; acceleration shall not skip safety events or change firmware timing semantics. */
    }
    requirement campaignExecution : CampaignExecution;
    requirement def <'SIM-021'> FirmwareComparison {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The simulator shall compare identified firmware and candidate revisions against a versioned mission and encounter campaign. */
        comment conditions /* Use paired initial conditions and random streams where applicable, retain directed hazard cases and independent held-out scenarios, and report outcome/uncertainty changes by configuration and condition. Preserve failing artifacts for diagnosis. Reassess affected evidence after firmware, inference model, plant, sensor, asset or distribution changes; do not select only favorable seeds or tune to the acceptance set. */
    }
    requirement firmwareComparison : FirmwareComparison;
    requirement def <'SIM-022'> SharedEnvironment {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The simulator shall use one identified environmental realization for physical queries and rendered wave geometry. */
        comment conditions /* Supply elevation, gradient/normal, orbital velocity, declared fluid-acceleration convention, current, depth and wind at explicit ENU position and simulation time. Persist coefficients, PRNG algorithm/version, streams, phases and valid space/time/depth domain. Separate mean current from orbital motion and intrinsic from ground-frame frequency. Reject unsupported queries. Bound CPU/GPU geometry discrepancy for the intended claim without synchronous GPU readback in the primary plant loop. Higher-frequency optical detail needs separate occlusion/glint assessment even if negligible for loads. */
    }
    requirement sharedEnvironment : SharedEnvironment;
    requirement def <'SIM-023'> WaveRealization {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* Each phase-resolved wave configuration shall identify and numerically verify its spectrum, discretization and propagation domain. */
        comment conditions /* Declare Hs, intrinsic peak period, enhancement, normalized directional spreading, independent wind-sea/swell systems, spectral cutoffs and quadrature, random phases and realization coefficients. Check spectral variance against Hs squared / 16 and convergence with component count. Declare deep or finite-depth dispersion, optional TMA spectral modification, fetch basis and current convention separately. Preserve coherent phases through time and checkpoint/restart. Nonuniform-current refraction, blocking, shoaling, breaking, wakes and wave-current interaction require their own evidence; uniform-current Doppler shift or JONSWAP does not supply these capabilities. Calm conditions and missing wave observations remain distinct. */
    }
    requirement waveRealization : WaveRealization;
    requirement def <'SIM-024'> GeographicPedigree {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The simulator shall retain the geographic registration, validity and permitted uses of each environment dataset. */
        comment conditions /* Identify terrain DEM, bathymetry, shoreline/collision boundaries, chart layers, imagery, current/wind fields and fetch geometry separately. Preserve horizontal and vertical datum, origin, units, epoch, resolution, accuracy, nodata and fingerprints. Verify local tangent-plane and camera/body transforms. Missing bathymetry or incompatible datums prevents depth-dependent claims. Provide a licensed offline dataset manifest; public display or accessible tiles do not establish redistribution rights. The Hatchery is a reference scene, not the accepted challenge course or measured local wave climate. */
    }
    requirement geographicPedigree : GeographicPedigree;
    requirement def <'SIM-025'> SensorTruthProducts {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The simulator shall associate each requested sensor frame with synchronized evaluator truth and scenario provenance. */
        comment conditions /* Support RGB, metric depth, semantic and instance IDs, boxes, entity pose/velocity, camera pose and visibility/occlusion as selected by the study. Define depth convention, instance identity, clipping, exposure/rolling-shutter times and label treatment of transparent water, blur and partially occluded targets. Derive labels from the same geometry/time as the image, not a later world step or tonal colors. Apply calibrated lens/exposure/noise/compression only where needed for intended-use validity. Keep all truth outside operational firmware channels. Support deterministic regeneration within a declared software/GPU environment and report cross-device optical nondeterminism. Include open-loop evaluation and perception-driven closed-loop avoidance with held-out real imagery. */
    }
    requirement sensorTruthProducts : SensorTruthProducts;
    requirement def <'SIM-026'> DynamicsAdmission {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* Each dynamics fidelity level shall identify the control questions and parameter evidence it can support. */
        comment conditions /* Progress from configured steady VPP through surge/sway/yaw, transient roll and six-DOF/distributed loads only as justified. Bind aero and keel/rudder loads, mass/inertia, hydrostatic restoring, added mass/damping, actuator limits/delays and wave excitation to identified inputs and domains. Use local water-relative and air-relative velocities and achieved motion. A steady VPP, prescribed attitude, generic engine rigid body or hydrofoil game model does not supply validated transient vessel dynamics. Keep missing inertia/coefficients and unsupported capsize/contact regimes explicit. Numerical convergence and agreement with physical measurements are separate objectives. */
    }
    requirement dynamicsAdmission : DynamicsAdmission;
    requirement def <'SIM-027'> BackendInterchange {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The simulator shall preserve authoritative state and scenario semantics when changing rendering fidelity or backend. */
        comment conditions /* Rust owns the world, sampling, scheduler, firmware harness and truth. C++ rendering consumes immutable versioned snapshots and returns requested sensor products. Preserve frame, units, simulation clock, environment coefficients and object identity; do not run a second physical simulation inside an engine. Benchmark each implemented backend and its synchronization, labels and error behavior. Stage one backend before adding another; proposed interchangeability does not establish backend parity or justify maintaining unused implementations. Browser review visualization may consume snapshots but does not replace the retained C++ sensor-renderer direction without owner disposition. */
    }
    requirement backendInterchange : BackendInterchange;
    requirement def <'SIM-028'> ProgrammaticWorkflow {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* The simulator shall expose versioned programmatic scenario construction, execution and inspection without requiring manual editor state. */
        comment conditions /* Machine-readable scenario, asset, calibration, fidelity and command definitions support unattended headless runs, telemetry/frame inspection, replay and future HIL. Record build/iteration latency, manual interventions and failure diagnosis in architecture benchmarks. Text visibility or coding-agent use alone does not establish lower cost or correct physics. GUI/editor-generated assets require reproducible exports and source/version identity. */
    }
    requirement programmaticWorkflow : ProgrammaticWorkflow;
    requirement def <'SIM-029'> NumericalPortability {
        metadata workStatus : ModelingMetadata::StatusInfo { status = ModelingMetadata::StatusKind::open; }
        doc /* Any generated numerical kernel used outside its qualified native execution path shall demonstrate parity with its pinned model definition. */
        comment conditions /* Retain generated C and model/runtime/source hashes, compiler/options, vector/record order, units and explicit InputChecks across Rust FFI, native C++ or a proposed WebAssembly build. Compare fresh and interleaved calls, missing/nonfinite inputs, boundaries and failure propagation using native OpenSysML as semantic authority. Separate pure numerical portability from service, tool, filesystem and Python/SciPy dependencies; no second SysML implementation is permitted. No WebAssembly support is credited until the intended exported subset is built and checked. */
    }
    requirement numericalPortability : NumericalPortability;
    dependency missionPurpose from completeMission to BlueDogRequirements::roundTrip;
    dependency recoveryPurpose from recoveryAndTeam to BlueDogRequirementsOperations::abortThroughRetrieval;
    dependency envelopePurpose from sensorAndServiceModels to BlueDogRequirementsOperations::operatingEnvelope;
    dependency reliabilityPurpose from statisticalClaims to BlueDogRequirementsPerformance::reliabilityEvidence;
    dependency safetyPurpose from faultCampaigns to BlueDogRequirementsPerformance::criticalFailureDisposition;
    dependency existingOutcomeSemantics from nativeAssessment to BlueDogAnalysisMissionSimulation::MissionOutcome;
}
