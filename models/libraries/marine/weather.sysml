package MarineWeatherCalculations {
    private import ScalarValues::*;
    calc def TwoRegimeCoverage {
        in eastProbability : Real;
        in westPass : Boolean;
        in eastPass : Boolean;
        return coverage : Real;
        (1-eastProbability)*(if westPass ? 1 else 0) + eastProbability*(if eastPass ? 1 else 0)
    }
    calc def ConditionalPassageHours {
        in eastProbability : Real;
        in westPass : Boolean;
        in eastPass : Boolean;
        in westHours : Real;
        in eastHours : Real;
        attribute coverage : Real = TwoRegimeCoverage(eastProbability,westPass,eastPass);
        return hours : Real;
        if coverage > 0 ? ((1-eastProbability)*(if westPass ? westHours else 0) + eastProbability*(if eastPass ? eastHours else 0))/coverage else 0
    }
    doc /* Arithmetic for two mutually exclusive full-passage regime hypotheses.
     * Caller must validate 0<=p<=1, finite nonnegative times for passing cases,
     * and report coverage=0 as no conditional time (not a zero-hour passage).
     * Station hourly direction fractions are not full-passage probabilities.
     * Coverage is a route-screen sensitivity, not system reliability. */
    attribute windClassNames : ScalarValues::String [5] ordered = ("unknown","light","east","west","other") {
        doc /* Labels in the native observation classifier result order. These are climatology bins, not sailing limits or launch permissions.*/
    }
    calc def ClassifyWindObservation {
        doc /* ISD-style observation classification. x order: speed in m/s, meteorological FROM direction in degrees, light threshold in m/s, east low/high degrees, west low/high degrees. Negative speed is missing. Light wind is classified before missing direction. Endpoints are inclusive. The integer category indexes windClassNames; no mission feasibility is implied.*/
        in attribute x : ScalarValues::Real [7] ordered nonunique;
        attribute category : ScalarValues::Integer = if x#(1) < 0 ? 1 else if x#(1) < x#(3) ? 2 else if x#(2) < 0 or x#(2) > 360 ? 1 else if x#(2) >= x#(4) and x#(2) <= x#(5) ? 3 else if x#(2) >= x#(6) and x#(2) <= x#(7) ? 4 else 5;
        return result : ScalarValues::Integer [1] ordered = (category);
    }
    calc def WindObservationClass {
        doc /* Return the native climatology label; shares classification with the compiled archive adapter.*/
        in attribute x : ScalarValues::Real [7] ordered nonunique;
        return label : ScalarValues::String = windClassNames#(ClassifyWindObservation(x)#(1));
    }
    calc def WindObservationClassCode {
        doc /* Numerical export boundary for repeated archive classification. The real-valued code preserves the native integer category exactly; this wrapper adds no classification policy.*/
        in attribute x : ScalarValues::Real [7] ordered nonunique;
        attribute categoryCode : ScalarValues::Real = ClassifyWindObservation(x)#(1);
        return result : ScalarValues::Real = categoryCode;
    }
}
