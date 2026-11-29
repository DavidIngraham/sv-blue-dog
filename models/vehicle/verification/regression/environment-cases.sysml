package BlueDogRegressionEnvironment {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* External implementation benchmarks executed through native objectives. Synthetic numerical and observation fixtures do not establish current-vessel feasibility or physical evidence.*/
    analysis unsupportedWind {
        subject vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic environmental numerical sequence: unsupportedWind; no physical qualification";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.covered == (true,false,false) }
            require constraint { actual.speedMps#(2) == 0 and actual.speedMps#(3) == 0 }
        }
        action actual : BlueDogRegressionSurfaceNumericsTool::Evaluate {
            in attribute scenario :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::scenario = "BlueDogRegressionEnvironmentFixtures::calmQueries";
            in attribute expectedModelHash :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::sourceSnapshot = executionSnapshot;
        }
    }
    analysis waveInterpolation {
        subject vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic environmental numerical sequence: waveInterpolation; no physical qualification";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.covered == (true,false,false) }
            require constraint { Near(actual.speedMps#(1),.8,1e-12,1e-6) }
            require constraint { actual.speedMps#(3) == 0 }
        }
        action actual : BlueDogRegressionSurfaceNumericsTool::Evaluate {
            in attribute scenario :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::scenario = "BlueDogRegressionEnvironmentFixtures::waveQueries";
            in attribute expectedModelHash :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::sourceSnapshot = executionSnapshot;
        }
    }
    analysis unsupportedWaveNodes {
        subject vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic environmental numerical sequence: unsupportedWaveNodes; no physical qualification";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.covered == (false,true) }
            require constraint { actual.speedMps#(1) == 0 }
        }
        action actual : BlueDogRegressionSurfaceNumericsTool::Evaluate {
            in attribute scenario :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::scenario = "BlueDogRegressionEnvironmentFixtures::unsupportedQueries";
            in attribute expectedModelHash :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::sourceSnapshot = executionSnapshot;
        }
    }
    analysis wakeNumericalHistory {
        subject vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic environmental numerical sequence: wakeNumericalHistory; no physical qualification";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.seenCount == (1,1) }
            require constraint { actual.wakeCount == (1,0) }
            require constraint { actual.speedMps#(1) >= 0 and actual.speedMps#(1) < 1 }
            require constraint { actual.speedMps#(2) == 1 }
        }
        action actual : BlueDogRegressionSurfaceNumericsTool::Evaluate {
            in attribute scenario :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::scenario = "BlueDogRegressionEnvironmentFixtures::wakeQueries";
            in attribute expectedModelHash :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionSurfaceNumericsTool::Evaluate::sourceSnapshot = executionSnapshot;
        }
    }
    analysis waveAdjustedMission : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionEnvironmentFixtures::waveAdjustedInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic ten-second environmental mission: waveAdjustedMission; no physical qualification";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { elapsed_seconds == 10 }
            require constraint { surface_maximumSignificantHeightM#(1) > 0 }
            require constraint { surface_maximumAddedResistanceN#(1) > 0 }
            require constraint { SequenceFunctions::size(surface_clearanceSampleIndices) > 0 and surface_clearanceSampleIndices#(1) == 1 }
        }
    }
    analysis waveCacheMission : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionEnvironmentFixtures::waveCachedInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic ten-second environmental mission: waveCacheMission; no physical qualification";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { distance_m > 5 }
            require constraint { Near(minimum_energy_wh,80-10*10/3600,1e-12,1e-6) }
            require constraint { surface_minimumSpeedRetention#(1) == 1 }
            require constraint { SequenceFunctions::size(surface_sampleSpeedRetention) > 0 and surface_sampleSpeedRetention->ControlFunctions::forAll { in retention : Real; retention == 1 } }
        }
    }
}
