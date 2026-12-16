package BlueDogDockMission {
    private import ScalarValues::*;
    part system {
        part scheduler;
        part vehicle { part guidance; part sail; part drive; part battery; part payload; }
        part floatingDock { part capture; part charger; part fixedReferenceSensor; }
        part shorePower;
        part operator;
        attribute architectureStatus : String = "Conceptual allocations only; dock is shore-powered and sheltered, not a selected installation.";
        attribute interfaces : String = "Vehicle/dock: relative pose, capture confirmation, latch status, charger availability and power. Shore/dock: energy supply. Payload/reference: timestamped calibrated measurements. Electrical connector, localization, time synchronization and capture hardware remain unresolved.";
    }
    action scheduleSortie;
    action acquireSpatialObservations;
    action returnWithReserve;
    action captureAndConfirm;
    action chargeAndRelease;
    action retainReferenceRecord;
    action recoverAndService;
    allocate scheduleSortie to system.scheduler;
    allocate acquireSpatialObservations to system.vehicle.payload;
    allocate returnWithReserve to system.vehicle.guidance;
    allocate captureAndConfirm to system.floatingDock.capture;
    allocate chargeAndRelease to system.floatingDock.charger;
    allocate retainReferenceRecord to system.floatingDock.fixedReferenceSensor;
    allocate recoverAndService to system.operator;
    requirement def ReserveBeforeReturn {
        doc /* The study controller shall initiate return when its declared return-energy allowance reaches the remaining energy above protected reserve. */
    }
    requirement def ConfirmBeforeCharging {
        doc /* The study controller shall admit dock charging only while capture is confirmed and charging power is available. */
    }
    requirement def SeparateObservationCoverage {
        doc /* The study shall exclude dock waiting, return and charging intervals from mobile survey opportunity and report incomplete scheduled circuits. */
    }
    requirement returnReserve : ReserveBeforeReturn;
    requirement chargeInterlock : ConfirmBeforeCharging;
    requirement coverage : SeparateObservationCoverage;
    dependency returnNeed from returnReserve to BlueDogPersistentMonitoring::serviceAndRecover;
    dependency chargeNeed from chargeInterlock to chargeAndRelease;
    dependency coverageNeed from coverage to BlueDogMethaneMonitoring::eventCoverage;
    dependency spatialProduct from acquireSpatialObservations to BlueDogMethaneScience::dissolvedMethane;
    part operatingConcept {
        attribute sequence : String = "Docked waiting/charging -> launch when schedule, weather and release energy permit -> survey -> return at completion, deadline, adverse conditions or return allowance -> motor-only approach -> confirmed capture -> recharge. Failed capture resets dwell, consumes retry time and energy; exhausted attempts require recovery. Charger outage preserves latch and state, with no energy reset.";
        attribute fixedReference : String = "A co-located fixed station could preserve a temporal reference; its scientific coverage is not simulated or credited to the mobile sampler.";
        attribute challengeProposal : String = "Complementary 14/28-day observation track permits autonomous dock cycles and motor-sailing. Report usable spatial coverage, longest gaps, captures/retries, grid plus onboard energy and human service effort. Formal thresholds remain open; C-004 passage sailing rule is unchanged.";
    }
    dependency mission from operatingConcept to BlueDogPersistentMonitoring::mission;
    dependency challenge from operatingConcept to GorgeChallenge::transGorgeChallenge;
}
