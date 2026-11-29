package BlueDogRegressionMissionEnergy {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* External implementation benchmarks executed through native objectives. Synthetic numerical and observation fixtures do not establish current-vessel feasibility or physical evidence.*/
    analysis storage {
        subject vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute maxChargeW : Real = 5;
        out attribute selfDischargeW : Real = 1;
    }
    analysis performance {
        subject vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute windSpeedsMps : Real [*] ordered nonunique = (3,4);
        out attribute velocityNodeCounts : Integer [*] ordered nonunique = (4,4);
        out attribute velocityXYMps : Real [*] ordered nonunique = (1,1,1,-1,-1,1,-1,-1,1,1,1,-1,-1,1,-1,-1);
        out attribute scope : String = "Synthetic interpolation hulls; no measured vessel performance";
    }
    analysis missingCoverageInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute continueAfterAbort :>> BlueDogRegressionMissionTool::Inputs::continueAfterAbort = true;
        out attribute controlPeriodSeconds :>> BlueDogRegressionMissionTool::Inputs::controlPeriodSeconds = 10;
        out attribute gateNames :>> BlueDogRegressionMissionTool::Inputs::gateNames [*] = ("eastGate");
        out attribute gateDirections :>> BlueDogRegressionMissionTool::Inputs::gateDirections [*] = (1);
        out attribute gateApproachM :>> BlueDogRegressionMissionTool::Inputs::gateApproachM = 20;
        out attribute time :>> BlueDogRegressionMissionTool::Inputs::time [*] = (10,10/3600,10,20,0,1);
        out attribute energy :>> BlueDogRegressionMissionTool::Inputs::energy [*] = (100,80,10,10,0,0,.8,.5);
        out attribute dimensions :>> BlueDogRegressionMissionTool::Inputs::dimensions [*] = (2,.5,3);
        out attribute weather :>> BlueDogRegressionMissionTool::Inputs::weather [*] = (270,7,0,36,.2,.85,0,.15,.8,.08,0,6,18,8);
        out attribute angles :>> BlueDogRegressionMissionTool::Inputs::angles [*] = (0,180);
        out attribute speedRatios :>> BlueDogRegressionMissionTool::Inputs::speedRatios [*] = (0,0);
        out attribute routeXY :>> BlueDogRegressionMissionTool::Inputs::routeXY [*] = (0,0,-100,0);
        out attribute waterBoundsM :>> BlueDogRegressionMissionTool::Inputs::waterBoundsM [*] = (-200,-100,100,100);
        out attribute geometryGateNames :>> BlueDogRegressionMissionTool::Inputs::geometryGateNames [*] = ("eastGate");
        out attribute gateSegmentsXY :>> BlueDogRegressionMissionTool::Inputs::gateSegmentsXY [*] = (0,-100,0,100);
        out attribute saveEvery :>> BlueDogRegressionMissionTool::Inputs::saveEvery = 1;
        out attribute storageConfiguration :>> BlueDogRegressionMissionTool::Inputs::storageConfiguration = "BlueDogRegressionMissionEnergy::storage";
        out attribute performanceConfiguration :>> BlueDogRegressionMissionTool::Inputs::performanceConfiguration = "BlueDogRegressionMissionEnergy::performance";
    }
    analysis missingCoverage : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionMissionEnergy::missingCoverageInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic ten-second candidate mission: unsupported-wind exposure; external convex-hull interpolation and motion integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { outside_performance_coverage_seconds == 10 }

        }
    }
}
