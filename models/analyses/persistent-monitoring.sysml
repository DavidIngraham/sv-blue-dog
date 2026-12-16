package BlueDogMonitoringAnalysis {
    private import ScalarValues::*;
    calc def PowerStep {
        doc /* Numeric adapter: x = stored Wh, capacity Wh, reserve Wh, base W,
         * payload W, PV peak W, solar fraction, charge efficiency, discharge
         * efficiency, charge cap W, self-loss W, through-water motor speed m/s,
         * cubic motor coefficient W/(m/s)^3, requested interval s.
         * Returns next Wh, total bus W, motor bus W, available interval s.
         * Native shared mission energy equation; truncate at reserve before
         * advancing motion. No reserve withdrawal or automatic restart credit. */
        in x : Real [14] ordered nonunique;
        attribute motorW : Real = x#(13)*x#(12)*x#(12)*x#(12);
        attribute busW : Real = x#(4)+x#(5)+motorW;
        attribute rateW : Real = MarineEnergy::StoragePowerRateW(x#(6)*x#(7)-busW,x#(8),x#(9),x#(10),x#(11));
        attribute availableS : Real = if x#(1) <= x#(3) ? 0 else if rateW < 0 ? NumericalFunctions::min(x#(14),(x#(1)-x#(3))*3600/(-rateW)) else x#(14);
        attribute nextWh : Real = BlueDogMissionEnergy::MainStepWh(x#(1),rateW,availableS,x#(2));
        return : Real [4] ordered nonunique;
        (nextWh,busW,motorW,availableS)
    }
    calc def Opportunity {
        doc /* x = interval s, prior consecutive dwell s, required dwell s,
         * geometric eligibility flag, sensor-available flag. Returns next dwell
         * and opportunity seconds. A missing sensor resets continuous dwell.
         * This is a measurement opportunity, not accepted scientific data. */
        in x : Real [5] ordered nonunique;
        attribute dwell : Real = if x#(4) == 1 and x#(5) == 1 ? x#(2)+x#(1) else 0;
        attribute opportunityS : Real = NumericalFunctions::max(0,dwell-NumericalFunctions::max(x#(2),x#(3)));
        return : Real [2] ordered nonunique;
        (dwell,opportunityS)
    }
    analysis def Assessment {
        subject mission = BlueDogPersistentMonitoring::mission;
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::UseIntent {
            category = "MonitoringScreen";
            intendedUse = "Summarize raw numerical observation opportunities and circuit completion for a named synthetic campaign.";
            domain = "Configured two-dimensional kinematic reach, environmental history, resources and fixed scientific tolerances.";
            excludedUses = "No physical feasibility, safety acceptance, measured methane flux, calibrated availability probability or hardware selection.";
            evidenceNeeded = "Measured polar/propulsion, local multiweek environment, payload QA, station/mooring qualification and independent pilot.";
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
        out attribute opportunityFraction : Real = opportunityS/horizonS;
        out attribute longestGapHours : Real = longestGapS/3600;
        out attribute circuitFraction : Real = if scheduledCircuits == 0 ? 0 else circuits/scheduledCircuits;
        out attribute physicalEvidenceAccepted : Boolean = false;
        objective transportConsistency {
            require constraint { horizonS > 0 and opportunityS >= 0 and opportunityS <= horizonS }
            require constraint { longestGapS >= 0 and longestGapS <= horizonS }
            require constraint { circuits >= 0 and circuits <= scheduledCircuits and motorWh >= 0 }
        }
    }
    part challengeDirection {
        attribute proposal : String = "Add a persistent-observation research demonstration: station-area coverage and scheduled repeat transects over weeks, compared on common environmental histories and independent measurement QA.";
        attribute measures : String = "Report opportunity fraction, longest missing interval, completed scheduled circuits, energy/reserve, motor assistance, loss of site and servicing effort. Do not collapse concentration and flux into one score.";
        attribute alternatives : String = "Compare sail-only, hybrid, solar-electric and fixed stations. BlueDogDockConfiguration adds a separate shore-powered dock study with simultaneous sail/motor force, directional waves and explicit capture/charge cycles; the original undocked screen retains its assumptions.";
        attribute ruleStatus : String = "Proposed complementary research track. Existing sailing qualification remains a separate passage demonstration. Owner/data-user agreement is still needed for scoring thresholds and any formal rule changes.";
        attribute nextEvidence : String = "Agree coverage tolerances; measure full installed energy and propulsion; calibrate local environmental sequences; compare paired reference observations in an accessible multiweek pilot.";
    }
    dependency missionBasis from challengeDirection to BlueDogPersistentMonitoring::mission;
    dependency scientificBasis from challengeDirection to BlueDogMethaneMonitoring::eventCoverage;
    dependency existingChallenge from challengeDirection to GorgeChallenge::transGorgeChallenge;
    dependency observationResponsibility from challengeDirection to BlueDogPersistentMonitoring::scheduleObservations;
}
