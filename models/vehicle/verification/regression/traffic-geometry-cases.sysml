package BlueDogRegressionTrafficGeometry {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* External implementation benchmarks executed through native objectives. Synthetic numerical and observation fixtures do not establish current-vessel feasibility or physical evidence.*/
    analysis fastCrossingInputs : BlueDogRegressionTrafficTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionTrafficTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
    }
    analysis fastCrossing {
        subject vessel = BlueDogRegressionTrafficTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic continuous encounter: fastCrossing; external geometry with native independent expectations.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.collision == (true) }
            require constraint { actual.safe == (false) }
        }
        action actual : BlueDogRegressionTrafficTool::Encounter {
            in attribute scenario :>> BlueDogRegressionTrafficTool::Encounter::scenario = "BlueDogRegressionTrafficGeometry::fastCrossingInputs";
            in attribute expectedModelHash :>> BlueDogRegressionTrafficTool::Encounter::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionTrafficTool::Encounter::sourceSnapshot = executionSnapshot;
        }
    }
    analysis differentTimesInputs : BlueDogRegressionTrafficTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionTrafficTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute trafficNames :>> BlueDogRegressionTrafficTool::Inputs::trafficNames [*] = ("fishing boat");
        out attribute trafficStartS :>> BlueDogRegressionTrafficTool::Inputs::trafficStartS [*] = (100);
        out attribute trafficSpeedMps :>> BlueDogRegressionTrafficTool::Inputs::trafficSpeedMps [*] = (2);
    }
    analysis differentTimes {
        subject vessel = BlueDogRegressionTrafficTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic continuous encounter: differentTimes; external geometry with native independent expectations.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.collision == (false) }
        }
        action actual : BlueDogRegressionTrafficTool::Encounter {
            in attribute scenario :>> BlueDogRegressionTrafficTool::Encounter::scenario = "BlueDogRegressionTrafficGeometry::differentTimesInputs";
            in attribute expectedModelHash :>> BlueDogRegressionTrafficTool::Encounter::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionTrafficTool::Encounter::sourceSnapshot = executionSnapshot;
        }
    }
    analysis fullTowFootprintInputs : BlueDogRegressionTrafficTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionTrafficTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute trafficNames :>> BlueDogRegressionTrafficTool::Inputs::trafficNames [*] = ("tow");
        out attribute trafficTrackXY :>> BlueDogRegressionTrafficTool::Inputs::trafficTrackXY [*] = (-1000,0,1000,0);
        out attribute trafficSpeedMps :>> BlueDogRegressionTrafficTool::Inputs::trafficSpeedMps [*] = (2);
        out attribute trafficLengthM :>> BlueDogRegressionTrafficTool::Inputs::trafficLengthM [*] = (180);
        out attribute trafficBeamM :>> BlueDogRegressionTrafficTool::Inputs::trafficBeamM [*] = (24);
        out attribute trafficClearanceM :>> BlueDogRegressionTrafficTool::Inputs::trafficClearanceM [*] = (30);
        out attribute previousM :>> BlueDogRegressionTrafficTool::Inputs::previousM [*] = (-930,0);
        out attribute endpointsXY :>> BlueDogRegressionTrafficTool::Inputs::endpointsXY [*] = (-930,0);
    }
    analysis fullTowFootprint {
        subject vessel = BlueDogRegressionTrafficTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic continuous encounter: fullTowFootprint; external geometry with native independent expectations.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.collision == (true) }
        }
        action actual : BlueDogRegressionTrafficTool::Encounter {
            in attribute scenario :>> BlueDogRegressionTrafficTool::Encounter::scenario = "BlueDogRegressionTrafficGeometry::fullTowFootprintInputs";
            in attribute expectedModelHash :>> BlueDogRegressionTrafficTool::Encounter::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionTrafficTool::Encounter::sourceSnapshot = executionSnapshot;
        }
    }
    analysis oncomingTowInputs : BlueDogRegressionTrafficTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionTrafficTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute trafficNames :>> BlueDogRegressionTrafficTool::Inputs::trafficNames [*] = ("oncoming tow");
        out attribute trafficTrackXY :>> BlueDogRegressionTrafficTool::Inputs::trafficTrackXY [*] = (-100,0,100,0);
        out attribute trafficTrackSizes :>> BlueDogRegressionTrafficTool::Inputs::trafficTrackSizes [*] = (2);
        out attribute trafficSpeedMps :>> BlueDogRegressionTrafficTool::Inputs::trafficSpeedMps [*] = (10);
        out attribute trafficLengthM :>> BlueDogRegressionTrafficTool::Inputs::trafficLengthM [*] = (8);
        out attribute trafficBeamM :>> BlueDogRegressionTrafficTool::Inputs::trafficBeamM [*] = (3);
        out attribute previousM :>> BlueDogRegressionTrafficTool::Inputs::previousM [*] = (100,0);
        out attribute endpointsXY :>> BlueDogRegressionTrafficTool::Inputs::endpointsXY [*] = (-100,0);
        out attribute intervalSeconds :>> BlueDogRegressionTrafficTool::Inputs::intervalSeconds = 20;
    }
    analysis oncomingTow {
        subject vessel = BlueDogRegressionTrafficTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic continuous encounter: oncomingTow; external geometry with native independent expectations.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.collision == (true) }
        }
        action actual : BlueDogRegressionTrafficTool::Encounter {
            in attribute scenario :>> BlueDogRegressionTrafficTool::Encounter::scenario = "BlueDogRegressionTrafficGeometry::oncomingTowInputs";
            in attribute expectedModelHash :>> BlueDogRegressionTrafficTool::Encounter::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionTrafficTool::Encounter::sourceSnapshot = executionSnapshot;
        }
    }
    analysis overtakingPowerboatInputs : BlueDogRegressionTrafficTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionTrafficTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute trafficNames :>> BlueDogRegressionTrafficTool::Inputs::trafficNames [*] = ("overtaking powerboat");
        out attribute trafficTrackXY :>> BlueDogRegressionTrafficTool::Inputs::trafficTrackXY [*] = (-100,0,200,0);
        out attribute trafficTrackSizes :>> BlueDogRegressionTrafficTool::Inputs::trafficTrackSizes [*] = (2);
        out attribute trafficSpeedMps :>> BlueDogRegressionTrafficTool::Inputs::trafficSpeedMps [*] = (20);
        out attribute trafficLengthM :>> BlueDogRegressionTrafficTool::Inputs::trafficLengthM [*] = (8);
        out attribute trafficBeamM :>> BlueDogRegressionTrafficTool::Inputs::trafficBeamM [*] = (3);
        out attribute previousM :>> BlueDogRegressionTrafficTool::Inputs::previousM [*] = (0,0);
        out attribute endpointsXY :>> BlueDogRegressionTrafficTool::Inputs::endpointsXY [*] = (50,0);
        out attribute intervalSeconds :>> BlueDogRegressionTrafficTool::Inputs::intervalSeconds = 20;
    }
    analysis overtakingPowerboat {
        subject vessel = BlueDogRegressionTrafficTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic continuous encounter: overtakingPowerboat; external geometry with native independent expectations.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.collision == (true) }
        }
        action actual : BlueDogRegressionTrafficTool::Encounter {
            in attribute scenario :>> BlueDogRegressionTrafficTool::Encounter::scenario = "BlueDogRegressionTrafficGeometry::overtakingPowerboatInputs";
            in attribute expectedModelHash :>> BlueDogRegressionTrafficTool::Encounter::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionTrafficTool::Encounter::sourceSnapshot = executionSnapshot;
        }
    }
    analysis reversingSkiBoatInputs : BlueDogRegressionTrafficTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionTrafficTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute trafficNames :>> BlueDogRegressionTrafficTool::Inputs::trafficNames [*] = ("reversing ski boat");
        out attribute trafficTrackXY :>> BlueDogRegressionTrafficTool::Inputs::trafficTrackXY [*] = (0,-50,0,50,0,-50);
        out attribute trafficTrackSizes :>> BlueDogRegressionTrafficTool::Inputs::trafficTrackSizes [*] = (3);
        out attribute trafficSpeedMps :>> BlueDogRegressionTrafficTool::Inputs::trafficSpeedMps [*] = (20);
        out attribute trafficLengthM :>> BlueDogRegressionTrafficTool::Inputs::trafficLengthM [*] = (8);
        out attribute trafficBeamM :>> BlueDogRegressionTrafficTool::Inputs::trafficBeamM [*] = (3);
        out attribute previousM :>> BlueDogRegressionTrafficTool::Inputs::previousM [*] = (-37.5,0);
        out attribute endpointsXY :>> BlueDogRegressionTrafficTool::Inputs::endpointsXY [*] = (62.5,0);
        out attribute intervalSeconds :>> BlueDogRegressionTrafficTool::Inputs::intervalSeconds = 20;
    }
    analysis reversingSkiBoat {
        subject vessel = BlueDogRegressionTrafficTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic continuous encounter: reversingSkiBoat; external geometry with native independent expectations.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.collision == (true) }
        }
        action actual : BlueDogRegressionTrafficTool::Encounter {
            in attribute scenario :>> BlueDogRegressionTrafficTool::Encounter::scenario = "BlueDogRegressionTrafficGeometry::reversingSkiBoatInputs";
            in attribute expectedModelHash :>> BlueDogRegressionTrafficTool::Encounter::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionTrafficTool::Encounter::sourceSnapshot = executionSnapshot;
        }
    }
    analysis crossingSailboatInputs : BlueDogRegressionTrafficTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionTrafficTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute trafficNames :>> BlueDogRegressionTrafficTool::Inputs::trafficNames [*] = ("crossing sailboat");
        out attribute trafficTrackXY :>> BlueDogRegressionTrafficTool::Inputs::trafficTrackXY [*] = (0,-50,0,50);
        out attribute trafficTrackSizes :>> BlueDogRegressionTrafficTool::Inputs::trafficTrackSizes [*] = (2);
        out attribute trafficSpeedMps :>> BlueDogRegressionTrafficTool::Inputs::trafficSpeedMps [*] = (5);
        out attribute trafficLengthM :>> BlueDogRegressionTrafficTool::Inputs::trafficLengthM [*] = (8);
        out attribute trafficBeamM :>> BlueDogRegressionTrafficTool::Inputs::trafficBeamM [*] = (3);
        out attribute previousM :>> BlueDogRegressionTrafficTool::Inputs::previousM [*] = (-50,0);
        out attribute endpointsXY :>> BlueDogRegressionTrafficTool::Inputs::endpointsXY [*] = (50,0);
        out attribute intervalSeconds :>> BlueDogRegressionTrafficTool::Inputs::intervalSeconds = 20;
    }
    analysis crossingSailboat {
        subject vessel = BlueDogRegressionTrafficTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic continuous encounter: crossingSailboat; external geometry with native independent expectations.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.collision == (true) }
        }
        action actual : BlueDogRegressionTrafficTool::Encounter {
            in attribute scenario :>> BlueDogRegressionTrafficTool::Encounter::scenario = "BlueDogRegressionTrafficGeometry::crossingSailboatInputs";
            in attribute expectedModelHash :>> BlueDogRegressionTrafficTool::Encounter::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionTrafficTool::Encounter::sourceSnapshot = executionSnapshot;
        }
    }
    analysis stationaryDurationInputs : BlueDogRegressionTrafficTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionTrafficTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute trafficNames :>> BlueDogRegressionTrafficTool::Inputs::trafficNames [*] = ("anchored fishing craft");
        out attribute trafficTrackXY :>> BlueDogRegressionTrafficTool::Inputs::trafficTrackXY [*] = (0,0,1,0);
        out attribute trafficSpeedMps :>> BlueDogRegressionTrafficTool::Inputs::trafficSpeedMps [*] = (0);
        out attribute trafficStationaryS :>> BlueDogRegressionTrafficTool::Inputs::trafficStationaryS [*] = (60);
        out attribute startSeconds :>> BlueDogRegressionTrafficTool::Inputs::startSeconds [*] = (0,70);
    }
    analysis stationaryDuration {
        subject vessel = BlueDogRegressionTrafficTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic continuous encounter: stationaryDuration; external geometry with native independent expectations.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.collision == (true,false) }
        }
        action actual : BlueDogRegressionTrafficTool::Encounter {
            in attribute scenario :>> BlueDogRegressionTrafficTool::Encounter::scenario = "BlueDogRegressionTrafficGeometry::stationaryDurationInputs";
            in attribute expectedModelHash :>> BlueDogRegressionTrafficTool::Encounter::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionTrafficTool::Encounter::sourceSnapshot = executionSnapshot;
        }
    }
}
