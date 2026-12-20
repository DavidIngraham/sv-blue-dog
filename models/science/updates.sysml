package BlueDogScienceUpdates {
    private import ScalarValues::*;
    private import StandardViewDefinitions::*;
    private import BlueDogArchitectureInterfaces::*;
    doc /* Shared single-owner data and update contracts for SC-010 and SC-011.
     * Reconcile each fitted image independently. A logical exchange is not
     * proof of installed recovery. Historical installations reuse these types. */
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

    part stationTrial {
        doc /* Version 1 simulation. A status report every 30 s on a working
         * link preempts retained batches. Staleness is based on acquisition
         * time, not receipt time. Only explicit low energy without emergency
         * or powered recovery uses the longer age. Preserve the original
         * clock on retransmission. The simulated byte limits do not qualify
         * airtime or assert a radio packet size. */
        attribute edgePath : String = "projects/shore/edge";
        attribute servicePath : String = "projects/shore/server";
        attribute applicationPath : String = "projects/shore/station";
        attribute statusS : Integer = 30;
        attribute normalAgeS : Integer = 120;
        attribute lowEnergyAgeS : Integer = 600;
        attribute commandAgeS : Integer = 30;
        attribute smallBytes : Integer = 1024;
        attribute rangeBytes : Integer = 16384;
        attribute artifactBytes : Integer = 16777216;
    }
    item def StationRecord {
        item context : ObservationContext;
        attribute vesselId : String;
        attribute acquisitionUtcS : Integer;
        attribute kind : String;
        attribute schema : String;
        attribute payload : String;
        doc /* Preserve the versioned object and its quality fields. The
         * vessel, source, source epoch and sequence identify one immutable
         * record. Reuse with different content is a conflict. An acknowledgment
         * names the contiguous prefix, not a deletion instruction. */
    }
    action retainRecord;
    action forwardLocal;
    action receiveBatch;
    action evaluateAccess;
    action approveRelease;
    action qualifyRevision;
    action exposePublished {
        doc /* Publish only an approved field projection. New fixes require
         * an accepted status with explicit position validity. A first science
         * credit requires separate observation and schedule checks. Neither
         * submission nor transmission confers credit. Keep source records
         * private and retain withdrawals independently of resubmission.
         * An isolated demo cannot submit to a field station. */
    }
    allocate retainRecord to BlueDogScience::vessel.core.vc1;
    allocate forwardLocal to BlueDogScience::operations.shoreReview.station.localGateway;
    allocate receiveBatch to BlueDogScience::operations.shoreReview.station.recordStore;
    allocate evaluateAccess to BlueDogScience::operations.shoreReview.station.accessService;
    allocate approveRelease to BlueDogScience::operations.shoreReview.administrator;
    allocate qualifyRevision to BlueDogScience::vessel.core.vc1;
    allocate exposePublished to BlueDogScience::operations.shoreReview.station.publication;
    dependency localHop from forwardLocal to BlueDogScience::vessel::rotatingMast::gateway::localRadio;
    dependency networkHop from RoutineAndBatch to BlueDogScience::vessel::rotatingMast::gateway::cellular;
    dependency recordDelivery from receiveBatch to retainRecord;
    dependency visibility from exposePublished to evaluateAccess;
    dependency mapSource from approveRelease to BlueDogScience::compileReach;
    dependency mapReview from qualifyRevision to approveRelease;
    dependency packageGuard from BlueDogScience::planRoute to qualifyRevision;
    dependency linkRule from forwardLocal to BlueDogScienceRequirements::localTransport;
    dependency roleRule from evaluateAccess to BlueDogScienceRequirements::shoreAccess;
    dependency mapRule from qualifyRevision to BlueDogScienceRequirements::chartProvision;
    dependency shareRule from exposePublished to BlueDogScienceRequirements::sciencePublication;

    calc def PermitAutomaticPublication {
        in accepted : Boolean;
        in approvedFields : Boolean;
        in newStatus : Boolean;
        in validFix : Boolean;
        in newScienceCredit : Boolean;
        in withdrawn : Boolean;
        in synthetic : Boolean;
        in isolatedDemo : Boolean;
        return published : Boolean = accepted and approvedFields and not withdrawn
            and (synthetic == isolatedDemo)
            and ((newStatus and validFix) or newScienceCredit);
        doc /* Applies only to the automatic event. Existing private records
         * stay private. An explicit correction or re-release requires a
         * separate authorized decision. The local demo has no field route. */
    }

    calc def AllowTransfer {
        in dock : Boolean;
        in cellular : Boolean;
        in localRadio : Boolean;
        in completePackage : Boolean;
        in approved : Boolean;
        in exactContext : Boolean;
        in transferBytes : Integer;
        return allowed : Boolean = approved and exactContext and transferBytes > 0
            and transferBytes <= stationTrial.artifactBytes
            and (dock or cellular or (localRadio and not completePackage
                 and transferBytes <= stationTrial.smallBytes));
        doc /* Test the whole declared update before sending any range.
         * Delivery cannot authorize boot, chart use or motion. */
    }

    occurrence def LocalReconnect {
        part vessel;
        part radio;
        part station;
        message persistCurrent of StationRecord from vessel to vessel;
        then message offerOverLocal of StationRecord from vessel to radio;
        then message retainAtStation of StationRecord from radio to station;
        then message loseAcknowledgment from station to radio;
        then message retryAfterReconnect of StationRecord from vessel to station;
        then message confirmContiguousPrefix from station to vessel;
        then message resumeDeferredRange of Chunk from station to vessel;
        then message verifyAndReadmitLocally from vessel to vessel;
    }
    view LocalReconnectView : SequenceView { expose LocalReconnect; }
    dependency localDecision from LocalReconnect to AllowTransfer;
    dependency replayCase from LocalReconnect to BlueDogScienceRequirements::localTransport;

    part peripheralTrial {
        doc /* Firmware implementation candidates. Each target keeps its own
         * hardware identity, image, service test and local recovery decision.
         * An Embassy executor or a successfully linked library supplies none
         * of the evidence required to grant motion or activate an update. */
        attribute checks : String = "tools/peripherals/check.sh";
        part receiver {
            attribute sources : String = "projects/ais/firmware";
            doc /* Receive only. A decoded frame cannot establish coverage
             * during a gap in input samples or a receiver restart. */
        }
        part anemometer {
            attribute sources : String = "projects/wind/firmware";
            doc /* Keep sensor frame, capture time, reciprocal path quality
             * and validity distinct from VC1 motion and flow corrections.
             * A legacy vector alone cannot stand in for four path speeds. */
        }
        part actuator {
            attribute sources : String = "projects/servo/firmware";
            attribute motor : String = BlueDogScienceBudget::servoHardware.motorSku;
            doc /* Both axes need their own settings and fresh local authority.
             * A simulated alternate motor does not authorize its use here. */
        }
        part supervisor {
            attribute sources : String = "libraries/boot";
            doc /* Independent boot selection and transfer service. Preserve
             * prior image and inhibits through interrupted staging and trial.
             * Local recovery must work with the network absent. */
        }
    }
    dependency listens from peripheralTrial::receiver to BlueDogScience::vessel::rotatingMast::ais;
    dependency senses from peripheralTrial::anemometer to BlueDogScience::vessel::rotatingMast::wind;
    dependency trims from peripheralTrial::actuator to BlueDogScience::vessel::wingDrive::s1;
    dependency steers from peripheralTrial::actuator to BlueDogScience::vessel::rudderDrive::s1;
    dependency transfer from peripheralTrial::supervisor to TrialAndCommit;
    dependency recoveryCase from peripheralTrial::supervisor to FailedTrial;

    dependency telemetry from RoutineAndBatch to BlueDogScienceRequirements::dataService;
    dependency installation from TrialAndCommit to BlueDogScienceRequirements::firmwareService;
    dependency rollback from FailedTrial to BlueDogScienceRequirements::firmwareService;
    dependency transportUse from UpdateTransport to BlueDogScience::vessel::rotatingMast::gateway;
}
