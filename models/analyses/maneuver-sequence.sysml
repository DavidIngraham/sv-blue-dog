package BlueDogAnalysisManeuverSequence {
    private import ScalarValues::*;
    private import BlueDogAnalysisManeuverExecution::*;
    doc /* Native repeated component execution; each iteration binds fresh state to the same production Step. Histories contain post-step values in temporal order. Completion is the first observed release after a step; absence remains an empty sequence. Position integration and contact geometry remain external. All coefficients are unvalidated hypotheses. */
    action def Trace {
        in initialHeadingDeg : Real;
        in initialSpeedMps : Real;
        in targetPresent : Boolean;
        in targetDeg : Real;
        in targetSpeedMps : Real;
        in intervalS : Real;
        in steps : Integer;
        in rudderFraction : Real;
        in kind : String;
        in maxTurnRateDegS : Real;
        in authoritySpeedMps : Real;
        in minimumSteerSpeedMps : Real;
        in accelerationMps2 : Real;
        in decelerationMps2 : Real;
        in turnSpeedRetention : Real;
        in tackSpeedRetention : Real;
        in gybeSpeedRetention : Real;
        in recoverySpeedRetention : Real;
        out admitted : Boolean;
        out initialNormalizedHeading : Real;
        out headingHistory : Real [*] ordered nonunique;
        out speedHistory : Real [*] ordered nonunique;
        out meanSpeedHistory : Real [*] ordered nonunique;
        out deltaHistory : Real [*] ordered nonunique;
        out turnRateHistory : Real [*] ordered nonunique;
        out turningHistory : Boolean [*] ordered nonunique;
        out completionSeconds : Real [0..1];
        attribute stateHeading : Real;
        attribute stateSpeed : Real;
        first start;
        then action initialize {
            assign admitted := steps >= 1 and CoefficientsValid(maxTurnRateDegS,authoritySpeedMps,minimumSteerSpeedMps,accelerationMps2,decelerationMps2,turnSpeedRetention,tackSpeedRetention,gybeSpeedRetention,recoverySpeedRetention) and StepInputsValid(initialSpeedMps,targetSpeedMps,intervalS,rudderFraction,kind);
            assign initialNormalizedHeading := NormalizeHeading(initialHeadingDeg);
            assign stateHeading := initialNormalizedHeading;
            assign stateSpeed := initialSpeedMps;
            assign headingHistory := ();
            assign speedHistory := ();
            assign meanSpeedHistory := ();
            assign deltaHistory := ();
            assign turnRateHistory := ();
            assign turningHistory := ();
            assign completionSeconds := ();
        }
        then if admitted {
            for index : Integer in 1..steps {
                action step : Step {
                    in attribute headingDeg :>> Step::headingDeg = stateHeading;
                    in attribute speedMps :>> Step::speedMps = stateSpeed;
                    in attribute targetPresent :>> Step::targetPresent = Trace::targetPresent;
                    in attribute targetDeg :>> Step::targetDeg = Trace::targetDeg;
                    in attribute targetSpeedMps :>> Step::targetSpeedMps = Trace::targetSpeedMps;
                    in attribute intervalS :>> Step::intervalS = Trace::intervalS;
                    in attribute rudderFraction :>> Step::rudderFraction = Trace::rudderFraction;
                    in attribute kind :>> Step::kind = Trace::kind;
                    in attribute maxTurnRateDegS :>> Step::maxTurnRateDegS = Trace::maxTurnRateDegS;
                    in attribute authoritySpeedMps :>> Step::authoritySpeedMps = Trace::authoritySpeedMps;
                    in attribute minimumSteerSpeedMps :>> Step::minimumSteerSpeedMps = Trace::minimumSteerSpeedMps;
                    in attribute accelerationMps2 :>> Step::accelerationMps2 = Trace::accelerationMps2;
                    in attribute decelerationMps2 :>> Step::decelerationMps2 = Trace::decelerationMps2;
                    in attribute turnSpeedRetention :>> Step::turnSpeedRetention = Trace::turnSpeedRetention;
                    in attribute tackSpeedRetention :>> Step::tackSpeedRetention = Trace::tackSpeedRetention;
                    in attribute gybeSpeedRetention :>> Step::gybeSpeedRetention = Trace::gybeSpeedRetention;
                    in attribute recoverySpeedRetention :>> Step::recoverySpeedRetention = Trace::recoverySpeedRetention;
                }
                action record {
                    assign stateHeading := step.headingNextDeg;
                    assign stateSpeed := step.speedNextMps;
                    assign headingHistory := (headingHistory,stateHeading);
                    assign speedHistory := (speedHistory,stateSpeed);
                    assign meanSpeedHistory := (meanSpeedHistory,step.speedMeanMps);
                    assign deltaHistory := (deltaHistory,step.deltaHeadingDeg);
                    assign turnRateHistory := (turnRateHistory,step.turnRateDegS);
                    assign turningHistory := (turningHistory,step.turningAfter);
                    assign completionSeconds := if not step.turningAfter and SequenceFunctions::isEmpty(completionSeconds) ? (index*intervalS) else completionSeconds;
                }
                first step;
                succession stepBeforeRecord first step then record;
                succession finishIteration first record then done;
            }
        }
        then done;
    }
}
