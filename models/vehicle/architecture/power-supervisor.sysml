package BlueDogPowerSupervisor {
    private import ScalarValues::*;
    private import BlueDogConfigurationInstalledStorage::*;
    doc /* PS1 bench proposal. One protected always-on island per bank,
     * downstream of the pack disconnect. Power flows in the physical model
     * retain their source and consumer. These are control overlays inside
     * the distribution and recovery support estimates. No transfer between
     * banks. A common design fault can affect both copies. */

    enum def Domain {
        enum host;
        enum navigation;
        enum observation;
        enum services;
        enum actuatorLogic;
        enum actuatorDrive;
        enum optionalPayload;
    }
    item def RailRequest {
        attribute bootEpoch : Integer;
        attribute challenge : Integer;
        attribute serial : Integer;
        attribute branch : Domain;
        attribute enable : Boolean;
        doc /* Local controller request, no maintenance or motor authority.
         * Echo PS1 challenge once in the same boot epoch. Reject malformed
         * or stale frames. No acceptance across rollover or isolation. */
    }
    item def RailReport {
        item bank : BankObservation;
        attribute bootEpoch : Integer;
        attribute challenge : Integer;
        attribute branch : Domain;
        attribute sensedV : Real;
        attribute valid : Boolean;
        attribute commanded : Boolean;
        attribute powerGood : Boolean;
        attribute inhibited : Boolean;
        attribute reason : Integer;
    }
    port def HostPort {
        out item request : RailRequest;
        in item report : RailReport;
    }
    interface def PowerLink {
        end controller : HostPort;
        end island : ~HostPort;
        flow ask from controller.request to island.request;
        flow reply from island.report to controller.report;
    }
    part def BankSupervisor {
        port localHost : ~HostPort;
        ref part source : Pack;
        attribute processor : String = "PS1 STM32U575RIT6Q, two flash banks, independent SPI nonvolatile journal";
        attribute hardware : String = "TPS62177, TPS3808G01, TPS3431. Hard-wired local isolation and downstream reset-dominant drive inhibit required.";
        doc /* BQ76922 owns independent cell protection. PS1 observes the
         * local pack only and sequences supply. No mission or propulsion
         * authority. The physical service selector arbitrates shared loads.
         * The host can remove companion power without PS1 software consent. */
    }
    part def BenchSettings {
        attribute cellTripV : Real = 2.90;
        attribute cellReleaseV : Real = 3.10;
        attribute senseV : Real = 0.405;
        attribute topKOhm : Real = 267;
        attribute bottomKOhm : Real = 10;
        attribute busTripV : Real = senseV*(1+topKOhm/bottomKOhm);
        attribute busReleaseV : Real = 12.40;
        attribute continuousLoadedS : Real = 5;
        attribute attemptLimit : Integer = 3;
        attribute pollMs : Integer = 100;
        attribute maximumAgeMs : Integer = 300;
        attribute watchdogMinimumMs : Integer = 1360;
        attribute watchdogMaximumMs : Integer = 1840;
        attribute baud : Integer = 115200;
        attribute standbyInputW : Real = 0.020;
        attribute physicallyQualified : Boolean = false;
        doc /* Fault injection stimuli on a current-limited pack emulator only.
         * No BMS settings, mission defaults or endurance credit. Apply
         * SupplyQualified to the protected input before dependent rails.
         * Individual point-of-load limits require regulator and load tests.
         * Standby target includes supervisor, always-on conversion, journal
         * and interface leakage. Measure at the bank, excluding upstream BMS. */
    }
    part bench : BenchSettings;
    calc def AcceptRequest {
        in validFrame : Boolean;
        in localOwner : Boolean;
        in epochMatches : Boolean;
        in outstandingChallenge : Boolean;
        in strictlyNew : Boolean;
        in elapsedMs : Integer;
        in maximumMs : Integer;
        return accepted : Boolean = validFrame and localOwner and epochMatches and
            outstandingChallenge and strictlyNew and elapsedMs >= 0 and elapsedMs < maximumMs;
        doc /* Time from local challenge emission to validated frame completion.
         * Issuing a new challenge replaces the previous one. Only acceptance
         * renews the lease. Silence expires it without clearing a safety latch. */
    }
    calc def DriveEligible {
        in hardwareHealthy : Boolean;
        in localRunLoop : Boolean;
        in tripLatchClear : Boolean;
        in supplyQualified : Boolean;
        in commissioned : Boolean;
        in liveHost : Boolean;
        in exclusiveOwner : Boolean;
        in actuatorReady : Boolean;
        in freshMotionPermission : Boolean;
        in serviceOrUpdate : Boolean;
        return eligible : Boolean = hardwareHealthy and localRunLoop and
            tripLatchClear and supplyQualified and commissioned and liveHost and
            exclusiveOwner and actuatorReady and freshMotionPermission and not serviceOrUpdate;
        doc /* Necessary gate only. Local motor isolation drops power directly
         * and remains latched until deliberate local reset. No UART message
         * or watchdog recovery closes it. A brownout discards previous enable. */
    }
    calc def GrantSharedFeed {
        in eligibleBank : Boolean;
        in soleSelection : Boolean;
        in previousFeedOpen : Boolean;
        in reverseBlocked : Boolean;
        in breakProved : Boolean;
        in selectorHealthy : Boolean;
        return grant : Boolean = eligibleBank and soleSelection and previousFeedOpen
            and reverseBlocked and breakProved and selectorHealthy;
        doc /* Transition guard at the one IC-01 selector only. Require positive
         * off feedback and dead time before closing the new path. Ambiguous
         * selection opens both. Never parallel sources or switch on timeout. */
    }
    dependency readiness from DriveEligible to BlueDogConfigurationInstalledStorage::OperationPermitted;
    dependency hysteresis from BankSupervisor to BlueDogConfigurationInstalledStorage::SupplyQualified;
    dependency isolation from BankSupervisor to BlueDogConfigurationInstalledStorage::ExchangePermitted;
    dependency driveTest from BlueDogVerificationRequirements::LowEnergyRecoveryVerification to DriveEligible;
    dependency bankTest from BlueDogVerificationRequirements::ServiceabilityVerification to BankSupervisor;
    dependency transferTest from BlueDogVerificationRequirements::LowEnergyRecoveryVerification to GrantSharedFeed;
    dependency updateTest from BlueDogVerificationRequirements::InstalledFirmwareVerification to BankSupervisor;
}