package BlueDogRegressionManeuverProvider {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Independent model-validation scenarios. Synthetic observations and reference expectations do not qualify a vessel or accept physical evidence.*/
    calc def ObservationsAgree {
        return : Boolean = not SequenceFunctions::isEmpty(actualAngles) and not SequenceFunctions::isEmpty(targetSpeeds) and Near(actualAngles#(1),BlueDogRegressionManeuverMissionFixtures::provider.firstActualAngleDeg,1e-9,0) and targetSpeeds->ControlFunctions::forAll { in speed : Real; Near(speed,BlueDogRegressionManeuverMissionFixtures::provider.speedMps,1e-9,0)#(1) } and StringFunctions::Substring(modelScope,1,StringFunctions::Length(BlueDogRegressionManeuverMissionFixtures::provider.scope)) == BlueDogRegressionManeuverMissionFixtures::provider.scope;
        in attribute actualAngles : Real [*] ordered nonunique;
        in attribute targetSpeeds : Real [*] ordered nonunique;
        in attribute modelScope : String;
    }
    analysis def EvaluateProvider {
        subject vessel;
        metadata definitionUse : BlueDogRegression::IntendedUse;
        in attribute actualAngles : Real [*] ordered nonunique;
        in attribute targetSpeeds : Real [*] ordered nonunique;
        in attribute modelScope : String;
        objective expected {
            require constraint { ObservationsAgree(actualAngles,targetSpeeds,modelScope) }
        }
    }
    analysis observedProvider : BlueDogRegressionManeuverProvider::EvaluateProvider {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
    }
}
