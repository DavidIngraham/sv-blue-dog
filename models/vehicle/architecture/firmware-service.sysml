package BlueDogFirmwareService {
    private import ScalarValues::*;
    private import BlueDogArchitectureInterfaces::*;
    private import StandardViewDefinitions::*;
    doc /* Onboard service architecture for E-155. The shore service is the
     * authenticated peer. This is a logical overlay on the installed hardware,
     * not an additional hardware or energy account. Inventory every image. Exempt only vendor
     * images without a supported update mechanism for this hardware revision. */

    item def ImageIdentity {
        attribute deviceSerial : String;
        attribute hardwareRevision : String;
        attribute role : String;
        attribute imageId : String;
        attribute version : String;
        attribute digest : String;
        attribute bootSlot : String;
    }
    item def Manifest {
        item baseline : ImageIdentity;
        item candidate : ImageIdentity;
        attribute campaign : String;
        attribute configuration : String;
        attribute protocolRevision : String;
        attribute byteCount : Integer;
        attribute dependencySetDigest : String;
        attribute versionFloor : String;
        attribute recoveryDigest : String;
        attribute signer : String;
        attribute signature : String;
        doc /* A verified signature binds all fields including compatibility,
         * release order and authorized recovery. Keys and encoding remain open. */
    }
    item def Chunk {
        attribute campaign : String;
        attribute manifestDigest : String;
        attribute offsetBytes : Integer;
        attribute payload : Integer [1..*] ordered nonunique;
        attribute chunkDigest : String;
        doc /* Bytes 0 to 255. Accept only bounded data for this identity.
         * Acknowledge the next contiguous offset after durable verification.
         * Identical retries are idempotent. Reject conflicting data and gaps.
         * Bulk traffic yields between bounded frames to live and control traffic. */
    }
    item def Activation {
        item context : CommandContext;
        attribute campaign : String;
        attribute manifestDigest : String;
        attribute targetSerial : String;
        attribute authorization : String;
        doc /* Separate signed grant. Bind device, configuration, campaign,
         * sequence, authority epoch and expiry. Consume once. Recheck local
         * state at boot selection. Reboot invalidates outstanding permission. */
    }
    item def Receipt {
        item context : ObservationContext;
        item running : ImageIdentity;
        attribute campaign : String;
        attribute manifestDigest : String;
        attribute nextVerifiedByte : Integer;
        attribute outcome : String;
        attribute healthConfirmed : Boolean;
        attribute reason : String;
        doc /* Inventory and status flow upstream. Missing or stale status
         * means unknown. A receipt acknowledging bytes never confirms boot. */
    }
    port def UpdateClient {
        out item offer : Manifest;
        out item data : Chunk;
        out item grant : Activation;
        in item status : Receipt;
    }
    interface def UpdateSession {
        end manager : UpdateClient;
        end device : ~UpdateClient;
        flow proposal from manager.offer to device.offer;
        flow content from manager.data to device.data;
        flow authority from manager.grant to device.grant;
        flow evidence from device.status to manager.status;
    }

    part def Coordinator {
        port dispatch : UpdateClient;
        port incoming : ~UpdateClient;
        doc /* Logical service on the MCU with current ownership. A separate
         * local recovery mechanism must survive its loss. NR-01 has no second
         * control MCU. IC-01 requires exclusive arbitration even after reset.
         * UART and the rotary link are transports, never sources of authority. */
    }
    part def RadioBoard {
        ref part installation = BlueDogConfigurationSharedInstallation::telemetry;
        port fromShore : ~UpdateClient;
        port toHull : UpdateClient;
        port localService : UpdateClient;
        port fromHull : ~UpdateClient;
        doc /* Proposed combined board. LTE-M terminates at SARA-R510S-01B.
         * Gateway controls a dedicated 3.8 V design rail, 1.8 V UART with
         * RTS/CTS, DTR/RI, startup and reset. Level translate at the gateway.
         * Candidate powered pair to hull uses half-duplex THVD8000, framing,
         * CRC, transaction ID, bounded length, retry and flow control. Qualify
         * noise, maximum blocking time, supply transients and takeover.
         * N1 and W1 use separate switched 5 V feeds and 3.3 V UARTs. XR1
         * is an optional switched CRSF branch. Provide isolated remote reset
         * and boot entry per target. Boot wiring is not on the N1 GH plug.
         * A radio or rotary failure must not remove independent local rollback. */
    }
    part def ImageGroup {
        attribute equipment : String;
        attribute route : String;
        port endpoint : ~UpdateClient;
        attribute demonstrated : Boolean default = false;
        doc /* Expand every group to device serial and image identity at build
         * and after replacement. Include recovery loaders, immutable ROM,
         * subordinate processors and vendor stacks. An unenumerated group,
         * unknown support or unproved restore for an applicable image blocks coverage.
         * Demonstration is per build, never inferred from a transport. */
    }
    part def InstalledServices {
        part shore { port request : UpdateClient; }
        part board : RadioBoard;
        part primary : Coordinator;
        interface cellularDelivery : UpdateSession connect shore.request to board.fromShore;
        interface rotaryDelivery : UpdateSession connect board.toHull to primary.incoming;
        interface mastCommand : UpdateSession connect primary.dispatch to board.fromHull;
        doc /* Downstream logical sessions multiplex by serial and image.
         * Return to mast uses the same pair in the reverse direction.
         * Common groups apply to NR-01 and IC-01. Enumerate options separately. */
        part primaryControl : ImageGroup {
            attribute :>> equipment = "Vessel STM32 application, platform, radio drivers, secure services and all boot stages";
            attribute :>> route = "Local trial slot and independent recovery selector. Prove self-update with a silent host and no LTE.";
        }
        interface primaryControlSession : UpdateSession connect primary.dispatch to primaryControl.endpoint;
        part primaryVision : ImageGroup {
            attribute :>> equipment = "C6490 primary companion, boot chain, OS, DSP, accelerator and peripheral firmware";
            attribute :>> route = "Host management and separate bulk channel. Vendor boot support, storage and independent restore unresolved.";
        }
        interface primaryVisionSession : UpdateSession connect primary.dispatch to primaryVision.endpoint;
        part primaryCameras : ImageGroup {
            attribute :>> equipment = "All eight IMX708 head assemblies and camera carrier";
            attribute :>> route = "Enumerate sensors, focus and carrier controllers per port. Record unsupported vendor images and prove applicable routes.";
        }
        interface primaryCamerasSession : UpdateSession connect primary.dispatch to primaryCameras.endpoint;
        part primaryNavigation : ImageGroup {
            attribute :>> equipment = "MAX-M10S primary, inertial and magnetic sensor firmware";
            attribute :>> route = "Record fixed MAX-M10S vendor ROM as exempt for the documented revision. Assess other sensor images separately.";
        }
        interface primaryNavigationSession : UpdateSession connect primary.dispatch to primaryNavigation.endpoint;
        part mastGateway : ImageGroup {
            attribute :>> equipment = "Mast gateway MCU, radio routing, power management and boot chain";
            attribute :>> route = "Stage over rotary pair before reset. Restore locally without using the gateway application.";
        }
        interface mastGatewaySession : UpdateSession connect board.localService to mastGateway.endpoint;
        part cellular : ImageGroup {
            attribute :>> equipment = "SARA-R510S-01B modem and application images";
            attribute :>> route = "Gateway stages vendor package before disconnect. Verify vendor authorization, offline recovery, version and reattachment.";
        }
        interface cellularSession : UpdateSession connect board.localService to cellular.endpoint;
        part subscriber : ImageGroup {
            attribute :>> equipment = "SIM or eSIM operating system and resident application firmware";
            attribute :>> route = "Provider access and recovery unresolved. Profile download alone does not replace firmware.";
        }
        interface subscriberSession : UpdateSession connect board.localService to subscriber.endpoint;
        part aisNode : ImageGroup {
            attribute :>> equipment = "N1 STM32WL33 radio application, protocol stack and loader";
            attribute :>> route = "Gateway UART plus independent reset and boot entry. Preserve receiver configuration and check reports on return.";
        }
        interface aisNodeSession : UpdateSession connect board.localService to aisNode.endpoint;
        part windHead : ImageGroup {
            attribute :>> equipment = "Wired Calypso installed reference";
            attribute :>> route = "Vendor interface and recovery unknown. UART observation does not establish update access.";
        }
        interface windHeadSession : UpdateSession connect board.localService to windHead.endpoint;
        part wingDrive : ImageGroup {
            attribute :>> equipment = "Wing servo including proposed worm drive controller and smart encoder";
            attribute :>> route = "Dedicated actuator service link with output inhibited. Confirm angle, references and holding state after restart.";
        }
        interface wingDriveSession : UpdateSession connect primary.dispatch to wingDrive.endpoint;
        part rudderDrive : ImageGroup {
            attribute :>> equipment = "Rudder servo and programmable feedback devices";
            attribute :>> route = "For supported images provide service access independent of position commands.";
        }
        interface rudderDriveSession : UpdateSession connect primary.dispatch to rudderDrive.endpoint;
        part signaling : ImageGroup {
            attribute :>> equipment = "Shape servo, programmable lamp, horn and signaling controllers";
            attribute :>> route = "Inventory every installed head. Classify supplier support and prove applicable paths. Preserve required signaling.";
        }
        interface signalingSession : UpdateSession connect primary.dispatch to signaling.endpoint;
        part powerAndSafety : ImageGroup {
            attribute :>> equipment = "Main PS1 application and boot stages, BMS, charger, converters and protection controllers";
            attribute :>> route = "Keep hardware inhibits active. Stage PS1 locally and prove autonomous rollback with the host off. Classify supplier images separately.";
        }
        interface powerAndSafetySession : UpdateSession connect primary.dispatch to powerAndSafety.endpoint;
        part storage : ImageGroup {
            attribute :>> equipment = "Journal card controller and other managed storage or security coprocessors";
            attribute :>> route = "Vendor access unresolved. Recovery cannot depend on the storage being updated.";
        }
        interface storageSession : UpdateSession connect primary.dispatch to storage.endpoint;
    }
    part def RecoveryServices :> InstalledServices {
        part standby : Coordinator;
        part selector {
            port isolated : UpdateClient;
            port upstream : ~UpdateClient;
            port downstream : UpdateClient;
            port command : ~UpdateClient;
        }
        interface standbyLink : UpdateSession connect board.toHull to selector.upstream;
        interface standbyCommand : UpdateSession connect selector.downstream to board.fromHull;
        interface isolatedDelivery : UpdateSession connect selector.isolated to standby.incoming;
        interface isolatedReturn : UpdateSession connect standby.dispatch to selector.command;
        doc /* Alternative connection through hardware takeover to the same
         * gateway. Only one owner may drive the pair. Confirm electrical isolation
         * before granting a new epoch. No automatic takeover on a stale grant. */
        part recoveryControl : ImageGroup {
            attribute :>> equipment = "Independent recovery MCU and boot chain";
            attribute :>> route = "Isolated takeover path and local restore. No reliance on primary controller for boot recovery.";
        }
        interface recoveryControlSession : UpdateSession connect standby.dispatch to recoveryControl.endpoint;
        part recoveryVision : ImageGroup {
            attribute :>> equipment = "Recovery C6490, OS, boot, accelerator and peripheral images";
            attribute :>> route = "Recovery controller management link. Qualify separately from primary companion.";
        }
        interface recoveryVisionSession : UpdateSession connect standby.dispatch to recoveryVision.endpoint;
        part recoveryCameras : ImageGroup {
            attribute :>> equipment = "Eight independent recovery camera assemblies and carrier";
            attribute :>> route = "Enumerate each fitted controller. Test each applicable image separately.";
        }
        interface recoveryCamerasSession : UpdateSession connect standby.dispatch to recoveryCameras.endpoint;
        part recoveryNavigation : ImageGroup {
            attribute :>> equipment = "Second MAX-M10S and independent attitude devices";
            attribute :>> route = "Record the separate receiver revision and vendor ROM exception. Verify reacquisition and any supported sensor updates.";
        }
        interface recoveryNavigationSession : UpdateSession connect standby.dispatch to recoveryNavigation.endpoint;
        part recoveryDrives : ImageGroup {
            attribute :>> equipment = "Four Basic ESC R3 speed controllers and any programmable interlocks";
            attribute :>> route = "Require individual addressing and inhibited outputs. Motor command wiring alone is insufficient.";
        }
        interface recoveryDrivesSession : UpdateSession connect standby.dispatch to recoveryDrives.endpoint;
        part recoveryPower : ImageGroup {
            attribute :>> equipment = "Recovery PS1 application and boot stages, BMS, supply and arbitration firmware";
            attribute :>> route = "Do not update both PS1 units together. Test local rollback with the primary unavailable and the drive inhibited.";
        }
        interface recoveryPowerSession : UpdateSession connect standby.dispatch to recoveryPower.endpoint;
    }
    part def Options {
        port service : UpdateClient;
        doc /* Apply only where fitted. Replacing the reference head with W1
         * substitutes the wind group. The active bill of materials controls
         * applicability, never absence of an update response. */
        part tuningReceiver : ImageGroup {
            attribute :>> equipment = "RadioMaster XR1 ExpressLRS firmware and boot stages when installed";
            attribute :>> route = "Gateway controlled 5 V, isolated CRSF UART and remote boot selection. Demonstrate vendor image and recovery without pressing a button.";
        }
        interface tuningReceiverSession : UpdateSession connect service to tuningReceiver.endpoint;
        part optionalEquipment : ImageGroup {
            attribute :>> equipment = "Solar charge controllers, science payloads and any additional programmable equipment when installed";
            attribute :>> route = "Enumerate new images before integration. No automatic approval for inherited hardware.";
        }
        interface optionalEquipmentSession : UpdateSession connect service to optionalEquipment.endpoint;
        part windPrototype : ImageGroup {
            ref part hardware = BlueDogConfigurationUltrasonicWindW1::candidate;
            attribute :>> equipment = "W1 revision A STM32L432 application and loader when fitted";
            attribute :>> route = "Dedicated gateway UART, boot and reset access required. Verify flash and sealed recovery before substitution.";
        }
        interface windPrototypeSession : UpdateSession connect service to windPrototype.endpoint;
        part windRevB : ImageGroup {
            ref part hardware = BlueDogConfigurationUltrasonicWindW1B::candidate;
            attribute :>> equipment = "W1 revision B STM32G431KBU6, application and boot chain if fitted";
            attribute :>> route = "Prove gateway boot entry, independent restore and concurrent receiver health. Reject revision A images.";
        }
        interface windRevBSession : UpdateSession connect service to windRevB.endpoint;
    }
    part nr01 : InstalledServices {
        ref part host = BlueDogControlDeployment::nr01.controller;
        ref part radio = BlueDogControlDeployment::nr01.modem;
    }
    part ic01 : RecoveryServices {
        ref part host = BlueDogArchitecturePhysical::ic01.primaryController;
        ref part radio = BlueDogArchitecturePhysical::ic01.telemetry;
        ref part recoveryHost = BlueDogArchitecturePhysical::ic01.recoveryController;
    }
    part fittedOptions : Options;
    allocate BlueDogArchitectureLogical::vessel.communications.maintenance to BlueDogControlDeployment::nr01.controller;
    allocate BlueDogArchitectureLogical::vessel.communications.maintenance to BlueDogControlDeployment::nr01.modem;
    allocate BlueDogArchitectureLogical::vessel.communications.maintenance to BlueDogArchitecturePhysical::ic01.primaryController;
    allocate BlueDogArchitectureLogical::vessel.communications.maintenance to BlueDogArchitecturePhysical::ic01.recoveryController;
    allocate BlueDogArchitectureLogical::vessel.communications.maintenance to BlueDogArchitecturePhysical::ic01.telemetry;
    allocate nr01.primary to BlueDogControlDeployment::nr01.controller;
    allocate nr01.board to BlueDogControlDeployment::nr01.modem;
    allocate ic01.primary to BlueDogArchitecturePhysical::ic01.primaryController;
    allocate ic01.board to BlueDogArchitecturePhysical::ic01.telemetry;
    allocate ic01.standby to BlueDogArchitecturePhysical::ic01.recoveryController;

    calc def PermitActivation {
        in inventoryComplete : Boolean;
        in authenticated : Boolean;
        in compatible : Boolean;
        in contentVerified : Boolean;
        in freshGrant : Boolean;
        in soleOwner : Boolean;
        in safeToInterrupt : Boolean;
        in powerQualified : Boolean;
        in reserveProtected : Boolean;
        in localRecoveryReady : Boolean;
        in dependenciesAvailable : Boolean;
        return permitted : Boolean = inventoryComplete and authenticated and compatible
            and contentVerified and freshGrant and soleOwner and safeToInterrupt
            and powerQualified and reserveProtected and localRecoveryReady and dependenciesAvailable;
        doc /* Proposal for an individual transition at boot selection. Only
         * positive, current evidence counts. Require a qualified supply for every affected domain throughout activation and rollback. Unknown is false. This predicate
         * cannot grant mission permission or stand in for boot implementation. */
    }
    calc def ConfirmRunning {
        in trialPending : Boolean;
        in freshBootIdentity : Boolean;
        in expectedImage : Boolean;
        in selfTestPassed : Boolean;
        in serviceRestored : Boolean;
        in beforeDeadline : Boolean;
        return confirmed : Boolean = trialPending and freshBootIdentity and expectedImage
            and selfTestPassed and serviceRestored and beforeDeadline;
        doc /* Recheck the trial epoch and persistent deadline after reset.
         * A missing receipt is never a pass. Expiry triggers independent
         * restoration, never an unbounded series of trial boots. */
    }
    calc def VendorException {
        in vendorOwned : Boolean;
        in documentedUnsupported : Boolean;
        in supportedRoute : Boolean;
        return exempt : Boolean = vendorOwned and documentedUnsupported and not supportedRoute;
        doc /* Evaluate per device revision. Missing board wiring, unavailable
         * credentials or a silent device do not establish lack of vendor support.
         * A vendor host tool counts as support even without native OTA. */
    }
    calc def AllImagesCovered {
        in reconciled : Boolean;
        in expectedImages : Integer;
        in verifiedImages : Integer;
        in exemptVendorImages : Integer;
        in unresolvedImages : Integer;
        return covered : Boolean = reconciled and expectedImages > 0 and
            verifiedImages > 0 and exemptVendorImages >= 0 and
            verifiedImages + exemptVendorImages == expectedImages and unresolvedImages == 0;
        doc /* Reconciled requires exact identity-set equality with the as-built
         * image list, including all vendor and boot layers, no duplicates and no
         * unknowns. Verified and VendorException sets must be disjoint. Exemptions
         * require supplier evidence. Verified means accepted remote install and failed-update
         * recovery evidence for each individual image on this configuration. */
    }

    occurrence def RoutineAndBatch {
        part controller;
        part gateway;
        part shore;
        part journal;
        message publishCurrentStatus from controller to gateway;
        then message deliverLiveReport from gateway to shore;
        then message requestLogRange from shore to gateway;
        then message forwardReadOnlyRequest from gateway to controller;
        then message readRetainedRange from controller to journal;
        then message returnVerifiedRecords from journal to controller;
        then message sendBatchChunk from controller to gateway;
        then message deliverBatchChunk from gateway to shore;
        then message preemptForLiveStatus from controller to gateway;
        then message deliverCurrentFirst from gateway to shore;
        then message acknowledgeContiguousRange from shore to gateway;
        then message returnCheckpoint from gateway to controller;
        then message completeRemainingBatch from controller to gateway;
        then message completeBatch from gateway to shore;
        then message returnToLowPower from gateway to gateway;
    }
    view RoutineAndBatchView : SequenceView { expose RoutineAndBatch; }

    occurrence def InventoryAndStage {
        part shore;
        part gateway;
        part coordinator;
        part target;
        message requestInventory from shore to gateway;
        then message forwardInventoryRequest from gateway to coordinator;
        then message enumerateAllImages from coordinator to target;
        then message reportRunningSet of Receipt from target to coordinator;
        then message reconcileWithBuild from coordinator to gateway;
        then message returnInventory from gateway to shore;
        then message authorizeRelease of Manifest from shore to gateway;
        then message forwardManifest of Manifest from gateway to coordinator;
        then message offerCompatibleImage of Manifest from coordinator to target;
        then message requestNextOffset of Receipt from target to coordinator;
        then message supplyVerifiedBlock of Chunk from shore to gateway;
        then message deliverBlock of Chunk from gateway to coordinator;
        then message stageBlock of Chunk from coordinator to target;
        then message reportDurableOffset of Receipt from target to coordinator;
        then message relayCheckpoint of Receipt from coordinator to gateway;
        then message acknowledgeBlock of Receipt from gateway to shore;
    }
    view InventoryAndStageView : SequenceView { expose InventoryAndStage; }

    occurrence def TrialAndCommit {
        part shore;
        part gateway;
        part coordinator;
        part target;
        part supervisor;
        message grantActivation of Activation from shore to gateway;
        then message relayGrant of Activation from gateway to coordinator;
        then message checkReserveAndAuthority from coordinator to supervisor;
        then message confirmMaintenancePermission from supervisor to coordinator;
        then message activateOnce of Activation from coordinator to target;
        then message revalidateAndSelectTrial from target to target;
        then message bootAndSelfTest from target to target;
        then message reportTrial of Receipt from target to coordinator;
        then message checkDependentServices from coordinator to supervisor;
        then message confirmHealth from supervisor to coordinator;
        then message confirmRunningRelease from coordinator to target;
        then message reportCommittedIdentity of Receipt from target to coordinator;
        then message persistResult of Receipt from coordinator to gateway;
        then message reportRunningSet of Receipt from gateway to shore;
    }
    view TrialAndCommitView : SequenceView { expose TrialAndCommit; }

    occurrence def InterruptedAndRejected {
        part shore;
        part gateway;
        part coordinator;
        part target;
        message stageChunk of Chunk from coordinator to target;
        then message persistOffset of Receipt from target to coordinator;
        then message signalLinkLoss from gateway to coordinator;
        then message retainRunningImage from coordinator to target;
        then message reportReconnection from gateway to coordinator;
        then message sendCurrentFirst from coordinator to gateway;
        then message deliverCurrentStatus from gateway to shore;
        then message recoverCheckpoint of Receipt from target to coordinator;
        then message requestMissingOffset of Receipt from coordinator to gateway;
        then message resumeSameManifest of Receipt from gateway to shore;
        then message resendChunk of Chunk from shore to gateway;
        then message forwardChunk of Chunk from gateway to coordinator;
        then message stageRemainingBytes of Chunk from coordinator to target;
        then message detectInvalidImage from target to target;
        then message rejectWithoutActivation of Receipt from target to coordinator;
        then message retainFailure of Receipt from coordinator to gateway;
        then message reportRejection of Receipt from gateway to shore;
    }
    view InterruptedAndRejectedView : SequenceView { expose InterruptedAndRejected; }

    occurrence def FailedTrial {
        part coordinator;
        part target;
        part recovery;
        part supervisor;
        part shore;
        message selectAuthorizedTrial of Activation from coordinator to target;
        then message armIndependentTrialLimit from target to recovery;
        then message bootCandidate from target to target;
        then message detectMissingConfirmation from recovery to recovery;
        then message preserveInhibitsAndLatches from recovery to supervisor;
        then message restoreKnownGoodLocally from recovery to target;
        then message attestRestoredVersion of Receipt from target to recovery;
        then message persistRollback of Receipt from recovery to coordinator;
        then message recheckServices from coordinator to supervisor;
        then message reportRollbackAfterReconnect of Receipt from coordinator to shore;
    }
    view FailedTrialView : SequenceView { expose FailedTrial; }

    occurrence def UpdateTransport {
        part shore;
        part coordinator;
        part localStore;
        part selectedHop;
        part independentBoot;
        message deliverReleaseBeforeOutage of Manifest from shore to coordinator;
        then message stageCandidateAndRecovery from coordinator to localStore;
        then message verifyLocalRecovery from localStore to independentBoot;
        then message confirmRecoverable from independentBoot to coordinator;
        then message isolateAndActivateOneHop of Activation from coordinator to selectedHop;
        then message startBoundedTrial from selectedHop to independentBoot;
        then message bootFromLocalImage from independentBoot to selectedHop;
        then message restoreCommunication from selectedHop to selectedHop;
        then message reportVersionAndHealth of Receipt from selectedHop to coordinator;
        then message requestRoundTrip from coordinator to shore;
        then message verifyRestoredRoute from shore to coordinator;
        then message confirmTrial from coordinator to independentBoot;
        then message reportRunningVersion of Receipt from coordinator to shore;
    }
    view UpdateTransportView : SequenceView { expose UpdateTransport; }

    occurrence def RecoveryHandover {
        part primary;
        part arbiter;
        part backup;
        part target;
        part shore;
        message releaseSharedServices from primary to arbiter;
        then message isolatePreviousOwner from arbiter to arbiter;
        then message grantExclusiveOwnership from arbiter to backup;
        then message reconcilePendingState from backup to target;
        then message reportIdentity of Receipt from target to backup;
        then message restoreCurrentReporting from backup to shore;
        then message authorizeMaintenance of Activation from shore to backup;
        then message activateIndependentTarget of Activation from backup to target;
        then message reportHealth of Receipt from target to backup;
        then message reportOutcome of Receipt from backup to shore;
    }
    view RecoveryHandoverView : SequenceView { expose RecoveryHandover; }
}

