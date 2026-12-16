package BlueDogAisRequirements {
    doc /* Proposed IC-01 primary receiver and fusion input allocations. Applicable
     * while using AIS for traffic observation. No recovery or navigation credit.
     * Simultaneous reception avoids scheduled gaps when channel traffic overlaps.
     * These project choices support tracking without changing the challenge. */
    requirement def <'AIS-01'> ConcurrentReception {
        subject chain;
        doc /* During primary traffic watch the receive-only chain shall monitor
         * 161.975 MHz and 162.025 MHz continuously and simultaneously. */
        comment conditions /* Include overlapping valid bursts on opposite channels
         * throughout camera processing and logging. No scheduled sleep or scanning. */
    }
    requirement reception : ConcurrentReception;
    requirement def <'AIS-02'> PositionDelivery {
        subject chain;
        doc /* For each valid in-envelope vessel position report of type 1, 2, 3,
         * 18 or 19 the chain shall deliver to fusion the channel, message type,
         * maritime mobile service identity, position, speed and course over ground,
         * true heading, source second with status, local monotonic reception time
         * and field availability within the reviewed tracking allocation. */
        comment conditions /* Preserve unavailable values as such. Measure from
         * burst end through queueing and assembly. Score by target class and
         * condition against S-101 acquisition and continuity criteria. */
        metadata issue : ModelingMetadata::Issue { text = "Open RF envelope, timing uncertainty, latency limit and permissible loss by class and confidence. Reconcile receiver output buffering with reception time before giving credit."; }
    }
    requirement delivery : PositionDelivery;
    requirement def <'AIS-03'> ObservationIntegrity {
        subject chain;
        doc /* The chain shall prevent a corrupt, incomplete, duplicate, expired
         * or out-of-order report from refreshing a contact as a new observation. */
        comment conditions /* Include failed radio frame checks, invalid transport
         * checksums and multipart gaps. Apply reviewed age limits. Receipt time
         * alone cannot establish the age of a queued source fix. */
    }
    requirement integrity : ObservationIntegrity;
    requirement def <'AIS-04'> LossIndication {
        subject chain;
        doc /* At each collision assessment the chain shall expose unavailable
         * AIS observation status after detected receiver failure, disconnect,
         * queue loss or restart until health and time continuity are re-established
         * and a fresh valid report arrives. */
        comment conditions /* Invalidate pre-reset queues. Silence cannot establish
         * free water or receiver health. Independent observations remain in scope. */
    }
    requirement availability : LossIndication;
    dependency supportsTracking from reception, delivery, integrity, availability to BlueDogRequirementsSafety::trafficTracking;
    dependency updateBasis from availability to BlueDogRequirementsSafety::collisionAssessmentCadence;
    dependency primaryScope from reception to BlueDogArchitectureCorrespondence::primaryObservation;
    dependency fusionScope from delivery, integrity, availability to BlueDogArchitectureCorrespondence::primaryAis;
}
