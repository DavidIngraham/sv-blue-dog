package BlueDogScienceHull {
    private import ScalarValues::*;
    part def Parent {
        doc /* H1 is an SC-01 sail study, in metres, kilograms and seconds.
         * Origin at mid-length on construction plane, x forward, y port, z up.
         * Depth to keel shoulder. Span below shoulder. Sweep from vertical
         * between shoulder and toe, with a straight aft edge. Surface is
         * finished outside glass. Round plan sections converge on a flat sole.
         * Bench access from deck to a reserved box inside the fixed fairing.
         * No approved offsets, laminate, speed, stability or fit evidence. */
        attribute length : Real = 1.32;
        attribute beam : Real = 0.38;
        attribute deck : Real = 0.125;
        attribute depth : Real = 0.105;
        attribute span : Real = 0.36;
        attribute aft : Real = -0.255;
        attribute rootChord : Real = 0.535;
        attribute rootWidth : Real = 0.118;
        attribute toeWidth : Real = 0.068;
        attribute sweepDeg : Real = 36;
        attribute labX : Real = -0.055;
        attribute labBottom : Real = -0.165;
        attribute labLength : Real = 0.155;
        attribute labWidth : Real = 0.064;
        attribute clearance : Real = 0.006;
        attribute waterDensity : Real = 1000;
        attribute ballastDensity : Real = 7800;
        attribute ballastKg : Real = 8;
        attribute ballastHeight : Real = 0.095;
        attribute skinKgM2 : Real = 2.4;
        attribute structureKg : Real = BlueDogChassis::allowance.installedKg;
        attribute rigKg : Real = 1.25;
        attribute rigZ : Real = 0.65;
        attribute labZ : Real = -0.065;
        attribute machineryZ : Real = 0.015;
        attribute machineryTravel : Real = 0.35;
        attribute sail : Real = 0.40;
        attribute aspect : Real = 3.6;
        attribute mast : Real = 0.105;
        attribute rudder : Real = 0.022;
        attribute rudderSpan : Real = 0.20;
        attribute arm : Real = 0.52;
        attribute beamStep : Real = 0.025;
        attribute spanStep : Real = 0.04;
        attribute sweepStepDeg : Real = 4;
        doc /* Screening allowances. Total includes the SC-01 sail subtotal once.
         * Installed lab is separated from the rest of that subtotal. Trim by
         * solving the required centroid of the remaining equipment. C1 resolves
         * the two drives at their axes and other structure at midships.
         * Uniform skin includes deck, PET-G and glass. Dense ballast occupies a
         * fraction of the lower keel. Use the three steps for a local grid.
         * Rudder and wing are trial force surfaces, outside the loft. */
    }
    part study {
        ref part parent = BlueDogScience::vessel.hull;
        attribute equipmentKg : Real = BlueDogScienceBudget::sail.subtotalKg - labKg;
        attribute labKg : Real = BlueDogScienceBudget::inputs.instrumentKg;
        attribute usableWh : Real = BlueDogScienceBudget::sail.usableWh;
        attribute reserveWh : Real = usableWh - BlueDogScienceBudget::sail.deployableWh;
        attribute averageW : Real = BlueDogScienceBudget::sail.dailyWh / 24;
    }
    dependency loading from study to BlueDogScienceBudget::sail;
}
