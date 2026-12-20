package BlueDogGorgeWaves {
    private import ScalarValues::*;

    part regionalForcing {
        doc /* Virtual exposure at six SC-01 departures. Use the declared
         * station episodes with hourly winds ending at their nominal UTC.
         * The incoming band develops west of Spring Creek Hatchery and travels
         * through the charted river. The external Hatchery simulator supplies
         * mature spectral targets, not observed wave heights or launch limits.
         * Imported winds, directional overlap, chart depth bands and uniform
         * flow are trial assumptions. No chart update, survey or release. */
        attribute configurationId : String = BlueDogScienceHull::gorgeCandidate.configurationId;
        attribute manifest : String = BlueDogScience::bridgeToLyle.sourceManifest;
        attribute gravity : Real = BlueDogScienceHull::structuralScreen.gravity;
        attribute stationHours : Integer = 10;
        attribute eastCurrentMps : Real = -0.18;
        attribute sourceLatitudeDeg : Real = 45.72271684969672;
        attribute sourceLongitudeDeg : Real = -121.55808258057;
        attribute breezeHistory : String = "Gorge breeze";
        attribute blowHistory : String = "Gorge blow";
        attribute breezeReference : String = "Hatchery marginal";
        attribute blowReference : String = "Hatchery classic";

        doc /* Dry calm and Light share a lighter local wind over the breeze
         * history. Impose both significant heights at the receiver in metres.
         * Light dry changes rain alone. */
        attribute lightWindMps : Real = 3;
        attribute dryLocalM : Real = 0.03;
        attribute dryIncomingM : Real = 0.02;
        attribute lightLocalM : Real = 0.08;
        attribute lightIncomingM : Real = 0.05;

        doc /* Gorge retains the breeze history with a specified local height
         * and an exposed incoming height before shelter. Swell combines local
         * wind growth with the imposed blow reference period at the source.
         * Neither uses the high-wave stress amplitudes. */
        attribute gorgeLocalM : Real = 0.12;
        attribute gorgeExposedM : Real = 0.21;
        attribute swellWindMps : Real = 10;
        attribute swellExposedM : Real = 0.50;
    }
    dependency chart from regionalForcing to BlueDogScience::bridgeToLyle;
    dependency forcing from regionalForcing to BlueDogScienceHull::gorgeTrial;
    dependency fit from regionalForcing to BlueDogScienceHull::gorgeCandidate;
}
