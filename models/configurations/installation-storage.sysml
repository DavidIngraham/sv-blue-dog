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
