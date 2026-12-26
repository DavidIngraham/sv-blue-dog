package BlueDogConfigurationWindEquipment {
    private import ScalarValues::*;
    private import OOSEM::hardware;
    #hardware part def Installation {
        attribute product : String;
        attribute dataInterface : String;
        attribute sensorMassKg : Real;
        attribute installationAllowanceKg : Real;
        attribute installedMassKg : Real = sensorMassKg + installationAllowanceKg;
        attribute sensorSupplyW : Real;
        attribute interfaceAllowanceW : Real;
        attribute conversionEfficiency : Real;
        attribute powerMargin : Real;
        attribute busPowerW : Real = (sensorSupplyW + interfaceAllowanceW) * powerMargin / conversionEfficiency;
        attribute internalBatteryRuntimeHours : Real;
        attribute xFraction : Real;
        attribute aboveDeckM : Real;
        attribute evidenceAccepted : Boolean = false;
    }
    part comparison : Installation {
        attribute :>> product = "Calypso ULP Wired Mini, 45 m/s UART variant";
        attribute :>> dataInterface = "UART 38400 baud, 1 Hz, 5 V vessel supply";
        attribute :>> sensorMassKg = 0.078;
        attribute :>> installationAllowanceKg = 0.072;
        attribute :>> sensorSupplyW = 5 * 0.00015;
        attribute :>> interfaceAllowanceW = 0.05;
        attribute :>> conversionEfficiency = 0.9;
        attribute :>> powerMargin = 1.25;
        attribute :>> internalBatteryRuntimeHours = 0;
        attribute :>> xFraction = 0;
        attribute :>> aboveDeckM = 0.3;
        metadata rationale : ModelingMetadata::Rationale { text = "Wired Calypso comparison for the wind-head trade. The ULP Wired Mini data sheet lists 78 g, 43 by 47 mm, 3.3–5 V, UART, and 0.15 mA at 5 V/38400 baud/1 Hz: https://www.calypsoinstruments.com/web/content/62187?download=true . Select the 45 m/s variant to cover more than the 25 m/s version. The 72 g cable/mount/interface allocation, 50 mW interface draw, 90 percent conversion and 25 percent power margin are project allowances. The generic 2.5 kg equipment and 4.5 W electronics allocations exclude this separately budgeted installation."; }
        metadata issue : ModelingMetadata::Issue { text = "Confirm currently orderable SKU and peak/startup power; 1 Hz data-sheet consumption is not a measured worst case. Qualify weather exposure, immersion and installed-flow errors. Centerline mounting 0.3 m above deck is a mass-centroid placeholder; finalize unobstructed siting and cable layout. Sensor displaced volume and windage remain outside the current geometry model."; }
    }
}
