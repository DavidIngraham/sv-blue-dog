package BlueDogFairing {
    private import ScalarValues::*;
    doc /* F1 port-side wet instrument and a fixed keel. All dimensions in
     * metres, x forward, y port, z up. Trial attachment sizes are geometry
     * probes. No joint allowables or accepted load cases. */
    part def Installation {
        part closedCup;
        part perimeterFrame;
        part floorTies;
        part hardPoints;
        part sealedHeader;
        part witnessBlank;
        attribute centreX : Real = BlueDogScience::vessel.hull.labX;
        attribute centreZ : Real = -0.109;
        attribute seatY : Real = 0.044;
        attribute length : Real = 0.136;
        attribute height : Real = 0.044;
        attribute reveal : Real = 0.0004;
        attribute surroundLength : Real = 0.166;
        attribute surroundHeight : Real = 0.064;
        attribute backing : Real = 0.002;
        attribute socketLength : Real = 0.104;
        attribute socketHeight : Real = 0.026;
        attribute socketDepth : Real = 0.052;
        attribute wall : Real = 0.0025;
        attribute shoeLength : Real = 0.100;
        attribute shoeHeight : Real = 0.022;
        attribute shoeDepth : Real = 0.042;
        attribute tieWidth : Real = 0.012;
        attribute tieGauge : Real = 0.003;
        attribute pitchX : Real = 0.120;
        attribute pitchZ : Real = 0.028;
        attribute bossWidth : Real = 0.010;
        attribute bossHeight : Real = 0.040;
        attribute bossDepth : Real = 0.014;
        attribute pilot : Real = 0.0046;
        attribute bore : Real = 0.0034;
        attribute screw : Real = 0.003;
        attribute reach : Real = 0.016;
        attribute head : Real = 0.006;
        attribute headHeight : Real = 0.002;
        attribute recess : Real = 0.007;
        attribute land : Real = 0.004;
        attribute blindDepth : Real = 0.013;
        attribute headerDiameter : Real = 0.010;
        attribute headerLength : Real = 0.016;
        attribute opticSide : Real = 0.014;
        attribute withdrawal : Real = 0.100;
        doc /* Outboard +y removal at the bench. Match the wetted surface
         * to H1. The fixed rim, cup and potted cable header close the hull
         * even with the module out. Seal the lab itself and isolate its wet
         * back pocket from the main bay. No dry-volume credit for the pocket.
         * Return continuous glass around the opening into the two C1 floors.
         * Keep the opposite side, nose, heel, ballast restraints and lid intact.
         * No ballast, grounding or hull girder load through removable parts.
         * Four recessed fasteners into blind seats are the working trial.
         * Restore the contour over head wells and verify seam drag and weed.
         * A blank closes the profile but never earns an observation. */
    }
    part comparison {
        attribute gravity : Real = 9.81;
        attribute transverseFactor : Real = 3.0;
        attribute pullN : Real = 100;
        attribute offset : Real = 0.010;
        attribute rootCouple : Real = 0.080;
        attribute headMassProbe : Real = 0.20;
        doc /* Trial kg at the window offset, taken from the lab budget
         * rather than added to it. A separate heel sensitivity only. */
        doc /* Sensitivity inputs only. Transverse acceleration in g at
         * the ballast centroid. Independent outward pull on the fairing
         * offset upward from its centre. Rigid plate, identical fastener
         * stiffness, no preload, no prying. Do not combine into a rating. */
    }
    part alternatives {
        part fourScrews;
        part sixScrews;
        part screwsAndPins;
        part separableKeel;
        doc /* Compare clamp count and access with the same port aperture.
         * Two shear pins in place of the upper screws cannot resist pull.
         * A removable whole keel is a separate transport option that would
         * need a closed root socket, independent ballast retention and a
         * verified assembled weed path. See BlueDogKeels for the split trial. */
    }
    calc def FitForService {
        in hullClosed : Boolean;
        in headerDry : Boolean;
        in retentionProved : Boolean;
        in geometryChecked : Boolean;
        in moduleSealed : Boolean;
        in functionalHead : Boolean;
        return ready : Boolean = hullClosed and headerDry and retentionProved
            and geometryChecked and moduleSealed and functionalHead;
        doc /* Feed retainedAndSealed for commissioning. Unknown is false.
         * Check the bare recess independently, then the installed lab.
         * Reset on withdrawal, impact, loss of retention or failed leak test. */
    }
    dependency service from BlueDogScience::vessel::labCarrier::fairing to BlueDogScienceRequirements::labExchange;
    dependency smooth from BlueDogScience::vessel::labCarrier::fairing to BlueDogScienceRequirements::weedShedding;
    dependency isolation from BlueDogScience::vessel::labCarrier::fairing::closedCup to BlueDogScienceRequirements::passiveFlotation;
    dependency loadRoute from BlueDogScience::vessel::labCarrier::fairing::floorTies to BlueDogScience::vessel::chassis::transverseFrames;
    dependency commissioning from FitForService to BlueDogWetLabs::Commissionable;
}
