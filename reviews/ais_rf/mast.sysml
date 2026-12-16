package BlueDogMastAntennaStudy {
    private import ScalarValues::*;
    part mastCoupons {
        ref part baseline = BlueDogRfScreen::revisionA;
        doc /* Proposed prototype envelopes, not available mast dimensions.
         * The driven element and counterpoise are thin-wire surrogates.
         * No change to the selected receiver, vessel geometry or mass. */
        attribute straight : Real [10] ordered nonunique =
            (445,445,400,180,270,160,140,140,50,130);
        comment ordering /* Active and return extents in mm by pair.
         * Study allowances: add 10 mm at each end to obtain carrier length. */
        attribute parameters : Real [12] ordered nonunique =
            (24,0.8,1.85,0.5,58e6,45,500,20,60,900,0.2,10);
        comment units /* Carrier width and thickness mm, laminate g/cm3, equivalent
         * copper radius mm, conductivity S/m, L and C quality factors, two
         * conductor offsets and conductor span mm, transition dB, end margin mm. */
    }
}
