package BlueDogRegressionCommandFixtures {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Independent model-validation scenarios. Synthetic observations and reference expectations do not qualify a vessel or accept physical evidence.*/
    part baseline {
        attribute seconds : Real = 0;
        attribute earliestEndSeconds : Real = 0;
        attribute pendingPresent : Boolean = false;
        attribute pendingAppliedSeconds : Real = 0;
        attribute pendingTurnRequested : Boolean = false;
        attribute dynamicEnabled : Boolean = false;
        attribute dynamicTurning : Boolean = false;
        attribute tracePresent : Boolean = false;
        attribute traceStatus : String = "";
        attribute traceCompletionKnown : Boolean = false;
        attribute traceCompletionSeconds : Real = 0;
        attribute latencySeconds : Real = 2;
        attribute maneuverSeconds : Real = 15;
        attribute initialHeadingDeg : Real = 90;
        attribute requestedHeadingDeg : Real = 180;
        attribute selectedSeconds : Real = 0;
        attribute maneuverKind : String = "turn";
        attribute cancellationReason : String = "synthetic fault";
    }
}
