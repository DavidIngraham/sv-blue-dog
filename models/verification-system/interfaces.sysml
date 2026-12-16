package BlueDogSimulationInterfaces {
    private import ScalarValues::*;
    doc /* Simulator-owned contracts, not wire encodings or a second engineering
     * result ontology. Rust owns simulation semantics. C++ owns image rendering
     * only. Values are SI unless a field explicitly declares another unit.
     * Shared buffers and artifact references are immutable and content-identified.
     * Simulator truth is never a firmware-platform observation channel. */
    item def Context {
        attribute runId : String;
        attribute configurationHash : String;
        attribute schemaVersion : String;
        attribute producerId : String;
        attribute producerEpoch : String;
        attribute sequence : Integer;
        attribute simulationTimeNs : Integer;
        doc /* Nonnegative integer nanoseconds since run origin; independent of wall
         * clock. Ordering is by declared event phase then producer sequence within
         * epoch. Reject wrong run/config/schema; duplicates are recorded and not
         * applied twice. Restore epoch, pending events and sequence on checkpoint.
         * Intentional bad firmware timestamps are injected inside sensor payloads,
         * not by corrupting this harness context. */
    }
    item def Artifact {
        attribute uri : String;
        attribute contentHash : String;
        attribute mediaType : String;
        attribute schemaVersion : String;
        doc /* Consumer verifies hash/schema before use. An unavailable artifact
         * is an infrastructure failure or explicitly missing evidence, never an
         * empty successful result. URI is a handle, not authority to execute code. */
    }
    item def CampaignRequest {
        attribute requestId : String;
        attribute campaignId : String;
        item specification : Artifact;
        attribute operation : String;
        doc /* Start, pause, resume or cancel an identified campaign. Specification
         * binds candidate/build, scenario population, metrics, stopping rule and
         * resource budget. Cancellation retains all partial trials and exposure. */
    }
    item def CampaignStatus {
        attribute campaignId : String;
        item ledger : Artifact;
        doc /* Run ledger preserves pending, active, complete, failed and censored
         * execution records. These are job states, not engineering verdicts. */
    }
    item def ArtifactRequest {
        attribute requestId : String;
        attribute campaignId : String;
        attribute runId : String;
        attribute artifactHash : String;
        doc /* Request an authorized recorded result, frame or replay artifact.
         * Backend resolves approved artifact identities; arbitrary browser paths
         * are not filesystem or execution authority. */
    }
    item def OperatorReply {
        attribute requestId : String;
        attribute accepted : Boolean;
        attribute detail : String;
        item artifact : Artifact [0..1];
        doc /* Command acceptance is distinct from completion and engineering
         * verdict. Errors are explicit. An artifact preserves source/run identity;
         * missing evidence is not an empty successful result. */
    }
    item def ModelRequest {
        attribute configurationName : String;
        item sourceManifest : Artifact;
        attribute runtimeRevision : String;
    }
    item def ModelSnapshot {
        attribute configurationName : String;
        attribute modelHash : String;
        attribute runtimeRevision : String;
        item valuesAndContracts : Artifact;
        doc /* Native-resolved configuration and named criterion interfaces.
         * No independent Rust SysML parser or duplicated acceptance equations. */
    }
    item def ScenarioRequest {
        attribute runId : String;
        item selectedModel : ModelSnapshot;
        item samplingSpecification : Artifact;
        attribute seed : Integer;
    }
    item def SceneManifest {
        attribute runId : String;
        item environment : BlueDogSimulationEnvironment::Definition;
        item geometryAndAssets : Artifact;
        item sampledHistory : Artifact;
        item streamsAndWeights : Artifact;
        doc /* Rust generates actors, environment histories, correlations and fault
         * schedules. Scene assets carry origin, scale and licensing provenance.
         * Samples include probability/importance weights and declared validity. */
    }
    item def RunManifest {
        attribute runId : String;
        item selectedModel : ModelSnapshot;
        item scene : SceneManifest;
        item firmwareBuild : Artifact;
        item platformConfiguration : Artifact;
        item timingAndFidelity : Artifact;
        item fidelity : BlueDogSimulationEnvironment::Fidelity;
        doc /* Identifies common Rust firmware source/build and selected simulated
         * platform; hardware runs identify the flashed build and physical target.
         * Initialize all participants before the first tick. No default candidate,
         * unseen ground-truth sensor or unallocated recovery actuator is supplied. */
    }
    item def TickGrant {
        item context : Context;
        item initialization : RunManifest [0..1];
        attribute advanceToNs : Integer;
        attribute phase : String;
        doc /* The initialization grant carries the immutable RunManifest; later grants
         * retain its identity without resending it. Rust scheduler owns time and deterministic phase/order. Per-step
         * ordering and multi-rate periods are in the run contract. Host execution
         * uses virtual time; target hardware uses wall-paced synchronization.
         * Never advance beyond pending required sensor/actuator events. */
    }
    item def TraceChunk {
        item context : Context;
        item records : Artifact;
        doc /* Typed, synchronized truth, deliveries, commands, state changes and
         * faults. Raw/native results retain their native schemas. Recorder failure
         * prevents a complete-evidence claim; bounded buffers cannot silently drop
         * safety events. Retain large frames by verified immutable references. */
    }
    item def TickCompletion {
        item context : Context;
        attribute completedThroughNs : Integer;
        attribute nextEventNs : Integer [0..1];
        attribute succeeded : Boolean;
        attribute failureDetail : String;
        item trace : TraceChunk;
        doc /* Scheduler validates participant, epoch and granted horizon; missing
         * or failed completion stops/marks the run, not the vessel. Intentional
         * simulated equipment faults are separate events. Trace includes outputs
         * and state needed for independent replay and evaluation. */
    }
    item def WorldTruth {
        item context : Context;
        item worldStateData : Artifact;
        attribute frameId : String;
        doc /* Rust owns vehicle/actor pose, velocities, weather, water surface,
         * resource state and achieved contacts. Geodetic origin WGS84; local world
         * east-north-up in metres, body forward-right-down, rotations/transforms
         * explicit in state. Angles radians, rates rad/s, power W and energy J.
         * Heave comparison identifies the same vessel reference point, local mean
         * level and state time as the navigation estimate; rigid-body motion at
         * sensor lever arms must remain distinguishable from reference-point heave.
         * This privileged payload goes only to simulation and scoring services. */
    }
    item def SensorDelivery {
        item context : Context;
        attribute channelId : String;
        attribute observedAtNs : Integer;
        attribute deliveredAtNs : Integer;
        attribute observationValid : Boolean;
        item encodedObservation : Artifact;
        doc /* Uses production firmware input schema/units/frame with declared
         * imperfections. Missing delivery, explicit invalid observation and valid
         * no-target observation are distinct. Camera frames are buffer references;
         * abstract detections are labeled a substituted perception mode. Context
         * and evaluator truth do not become additional firmware features. */
    }
    item def ServiceRequest {
        item context : Context;
        attribute channelId : String;
        item encodedRequest : Artifact;
        doc /* Operational requests such as weather, communications or storage.
         * Response is a SensorDelivery with matching request identity in its
         * production schema. No future truth is returned as a perfect forecast. */
    }
    item def ActuatorCommand {
        item context : Context;
        attribute actuatorId : String;
        attribute effectiveAtNs : Integer;
        attribute expiresAtNs : Integer;
        item encodedCommand : Artifact;
        doc /* Actual production output interpreted by a Rust platform adapter.
         * Channel contract declares angle/rate/thrust/enable semantics and limits.
         * World model applies configured lag, saturation, faults and power demand;
         * acceptance by the adapter is not achieved motion. Reject wrong-epoch,
         * unavailable actuator and expired commands; preserve firmware safety
         * latches rather than granting permissions in the simulator. */
    }
    item def RenderRequest {
        item context : Context;
        attribute cameraId : String;
        attribute frameId : String;
        item sceneSnapshot : Artifact;
        item environment : BlueDogSimulationEnvironment::Definition;
        item cameraAndOptics : Artifact;
        attribute captureAtNs : Integer;
        attribute exposureNs : Integer;
        attribute renderSeed : Integer;
        doc /* Rust supplies time-consistent geometry/poses, illumination, materials,
         * water/atmosphere and camera parameters. C++ renders this snapshot; it
         * does not advance physics, decide actor behavior or sample mission faults.
         * Camera transform and intrinsics are explicit; asset misses are errors. */
    }
    item def RenderedFrame {
        item context : Context;
        attribute cameraId : String;
        attribute frameId : String;
        attribute widthPx : Integer;
        attribute heightPx : Integer;
        attribute rowStrideBytes : Integer;
        attribute pixelFormat : String;
        item imageBuffer : Artifact;
        attribute completed : Boolean;
        attribute errorDetail : String;
        doc /* A completed frame matches request identity and exposure; its GPU
         * fence has signaled before CPU consumption. C ABI returns opaque owned
         * buffer handles with explicit release; no Rust/C++ object layout crosses
         * the boundary. Exceptions/panics do not cross ABI. Version/capability
         * handshake precedes calls; stale handles and unsupported formats fail.
         * Renderer/GPU versions and nondeterminism remain in provenance. */
    }
    item def EvidenceManifest {
        attribute runId : String;
        item run : RunManifest;
        item ledgerAndTraces : Artifact;
        attribute complete : Boolean;
        doc /* Includes retained partial/error histories, missing-data declarations
         * and content hashes. Complete recording is not an engineering pass. */
    }
    item def NativeRequest {
        attribute requestId : String;
        attribute runtimeRevision : String;
        attribute modelHash : String;
        attribute nativeOperation : String;
        attribute subjectName : String;
        item inputs : Artifact;
        doc /* Calls the pinned upstream API for parse/query/evaluation/analysis/
         * verification. Adapter preserves native diagnostics, result and verdict
         * semantics. Numerical batch adapters require native parity/provenance. */
    }
    item def NativeResponse {
        attribute requestId : String;
        item nativeResult : Artifact;
    }
    port def OperatorClient {
        out item campaignRequest : CampaignRequest;
        out item artifactRequest : ArtifactRequest;
        in item reply : OperatorReply;
        in item status : CampaignStatus;
    }
    port def CampaignConsole { out item request : CampaignRequest; in item status : CampaignStatus; }
    port def ModelClient { out item request : ModelRequest; in item resolvedModel : ModelSnapshot; }
    port def ScenarioClient { out item request : ScenarioRequest; in item scene : SceneManifest; }
    port def RunOutput { out item manifest : RunManifest; }
    port def TickServer { out item grant : TickGrant; in item completion : TickCompletion; }
    port def TruthOutput { out item truthSample : WorldTruth; }
    port def FirmwareObservationServer { out item observation : SensorDelivery; in item request : ServiceRequest; }
    port def ActuatorOutput { out item command : ActuatorCommand; }
    port def RenderClient { out item request : RenderRequest; in item renderedFrame : RenderedFrame; }
    port def TraceOutput { out item chunk : TraceChunk; }
    port def ArchiveOutput { out item manifest : EvidenceManifest; }
    port def NativeClient { out item request : NativeRequest; in item response : NativeResponse; }
    port def ResultOutput { out item response : NativeResponse; }
    interface def OperatorAccess {
        end frontend : OperatorClient; end backend : ~OperatorClient;
        flow campaignRequests from frontend.campaignRequest to backend.campaignRequest;
        flow artifactRequests from frontend.artifactRequest to backend.artifactRequest;
        flow replies from backend.reply to frontend.reply;
        flow status from backend.status to frontend.status;
        doc /* Versioned browser-facing API between React and Rust. Backend
         * validates schema, access and configuration before dispatch; repeated
         * request IDs cannot execute a control operation twice. Reconnect restores
         * authoritative campaign status without restarting runs. Status delivery
         * and artifact retrieval do not alter simulation timing. Transport and
         * authentication details remain open; no frontend-only authorization. */
    }
    interface def CampaignControl {
        end client : CampaignConsole; end server : ~CampaignConsole;
        flow requests from client.request to server.request;
        flow status from server.status to client.status;
    }
    interface def ModelResolution {
        end client : ModelClient; end server : ~ModelClient;
        flow requests from client.request to server.request;
        flow resolvedModels from server.resolvedModel to client.resolvedModel;
    }
    interface def ScenarioGeneration {
        end client : ScenarioClient; end server : ~ScenarioClient;
        flow requests from client.request to server.request;
        flow scenes from server.scene to client.scene;
    }
    interface def RunConfiguration {
        end producer : RunOutput; end consumer : ~RunOutput;
        flow manifests from producer.manifest to consumer.manifest;
    }
    interface def ClockedExecution {
        end scheduler : TickServer; end participant : ~TickServer;
        flow grants from scheduler.grant to participant.grant;
        flow completions from participant.completion to scheduler.completion;
    }
    interface def TruthTransfer {
        end producer : TruthOutput; end consumer : ~TruthOutput;
        flow worldSamples from producer.truthSample to consumer.truthSample;
    }
    interface def FirmwareObservationIO {
        end provider : FirmwareObservationServer; end firmware : ~FirmwareObservationServer;
        flow observations from provider.observation to firmware.observation;
        flow requests from firmware.request to provider.request;
    }
    interface def Actuation {
        end producer : ActuatorOutput; end consumer : ~ActuatorOutput;
        flow commands from producer.command to consumer.command;
    }
    interface def Rendering {
        end client : RenderClient; end renderer : ~RenderClient;
        flow requests from client.request to renderer.request;
        flow frames from renderer.renderedFrame to client.renderedFrame;
    }
    interface def TraceRecording {
        end producer : TraceOutput; end consumer : ~TraceOutput;
        flow chunks from producer.chunk to consumer.chunk;
    }
    interface def EvidenceTransfer {
        end producer : ArchiveOutput; end consumer : ~ArchiveOutput;
        flow manifests from producer.manifest to consumer.manifest;
    }
    interface def NativeExecution {
        end client : NativeClient; end service : ~NativeClient;
        flow requests from client.request to service.request;
        flow responses from service.response to client.response;
    }
    interface def ResultTransfer {
        end producer : ResultOutput; end consumer : ~ResultOutput;
        flow responses from producer.response to consumer.response;
    }
}
