package BlueDogRfScreen {
    private import ScalarValues::*;
    private alias fit for BlueDogAisConfiguration::dualReceiver;
    private alias study for BlueDogAisConfiguration::primaryStudy;
    private alias watch for BlueDogAnalysisAis::continuousWatch;
    private alias hull for BlueDogConfigurationIC01::design;
    part revisionA {
        doc /* Dual Si4362 benchmark only. Input 6 is the remaining chain allowance if fitted instead of N1. No qualification or
         * change to the installed budget. Unmeasured values are explicit
         * sensitivity axes. Lengths describe electrical scale, not antenna fit. */
        ref part receiver = fit;
        attribute inputs : Real [10] ordered nonunique =
            (fit.channelMHz#(1), fit.channelMHz#(2), study.studyLogicV,
             watch.pairW, watch.selectedRailW, watch.selectedRailW - watch.pairW, study.efficiency,
             RealFunctions::sqrt(hull.sail_m2 * hull.sail_AR), fit.radioCount, watch.selectedWhPerDay);
        attribute conditions : Real [16] ordered nonunique =
            (536, 0.98, 0.2, 50, 500, 6, 9600, 12, 15, 2, 3.5, 0.01, 4, 0.5, 1.5, 1);
        comment ordering /* Parallel differential ohms, pF at 169 MHz from AN643.
         * ESD pF, inductor Q, capacitor Q, receiver NF dB, AIS bit/s, required
         * Eb/N0 dB, amplifier gain dB, NF dB, mA, compact radiation efficiency,
         * VSWR, mast radiation efficiency, VSWR, common feed dB.
         * Only the impedance proxy and bit rate are reference data. */
    }
}
