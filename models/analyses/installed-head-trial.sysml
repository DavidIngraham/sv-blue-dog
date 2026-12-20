package BlueDogInstalledHeadTrial {
    private import ScalarValues::*;
    private alias electronics for BlueDogConfigurationUltrasonicWindW1C::candidate;
    private alias electric for BlueDogAnalysisUltrasonicWindW1C::Power;
    private alias gorge for BlueDogScienceHull::gorgeTrial;

    part reply {
        doc /* Installed W1G controller study on SC-01. Command 7/23 requests a
         * diagnostic containing four reciprocal path pairs. It is not the
         * Rev F 1 Hz streaming frame. No demonstrated rotary bridge, wake,
         * idle power, installed error or wet recovery claim. Keep the existing
         * 32 byte allowance as historical input. Recompute the 60 byte return
         * plus a three-byte request at the same incremental currents. */
        attribute originJ : Real = gorge.attemptJ;
        attribute originBytes : Integer = electronics.uartBytes;
        attribute requestBytes : Integer = 3;
        attribute replyBytes : Integer = 60;
        attribute transactionS : Real = (requestBytes+replyBytes)*electronics.uartBitsPerByte/electronics.uartBaud;
        attribute extraWireS : Real = transactionS - electric.uartS;
        attribute planningWakeS : Real = 0.0005;
        attribute measuredWakeAvailable : Boolean = false;
        attribute measuredIdleAvailable : Boolean = false;
        attribute wakeJ : Real = electronics.inputV*electronics.acquisitionIncrementA*planningWakeS;
        attribute serialIncrementA : Real = electronics.processingIncrementA+electronics.uartIncrementA;
        attribute attemptJ : Real = electric.incrementalFrameEnergyJ
            + electronics.inputV*(electric.uartS*electronics.processingIncrementA
            + extraWireS*serialIncrementA) + wakeJ;
        attribute acquisitionS : Real = electric.acquisitionS;
        attribute processingS : Real = electronics.processingS;
        attribute wallS : Real = acquisitionS+processingS+planningWakeS+transactionS;
        attribute plannedIdleW : Real = electric.idleInputW;
        attribute allocationW : Real = electronics.headInputAllocationW;
        attribute activeLimit : Integer = 3;
        attribute budgetIntervalMs : Integer = 1000;
        attribute minGapMs : Integer = 200;
        attribute deliveryMs : Integer = 100;
        attribute slowDeliveryMs : Integer = 300;
        attribute missedDeliveryMs : Integer = 1100;
        attribute triggerAgeMs : Integer = 300;
        attribute planW : Real = plannedIdleW+1000*activeLimit*attemptJ/budgetIntervalMs;
        attribute wakeRoomS : Real = deliveryMs/1000.0-wallS;
        attribute vesselProvisionW : Real = BlueDogScienceBudget::inputs.windW;
        doc /* The proxy head increment is charged on top of the existing
         * vessel allocation for a powered wind service. The larger branch
         * is not evidence of compliance with the independent head ceiling.
         * TriggerAgeMs reserves two retry slots. Service loss is recorded
         * at expiry. None of these values allows older steering data. */
    }
    dependency installation from reply to BlueDogScienceHull::gorgeCandidate;
    dependency acquisition from reply to BlueDogRequirementsWind::windSampleCadence;
    dependency endurance from reply to BlueDogRequirementsWind::windSensingEndurance;
    dependency applicability from reply to BlueDogScienceEndurance::sealedTrial;
    dependency coveredEnergy from reply to BlueDogScienceRequirements::protectedReturn;
}
