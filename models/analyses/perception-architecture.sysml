package BlueDogAnalysisPerceptionArchitecture {
    private import ScalarValues::*;
    private import SI::*;
    private alias a for BlueDogConfigurationPerceptionArchitecture;
    private alias t for BlueDogConfigurationPerceptionTiming::study;
    calc def FocalPixels {
        in widthPx : Real;
        in horizontalFovDeg : Real;
        return : Real = widthPx/(2*TrigFunctions::tan(horizontalFovDeg*TrigFunctions::pi/360));
    }
    calc def TileCount {
        in pixels : Real;
        in tile : Real;
        in overlap : Real;
        return : Real = if pixels <= tile ? 1 else 1-RealFunctions::floor(-(pixels-tile)/(tile-overlap));
    }
    analysis def ArchitectureScreen {
        subject candidate : a::Candidate;
        out attribute id : String = candidate.id;
        out attribute cameraCount : Real = candidate.cameras;
        out attribute nodeCount : Real = candidate.nodes;
        out attribute nominalOverlapDeg : Real = candidate.camera.horizontalFovDeg-360/candidate.cameras;
        out attribute cameraPortsSufficient : Boolean = candidate.nodes*candidate.exposedCsiPortsPerNode >= candidate.cameras;
        out attribute documentedCameraSupport : Boolean = candidate.documentedCameraSupport;
        out attribute currentPublishedNodePriceBasis : Boolean = candidate.currentPublishedNodePriceBasis;
        out attribute partialHardwareCostUsd : Real = candidate.nodes*candidate.nodePriceBasisUsd+
            candidate.cameras*candidate.camera.priceBasisUsd;
        out attribute twoCameraBenchCostUsd : Real = candidate.nodePriceBasisUsd+2*candidate.camera.priceBasisUsd;
        out attribute bareCameraMassKg : Real = candidate.cameras*candidate.camera.sensorMassKg;
        out attribute primarySubtotalLowW : Real = candidate.lowLoad.averagePower/(1 [W]);
        out attribute primarySubtotalHighW : Real = candidate.highLoad.averagePower/(1 [W]);
        out attribute cameraPowerSweepLowNodeBusW : Real [3] ordered nonunique = a::loadStudy.cameraPowerSweepW->ControlFunctions::collect {
            in cameraW : Real; (candidate.nodes*candidate.nodeRailLowW+candidate.cameras*cameraW+
            a::loadStudy.aisRailW+a::loadStudy.attitudeInterfaceW)/a::loadStudy.conversionEfficiency };
        out attribute baseRetainedElectronicsLowW : Real = BlueDogConfigurations::assumptions.electronicsW+primarySubtotalLowW;
        out attribute delta24hStorageVsIC01Wh : Real = BlueDogAnalysisTrafficCompute::StorageDifferenceWh(
            primarySubtotalLowW,BlueDogConfigurationIC01::integration.additionalBusW,24);
        out attribute delta24hNameplateVsIC01Wh : Real = BlueDogAnalysisTrafficCompute::NameplateEquivalentWh(delta24hStorageVsIC01Wh);
        out attribute delta24hBatteryEquivalentKg : Real = delta24hNameplateVsIC01Wh/
            BlueDogConfigurationIC01::integration.batteryWhKg;
        out attribute installedBudgetComplete : Boolean = candidate.installedBudgetComplete;
        out attribute evidenceAccepted : Boolean = candidate.evidenceAccepted;
        objective accountingInputs {
            require constraint { candidate.lowLoad.valid and candidate.highLoad.valid and cameraPortsSufficient
                and candidate.cameras > 0 and candidate.nodes > 0 and nominalOverlapDeg >= 0 }
        }
    }
    analysis sc04 : ArchitectureScreen { subject = a::sc04; }
    analysis sc05 : ArchitectureScreen { subject = a::sc05; }
    analysis sc06 : ArchitectureScreen { subject = a::sc06; }
    analysis Timing {
        attribute closingMps : Real = t.ownSpeedMps+t.fastTargetSpeedMps;
        out attribute ratesHz : Real [6] ordered nonunique = t.detectorRatesHz;
        out attribute firstObservationS : Real [6] ordered nonunique = ratesHz->ControlFunctions::collect {
            in hz : Real; 1/hz+t.nonSamplingDelayS };
        out attribute firstObservationWithMissS : Real [6] ordered nonunique = ratesHz->ControlFunctions::collect {
            in hz : Real; (1+t.missedFrames)/hz+t.nonSamplingDelayS };
        out attribute confirmedTrackNoMissS : Real [6] ordered nonunique = ratesHz->ControlFunctions::collect {
            in hz : Real; t.confirmFrames/hz+t.nonSamplingDelayS };
        out attribute confirmedTrackWithMissS : Real [6] ordered nonunique = ratesHz->ControlFunctions::collect {
            in hz : Real; (t.confirmFrames+t.missedFrames)/hz+t.nonSamplingDelayS };
        out attribute noMissMeetsDeliveryTarget : Boolean [6] ordered nonunique = confirmedTrackNoMissS->ControlFunctions::collect {
            in seconds : Real; seconds <= t.trackDeliveryTargetS };
        out attribute boundedMissMeetsDeliveryTarget : Boolean [6] ordered nonunique = confirmedTrackWithMissS->ControlFunctions::collect {
            in seconds : Real; seconds <= t.trackDeliveryTargetS };
        out attribute fullResolutionSensorRatePossible : Boolean [6] ordered nonunique = ratesHz->ControlFunctions::collect {
            in hz : Real; hz <= t.publishedFullResolutionMaxHz };
        out attribute closingDistanceDuringConfirmationM : Real [6] ordered nonunique = confirmedTrackWithMissS->ControlFunctions::collect {
            in seconds : Real; BlueDogAnalysisEncounterEnvelope::RangeForResponse(closingMps,seconds,0,0) };
        out attribute minimumRateForDeliveryWithMissHz : Real = (t.confirmFrames+t.missedFrames)/
            (t.trackDeliveryTargetS-t.nonSamplingDelayS);
        out attribute candidateUsableRangesM : Real [5] ordered nonunique = t.candidateRangesM;
        out attribute observationTimeAvailableS : Real [5] ordered nonunique = t.candidateRangesM->ControlFunctions::collect {
            in distance : Real; (distance-t.clearanceM-t.positionAllowanceM)/closingMps-t.afterDeliveryS };
        out attribute rangeHasPositiveSamplingBudget : Boolean [5] ordered nonunique = observationTimeAvailableS->ControlFunctions::collect {
            in seconds : Real; seconds > t.nonSamplingDelayS };
        out attribute requiredRateForRangeHz : Real [5] ordered nonunique = observationTimeAvailableS->ControlFunctions::collect {
            in seconds : Real; if seconds <= t.nonSamplingDelayS ? -1 else
            (t.confirmFrames+t.missedFrames)/(seconds-t.nonSamplingDelayS) };
        out attribute rangeForFiveHzM : Real = BlueDogAnalysisEncounterEnvelope::RangeForResponse(closingMps,
            (t.confirmFrames+t.missedFrames)/t.discoveryHz+t.nonSamplingDelayS+t.afterDeliveryS,t.clearanceM,t.positionAllowanceM);
        out attribute rangeForTenHzM : Real = BlueDogAnalysisEncounterEnvelope::RangeForResponse(closingMps,
            (t.confirmFrames+t.missedFrames)/t.roiHz+t.nonSamplingDelayS+t.afterDeliveryS,t.clearanceM,t.positionAllowanceM);
        objective timingInputs { require constraint { t.trackDeliveryTargetS > t.nonSamplingDelayS
            and t.confirmFrames >= 1 and t.missedFrames >= 0 and closingMps > 0 } }
        doc /* Worst sampling phase included: first usable sample may wait a full
         * interval. No probabilistic independence claim. -1 means no positive
         * sampling budget; infinite FPS cannot fix inadequate observation range. */
    }
    analysis OpticsAndMotion {
        attribute focalPx : Real = FocalPixels(a::wide.widthPx,a::wide.horizontalFovDeg);
        out attribute targetWidthsM : Real [3] ordered nonunique = t.targetWidthsM;
        out attribute targetRangesM : Real [3] ordered nonunique = t.targetRangesM;
        out attribute nativeTargetPixels : Real [3] ordered nonunique = (1..3)->ControlFunctions::collect {
            in i : Integer; focalPx*t.targetWidthsM#(i)/t.targetRangesM#(i) };
        out attribute resized640TargetPixels : Real [3] ordered nonunique = nativeTargetPixels->ControlFunctions::collect {
            in pixels : Real; pixels*t.tilePixels/a::wide.widthPx };
        out attribute binnedTargetPixels : Real [3] ordered nonunique = nativeTargetPixels->ControlFunctions::collect {
            in pixels : Real; pixels/2 };
        out attribute rotationDegS : Real [3] ordered nonunique = t.rotationRatesDegS;
        out attribute exposureLimitMs : Real [3] ordered nonunique = rotationDegS->ControlFunctions::collect {
            in degS : Real; 1000*t.blurAllowancePixels/(focalPx*degS*TrigFunctions::pi/180) };
        out attribute associationMinCompensatedHz : Real = focalPx*
            (t.residualRotationDegS*TrigFunctions::pi/180+t.transverseSpeedMps/t.trackingRangeM)/t.associationGatePixels;
        out attribute associationMinUncompensatedHz : Real = focalPx*
            (t.rotationRatesDegS#(2)*TrigFunctions::pi/180+t.transverseSpeedMps/t.trackingRangeM)/t.associationGatePixels;
        objective opticalInputs { require constraint { focalPx > 0 and t.blurAllowancePixels > 0
            and t.trackingRangeM > 0 and t.associationGatePixels > 0 } }
        doc /* Rectilinear projection near optical axis for a fronto-parallel
         * target. Wide-lens distortion/edge scale, foreshortening, blur, contrast,
         * weather and quantization require calibration/evidence. Pixels are NOT
         * detection/classification probability or an accepted range. Exposure
         * bounds cover rotation alone; translation can tighten them further.
         * Association gate is an algorithm probe, not a guaranteed track bound. */
    }
    analysis Workload {
        attribute cameras : Real = a::sc04.cameras;
        attribute columns : Real = TileCount(a::wide.widthPx,t.tilePixels,t.tileOverlapPixels);
        attribute rows : Real = TileCount(a::wide.heightPx,t.tilePixels,t.tileOverlapPixels);
        out attribute overlappingColumns : Real = columns;
        out attribute fullFrameTilesPerCamera : Real = columns*rows;
        out attribute fullFrameFiveHzInferencesS : Real = cameras*columns*rows*t.discoveryHz;
        out attribute horizonFiveHzInferencesS : Real = cameras*columns*
            TileCount(t.horizonBandPixels,t.tilePixels,t.tileOverlapPixels)*t.discoveryHz;
        out attribute overviewInferencesS : Real = cameras*t.overviewHz;
        out attribute activeRoiInferencesS : Real = cameras*t.roiWindowsPerCamera*t.roiHz;
        out attribute scheduledInferencesS : Real = horizonFiveHzInferencesS+overviewInferencesS+activeRoiInferencesS;
        out attribute scheduledPerNodeS : Real = scheduledInferencesS/a::sc04.nodes;
        out attribute hailoReferenceDemandRatio : Real = scheduledPerNodeS/
            BlueDogConfigurationTrafficCompute::hailo.referenceBatchOneFps;
        out attribute qualcommReferenceDemandRatio : Real = scheduledPerNodeS*
            BlueDogConfigurationTrafficCompute::qualcomm.referenceInferenceMs/1000;
        out attribute fullFrameHailoDemandRatio : Real = fullFrameFiveHzInferencesS/a::sc04.nodes/
            BlueDogConfigurationTrafficCompute::hailo.referenceBatchOneFps;
        out attribute rawPayloadPerNodeMbitS : Real = cameras/a::sc04.nodes*a::wide.widthPx*
            a::wide.heightPx*t.fullResolutionCaptureHz*t.imageBitsPerPixel/1000000;
        out attribute rawPayloadExceedsOneGigabit : Boolean = rawPayloadPerNodeMbitS > 1000;
        objective workloadInputs { require constraint { t.tilePixels > t.tileOverlapPixels
            and t.tileOverlapPixels >= 0 and t.fullResolutionCaptureHz >= t.roiHz } }
        doc /* SC-04/05 four-camera workload, not the six-camera variant. RAW10
         * payload excludes CSI overhead. Keeping ISP/inference local avoids
         * claiming raw transport fits a 1GbE link. Vendor rate ratios are arithmetic
         * screens, not pipeline utilization, deadline proof or measured throughput.
         * Full-image resize is a coarse fallback only; the high-detail horizon
         * band and ROIs need field-coverage and miss-rate evidence. */
    }
    dependency policy from Timing to BlueDogAnalysisClassDetection::policy;
    dependency riskCadence from Timing to BlueDogRequirementsSafety::collisionAssessmentCadence;
    dependency commandDeadline from Timing to BlueDogRequirementsSafety::avoidanceCommandDeadline;
    dependency candidateGeometry from sc04 to BlueDogConfigurationIC01::design;
    dependency reserve from ArchitectureScreen to BlueDogRequirements::lowEnergyRecovery;
}
