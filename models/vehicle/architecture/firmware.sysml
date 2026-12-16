package BlueDogFirmwareArchitecture {
    private import ScalarValues::*;
    doc /* Owner direction: firmware is Rust and must target simulation or real
     * hardware. RTOS is TBD. Shared Rust source supplies separately deployed
     * vessel-control and optional perception applications. This definition
     * selects software boundaries, not an implementation or proven target parity. */
    item def PlatformObservation {
        attribute channelId : String;
        attribute schemaVersion : String;
        attribute capturedAtNs : Integer;
        attribute receivedAtNs : Integer;
        attribute valid : Boolean;
        attribute payloadHandle : String;
        doc /* Production sensor/service data, with explicit units/frames and buffer
         * ownership in the channel schema. No actor truth, future state, simulator
         * verdict or synthetic perfect forecast is exposed by this interface. */
    }
    item def PlatformRequest {
        attribute channelId : String;
        attribute requestId : String;
        attribute issuedAtNs : Integer;
        attribute expiresAtNs : Integer;
        attribute payloadHandle : String;
        doc /* Application requests actuator I/O, communications or persistent
         * storage. Channel-specific acknowledgement distinguishes receipt, durable
         * storage and achieved device state. Neither platform grants mission
         * permission absent the application's model-aligned safety decision. */
    }
    item def ExecutionGrant {
        attribute monotonicTimeNs : Integer;
        attribute deadlineNs : Integer;
        attribute taskId : String;
        doc /* Abstract clock/task wake contract, not an RTOS API. Hardware maps
         * monotonic time and executor/interrupt events; sim maps virtual time.
         * Queues, cancellation and deadlines retain the same application meaning. */
    }
    item def ExecutionReport {
        attribute taskId : String;
        attribute completedAtNs : Integer;
        attribute deadlineMissed : Boolean;
        attribute diagnosticHandle : String;
    }
    port def PlatformServices {
        out item observation : PlatformObservation;
        in item request : PlatformRequest;
        out item execution : ExecutionGrant;
        in item completion : ExecutionReport;
    }
    interface def FirmwarePlatformContract {
        end platform : PlatformServices; end application : ~PlatformServices;
        flow observations from platform.observation to application.observation;
        flow requests from application.request to platform.request;
        flow execution from platform.execution to application.execution;
        flow completion from application.completion to platform.completion;
    }
    part def EquipmentServicesRust {
        doc /* Power sequencing, watchdog servicing, signaling commands and
         * feedback, peripheral health and communication-driver abstraction.
         * Independent hardware watchdog/inhibits do not depend on this task
         * remaining alive. Cellular and future satellite adapters share service
         * semantics; availability and command latency remain mission-specific. */
    }
    part def VesselControlRust {
        part aisProcessing : BlueDogArchitectureLogical::TrafficObservationService {
            doc /* Validate N1 serial reports, map node time to vessel monotonic
             * time and associate with optical tracks. Bound queue work and
             * invalidate continuity on node reset, link loss or overflow. */
        }
        part navigation : BlueDogArchitectureLogical::NavigationEstimation;
        part wind : BlueDogArchitectureLogical::WindEstimation;
        part collision : BlueDogArchitectureLogical::CollisionAssessment;
        part boundary : BlueDogArchitectureLogical::BoundaryManagement;
        part safety : BlueDogArchitectureLogical::SafetyAssessment;
        part energy : BlueDogArchitectureLogical::EnergyManagement;
        part supervision : BlueDogArchitectureLogical::MissionSupervision;
        part guidance : BlueDogArchitectureLogical::Guidance;
        part actuation : BlueDogArchitectureLogical::SailingActuation;
        part recording : BlueDogArchitectureLogical::Recording;
        part communications : BlueDogArchitectureLogical::Communications;
        part equipment : EquipmentServicesRust;
        doc /* MCU-resident Rust owns navigation including heave, collision assessment subject to memory/deadline fit, and final output authority. An absent optional companion never removes navigation/control code; loss of required traffic observations invokes existing mission policy. Guidance decomposes into shared Rust situation, reach-planning, tactical and feedback-control responsibilities. One primary MCU is the baseline; INS and planner timing/memory must be measured together. No dual-core processor or RTOS is selected. These are modules, not one task per box.*/
    }
    part def RecoveryControlRust {
        part navigation : BlueDogArchitectureLogical::NavigationEstimation;
        part collision : BlueDogArchitectureLogical::CollisionAssessment;
        part boundary : BlueDogArchitectureLogical::BoundaryManagement;
        part safety : BlueDogArchitectureLogical::SafetyAssessment;
        part energy : BlueDogArchitectureLogical::EnergyManagement;
        part supervision : BlueDogArchitectureLogical::MissionSupervision;
        part recovery : BlueDogArchitectureLogical::RecoveryManagement;
        part actuation : BlueDogArchitectureLogical::RecoveryActuation;
        part recording : BlueDogArchitectureLogical::Recording;
        part communications : BlueDogArchitectureLogical::Communications;
        part equipment : EquipmentServicesRust;
        doc /* Independent recovery MCU deployment of shared Rust estimator,
         * assessment and service crates with recovery guidance/actuation.
         * No dependency on primary compute or primary sensor validity. */
    }
    part def PerceptionRust {
        part observation : BlueDogArchitectureLogical::TrafficObservationService;
        doc /* Companion-resident Rust acquisition integration, visual detection,
         * tracking and selective classification. Supplies
         * timestamped tracks and health; no direct actuator or permission output. */
    }
    part def FirmwareApplicationRust {
        part control : VesselControlRust;
        part perception : PerceptionRust [0..1];
        port platform : ~PlatformServices;
        doc /* Common application source/crates for perception, estimation,
         * decision-making, avoidance, guidance, control, qualification and recovery.
         * Navigation includes heave estimation from navigation/inertial sensor
         * observations on both targets; simulator truth is not an estimator input.
         * Platform-neutral Rust traits/ports isolate sensor/actuator drivers, time,
         * scheduling, communications, persistent storage and diagnostics. A host
         * build must not replace production decision logic with a simulation stub.
         * Target-specific inference acceleration is an explicit backend with
         * parity evidence, not an unrecorded perception substitution. */
    }
    part def SimulationPlatformRust {
        port services : PlatformServices;
        port clock : ~BlueDogSimulationInterfaces::TickServer;
        port observations : ~BlueDogSimulationInterfaces::FirmwareObservationServer;
        port actuators : BlueDogSimulationInterfaces::ActuatorOutput;
        doc /* Rust virtual clock/executor, simulated devices and services,
         * deterministic fault injection and persistent-state emulation. Translate
         * simulator deliveries into production observation types and requests into
         * plant/service operations. Ground truth remains outside the contract. */
    }
    part def HardwarePlatformRust {
        port services : PlatformServices;
        attribute rtosSelection : String = "TBD";
        doc /* Rust board support, real drivers, monotonic clock, interrupts/tasks,
         * communication and durable storage adapters. RTOS/executor selection is
         * unresolved; no RTOS-specific types enter common application contracts.
         * Hardware access, timing, memory and reset behavior need qualification. */
    }
    part def SimulationTargetRust {
        port clock : ~BlueDogSimulationInterfaces::TickServer;
        port observations : ~BlueDogSimulationInterfaces::FirmwareObservationServer;
        port actuators : BlueDogSimulationInterfaces::ActuatorOutput;
        part application : FirmwareApplicationRust;
        part platform : SimulationPlatformRust;
        connection clockDelegation connect clock to platform.clock;
        connection observationsDelegation connect observations to platform.observations;
        connection actuatorsDelegation connect platform.actuators to actuators;
        interface services : FirmwarePlatformContract connect platform.services to application.platform;
    }
    part def HardwareTargetRust {
        part application : FirmwareApplicationRust;
        part platform : HardwarePlatformRust;
        interface services : FirmwarePlatformContract connect platform.services to application.platform;
    }
    dependency commonPolicy from FirmwareApplicationRust to BlueDogBehavior::MissionLogic::SupervisoryCycle;
    dependency recoveryPolicy from RecoveryControlRust to BlueDogBehavior::MissionLogic::SupervisoryCycle;
    dependency operatingPolicy from FirmwareApplicationRust to BlueDogBehaviorOperations::OperatingCycle;
    dependency authorityPolicy from FirmwareApplicationRust to BlueDogBehaviorOperations::AssessCommandAuthority;
    dependency parityObligation from SimulationTargetRust to BlueDogSimulationRequirements::productionFirmware;
    dependency targetParityObligation from HardwareTargetRust to BlueDogSimulationRequirements::productionFirmware;
    comment buildSelection /* Simulation and hardware build targets select platform
     * adapters through explicit Rust build configuration. They share application
     * source and model-derived policy. Hardware builds deploy vessel control,
     * perception and recovery to their allocated devices, not one full binary
     * to every processor. Simulation reproduces those interfaces and failures.
     * Artifacts/build flags remain distinct and
     * fingerprinted. Simulation does not establish RTOS timing or electrical I/O. */
}
