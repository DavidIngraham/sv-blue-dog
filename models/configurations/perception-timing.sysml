package BlueDogConfigurationPerceptionTiming {
    private import ScalarValues::*;
    doc /* Frame-rate design hypotheses, 29 November 2026; no accepted maritime
     * detector envelope. These numbers are exposed for sensitivity and measurement,
     * not new mission requirements or probabilistic independence assumptions. */
    part study {
        attribute detectorRatesHz : Real [6] ordered = (1,2,5,10,20,30);
        attribute confirmFrames : Real = 3;
        attribute missedFrames : Real = 2;
        attribute nonSamplingDelayS : Real = 0.2;
        attribute trackDeliveryTargetS : Real = BlueDogConfigurationIC01::integration.sensorLatencyS;
        attribute fullResolutionCaptureHz : Real = 10;
        attribute publishedFullResolutionMaxHz : Real = 14.35;
        attribute discoveryHz : Real = 5;
        attribute roiHz : Real = 10;
        attribute overviewHz : Real = 2;
        attribute roiWindowsPerCamera : Real = 2;
        attribute tilePixels : Real = 640;
        attribute tileOverlapPixels : Real = 128;
        attribute horizonBandPixels : Real = 640;
        attribute imageBitsPerPixel : Real = 10;
        attribute rotationRatesDegS : Real [3] ordered = (10,30,60);
        attribute residualRotationDegS : Real = 2;
        attribute transverseSpeedMps : Real = 5;
        attribute trackingRangeM : Real = 100;
        attribute associationGatePixels : Real = 50;
        attribute blurAllowancePixels : Real = 2;
        attribute targetWidthsM : Real [3] ordered = (0.3,1,3);
        attribute targetRangesM : Real [3] ordered = (100,200,600);
        attribute candidateRangesM : Real [5] ordered = (600,650,700,750,800);
        attribute ownSpeedMps : Real = BlueDogAnalysisClassDetection::illustrative.ownSpeedMps;
        attribute fastTargetSpeedMps : Real = BlueDogAnalysisClassDetection::illustrative.targetSpeedMps#(3);
        attribute clearanceM : Real = BlueDogAnalysisClassDetection::illustrative.historicalSeparationM#(3);
        attribute positionAllowanceM : Real = BlueDogAnalysisClassDetection::illustrative.positionAllowanceM;
        attribute afterDeliveryS : Real = BlueDogAnalysisEncounterEnvelope::ResponseAfterDelivery(
            0,0,0,1,BlueDogConfigurationIC01::integration.commandS,
            BlueDogConfigurationIC01::integration.maneuverS,15);
        doc /* Historical fast-encounter motion/clearance/contingency sensitivity:
         * no current accepted class range. Range inputs are hypothesized usable
         * track ranges, not catalogue range or pixel-based performance claims.
         * Three confirmation frames and two intervening misses are bounded
         * scenarios; correlated glare/occlusion can invalidate the miss bound.
         * Alert on the first usable observation; do not wait for classification
         * to apply the conservative unknown-class policy. 0.2 s covers capture
         * age/readout/transport/inference/fusion outside detector sampling and
         * must be MEASURED, including dual-stream contention and worst queues.
         * The 1 s delivery target is an IC-01 hypothesis, not a derived sensor FPS
         * obligation. Risk assessment cadence and command deadline stay separate.
         * Capture full sensor at 10 Hz; overview 2 Hz, detailed horizon search
         * 5 Hz and active ROIs 10 Hz are bench scheduling targets. A 640-pixel band
         * needs attitude-aligned coverage proof; below/above-band hazards cannot
         * be discarded. If the band is invalid, report coverage loss rather than
         * silently assuming full high-detail coverage. Full-frame fallback costs
         * are explicitly evaluated. Extra targets/networks add workload.
         * Rotation/transverse motion/gate/blur and target dimensions are probes,
         * not measured boat dynamics or universal tracking/recognition thresholds.
         * Pose compensation cannot undo exposure blur or unmodeled rolling skew. */
    }
}
