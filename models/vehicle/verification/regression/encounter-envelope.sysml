package BlueDogRegressionEncounterEnvelope {
    private import BlueDogRegression::*;
    analysis def ReferenceEncounter :> BlueDogAnalysisEncounterEnvelope::Envelope {
        metadata intendedUse : IntendedUse;
        subject :>> encounter default = BlueDogAnalysisEncounterEnvelope::study;
        in attribute :>> ownEastMps default = 3;
        in attribute :>> ownNorthMps default = 0;
        in attribute :>> targetEastMps default = -15;
        in attribute :>> targetNorthMps default = 0;
        in attribute :>> acquisitionS default = 5;
        in attribute :>> deliveryS default = 1;
        in attribute :>> occupiedS default = 0;
        in attribute :>> occupiedAtDelivery default = true;
        in attribute :>> assessmentPhaseS default = 1;
        in attribute :>> commandS default = 2;
        in attribute :>> avoidanceS default = 15;
        in attribute :>> contingencyS default = 15;
        in attribute :>> separationM default = 30;
        in attribute :>> positionAllowanceM default = 10;
        in attribute :>> motionBoundAvailable default = true;
        in attribute :>> observationBoundAvailable default = true;
        in attribute :>> appliesTrafficRequirement default = true;
    }
}
