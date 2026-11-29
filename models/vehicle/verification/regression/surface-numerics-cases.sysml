package BlueDogRegressionSurfaceNumerics {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* External implementation benchmarks executed through native objectives. Synthetic numerical and observation fixtures do not establish current-vessel feasibility or physical evidence.*/
    analysis uniformFlowParity {
        subject vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic numerical surface comparison: uniformFlowParity. No installed or physical qualification.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        action left : BlueDogRegressionSurfaceNumericsTool::Evaluate {
            in attribute scenario :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::scenario = "BlueDogRegressionSurfaceNumericsFixtures::legacyUniform";
            in attribute expectedModelHash :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::sourceSnapshot = executionSnapshot;
        }
        action right : BlueDogRegressionSurfaceNumericsTool::Evaluate {
            in attribute scenario :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::scenario = "BlueDogRegressionSurfaceNumericsFixtures::stripUniform";
            in attribute expectedModelHash :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::sourceSnapshot = executionSnapshot;
        }
        out attribute leftNames : String [*] ordered nonunique = left.recordNames;
        out attribute leftValues : Real [*] ordered nonunique = left.recordValues;
        out attribute rightNames : String [*] ordered nonunique = right.recordNames;
        out attribute rightValues : Real [*] ordered nonunique = right.recordValues;
        objective expected {
            require constraint { left.executedModelHash == executionModelHash }
            require constraint { right.executedModelHash == executionModelHash }
            require constraint { SequenceFunctions::size(leftNames) > 0 }
            require constraint { SequenceFunctions::size(leftNames) == SequenceFunctions::size(rightNames) }
            require constraint { SequenceFunctions::size(leftValues) == SequenceFunctions::size(rightValues) }
            require constraint { (1..SequenceFunctions::size(leftNames))->ControlFunctions::forAll { in index : Integer; leftNames#(index) == rightNames#(index) and Near(rightValues#(index),leftValues#(index),1e-10,1e-10) } }
        }
    }
    analysis zeroMotionParity {
        subject vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic numerical surface comparison: zeroMotionParity. No installed or physical qualification.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        action left : BlueDogRegressionSurfaceNumericsTool::Evaluate {
            in attribute scenario :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::scenario = "BlueDogRegressionSurfaceNumericsFixtures::steady";
            in attribute expectedModelHash :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::sourceSnapshot = executionSnapshot;
        }
        action right : BlueDogRegressionSurfaceNumericsTool::Evaluate {
            in attribute scenario :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::scenario = "BlueDogRegressionSurfaceNumericsFixtures::zeroMotion";
            in attribute expectedModelHash :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::sourceSnapshot = executionSnapshot;
        }
        out attribute leftNames : String [*] ordered nonunique = left.recordNames;
        out attribute leftValues : Real [*] ordered nonunique = left.recordValues;
        out attribute rightNames : String [*] ordered nonunique = right.recordNames;
        out attribute rightValues : Real [*] ordered nonunique = right.recordValues;
        objective expected {
            require constraint { left.executedModelHash == executionModelHash }
            require constraint { right.executedModelHash == executionModelHash }
            require constraint { SequenceFunctions::size(leftNames) > 0 }
            require constraint { SequenceFunctions::size(leftNames) == SequenceFunctions::size(rightNames) }
            require constraint { SequenceFunctions::size(leftValues) == SequenceFunctions::size(rightValues) }
            require constraint { (1..SequenceFunctions::size(leftNames))->ControlFunctions::forAll { in index : Integer; leftNames#(index) == rightNames#(index) and Near(rightValues#(index),leftValues#(index),1e-12,1e-6) } }
        }
    }
    analysis smallWaveLimit {
        subject vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic numerical surface comparison: smallWaveLimit. No installed or physical qualification.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        action left : BlueDogRegressionSurfaceNumericsTool::Evaluate {
            in attribute scenario :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::scenario = "BlueDogRegressionSurfaceNumericsFixtures::smallWaveSteady";
            in attribute expectedModelHash :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::sourceSnapshot = executionSnapshot;
        }
        action right : BlueDogRegressionSurfaceNumericsTool::Evaluate {
            in attribute scenario :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::scenario = "BlueDogRegressionSurfaceNumericsFixtures::smallWave";
            in attribute expectedModelHash :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::sourceSnapshot = executionSnapshot;
        }
        out attribute leftNames : String [*] ordered nonunique = left.recordNames;
        out attribute leftValues : Real [*] ordered nonunique = left.recordValues;
        out attribute rightNames : String [*] ordered nonunique = right.recordNames;
        out attribute rightValues : Real [*] ordered nonunique = right.recordValues;
        objective expected {
            require constraint { left.executedModelHash == executionModelHash }
            require constraint { right.executedModelHash == executionModelHash }
            require constraint { SequenceFunctions::size(leftNames) > 0 }
            require constraint { SequenceFunctions::size(leftNames) == SequenceFunctions::size(rightNames) }
            require constraint { SequenceFunctions::size(leftValues) == SequenceFunctions::size(rightValues) }
            require constraint { (1..SequenceFunctions::size(leftNames))->ControlFunctions::forAll { in index : Integer; leftNames#(index) == rightNames#(index) and Near(rightValues#(index),leftValues#(index),1e-7,1e-7) } }
        }
    }
    analysis stripRefinement {
        subject vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic numerical surface comparison: stripRefinement. No installed or physical qualification.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        action uniform : BlueDogRegressionSurfaceNumericsTool::Evaluate {
            in attribute scenario :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::scenario = "BlueDogRegressionSurfaceNumericsFixtures::uniformDrive";
            in attribute expectedModelHash :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::sourceSnapshot = executionSnapshot;
        }
        action coarse : BlueDogRegressionSurfaceNumericsTool::Evaluate {
            in attribute scenario :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::scenario = "BlueDogRegressionSurfaceNumericsFixtures::coarseShear";
            in attribute expectedModelHash :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::sourceSnapshot = executionSnapshot;
        }
        action fine : BlueDogRegressionSurfaceNumericsTool::Evaluate {
            in attribute scenario :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::scenario = "BlueDogRegressionSurfaceNumericsFixtures::fineShear";
            in attribute expectedModelHash :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::sourceSnapshot = executionSnapshot;
        }
        objective expected {
            require constraint { uniform.executedModelHash == executionModelHash }
            require constraint { coarse.executedModelHash == executionModelHash }
            require constraint { fine.executedModelHash == executionModelHash }
            require constraint { coarse.recordValues#(1) < uniform.recordValues#(1) }
            require constraint { Near(coarse.recordValues#(1),fine.recordValues#(1),1e-12,.01) }
            require constraint { coarse.recordValues#(2) < coarse.recordValues#(3) and coarse.recordValues#(3) < 1 }
        }
    }
    analysis heaveChangesWind {
        subject vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic numerical surface comparison: heaveChangesWind. No installed or physical qualification.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        action left : BlueDogRegressionSurfaceNumericsTool::Evaluate {
            in attribute scenario :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::scenario = "BlueDogRegressionSurfaceNumericsFixtures::steadyWind";
            in attribute expectedModelHash :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::sourceSnapshot = executionSnapshot;
        }
        action right : BlueDogRegressionSurfaceNumericsTool::Evaluate {
            in attribute scenario :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::scenario = "BlueDogRegressionSurfaceNumericsFixtures::heave";
            in attribute expectedModelHash :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::sourceSnapshot = executionSnapshot;
        }
        objective expected {
            require constraint { left.executedModelHash == executionModelHash }
            require constraint { right.executedModelHash == executionModelHash }
            require constraint { right.recordValues#(1) > left.recordValues#(1) }
        }
    }
    analysis rollChangesIncidence {
        subject vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic numerical surface comparison: rollChangesIncidence. No installed or physical qualification.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        action left : BlueDogRegressionSurfaceNumericsTool::Evaluate {
            in attribute scenario :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::scenario = "BlueDogRegressionSurfaceNumericsFixtures::quietIncidence";
            in attribute expectedModelHash :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::sourceSnapshot = executionSnapshot;
        }
        action right : BlueDogRegressionSurfaceNumericsTool::Evaluate {
            in attribute scenario :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::scenario = "BlueDogRegressionSurfaceNumericsFixtures::rolling";
            in attribute expectedModelHash :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::sourceSnapshot = executionSnapshot;
        }
        objective expected {
            require constraint { left.executedModelHash == executionModelHash }
            require constraint { right.executedModelHash == executionModelHash }
            require constraint { right.recordValues#(1) > left.recordValues#(1) }
        }
    }
    analysis waveFollowingClearance {
        subject vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic numerical surface comparison: waveFollowingClearance. No installed or physical qualification.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        action follow : BlueDogRegressionSurfaceNumericsTool::Evaluate {
            in attribute scenario :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::scenario = "BlueDogRegressionSurfaceNumericsFixtures::heaveFollowing";
            in attribute expectedModelHash :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::sourceSnapshot = executionSnapshot;
        }
        action fixed : BlueDogRegressionSurfaceNumericsTool::Evaluate {
            in attribute scenario :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::scenario = "BlueDogRegressionSurfaceNumericsFixtures::fixedVertical";
            in attribute expectedModelHash :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::sourceSnapshot = executionSnapshot;
        }
        action calm : BlueDogRegressionSurfaceNumericsTool::Evaluate {
            in attribute scenario :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::scenario = "BlueDogRegressionSurfaceNumericsFixtures::noWaves";
            in attribute expectedModelHash :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::sourceSnapshot = executionSnapshot;
        }
        out attribute sampledHeightsM : Real [*] ordered nonunique = follow.pointHeightsM;
        objective expected {
            require constraint { follow.executedModelHash == executionModelHash }
            require constraint { fixed.executedModelHash == executionModelHash }
            require constraint { calm.executedModelHash == executionModelHash }
            require constraint { Near(follow.recordValues#(1),.1,1e-12,1e-6) }
            require constraint { Near(fixed.recordValues#(1),-.1,1e-12,1e-6) }
            require constraint { Near(calm.recordValues#(2),.1,1e-12,1e-6) }
            require constraint { Near((sampledHeightsM->ControlFunctions::reduce { in x : Real; in y : Real; NumericalFunctions::max(x,y) })-(sampledHeightsM->ControlFunctions::reduce { in x : Real; in y : Real; NumericalFunctions::min(x,y) }),.4,1e-12,1e-6) }
        }
    }
}
