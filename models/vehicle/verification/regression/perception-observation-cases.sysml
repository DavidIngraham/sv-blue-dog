package BlueDogRegressionPerception {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* External implementation benchmarks executed through native objectives. Synthetic numerical and observation fixtures do not establish current-vessel feasibility or physical evidence.*/
    analysis latencyEnvelope : BlueDogRegressionPerceptionTool::Envelope {
        subject vessel :>> vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute latencySeconds :>> BlueDogRegressionPerceptionTool::Envelope::latencySeconds = 2;
        out attribute expirySeconds :>> BlueDogRegressionPerceptionTool::Envelope::expirySeconds = 4;
        out attribute dropoutIntervalsSeconds :>> BlueDogRegressionPerceptionTool::Envelope::dropoutIntervalsSeconds [*] = (1,10);
    }
    analysis wideEnvelope : BlueDogRegressionPerceptionTool::Envelope {
        subject vessel :>> vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute craftRangeM :>> BlueDogRegressionPerceptionTool::Envelope::craftRangeM = 1000;
        out attribute lowRangeM :>> BlueDogRegressionPerceptionTool::Envelope::lowRangeM = 1000;
        out attribute weedRangeM :>> BlueDogRegressionPerceptionTool::Envelope::weedRangeM = 1000;
    }
    analysis cooperationEnvelope : BlueDogRegressionPerceptionTool::Envelope {
        subject vessel :>> vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute craftRangeM :>> BlueDogRegressionPerceptionTool::Envelope::craftRangeM = 10;
        out attribute lowRangeM :>> BlueDogRegressionPerceptionTool::Envelope::lowRangeM = 5;
        out attribute weedRangeM :>> BlueDogRegressionPerceptionTool::Envelope::weedRangeM = 0;
        out attribute cooperativeRangeM :>> BlueDogRegressionPerceptionTool::Envelope::cooperativeRangeM = 1000;
    }
    analysis repeatableEnvelope : BlueDogRegressionPerceptionTool::Envelope {
        subject vessel :>> vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute missProbability :>> BlueDogRegressionPerceptionTool::Envelope::missProbability = 0.3;
        out attribute positionErrorM :>> BlueDogRegressionPerceptionTool::Envelope::positionErrorM = 5;
        out attribute randomSeed :>> BlueDogRegressionPerceptionTool::Envelope::randomSeed = 17;
    }
    analysis dayEnvelope : BlueDogRegressionPerceptionTool::Envelope {
        subject vessel :>> vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute positionErrorM :>> BlueDogRegressionPerceptionTool::Envelope::positionErrorM = 5;
        out attribute nightFactor :>> BlueDogRegressionPerceptionTool::Envelope::nightFactor = 0.1;
    }
    analysis nightEnvelope : BlueDogRegressionPerceptionTool::Envelope {
        subject vessel :>> vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute positionErrorM :>> BlueDogRegressionPerceptionTool::Envelope::positionErrorM = 5;
        out attribute nightFactor :>> BlueDogRegressionPerceptionTool::Envelope::nightFactor = 0.1;
        out attribute night :>> BlueDogRegressionPerceptionTool::Envelope::night = true;
    }
    analysis futureTruth : BlueDogRegressionPerceptionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute trafficNames :>> BlueDogRegressionPerceptionTool::Inputs::trafficNames [*] = ("turner");
        out attribute trafficTrackSizes :>> BlueDogRegressionPerceptionTool::Inputs::trafficTrackSizes [*] = (3);
        out attribute trafficTrackXY :>> BlueDogRegressionPerceptionTool::Inputs::trafficTrackXY [*] = (0,0,10,0,10,100);
        out attribute trafficStartS :>> BlueDogRegressionPerceptionTool::Inputs::trafficStartS [*] = (10);
    }
    analysis presentTruth : BlueDogRegressionPerceptionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute trafficNames :>> BlueDogRegressionPerceptionTool::Inputs::trafficNames [*] = ("turner");
        out attribute trafficTrackSizes :>> BlueDogRegressionPerceptionTool::Inputs::trafficTrackSizes [*] = (3);
        out attribute trafficTrackXY :>> BlueDogRegressionPerceptionTool::Inputs::trafficTrackXY [*] = (0,0,10,0,10,100);
    }
    analysis latencyInputs : BlueDogRegressionPerceptionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute observationConfiguration :>> BlueDogRegressionPerceptionTool::Inputs::observationConfiguration = "BlueDogRegressionPerception::latencyEnvelope";
        out attribute observationSeconds :>> BlueDogRegressionPerceptionTool::Inputs::observationSeconds [*] = (0,1,2,3,4);
    }
    analysis futureInputs : BlueDogRegressionPerceptionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute observationConfiguration :>> BlueDogRegressionPerceptionTool::Inputs::observationConfiguration = "BlueDogRegressionPerception::wideEnvelope";
        out attribute observationSeconds :>> BlueDogRegressionPerceptionTool::Inputs::observationSeconds [*] = (0,1,2);
        out attribute querySeconds :>> BlueDogRegressionPerceptionTool::Inputs::querySeconds [*] = (0,1,50);
        out attribute truthScenarios :>> BlueDogRegressionPerceptionTool::Inputs::truthScenarios [*] = ("BlueDogRegressionPerception::futureTruth","BlueDogRegressionPerception::presentTruth","BlueDogRegressionPerception::presentTruth");
    }
    analysis noncooperativeInputs : BlueDogRegressionPerceptionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute observationConfiguration :>> BlueDogRegressionPerceptionTool::Inputs::observationConfiguration = "BlueDogRegressionPerception::cooperationEnvelope";
        out attribute ownPositionM :>> BlueDogRegressionPerceptionTool::Inputs::ownPositionM [*] = (500,0);
    }
    analysis cooperativeInputs : BlueDogRegressionPerceptionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute observationConfiguration :>> BlueDogRegressionPerceptionTool::Inputs::observationConfiguration = "BlueDogRegressionPerception::cooperationEnvelope";
        out attribute ownPositionM :>> BlueDogRegressionPerceptionTool::Inputs::ownPositionM [*] = (500,0);
        out attribute trafficAisEquipped :>> BlueDogRegressionPerceptionTool::Inputs::trafficAisEquipped [*] = (true);
    }
    analysis weedInputs : BlueDogRegressionPerceptionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute observationConfiguration :>> BlueDogRegressionPerceptionTool::Inputs::observationConfiguration = "BlueDogRegressionPerception::cooperationEnvelope";
        out attribute trafficKinds :>> BlueDogRegressionPerceptionTool::Inputs::trafficKinds [*] = ("weed");
    }
    analysis repeatableInputs : BlueDogRegressionPerceptionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute observationConfiguration :>> BlueDogRegressionPerceptionTool::Inputs::observationConfiguration = "BlueDogRegressionPerception::repeatableEnvelope";
        out attribute observationSeconds :>> BlueDogRegressionPerceptionTool::Inputs::observationSeconds [*] = (0,1,2,3,4,5,6,7,8,9);
    }
    analysis dayInputs : BlueDogRegressionPerceptionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute observationConfiguration :>> BlueDogRegressionPerceptionTool::Inputs::observationConfiguration = "BlueDogRegressionPerception::dayEnvelope";
        out attribute ownPositionM :>> BlueDogRegressionPerceptionTool::Inputs::ownPositionM [*] = (50,0);
    }
    analysis nightInputs : BlueDogRegressionPerceptionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute observationConfiguration :>> BlueDogRegressionPerceptionTool::Inputs::observationConfiguration = "BlueDogRegressionPerception::nightEnvelope";
        out attribute ownPositionM :>> BlueDogRegressionPerceptionTool::Inputs::ownPositionM [*] = (50,0);
    }
    analysis latencyExpiryAndDropout {
        subject vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Hypothetical perception latencyExpiryAndDropout: native inputs and independent objectives; external sampling and geometry.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.contactCounts == (0,0,1,1,0) }
        }
        action actual : BlueDogRegressionPerceptionTool::Observe {
            in attribute scenario :>> BlueDogRegressionPerceptionTool::Observe::scenario = "BlueDogRegressionPerception::latencyInputs";
            in attribute expectedModelHash :>> BlueDogRegressionPerceptionTool::Observe::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionPerceptionTool::Observe::sourceSnapshot = executionSnapshot;
        }
    }
    analysis noFutureTruthLeak {
        subject vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Hypothetical perception noFutureTruthLeak: native inputs and independent objectives; external sampling and geometry.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.contactCounts == (0,1,1) }
            require constraint { actual.contactQuerySeconds#(2) == 50 }
            require constraint { actual.contactXYM#(4) == 0 }
        }
        action actual : BlueDogRegressionPerceptionTool::Observe {
            in attribute scenario :>> BlueDogRegressionPerceptionTool::Observe::scenario = "BlueDogRegressionPerception::futureInputs";
            in attribute expectedModelHash :>> BlueDogRegressionPerceptionTool::Observe::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionPerceptionTool::Observe::sourceSnapshot = executionSnapshot;
        }
    }
    analysis rangeCooperationAndWeeds {
        subject vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Hypothetical perception rangeCooperationAndWeeds: native inputs and independent objectives; external sampling and geometry.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { noncooperative.executedModelHash == executionModelHash }
            require constraint { cooperative.executedModelHash == executionModelHash }
            require constraint { weed.executedModelHash == executionModelHash }
            require constraint { noncooperative.contactCounts == (0) }
            require constraint { cooperative.contactCounts == (1) }
            require constraint { weed.contactCounts == (0) }
        }
        action noncooperative : BlueDogRegressionPerceptionTool::Observe {
            in attribute scenario :>> BlueDogRegressionPerceptionTool::Observe::scenario = "BlueDogRegressionPerception::noncooperativeInputs";
            in attribute expectedModelHash :>> BlueDogRegressionPerceptionTool::Observe::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionPerceptionTool::Observe::sourceSnapshot = executionSnapshot;
        }
        action cooperative : BlueDogRegressionPerceptionTool::Observe {
            in attribute scenario :>> BlueDogRegressionPerceptionTool::Observe::scenario = "BlueDogRegressionPerception::cooperativeInputs";
            in attribute expectedModelHash :>> BlueDogRegressionPerceptionTool::Observe::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionPerceptionTool::Observe::sourceSnapshot = executionSnapshot;
        }
        action weed : BlueDogRegressionPerceptionTool::Observe {
            in attribute scenario :>> BlueDogRegressionPerceptionTool::Observe::scenario = "BlueDogRegressionPerception::weedInputs";
            in attribute expectedModelHash :>> BlueDogRegressionPerceptionTool::Observe::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionPerceptionTool::Observe::sourceSnapshot = executionSnapshot;
        }
    }
    analysis seededObservationsRepeat {
        subject vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Hypothetical perception seededObservationsRepeat: native inputs and independent objectives; external sampling and geometry.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { firstRun.executedModelHash == executionModelHash }
            require constraint { secondRun.executedModelHash == executionModelHash }
            require constraint { firstRun.contactCounts == secondRun.contactCounts }
            require constraint { firstRun.contactNames == secondRun.contactNames }
            require constraint { firstRun.contactActorIndices == secondRun.contactActorIndices }
            require constraint { firstRun.contactQuerySeconds == secondRun.contactQuerySeconds }
            require constraint { firstRun.contactXYM == secondRun.contactXYM }
            require constraint { firstRun.truthXYM == secondRun.truthXYM }
            require constraint { firstRun.contactBeamM == secondRun.contactBeamM }
            require constraint { firstRun.traceSampleSeconds == secondRun.traceSampleSeconds }
            require constraint { firstRun.traceDeliverySeconds == secondRun.traceDeliverySeconds }
            require constraint { firstRun.traceNames == secondRun.traceNames }
            require constraint { firstRun.traceDistanceM == secondRun.traceDistanceM }
        }
        action firstRun : BlueDogRegressionPerceptionTool::Observe {
            in attribute scenario :>> BlueDogRegressionPerceptionTool::Observe::scenario = "BlueDogRegressionPerception::repeatableInputs";
            in attribute expectedModelHash :>> BlueDogRegressionPerceptionTool::Observe::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionPerceptionTool::Observe::sourceSnapshot = executionSnapshot;
        }
        action secondRun : BlueDogRegressionPerceptionTool::Observe {
            in attribute scenario :>> BlueDogRegressionPerceptionTool::Observe::scenario = "BlueDogRegressionPerception::repeatableInputs";
            in attribute expectedModelHash :>> BlueDogRegressionPerceptionTool::Observe::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionPerceptionTool::Observe::sourceSnapshot = executionSnapshot;
        }
    }
    analysis nightRangeAndPositionError {
        subject vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Hypothetical perception nightRangeAndPositionError: native inputs and independent objectives; external sampling and geometry.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { day.executedModelHash == executionModelHash }
            require constraint { night.executedModelHash == executionModelHash }
            require constraint { night.contactCounts == (0) }
            require constraint { day.contactCounts == (1) }
            require constraint { Near(RealFunctions::sqrt((day.contactXYM#(1)-day.truthXYM#(1))**2+(day.contactXYM#(2)-day.truthXYM#(2))**2),5,1e-12,1e-6) }
            require constraint { day.contactBeamM == (11) }
        }
        action day : BlueDogRegressionPerceptionTool::Observe {
            in attribute scenario :>> BlueDogRegressionPerceptionTool::Observe::scenario = "BlueDogRegressionPerception::dayInputs";
            in attribute expectedModelHash :>> BlueDogRegressionPerceptionTool::Observe::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionPerceptionTool::Observe::sourceSnapshot = executionSnapshot;
        }
        action night : BlueDogRegressionPerceptionTool::Observe {
            in attribute scenario :>> BlueDogRegressionPerceptionTool::Observe::scenario = "BlueDogRegressionPerception::nightInputs";
            in attribute expectedModelHash :>> BlueDogRegressionPerceptionTool::Observe::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionPerceptionTool::Observe::sourceSnapshot = executionSnapshot;
        }
    }
}
