package BlueDogScienceBudget {
    private import ScalarValues::*;
    private import BlueDogScience::*;
    private import DocumentQueries::*;
    doc /* SC-01 planning envelope for paired 14-day trials. No calibration,
     * hull feasibility, physical acceptance or mission authorization.
     * Provisional allocations at pack output include conversion unless
     * explicitly stated. Zero generation and zero dock credit. */
    part inputs {
        attribute days : Integer = 14;
        attribute windowsPerDay : Integer = 4;
        attribute secondsPerWindow : Real = 300;
        attribute usableFraction : Real = 0.70;
        attribute reserveFractionOfUsable : Real = 0.20;
        attribute conversion : Real = 0.90;
        attribute electronicsKg : Real = 0.50;
        attribute navigationKg : Real = 0.20;
        attribute telemetryKg : Real = 0.10;
        attribute journalKg : Real = 0.025;
        attribute instrumentKg : Real = 1;
        attribute driveKitKg : Real = 0.75;
        attribute controlW : Real = 0.40;
        attribute navigationW : Real = 0.20;
        attribute journalW : Real = 0.10;
        attribute windW : Real = 0.06;
        attribute radioActiveW : Real = 2;
        attribute radioIdleW : Real = 0.2;
        attribute radioDuty : Real = 0.10;
        attribute actuatorW : Real = 1;
        attribute payloadW : Real = 10;
        attribute propulsionW : Real = 40;
        attribute assistedHoursPerDay : Real = 0.5;
        attribute evidenceAccepted : Boolean = false;
        doc /* Candidate allowances only. Control includes PS1, enclosure
         * and harness. GNSS, radio, journal and control use the shared
         * installation estimates. AIS uses N1 allocation, wind and actuators
         * use the approximate sailing screen. Payload and optional drive
         * are sizing probes. Measure signaling, payload warmup, bulk data,
         * rotary interface, pack overhead and survival loads before use.
         * Missing mass includes hull, rig, ballast, steering, mounting and
         * signaling. Control power includes a provisional leak watch within
         * the existing allowance. Verify idle draw. No bilge pump fitted. */
    }
    attribute labAllowanceWhPerDay : Real = inputs.payloadW*inputs.windowsPerDay*inputs.secondsPerWindow/3600;
    part def Scenario {
        attribute label : String;
        attribute assist : Boolean;
        attribute windows : Integer = inputs.days*inputs.windowsPerDay;
        attribute packWh : Real = trialPack.nameplateWh;
        attribute usableWh : Real = packWh*inputs.usableFraction;
        attribute deployableWh : Real = usableWh*(1-inputs.reserveFractionOfUsable);
        attribute subtotalKg : Real = trialPack.massKg + inputs.electronicsKg + inputs.navigationKg
            + inputs.telemetryKg + inputs.journalKg + BlueDogAisConfiguration::n1.installationKg
            + inputs.instrumentKg + (if assist ? inputs.driveKitKg else 0);
        attribute chassisKg : Real = BlueDogChassis::allowance.installedKg;
        attribute beforeSkinKg : Real = subtotalKg + chassisKg + vessel.hull.rigKg + vessel.hull.ballastKg;
        attribute pumpReserveKg : Real = BlueDogChassis::allowance.pumpGrowthKg;
        attribute futureBeforeSkinKg : Real = beforeSkinKg + pumpReserveKg;
        attribute continuousW : Real = inputs.controlW + inputs.navigationW + inputs.journalW
            + inputs.windW + inputs.actuatorW + (BlueDogAisConfiguration::n1.allocatedRailW
            + inputs.radioActiveW*inputs.radioDuty + inputs.radioIdleW*(1-inputs.radioDuty))/inputs.conversion;
        attribute dailyWh : Real = 24*continuousW
            + labAllowanceWhPerDay
            + (if assist ? inputs.propulsionW*inputs.assistedHoursPerDay else 0);
        attribute campaignWh : Real = dailyWh*inputs.days;
        attribute marginWh : Real = deployableWh-campaignWh;
        attribute daysToReserve : Real = deployableWh/dailyWh;
        attribute sustainable : Boolean = inputs.evidenceAccepted and marginWh > 0;
    }
    part sail : Scenario {
        attribute :>> label = "SC-01 sail";
        attribute :>> assist = false;
    }
    part hybrid : Scenario {
        attribute :>> label = "SC-01 with optional assist";
        attribute :>> assist = true;
    }
    dependency application from inputs to vessel;
    dependency planning from sail to BlueDogScienceRequirements::protectedReturn;
    dependency assistance from hybrid to BlueDogScienceRequirements::propulsion;
    calc def Cases :> Query {
        Project(source = Named(qualifiedName = ("BlueDogScienceBudget::sail", "BlueDogScienceBudget::hybrid")), columns = (
            Column(name = "Case", path = "label"),
            Column(name = "Windows", path = "windows"),
            Column(name = "Partial mass (kg)", path = "subtotalKg"),
            Column(name = "Before skin (kg)", path = "beforeSkinKg"),
            Column(name = "Daily Wh", path = "dailyWh"),
            Column(name = "Campaign Wh", path = "campaignWh"),
            Column(name = "Margin Wh", path = "marginWh")))
    }
    calc def MissingRun {
        in previous : Integer;
        in credited : Boolean;
        return count : Integer = if previous < 0 ? -1 else if credited ? 0 else previous+1;
        doc /* Consume each planned window exactly once in chronological order,
         * including windows lost to service and downtime. A negative state is
         * invalid. Never reset at relaunch or on a duplicate observation. */
    }
    calc def PerAccepted {
        in resource : Real;
        in accepted : Integer;
        in scheduled : Integer;
        return unitValue : Real = if resource >= 0 and accepted > 0 and accepted <= scheduled
            ? resource/accepted else -1;
        doc /* Nonnegative campaign resource including failures. A negative
         * result means undefined, never a free observation. */
    }
}
