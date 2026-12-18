package BlueDogScienceSolar {
    private import ScalarValues::*;
    private import BlueDogScience::*;
    doc /* SC-01 H1 optional photovoltaic study. Compare battery, deck,
     * wing and both on one protected sail schedule. No generation credit
     * for launch, propulsion, retrieval or an installed load. */
    part trial {
        ref part parent = vessel.hull;
        ref part budget = BlueDogScienceBudget::sail;
        ref part duty = BlueDogScienceBudget::inputs;
        attribute minimumDailyWh : Real = -budget.marginWh / duty.days;
        attribute assistMinimumDailyWh : Real = -BlueDogScienceBudget::hybrid.marginWh / duty.days;
        doc /* Two equal horizontal lanes in m. Split each length into
         * one, two or four equal modules with independent parallel leads.
         * One centered spanwise laminate per wing face clear of the pivot.
         * Blank intervals for seams and inactive cells enter via efficiency.
         * Tube envelope as conservative circular above-deck obstruction. */
        attribute deckLength : Real = 0.60;
        attribute deckWidth : Real = 0.09;
        attribute deckCenterX : Real = -0.10;
        attribute innerY : Real = 0.055;
        attribute shaftRadius : Real = vessel.chassis.tubeRadius;
        attribute thicknessRatio : Real = vessel.chassis.wingThicknessRatio;
        attribute faceSpan : Real = 1.0;
        attribute faceWidth : Real = 0.10;
        attribute axisGap : Real = 0.04;
        attribute pivot : Real = BlueDogScienceHull::steeringTrial.pivot;
        doc /* Assumed gross-area module efficiency, aggregate derating
         * for temperature, fouling and leads, conversion to stored Wh,
         * additional wing transfer, net charge limit in W and incremental
         * controller loads in W. No component or pack ratings implied. */
        attribute efficiency : Real = 0.20;
        attribute derating : Real = 0.85;
        attribute conversion : Real = 0.90;
        attribute rotary : Real = 0.95;
        attribute limitW : Real = 20;
        attribute awakeW : Real = 0.040;
        attribute channelW : Real = 0.020;
        attribute sleepW : Real = 0.005;
        attribute laminateKgM2 : Real = 2;
        attribute supportKg : Real = 0.20;
        attribute cells : Integer = 12;
        attribute bypassGroups : Integer = 3;
        attribute bypassCellLoss : Real = 0.6;
        doc /* Wind-relative heading and chord offsets in degrees.
         * Site proxy only. No course completion or heel distribution inferred.
         * Change resource, pointing and losses separately before downselection. */
        attribute headingDeg : Real = 60;
        attribute trimDeg : Real = 35;
        attribute lossFactor : Real = 0.75;
        attribute extraW : Real = 0.25;
    }
    dependency scope from trial to options::solar;
    dependency reserve from trial to BlueDogScienceRequirements::protectedReturn;
    part chargerCandidate {
        part deckInputs;
        part wingInputs;
        part tracking;
        part chargeControl;
        doc /* Compare equal-voltage isolated parallel strings per tracker.
         * Proposed removable charger board. PD1 retains load protection,
         * VC1 receives status. Verify reverse isolation, temperature, pack
         * limits, interrupted rotary contacts and loss of telemetry. */
    }
    dependency integration from chargerCandidate to vessel::core::pd1;
    dependency reporting from chargerCandidate to vessel::core::vc1;
    dependency wingTransfer from chargerCandidate::wingInputs to vessel::rotatingMast;
}
