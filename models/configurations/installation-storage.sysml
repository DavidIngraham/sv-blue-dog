package BlueDogConfigurationInstalledStorage {
    private import ScalarValues::*;
    doc /* Selected custom packs using Molicel INR-21700-P45B cells. Manufacturer
     * minimum 4.35 Ah at 3.6 V is used for nameplate sizing; 4.5 Ah typical earns
     * no extra credit. Pack hardware estimates are additional to cells, not an
     * unexplained specific-energy assumption. Usable/departure fractions remain
     * the existing operating policy, not evidence of cold or aged pack capacity. */
    part def Pack {
        attribute series : Real = 4;
        attribute parallelCount : Real;
        attribute cellAh : Real = 4.35;
        attribute cellV : Real = 3.6;
        attribute cellKg : Real = 0.070;
        attribute supportKg : Real;
        attribute cells : Real = series*parallelCount;
        attribute nameplateWh : Real = cells*cellAh*cellV;
        attribute massKg : Real = cells*cellKg+supportKg;
        attribute specificEnergyWhKg : Real = nameplateWh/massKg;
        attribute lowVoltage : Real = series*2.5;
        attribute highVoltage : Real = series*4.2;
        attribute currentLimitA : Real;
        attribute protectedBusPeakW : Real = lowVoltage*currentLimitA;
        attribute hardware : String = "Molicel P45B; custom TI BQ76922 protection/monitor board, back-to-back MOSFETs, branch fuses, disconnect, busbars, cell holders and sealed box";
        attribute source : String = "evidence/sensing/2026-11-29-installation/sources.json";
        attribute physicalEvidenceAccepted : Boolean = false;
        doc /* Current limit is a pack design target requiring fuse, conductor,
         * thermal and interruption coordination. Cell current rating alone does
         * not qualify a pack. No charge while submerged or outside cell limits. */
    }
    enum def ServiceMode {
        enum storage;
        enum isolatedExchange;
        enum chargeOnly;
        enum poweredDiagnostics;
        enum recommission;
        enum operation;
    }
    item def BankObservation {
        attribute bankSerial : String;
        attribute minimumCellV : Real;
        attribute loadedRailV : Real;
        attribute ageS : Real;
        attribute protectionHealthy : Boolean;
        attribute isolationProved : Boolean;
        attribute serviceMode : ServiceMode;
        attribute failedRestarts : Integer;
    }
    calc def ExchangePermitted {
        in betweenAttempts : Boolean;
        in localIsolationHeld : Boolean;
        in motionInhibited : Boolean;
        in allSourcesSeparated : Boolean;
        in boundaryDeenergized : Boolean;
        in freshProof : Boolean;
        return permitted : Boolean = betweenAttempts and localIsolationHeld and
            motionInhibited and allSourcesSeparated and boundaryDeenergized and freshProof;
        doc /* The removable pack remains an energy source. Require physical
         * local isolation and independent proof at the accessible interface.
         * No software command or pack sleep indication establishes isolation. */
    }
    calc def SupplyQualified {
        in previouslyQualified : Boolean;
        in valid : Boolean;
        in protectionHealthy : Boolean;
        in resetOrIsolation : Boolean;
        in stageFailed : Boolean;
        in minimumCellV : Real;
        in railV : Real;
        in cellTripV : Real;
        in cellReleaseV : Real;
        in railTripV : Real;
        in railReleaseV : Real;
        in continuousS : Real;
        in dwellS : Real;
        in loadedProof : Boolean;
        in failedStarts : Integer;
        in attemptLimit : Integer;
        return qualified : Boolean = valid and protectionHealthy and not resetOrIsolation and not stageFailed
            and cellTripV > 0 and cellReleaseV > cellTripV
            and railTripV > 0 and railReleaseV > railTripV
            and dwellS > 0 and continuousS >= 0
            and failedStarts >= 0 and failedStarts < attemptLimit
            and minimumCellV > cellTripV and railV > railTripV
            and (previouslyQualified or (minimumCellV >= cellReleaseV
                and railV >= railReleaseV and continuousS >= dwellS and loadedProof));
        doc /* Apply per bank and dependent load rail. Feed back only the last
         * result for the same pack and stage. Start inhibited on unknown history.
         * Reset the dwell clock on any invalid interval, reset, isolation,
         * trip or excursion below either release limit. Count only continuous
         * time under representative test load. A failed stage drops qualification
         * and increments a persistent counter before retry. Exhaustion locks
         * out automatic restart until inspected local recommissioning. Invalid
         * counter storage inhibits restart. Values require installed evidence.
         * Hardware protection remains independent and takes precedence. */
    }
    calc def OperationPermitted {
        in operationalSelection : Boolean;
        in serviceLatchReleased : Boolean;
        in commissioningPassed : Boolean;
        in supplyQualified : Boolean;
        in existingAuthority : Boolean;
        return permitted : Boolean = operationalSelection and serviceLatchReleased
            and commissioningPassed and supplyQualified and existingAuthority;
        doc /* Storage disconnects discretionary loads. Isolated exchange needs
         * ExchangePermitted. Charge only requires pack protection, permitted
         * temperature, dry conditions and no motion. Powered diagnostics uses
         * a limited service supply with no backfeed or motion. Recommission
         * checks identity, polarity, retention, seals, protection and staged
         * load response after local release. Service selections are local
         * between attempts. Reset cannot cancel service. A normal autonomous
         * brownout does not require local release unless retries are exhausted.
         * Re-evaluate the existing command and reserve policy per load.
         * The result alone never commands motion or authorizes an update. */
    }
    dependency exchangeObjective from ExchangePermitted to BlueDogRequirementsHandling::batteryServiceIsolation;
    dependency supplyObjective from SupplyQualified to BlueDogRequirementsOperation::brownoutRecovery;
    dependency readinessObjective from OperationPermitted to BlueDogRequirementsOperation::activationAuthority;
    dependency primarySupervision from BlueDogControlDeployment::nr01::controller to SupplyQualified;
    dependency independentSupervision from BlueDogArchitecturePhysical::ic01::recoveryController to SupplyQualified;
    dependency sailingSupervision from BlueDogArchitecturePhysical::ic01::primaryController to SupplyQualified;

    part main : Pack {
        attribute :>> parallelCount = 32;
        attribute :>> supportKg = 1.20;
        attribute :>> currentLimitA = 20;
        doc /* Shared NR-01/IC-01 main-pack selection: 4S32P. Support estimate:
         * protection/disconnect/fuses 0.15 kg; holders/busbars/insulation 0.35 kg;
         * sealed box, restraint and cable 0.70 kg. No recovery equipment included.
         * Discrete complete pack replaces both 1450 Wh and fractional NR seed. */
    }
    part recovery : Pack {
        attribute :>> parallelCount = 4;
        attribute :>> supportKg = 0.30;
        attribute :>> currentLimitA = 25;
        doc /* Independent 4S4P pack. Support estimate: protection/fuses 0.08 kg,
         * holders/busbars 0.07 kg, separate sealed box/restraint/cable 0.15 kg.
         * Recovery propulsion and shared emergency services draw from this bank;
         * no main-bank charging or transfer is credited. */
    }
}
