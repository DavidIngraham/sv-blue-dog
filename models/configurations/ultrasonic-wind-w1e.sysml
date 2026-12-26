package BlueDogConfigurationUltrasonicWindW1E {
    private import ScalarValues::*;
    private alias prior for BlueDogConfigurationUltrasonicWindW1C::candidate;
    part compact {
        doc /* Rev E fit and sourcing trial for the Rev D concurrent circuit.
         * A,C,B,D clockwise. Four adjacent paths and one hollow center tube.
         * The directivity is a full width. A clear trial corridor does not
         * establish coupling, timing accuracy or environmental qualification. */
        attribute headDiameterM : Real = 0.043;
        attribute pcbDiameterM : Real = 0.040;
        attribute mountingCircleM : Real = 0.030;
        attribute gapM : Real = 0.029;
        attribute reflectorDiameterM : Real = 0.042;
        attribute tubeDiameterM : Real = 0.003;
        attribute boreM : Real = 0.0022;
        attribute canDiameterM : Real = 0.010;
        attribute canHeightM : Real = 0.007;
        attribute seatRadialM : Real = 0.00065;
        attribute narrowFullWidthDeg : Real = 45;
        attribute nominalFullWidthDeg : Real = 60;
        attribute broadFullWidthDeg : Real = 75;
        attribute capacitanceF : Real = 0.000000002;
        attribute element : String = "MSW-A1040H07TR";
        attribute alternative : String = "CUSA-TR60-02-2000-TH67";
        attribute buffer : String = "SN74AHCT126PWR";
        attribute busResistorOhm : Real = 330;
        attribute postAllowanceM : Real = prior.beamRadiusAllowanceM;
        attribute toleranceM : Real = prior.assemblyToleranceM;
        attribute minimumBuy : Integer = 50;
        attribute listingUsd : Real = 1.50;
        attribute distributor20Usd : Real = 6.69;
        attribute distributor40Usd : Real = 6.35;
        attribute pcbImportFraction : Real = 0.35;
        attribute elementImportScenario : Real = 0.35;
        attribute distributorImportScenario : Real = 0.20;
        attribute freightScenarioUsd : Real = 40;
        metadata rationale : ModelingMetadata::Rationale {
            text = "Screen two 40 kHz IP67 combinations. Evaluate 5 and 10 heads, charge the minimum order in full. Element import and combined freight are stress assumptions. Require physical checks of tube strength, lead fit, scattering, wet response and 1 Hz energy. Supplier and duty basis in projects/vessel/sensors/wind/analysis/layout.";
        }
    }
}
