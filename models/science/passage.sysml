package BlueDogSciencePassage {
    private import ScalarValues::*;
    private import BlueDogScience::*;
    private import BlueDogScienceBudget::*;
    private import DocumentQueries::*;

    action selfDeploy {
        action reviewReachAndFallback;
        then action transitFromLaunch;
        then action confirmStationAndReference;
        then action observeOrRecordGap;
        then action returnToRecovery;
        doc /* Optional access to the SC-01 transect. Recheck authority,
         * traffic coverage, remaining energy and retrieval at each decision.
         * Hold or request retrieval when limits fail. Transit earns no samples. */
    }
    dependency branch from selfDeploy to Survey;
    dependency access from selfDeploy to BlueDogScienceRequirements::reachAdmission;
    dependency reserve from selfDeploy to BlueDogScienceRequirements::protectedReturn;
    dependency gaps from selfDeploy to BlueDogScienceRequirements::scheduledCoverage;
    allocate selfDeploy.reviewReachAndFallback to operations.dutyOperator;
    allocate selfDeploy.transitFromLaunch to vessel.core.vc1;
    allocate selfDeploy.confirmStationAndReference to operations.acquisition;
    allocate selfDeploy.observeOrRecordGap to operations.scheduler;
    allocate selfDeploy.returnToRecovery to operations.retrievalTeam;

    part probe {
        doc /* Synthetic straight reach. Speeds are sustained along-track
         * progress through water after tacking losses, not polar predictions.
         * Constant downstream current. Trial assistance on both transit legs
         * is separate from the on-station daily allowance. One complete
         * day on station. First planned slot is one interval after launch.
         * No charge or generation. No route, operating or motor authority. */
        attribute distanceM : Real = 5000;
        attribute currentMps : Real = 0.4;
        attribute sailMps : Real = 0.7;
        attribute assistedMps : Real = 1.0;
        attribute headwayLimitMps : Real = sailMps;
        attribute strongerMps : Real = 0.55;
        attribute highMps : Real = 0.8;
        attribute intervalHours : Real = 24 / inputs.windowsPerDay;
        attribute stationDays : Integer = 1;
    }
    calc def LegHours {
        in metres : Real;
        in progressMps : Real;
        return hours : Real = if metres < 0 or progressMps <= 0 ? -1 else metres / (3600 * progressMps);
    }
    calc def Fits {
        in outward : Real;
        in homeward : Real;
        in available : Real;
        in spend : Real;
        return fits : Boolean = outward >= 0 and homeward >= 0 and spend >= 0 and available > spend;
    }
    part def Passage {
        attribute label : String;
        attribute motor : Boolean;
        attribute upstreamFirst : Boolean;
        attribute current : Real default = probe.currentMps;
        attribute speed : Real = if motor ? probe.assistedMps else probe.sailMps;
        attribute outboundFlow : Real = if upstreamFirst ? -current else current;
        attribute outHours : Real = LegHours(probe.distanceM, speed + outboundFlow);
        attribute returnHours : Real = LegHours(probe.distanceM, speed - outboundFlow);
        attribute progress : Boolean = outHours >= 0 and returnHours >= 0;
        attribute transitW : Real = if motor ? hybrid.continuousW + inputs.propulsionW else sail.continuousW;
        attribute travelWh : Real = if progress ? (outHours + returnHours)*transitW else -1;
        attribute dayWh : Real = if motor ? hybrid.dailyWh else sail.dailyWh;
        attribute workWh : Real = if progress ? travelWh + probe.stationDays*dayWh else -1;
        attribute availableWh : Real = if motor ? hybrid.deployableWh else sail.deployableWh;
        attribute slackWh : Real = if progress ? availableWh - workWh else -1;
        attribute fits : Boolean = Fits(outHours, returnHours, availableWh, workWh);
        attribute firstSlotReachable : Boolean = fits and outHours <= probe.intervalHours;
        doc /* -1 marks unavailable times or costs on a blocked path.
         * A reachable slot is only a geometric opportunity. A positive
         * margin is a necessary condition, never authorization. */
    }
    part upstream : Passage {
        attribute :>> label = "Sail upstream first";
        attribute :>> upstreamFirst = true;
        attribute :>> motor = false;
    }
    part downstream : Passage {
        attribute :>> label = "Sail downstream first";
        attribute :>> upstreamFirst = false;
        attribute :>> motor = false;
    }
    part assisted : Passage {
        attribute :>> label = "Assisted upstream first";
        attribute :>> upstreamFirst = true;
        attribute :>> motor = true;
    }
    part late : Passage {
        attribute :>> label = "Sail against stronger current";
        attribute :>> upstreamFirst = true;
        attribute :>> motor = false;
        attribute :>> current = probe.strongerMps;
    }
    part depleted : Passage {
        attribute :>> label = "Assist against high current";
        attribute :>> upstreamFirst = true;
        attribute :>> motor = true;
        attribute :>> current = probe.highMps;
    }
    part blockedReturn : Passage {
        attribute :>> label = "Following current, no return headway";
        attribute :>> upstreamFirst = false;
        attribute :>> motor = false;
        attribute :>> current = probe.headwayLimitMps;
    }
    calc def Trials :> Query {
        Project(source = Named(qualifiedName = ("BlueDogSciencePassage::upstream",
            "BlueDogSciencePassage::downstream", "BlueDogSciencePassage::assisted",
            "BlueDogSciencePassage::late", "BlueDogSciencePassage::depleted",
            "BlueDogSciencePassage::blockedReturn")), columns = (
            Column(name = "Case", path = "label"), Column(name = "Outward h", path = "outHours"),
            Column(name = "Return h", path = "returnHours"), Column(name = "Transit Wh", path = "travelWh"),
            Column(name = "Remaining above reserve Wh", path = "slackWh"),
            Column(name = "Energy and progress", path = "fits"),
            Column(name = "First slot reachable", path = "firstSlotReachable")))
    }
    part def Comparison :> Document {
        attribute redefines title = "Self-deployment and one day of observation";
        part rows : Table { calc cases : Trials; }
    }
}
