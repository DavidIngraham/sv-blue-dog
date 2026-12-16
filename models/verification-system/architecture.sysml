package BlueDogSimulationArchitecture {
    private import BlueDogSimulationInterfaces::*;
    private import BlueDogSimulationComponents::*;
    doc /* Proposed React operator frontend and Rust backend/simulator with C++ rendering only. Production firmware
     * is Rust with separate simulation/hardware platform targets; hardware RTOS
     * remains TBD. Interface instances are real modeled exchanges, not dependency
     * arrows. No implementation or satisfaction is asserted. */
    part def SimulationRunRust {
        port run : ~RunOutput;
        port trace : TraceOutput;
        part scheduler : SchedulerRust;
        part world : WorldAndPlantRust;
        part sensors : SensorServicesRust;
        part renderer : RendererCpp;
        part firmware : FirmwareHarnessRust;
        connection runDelegation connect run to scheduler.run;
        connection traceDelegation connect scheduler.trace to trace;
        interface worldClock : ClockedExecution connect scheduler.world to world.clock;
        interface sensorClock : ClockedExecution connect scheduler.sensors to sensors.clock;
        interface firmwareClock : ClockedExecution connect scheduler.firmware to firmware.clock;
        interface worldObservations : TruthTransfer connect world.truth to sensors.truth;
        interface imageRendering : Rendering connect sensors.imageIO to renderer.imageIO;
        interface operationalIO : FirmwareObservationIO connect sensors.firmware to firmware.observations;
        interface actuatorResponse : Actuation connect firmware.actuators to world.commands;
    }
    part def Simulator {
        part operatorConsole : OperatorFrontendReact;
        part operatorBackend : OperatorBackendRust;
        part campaignCoordinator : CampaignCoordinatorRust;
        part scenarioGenerator : ScenarioGeneratorRust;
        part execution : SimulationRunRust;
        part nativeAssessment : NativeAssessmentRust;
        part evidenceRecorder : EvidenceRecorderRust;
        ref part openSysML : OpenSysMLService;
        interface operatorAccess : OperatorAccess connect operatorConsole.operatorApi to operatorBackend.operatorApi;
        interface campaignControl : CampaignControl connect operatorBackend.campaigns to campaignCoordinator.operator;
        interface modelResolution : ModelResolution connect campaignCoordinator.model to nativeAssessment.model;
        interface scenarioGeneration : ScenarioGeneration connect campaignCoordinator.scenarios to scenarioGenerator.generation;
        interface runConfiguration : RunConfiguration connect campaignCoordinator.runs to execution.run;
        interface traceRecording : TraceRecording connect execution.trace to evidenceRecorder.trace;
        interface evidenceTransfer : EvidenceTransfer connect evidenceRecorder.archive to nativeAssessment.archive;
        interface nativeExecution : NativeExecution connect nativeAssessment.nativeApi to openSysML.nativeApi;
        interface resultTransfer : ResultTransfer connect nativeAssessment.results to campaignCoordinator.results;
    }
    part simulator : Simulator;
    action configureCampaign { doc /* Bind model/configuration, firmware build,
        scenarios, stochastic assumptions and predeclared claim criteria. */ }
    action advanceWorld { doc /* Apply achieved actuation to vehicle/resource
        dynamics and evolve environment/actors on the synchronized clock. */ }
    action deliverObservations { doc /* Render or emulate only operationally
        available observations; apply installed interfaces and impairments. */ }
    action executeFirmware { doc /* Run production logic; emit commands through
        the operational interface. Truth is not an input to this responsibility. */ }
    action assessHistory { doc /* Evaluate recorded observed outcomes using native
        model criteria and declared statistical methods, separate from firmware. */ }
    action retainEvidence { doc /* Persist synchronized truth, observations,
        commands, identity, outcome and replay artifacts, including failures. */ }
    allocate configureCampaign to simulator.campaignCoordinator;
    allocate advanceWorld to simulator.execution.world;
    allocate deliverObservations to simulator.execution.sensors;
    allocate executeFirmware to simulator.execution.firmware;
    allocate assessHistory to simulator.nativeAssessment;
    allocate retainEvidence to simulator.evidenceRecorder;
    dependency campaignContract from configureCampaign to BlueDogSimulationRequirements::monteCarloSampling;
    dependency worldContract from advanceWorld to BlueDogSimulationRequirements::closedLoopPlant;
    dependency sceneContract from advanceWorld to BlueDogSimulationRequirements::sceneGeneration;
    dependency sensorContract from deliverObservations to BlueDogSimulationRequirements::renderedPerception;
    dependency isolationContract from deliverObservations to BlueDogSimulationRequirements::interfaceIsolation;
    dependency firmwareContract from executeFirmware to BlueDogSimulationRequirements::productionFirmware;
    dependency assessmentContract from assessHistory to BlueDogSimulationRequirements::nativeAssessment;
    dependency evidenceContract from retainEvidence to BlueDogSimulationRequirements::reproducibleEvidence;
    comment feedbackLoop /* Firmware commands -> plant/actuator response -> world
     * truth -> sensor/service emulation -> firmware observations. Independent
     * assessment reads the recorded history and model criteria. Campaign sampling
     * sets initial/uncertain conditions; assessment results inform engineering
     * review and revised campaigns, never silently modify policy or acceptance. */
}
