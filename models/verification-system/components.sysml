package BlueDogSimulationComponents {
    private import BlueDogSimulationInterfaces::*;
    doc /* Owner implementation direction: build simulator components primarily
     * from scratch in Rust, with a React operator frontend; C++ only for rendering. Existing OpenSysML is an
     * external pinned service, not rewritten. These are proposed software parts,
     * not running implementations or a selection of renderer/RTOS products. */
    part def OperatorFrontendReact {
        port operatorApi : OperatorClient;
        doc /* React campaign configuration, run control, status, results and replay
         * presentation. Rust backend owns accepted state and operations. Browser
         * state is not simulation state, a verdict or a separate policy engine. */
    }
    part def OperatorBackendRust {
        port operatorApi : ~OperatorClient;
        port campaigns : CampaignConsole;
        doc /* Rust API boundary validates requests, enforces access, dispatches
         * campaign operations and serves status/evidence/replay artifacts to React.
         * Preserve request identity through retries and reconnect. UI disconnect
         * does not cancel an unattended run. Server framework, authentication
         * mechanism and browser transport are not selected by this architecture. */
    }
    part def CampaignCoordinatorRust {
        port operator : ~CampaignConsole;
        port model : ModelClient;
        port scenarios : ScenarioClient;
        port runs : RunOutput;
        port results : ~ResultOutput;
        doc /* Seeds, sample weights, isolated workers, retries, paired comparisons,
         * stopping rules and retained denominators. Never rewrite acceptance. */
    }
    part def ScenarioGeneratorRust {
        port generation : ~ScenarioClient;
        doc /* Generate course scenes, actors, weather histories, uncertainty and
         * fault schedules from model configuration and versioned assets. C++ does
         * not own traffic behavior or Monte Carlo sampling. */
    }
    part def SchedulerRust {
        port run : ~RunOutput;
        port world : TickServer;
        port sensors : TickServer;
        port firmware : TickServer;
        port trace : TraceOutput;
        doc /* Initialize configuration and scenario, grant virtual-time phases,
         * collect completions/trace references, enforce event order and bound
         * queues. Real-target mode is wall-paced. Worker failure is recorded.
         * Run configuration reaches each participant through its initialization
         * context before any grant; checkpoints include all participant state. */
    }
    part def WorldAndPlantRust {
        part environment : BlueDogSimulationEnvironment::SharedFieldRust;
        port clock : ~TickServer;
        port commands : ~ActuatorOutput;
        port truth : TruthOutput;
        doc /* Rust dynamics, wind/waves/current, traffic evolution, swept contacts,
         * actuator response and energy/resource accounting. Reuse model equations
         * through native or parity-qualified adapters; numerical integration is
         * simulator work. Vehicle and team recovery follow selected allocation. */
    }
    part def SensorServicesRust {
        port clock : ~TickServer;
        port truth : ~TruthOutput;
        port imageIO : RenderClient;
        port firmware : FirmwareObservationServer;
        doc /* Camera capture scheduling, calibrated errors and latency, nonimage
         * sensors, weather/network services and fault injection. Rendering is a
         * synchronous/asynchronously completed subordinate operation in its grant.
         * Deliver only production-platform observations; retain evaluator truth
         * separately. Persistence services preserve reset/restart semantics. */
    }
    part def RendererCpp {
        port imageIO : ~RenderClient;
        doc /* C++ optical/image renderer only: geometry, shading, illumination,
         * water/atmosphere and camera optics from Rust-supplied snapshots. Exposes
         * a versioned C ABI and owned-buffer/fence contract. No dynamics, actor
         * decisions, firmware policy, scheduling or campaign logic in C++. */
    }
    part def FirmwareHarnessRust {
        port clock : ~TickServer;
        port observations : ~FirmwareObservationServer;
        port actuators : ActuatorOutput;
        part target : BlueDogFirmwareArchitecture::SimulationTargetRust;
        connection clockDelegation connect clock to target.clock;
        connection observationDelegation connect observations to target.observations;
        connection commandDelegation connect target.actuators to actuators;
        doc /* Hosts the same Rust application built against the simulation
         * platform; a hardware adapter can instead bridge a physical target.
         * The harness owns transport/time injection, not duplicated decisions.
         * Never forward privileged run context/truth to the firmware application.
         * Firmware traces accompany completion; target timing needs measurement. */
    }
    part def EvidenceRecorderRust {
        port trace : ~TraceOutput;
        port archive : ArchiveOutput;
        doc /* Immutable artifacts and run ledger, loss accounting, checkpoint/
         * replay, synchronized images and observations. Durable admission of a
         * chunk precedes a complete-evidence claim; partial runs are retained. */
    }
    part def NativeAssessmentRust {
        port model : ~ModelClient;
        port archive : ~ArchiveOutput;
        port nativeApi : NativeClient;
        port results : ResultOutput;
        doc /* Rust adapter to pinned upstream OpenSysML query/execution APIs.
         * Resolve configuration, submit recorded measurements to native criteria,
         * retain native verdicts/diagnostics and summarize campaign statistics.
         * Raw/native results stay linked; no second SysML parser or rule engine. */
    }
    part def OpenSysMLService {
        port nativeApi : ~NativeClient;
        doc /* Existing external pinned tool service; outside the custom Rust/C++
         * implementation boundary. Owns SysML semantics and native execution. */
    }
}
