package BlueDogRegressionWeatherObservations {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Independent model-validation scenarios. Synthetic observations and reference expectations do not qualify a vessel or accept physical evidence.*/
    analysis Inputs {
        doc /* Synthetic ISD-Lite observations shared by native cases and archive transport checks; speed is in tenths of m/s only at this file-format boundary.*/
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute caseNames : String [14] ordered nonunique = ("west","east","north","lightUnknownDirection","missingDirection","missingSpeed","eastLower","westLower","eastUpper","westUpper","outsideEast","outsideWest","invalidDirection","justBelowLightThreshold");
        out attribute directionDegrees : Real [14] ordered nonunique = (270,90,360,-9999,-9999,90,45,225,135,315,136,316,361,90);
        out attribute speedTenthsMps : Real [14] ordered nonunique = (50,50,50,10,50,-9999,20,20,20,20,20,20,50,19);
    }
}
