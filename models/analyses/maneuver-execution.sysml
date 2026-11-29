package BlueDogAnalysisManeuverExecution {
    private import ScalarValues::*;
    doc /* Executable component decisions around the unvalidated maneuver hypothesis. Angles are degrees, speeds metres per second and durations seconds. This package neither grants actuation permission nor establishes an installed maneuver envelope. Continuous position integration and geometric contact remain external. */
    part numerics {
        attribute rayToleranceDeg : Real = 1e-9;
        attribute completionToleranceDeg : Real = 1e-7;
    }
    part traceScope {
        attribute maneuverModel : String = "bounded-rate-hypothesis";
        attribute physicalValidation : Boolean = false;
    }
    calc def NormalizeHeading {
        in degrees : Real;
        attribute remainderDeg : Real = degrees % 360;
        return result : Real = if remainderDeg < 0 ? remainderDeg+360 else remainderDeg;
    }
    calc def HeadingError {
        in targetDeg : Real;
        in headingDeg : Real;
        return result : Real = NormalizeHeading(targetDeg-headingDeg+180)-180;
    }
    calc def Turning {
        in headingDeg : Real;
        in targetPresent : Boolean;
        in targetDeg : Real;
        return result : Boolean = targetPresent and RealFunctions::abs(HeadingError(targetDeg,headingDeg)) > numerics.completionToleranceDeg;
    }
    calc def CrossesRay {
        in crossingDeg : Real;
        in deltaDeg : Real;
        return result : Boolean = RealFunctions::abs(crossingDeg) > numerics.rayToleranceDeg and crossingDeg*deltaDeg > 0 and RealFunctions::abs(crossingDeg) <= RealFunctions::abs(deltaDeg);
    }
    calc def Classify {
        in headingDeg : Real;
        in targetPresent : Boolean;
        in targetDeg : Real;
        in windFromDeg : Real;
        attribute deltaDeg : Real = HeadingError(targetDeg,headingDeg);
        return result : String = if not targetPresent ? "turn" else if CrossesRay(HeadingError(windFromDeg,headingDeg),deltaDeg) ? "tack" else if CrossesRay(HeadingError(windFromDeg+180,headingDeg),deltaDeg) ? "gybe" else "turn";
    }
    calc def CoefficientsValid {
        in maxTurnRateDegS : Real;
        in authoritySpeedMps : Real;
        in minimumSteerSpeedMps : Real;
        in accelerationMps2 : Real;
        in decelerationMps2 : Real;
        in turnSpeedRetention : Real;
        in tackSpeedRetention : Real;
        in gybeSpeedRetention : Real;
        in recoverySpeedRetention : Real;
        return result : Boolean =
            maxTurnRateDegS > 0 and minimumSteerSpeedMps >= 0 and authoritySpeedMps > minimumSteerSpeedMps and accelerationMps2 > 0 and decelerationMps2 > 0
        and turnSpeedRetention >= 0 and turnSpeedRetention <= 1
        and tackSpeedRetention >= 0 and tackSpeedRetention <= 1
        and gybeSpeedRetention >= 0 and gybeSpeedRetention <= 1
        and recoverySpeedRetention >= 0 and recoverySpeedRetention <= 1;
    }
    calc def InitialSpeedValid {
        in speedMps : Real;
        return result : Boolean = speedMps >= 0;
    }
    calc def StepInputsValid {
        in speedMps : Real;
        in targetSpeedMps : Real;
        in intervalS : Real;
        in rudderFraction : Real;
        in kind : String;
        return result : Boolean = speedMps >= 0 and targetSpeedMps >= 0 and intervalS > 0 and rudderFraction >= 0 and rudderFraction <= 1 and (kind == "turn" or kind == "tack" or kind == "gybe" or kind == "recovery");
    }
    calc def Retention {
        in turning : Boolean;
        in kind : String;
        in turnSpeedRetention : Real;
        in tackSpeedRetention : Real;
        in gybeSpeedRetention : Real;
        in recoverySpeedRetention : Real;
        return result : Real = if not turning ? 1 else if kind == "turn" ? turnSpeedRetention else if kind == "tack" ? tackSpeedRetention else if kind == "gybe" ? gybeSpeedRetention else recoverySpeedRetention;
    }
    action def Step {
        doc /* Fresh water-relative state and requested motion. admitted is the explicit domain guard. Rejected inputs produce no numerical result fields; consumers must check admission before reading them. The achieved-heading threshold and maneuver retention are model-owned. This calculation does not observe a physical vessel. */
        in headingDeg : Real;
        in targetPresent : Boolean;
        in targetDeg : Real;
        in speedMps : Real;
        in targetSpeedMps : Real;
        in intervalS : Real;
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
        out commandErrorDeg : Real;
        out turningBefore : Boolean;
        out retentionUsed : Real;
        out speedNextMps : Real;
        out speedMeanMps : Real;
        out turnRateDegS : Real;
        out deltaHeadingDeg : Real;
        out headingNextDeg : Real;
        out turningAfter : Boolean;
        first start;
        then assign admitted := CoefficientsValid(maxTurnRateDegS,authoritySpeedMps,minimumSteerSpeedMps,accelerationMps2,decelerationMps2,turnSpeedRetention,tackSpeedRetention,gybeSpeedRetention,recoverySpeedRetention) and StepInputsValid(speedMps,targetSpeedMps,intervalS,rudderFraction,kind);
        then if admitted {
            action core : BlueDogAnalysisManeuverDynamics::Advance {
                in attribute headingErrorDeg :>> BlueDogAnalysisManeuverDynamics::Advance::headingErrorDeg = commandErrorDeg;
                in attribute speedRetention :>> BlueDogAnalysisManeuverDynamics::Advance::speedRetention = retentionUsed;
                in attribute speedMps :>> BlueDogAnalysisManeuverDynamics::Advance::speedMps = Step::speedMps;
                in attribute targetSpeedMps :>> BlueDogAnalysisManeuverDynamics::Advance::targetSpeedMps = Step::targetSpeedMps;
                in attribute intervalS :>> BlueDogAnalysisManeuverDynamics::Advance::intervalS = Step::intervalS;
                in attribute rudderFraction :>> BlueDogAnalysisManeuverDynamics::Advance::rudderFraction = Step::rudderFraction;
                in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverDynamics::Advance::maxTurnRateDegS = Step::maxTurnRateDegS;
                in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverDynamics::Advance::authoritySpeedMps = Step::authoritySpeedMps;
                in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverDynamics::Advance::minimumSteerSpeedMps = Step::minimumSteerSpeedMps;
                in attribute accelerationMps2 :>> BlueDogAnalysisManeuverDynamics::Advance::accelerationMps2 = Step::accelerationMps2;
                in attribute decelerationMps2 :>> BlueDogAnalysisManeuverDynamics::Advance::decelerationMps2 = Step::decelerationMps2;
            }
            action request {
                assign turningBefore := Turning(headingDeg,targetPresent,targetDeg);
                assign commandErrorDeg := if turningBefore ? HeadingError(targetDeg,headingDeg) else 0;
                assign retentionUsed := Retention(turningBefore,kind,turnSpeedRetention,tackSpeedRetention,gybeSpeedRetention,recoverySpeedRetention);
            }
            action record {
                assign speedNextMps := core.speedNextMps;
                assign speedMeanMps := core.speedMeanMps;
                assign turnRateDegS := core.turnRateDegS;
                assign deltaHeadingDeg := core.deltaHeadingDeg;
                assign headingNextDeg := NormalizeHeading(headingDeg+deltaHeadingDeg);
                assign turningAfter := Turning(headingNextDeg,targetPresent,targetDeg);
            }
            first request;
            succession requestBeforeCore first request then core;
            succession coreBeforeRecord first core then record;
            succession finishStep first record then done;
        }
        then done;
    }
    comment scope about Step, BlueDogCommandScheduling::Evaluate, BlueDogRequirements::trafficSafety /* Achieved-heading observations inform the scheduling guard; neither an assigned duration nor a successful component calculation proves avoidance feasibility or the physical command deadline. */
}
