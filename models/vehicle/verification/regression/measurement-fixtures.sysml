package BlueDogRegressionMeasurementFixtures {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Independent model-validation scenarios. Synthetic observations and reference expectations do not qualify a vessel or accept physical evidence.*/
    analysis nominal {
        subject installation = BlueDogRegressionMeasurementTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute powerSeconds : Real [*] ordered nonunique = (0,10,20);
        out attribute voltageV : Real [*] ordered nonunique = (5,5,5);
        out attribute currentA : Real [*] ordered nonunique = (1,3,1);
        out attribute frameSeconds : Real [*] ordered nonunique = (0,5,10);
        out attribute targetPresent : Boolean [*] ordered nonunique = (true,true,true);
        out attribute detected : Boolean [*] ordered nonunique = (true,false,true);
        out attribute decisionSeconds : Real [*] ordered nonunique = (2,13);
        out attribute meta_installationId : String = "synthetic";
        out attribute meta_pipelineRevision : String = "test";
        out attribute meta_conditions : String = "fixture";
        out attribute meta_clockBasis : String = "shared";
        out attribute meta_instrument : String = "fixture";
        out attribute meta_operator : String = "test";
        out attribute meta_measuredOn : String = "2026-10-15";
        out attribute meta_measurementBoundary : String = "regulated-bus";
        out attribute meta_evidenceType : String = "synthetic-test";
        out attribute meta_replacementScope : String = "declared fixture functions";
        out attribute meta_replacedBaseElectronicsW : Real = 4.5;
    }
    analysis excessReplacement {
        subject installation = BlueDogRegressionMeasurementTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute powerSeconds : Real [*] ordered nonunique = BlueDogRegressionMeasurementFixtures::nominal.powerSeconds;
        out attribute voltageV : Real [*] ordered nonunique = BlueDogRegressionMeasurementFixtures::nominal.voltageV;
        out attribute currentA : Real [*] ordered nonunique = BlueDogRegressionMeasurementFixtures::nominal.currentA;
        out attribute frameSeconds : Real [*] ordered nonunique = BlueDogRegressionMeasurementFixtures::nominal.frameSeconds;
        out attribute targetPresent : Boolean [*] ordered nonunique = BlueDogRegressionMeasurementFixtures::nominal.targetPresent;
        out attribute detected : Boolean [*] ordered nonunique = BlueDogRegressionMeasurementFixtures::nominal.detected;
        out attribute decisionSeconds : Real [*] ordered nonunique = BlueDogRegressionMeasurementFixtures::nominal.decisionSeconds;
        out attribute meta_installationId : String = BlueDogRegressionMeasurementFixtures::nominal.meta_installationId;
        out attribute meta_pipelineRevision : String = BlueDogRegressionMeasurementFixtures::nominal.meta_pipelineRevision;
        out attribute meta_conditions : String = BlueDogRegressionMeasurementFixtures::nominal.meta_conditions;
        out attribute meta_clockBasis : String = BlueDogRegressionMeasurementFixtures::nominal.meta_clockBasis;
        out attribute meta_instrument : String = BlueDogRegressionMeasurementFixtures::nominal.meta_instrument;
        out attribute meta_operator : String = BlueDogRegressionMeasurementFixtures::nominal.meta_operator;
        out attribute meta_measuredOn : String = BlueDogRegressionMeasurementFixtures::nominal.meta_measuredOn;
        out attribute meta_measurementBoundary : String = BlueDogRegressionMeasurementFixtures::nominal.meta_measurementBoundary;
        out attribute meta_evidenceType : String = BlueDogRegressionMeasurementFixtures::nominal.meta_evidenceType;
        out attribute meta_replacementScope : String = BlueDogRegressionMeasurementFixtures::nominal.meta_replacementScope;
        out attribute meta_replacedBaseElectronicsW : Real = 5;
    }
    analysis noDetection {
        subject installation = BlueDogRegressionMeasurementTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute powerSeconds : Real [*] ordered nonunique = BlueDogRegressionMeasurementFixtures::nominal.powerSeconds;
        out attribute voltageV : Real [*] ordered nonunique = BlueDogRegressionMeasurementFixtures::nominal.voltageV;
        out attribute currentA : Real [*] ordered nonunique = BlueDogRegressionMeasurementFixtures::nominal.currentA;
        out attribute frameSeconds : Real [*] ordered nonunique = BlueDogRegressionMeasurementFixtures::nominal.frameSeconds;
        out attribute targetPresent : Boolean [*] ordered nonunique = BlueDogRegressionMeasurementFixtures::nominal.targetPresent;
        out attribute detected : Boolean [*] ordered nonunique = (false,false,false);
        out attribute decisionSeconds : Real [*] ordered nonunique = ();
        out attribute meta_installationId : String = BlueDogRegressionMeasurementFixtures::nominal.meta_installationId;
        out attribute meta_pipelineRevision : String = BlueDogRegressionMeasurementFixtures::nominal.meta_pipelineRevision;
        out attribute meta_conditions : String = BlueDogRegressionMeasurementFixtures::nominal.meta_conditions;
        out attribute meta_clockBasis : String = BlueDogRegressionMeasurementFixtures::nominal.meta_clockBasis;
        out attribute meta_instrument : String = BlueDogRegressionMeasurementFixtures::nominal.meta_instrument;
        out attribute meta_operator : String = BlueDogRegressionMeasurementFixtures::nominal.meta_operator;
        out attribute meta_measuredOn : String = BlueDogRegressionMeasurementFixtures::nominal.meta_measuredOn;
        out attribute meta_measurementBoundary : String = BlueDogRegressionMeasurementFixtures::nominal.meta_measurementBoundary;
        out attribute meta_evidenceType : String = BlueDogRegressionMeasurementFixtures::nominal.meta_evidenceType;
        out attribute meta_replacementScope : String = BlueDogRegressionMeasurementFixtures::nominal.meta_replacementScope;
        out attribute meta_replacedBaseElectronicsW : Real = BlueDogRegressionMeasurementFixtures::nominal.meta_replacedBaseElectronicsW;
    }
    analysis missingReplacementScope {
        subject installation = BlueDogRegressionMeasurementTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute powerSeconds : Real [*] ordered nonunique = BlueDogRegressionMeasurementFixtures::nominal.powerSeconds;
        out attribute voltageV : Real [*] ordered nonunique = BlueDogRegressionMeasurementFixtures::nominal.voltageV;
        out attribute currentA : Real [*] ordered nonunique = BlueDogRegressionMeasurementFixtures::nominal.currentA;
        out attribute frameSeconds : Real [*] ordered nonunique = BlueDogRegressionMeasurementFixtures::nominal.frameSeconds;
        out attribute targetPresent : Boolean [*] ordered nonunique = BlueDogRegressionMeasurementFixtures::nominal.targetPresent;
        out attribute detected : Boolean [*] ordered nonunique = BlueDogRegressionMeasurementFixtures::nominal.detected;
        out attribute decisionSeconds : Real [*] ordered nonunique = BlueDogRegressionMeasurementFixtures::nominal.decisionSeconds;
        out attribute meta_installationId : String = BlueDogRegressionMeasurementFixtures::nominal.meta_installationId;
        out attribute meta_pipelineRevision : String = BlueDogRegressionMeasurementFixtures::nominal.meta_pipelineRevision;
        out attribute meta_conditions : String = BlueDogRegressionMeasurementFixtures::nominal.meta_conditions;
        out attribute meta_clockBasis : String = BlueDogRegressionMeasurementFixtures::nominal.meta_clockBasis;
        out attribute meta_instrument : String = BlueDogRegressionMeasurementFixtures::nominal.meta_instrument;
        out attribute meta_operator : String = BlueDogRegressionMeasurementFixtures::nominal.meta_operator;
        out attribute meta_measuredOn : String = BlueDogRegressionMeasurementFixtures::nominal.meta_measuredOn;
        out attribute meta_measurementBoundary : String = BlueDogRegressionMeasurementFixtures::nominal.meta_measurementBoundary;
        out attribute meta_evidenceType : String = BlueDogRegressionMeasurementFixtures::nominal.meta_evidenceType;
        out attribute meta_replacementScope : String = "";
        out attribute meta_replacedBaseElectronicsW : Real = BlueDogRegressionMeasurementFixtures::nominal.meta_replacedBaseElectronicsW;
    }
}
