package BlueDogDockAnalysis {
    private import ScalarValues::*;
    calc def Propulsion {
        doc /* x: requested water speed m/s, polar speed m/s, bare hull quadratic resistance N/(m/s)^2, rig drag factor, motor coefficient W/(m/s)^3, max motor thrust N, wave resistance N, sail enabled 0/1. Returns achieved water speed, motor bus W, sail N, motor N. Forces combine along heading, not by adding speeds. Polar force is a surrogate evaluated at the unassisted state; no apparent-wind or lateral equilibrium re-solve. Motor power uses equivalent static-thrust speed, an uncalibrated actuator map. */
        in x : Real [8] ordered nonunique;
        attribute drag : Real = x#(3)*x#(4);
        attribute needed : Real = drag*x#(1)*x#(1)+x#(7);
        attribute sail : Real = if x#(8) == 1 ? NumericalFunctions::min(needed,x#(3)*x#(2)*x#(2)) else 0;
        attribute motor : Real = NumericalFunctions::min(x#(6),NumericalFunctions::max(0,needed-sail));
        attribute equivalent : Real = RealFunctions::sqrt(motor/x#(3));
        attribute power : Real = x#(5)*equivalent*equivalent*equivalent;
        attribute speed : Real = RealFunctions::sqrt(NumericalFunctions::max(0,(sail+motor-x#(7))/drag));
        return : Real [4] ordered nonunique;
        (speed,power,sail,motor)
    }
    calc def Power {
        doc /* x: Wh, capacity, reserve, total bus W, PV W, delivered dock DC W, charge efficiency, discharge efficiency, storage charge cap W, self-loss W, seconds, captured flag. Returns next Wh, usable seconds, storage rate W. A captured vessel may recharge from reserve; an uncaptured one cannot restart there. Dock DC is interlocked with capture. */
        in x : Real [12] ordered nonunique;
        attribute rate : Real = MarineEnergy::StoragePowerRateW(x#(5)+(if x#(12)==1 ? x#(6) else 0)-x#(4),x#(7),x#(8),x#(9),x#(10));
        attribute usable : Real = if rate < 0 ? NumericalFunctions::min(x#(11),NumericalFunctions::max(0,x#(1)-x#(3))*3600/(-rate)) else if x#(1)<=x#(3) and x#(12)==0 ? 0 else x#(11);
        attribute nextWh : Real = BlueDogMissionEnergy::MainStepWh(x#(1),rate,usable,x#(2));
        return : Real [3] ordered nonunique;
        (nextWh,usable,rate)
    }
    calc def ReturnAllowance {
        doc /* x: distance m, planned ground speed m/s, retry/approach allowance s, worst motor bus W, hotel W, discharge efficiency, extra Wh. This is a declared planning allowance, not a guaranteed reachable-set proof; adverse progress may invalidate it. */
        in x : Real [7] ordered nonunique;
        attribute allowance : Real = (x#(1)/x#(2)+x#(3))*(x#(4)+x#(5))/x#(6)/3600+x#(7);
        return : Real;
        allowance
    }
    calc def CaptureGate {
        doc /* x: range, radius, ground speed, speed limit, local current, current limit, wind, wind limit, local Hs, Hs limit, latch available flag. All limits inclusive; returns 1 only when capture may accumulate dwell. */
        in x : Real [11] ordered nonunique;
        attribute admitted : Real = if x#(1)<=x#(2) and x#(3)<=x#(4) and x#(5)<=x#(6) and x#(7)<=x#(8) and x#(9)<=x#(10) and x#(11)==1 ? 1 else 0;
        return : Real;
        admitted
    }
    analysis def Assessment {
        subject mission = BlueDogPersistentMonitoring::mission;
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::UseIntent {
            category = "DockMonitoringScreen";
            intendedUse = "Compare synthetic dock-supported observation opportunities and energy with paired histories.";
            domain = "Mean-force kinematics, provisional current/wave/capture envelopes and shore-powered charging.";
            excludedUses = "No physical feasibility, probability, scientific-data acceptance or propulsion selection.";
            evidenceNeeded = "Measured thrust/power/polar, wave response, local environment, capture trials, payload calibration and independent pilot.";
        }
        in attribute configuration : String;
        in attribute horizonS : Real;
        in attribute opportunityS : Real;
        in attribute longestGapS : Real;
        in attribute circuits : Integer;
        in attribute scheduledCircuits : Integer;
        in attribute motorWh : Real;
        in attribute minimumWh : Real;
        in attribute termination : String;
        in attribute gridWh : Real;
        in attribute dockedS : Real;
        in attribute successfulCaptures : Integer;
        in attribute failedCaptures : Integer;
        in attribute combinedThrustS : Real;
        in attribute completedObservationCircuits : Integer;
        out attribute mobileOpportunityFraction : Real = opportunityS/horizonS;
        out attribute longestGapHours : Real = longestGapS/3600;
        out attribute circuitFraction : Real = if scheduledCircuits==0 ? 0 else circuits/scheduledCircuits;
        out attribute physicalEvidenceAccepted : Boolean = false;
        objective cycleConsistency {
            require constraint { horizonS>0 and opportunityS>=0 and opportunityS<=horizonS and longestGapS>=0 and longestGapS<=horizonS }
            require constraint { circuits>=0 and circuits<=scheduledCircuits and motorWh>=0 }
            require constraint { gridWh>=0 and dockedS>=0 and dockedS<=horizonS }
            require constraint { successfulCaptures>=0 and failedCaptures>=0 and combinedThrustS>=0 and combinedThrustS<=horizonS }
            require constraint { completedObservationCircuits>=0 and completedObservationCircuits<=circuits }
        }
    }
    dependency configuration from Assessment to BlueDogDockConfiguration::study;
    dependency captureRequirement from CaptureGate to BlueDogDockMission::chargeInterlock;
    dependency returnRequirement from ReturnAllowance to BlueDogDockMission::returnReserve;
    dependency coverageRequirement from Assessment to BlueDogDockMission::coverage;
}
