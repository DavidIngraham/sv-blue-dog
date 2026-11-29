package BlueDogRegressionManeuverSequences {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Input variants for native-versus-adapter comparisons. Expected results come from fresh native execution; no engineering acceptance is asserted.*/
    analysis turnRetention {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant turnRetention: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogAnalysisManeuverSequence::Trace {
            in attribute initialHeadingDeg :>> BlueDogAnalysisManeuverSequence::Trace::initialHeadingDeg = BlueDogRegressionManeuverFixtures::baseline.headingDeg;
            in attribute initialSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::initialSpeedMps = BlueDogRegressionManeuverFixtures::baseline.speedMps;
            in attribute steps :>> BlueDogAnalysisManeuverSequence::Trace::steps = BlueDogRegressionManeuverFixtures::baseline.steps;
            in attribute targetPresent :>> BlueDogAnalysisManeuverSequence::Trace::targetPresent = BlueDogRegressionManeuverFixtures::baseline.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverSequence::Trace::targetDeg = 170;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::targetSpeedMps = BlueDogRegressionManeuverFixtures::baseline.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverSequence::Trace::intervalS = .25;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverSequence::Trace::rudderFraction = BlueDogRegressionManeuverFixtures::baseline.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverSequence::Trace::kind = "turn";
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverSequence::Trace::maxTurnRateDegS = BlueDogRegressionManeuverFixtures::baseline.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::authoritySpeedMps = BlueDogRegressionManeuverFixtures::baseline.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::minimumSteerSpeedMps = BlueDogRegressionManeuverFixtures::baseline.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::accelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::decelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::turnSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::tackSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::gybeSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::recoverySpeedRetention = BlueDogRegressionManeuverFixtures::baseline.recoverySpeedRetention;
        }
    }
    analysis tackRetention {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant tackRetention: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogAnalysisManeuverSequence::Trace {
            in attribute initialHeadingDeg :>> BlueDogAnalysisManeuverSequence::Trace::initialHeadingDeg = BlueDogRegressionManeuverFixtures::baseline.headingDeg;
            in attribute initialSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::initialSpeedMps = BlueDogRegressionManeuverFixtures::baseline.speedMps;
            in attribute steps :>> BlueDogAnalysisManeuverSequence::Trace::steps = BlueDogRegressionManeuverFixtures::baseline.steps;
            in attribute targetPresent :>> BlueDogAnalysisManeuverSequence::Trace::targetPresent = BlueDogRegressionManeuverFixtures::baseline.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverSequence::Trace::targetDeg = 170;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::targetSpeedMps = BlueDogRegressionManeuverFixtures::baseline.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverSequence::Trace::intervalS = .25;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverSequence::Trace::rudderFraction = BlueDogRegressionManeuverFixtures::baseline.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverSequence::Trace::kind = "tack";
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverSequence::Trace::maxTurnRateDegS = BlueDogRegressionManeuverFixtures::baseline.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::authoritySpeedMps = BlueDogRegressionManeuverFixtures::baseline.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::minimumSteerSpeedMps = BlueDogRegressionManeuverFixtures::baseline.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::accelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::decelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::turnSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::tackSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::gybeSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::recoverySpeedRetention = BlueDogRegressionManeuverFixtures::baseline.recoverySpeedRetention;
        }
    }
    analysis gybeRetention {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant gybeRetention: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogAnalysisManeuverSequence::Trace {
            in attribute initialHeadingDeg :>> BlueDogAnalysisManeuverSequence::Trace::initialHeadingDeg = BlueDogRegressionManeuverFixtures::baseline.headingDeg;
            in attribute initialSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::initialSpeedMps = BlueDogRegressionManeuverFixtures::baseline.speedMps;
            in attribute steps :>> BlueDogAnalysisManeuverSequence::Trace::steps = BlueDogRegressionManeuverFixtures::baseline.steps;
            in attribute targetPresent :>> BlueDogAnalysisManeuverSequence::Trace::targetPresent = BlueDogRegressionManeuverFixtures::baseline.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverSequence::Trace::targetDeg = 170;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::targetSpeedMps = BlueDogRegressionManeuverFixtures::baseline.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverSequence::Trace::intervalS = .25;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverSequence::Trace::rudderFraction = BlueDogRegressionManeuverFixtures::baseline.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverSequence::Trace::kind = "gybe";
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverSequence::Trace::maxTurnRateDegS = BlueDogRegressionManeuverFixtures::baseline.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::authoritySpeedMps = BlueDogRegressionManeuverFixtures::baseline.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::minimumSteerSpeedMps = BlueDogRegressionManeuverFixtures::baseline.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::accelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::decelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::turnSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::tackSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::gybeSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::recoverySpeedRetention = BlueDogRegressionManeuverFixtures::baseline.recoverySpeedRetention;
        }
    }
    analysis recoveryRetention {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant recoveryRetention: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogAnalysisManeuverSequence::Trace {
            in attribute initialHeadingDeg :>> BlueDogAnalysisManeuverSequence::Trace::initialHeadingDeg = BlueDogRegressionManeuverFixtures::baseline.headingDeg;
            in attribute initialSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::initialSpeedMps = BlueDogRegressionManeuverFixtures::baseline.speedMps;
            in attribute steps :>> BlueDogAnalysisManeuverSequence::Trace::steps = BlueDogRegressionManeuverFixtures::baseline.steps;
            in attribute targetPresent :>> BlueDogAnalysisManeuverSequence::Trace::targetPresent = BlueDogRegressionManeuverFixtures::baseline.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverSequence::Trace::targetDeg = 170;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::targetSpeedMps = BlueDogRegressionManeuverFixtures::baseline.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverSequence::Trace::intervalS = .25;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverSequence::Trace::rudderFraction = BlueDogRegressionManeuverFixtures::baseline.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverSequence::Trace::kind = "recovery";
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverSequence::Trace::maxTurnRateDegS = BlueDogRegressionManeuverFixtures::baseline.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::authoritySpeedMps = BlueDogRegressionManeuverFixtures::baseline.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::minimumSteerSpeedMps = BlueDogRegressionManeuverFixtures::baseline.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::accelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::decelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::turnSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::tackSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::gybeSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::recoverySpeedRetention = BlueDogRegressionManeuverFixtures::baseline.recoverySpeedRetention;
        }
    }
    analysis lowWaterAuthority {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant lowWaterAuthority: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogAnalysisManeuverSequence::Trace {
            in attribute initialHeadingDeg :>> BlueDogAnalysisManeuverSequence::Trace::initialHeadingDeg = BlueDogRegressionManeuverFixtures::baseline.headingDeg;
            in attribute initialSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::initialSpeedMps = .1;
            in attribute steps :>> BlueDogAnalysisManeuverSequence::Trace::steps = 10;
            in attribute targetPresent :>> BlueDogAnalysisManeuverSequence::Trace::targetPresent = BlueDogRegressionManeuverFixtures::baseline.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverSequence::Trace::targetDeg = BlueDogRegressionManeuverFixtures::baseline.targetDeg;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::targetSpeedMps = .1;
            in attribute intervalS :>> BlueDogAnalysisManeuverSequence::Trace::intervalS = BlueDogRegressionManeuverFixtures::baseline.intervalS;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverSequence::Trace::rudderFraction = BlueDogRegressionManeuverFixtures::baseline.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverSequence::Trace::kind = BlueDogRegressionManeuverFixtures::baseline.kind;
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverSequence::Trace::maxTurnRateDegS = BlueDogRegressionManeuverFixtures::baseline.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::authoritySpeedMps = BlueDogRegressionManeuverFixtures::baseline.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::minimumSteerSpeedMps = BlueDogRegressionManeuverFixtures::baseline.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::accelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::decelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::turnSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::tackSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::gybeSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::recoverySpeedRetention = BlueDogRegressionManeuverFixtures::baseline.recoverySpeedRetention;
        }
    }
    analysis stoppedHull {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant stoppedHull: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogAnalysisManeuverSequence::Trace {
            in attribute initialHeadingDeg :>> BlueDogAnalysisManeuverSequence::Trace::initialHeadingDeg = 45;
            in attribute initialSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::initialSpeedMps = 0;
            in attribute steps :>> BlueDogAnalysisManeuverSequence::Trace::steps = 1;
            in attribute targetPresent :>> BlueDogAnalysisManeuverSequence::Trace::targetPresent = BlueDogRegressionManeuverFixtures::baseline.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverSequence::Trace::targetDeg = 180;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::targetSpeedMps = 0;
            in attribute intervalS :>> BlueDogAnalysisManeuverSequence::Trace::intervalS = BlueDogRegressionManeuverFixtures::baseline.intervalS;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverSequence::Trace::rudderFraction = BlueDogRegressionManeuverFixtures::baseline.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverSequence::Trace::kind = BlueDogRegressionManeuverFixtures::baseline.kind;
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverSequence::Trace::maxTurnRateDegS = BlueDogRegressionManeuverFixtures::baseline.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::authoritySpeedMps = BlueDogRegressionManeuverFixtures::baseline.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::minimumSteerSpeedMps = BlueDogRegressionManeuverFixtures::baseline.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::accelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::decelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::turnSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::tackSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::gybeSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::recoverySpeedRetention = BlueDogRegressionManeuverFixtures::baseline.recoverySpeedRetention;
        }
    }
    analysis failedRudder {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant failedRudder: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogAnalysisManeuverSequence::Trace {
            in attribute initialHeadingDeg :>> BlueDogAnalysisManeuverSequence::Trace::initialHeadingDeg = BlueDogRegressionManeuverFixtures::baseline.headingDeg;
            in attribute initialSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::initialSpeedMps = BlueDogRegressionManeuverFixtures::baseline.speedMps;
            in attribute steps :>> BlueDogAnalysisManeuverSequence::Trace::steps = 10;
            in attribute targetPresent :>> BlueDogAnalysisManeuverSequence::Trace::targetPresent = BlueDogRegressionManeuverFixtures::baseline.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverSequence::Trace::targetDeg = BlueDogRegressionManeuverFixtures::baseline.targetDeg;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::targetSpeedMps = BlueDogRegressionManeuverFixtures::baseline.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverSequence::Trace::intervalS = BlueDogRegressionManeuverFixtures::baseline.intervalS;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverSequence::Trace::rudderFraction = 0;
            in attribute kind :>> BlueDogAnalysisManeuverSequence::Trace::kind = BlueDogRegressionManeuverFixtures::baseline.kind;
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverSequence::Trace::maxTurnRateDegS = BlueDogRegressionManeuverFixtures::baseline.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::authoritySpeedMps = BlueDogRegressionManeuverFixtures::baseline.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::minimumSteerSpeedMps = BlueDogRegressionManeuverFixtures::baseline.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::accelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::decelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::turnSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::tackSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::gybeSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::recoverySpeedRetention = BlueDogRegressionManeuverFixtures::baseline.recoverySpeedRetention;
        }
    }
    analysis coarseCompletion {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant coarseCompletion: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogAnalysisManeuverSequence::Trace {
            in attribute initialHeadingDeg :>> BlueDogAnalysisManeuverSequence::Trace::initialHeadingDeg = BlueDogRegressionManeuverFixtures::baseline.headingDeg;
            in attribute initialSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::initialSpeedMps = BlueDogRegressionManeuverFixtures::baseline.speedMps;
            in attribute steps :>> BlueDogAnalysisManeuverSequence::Trace::steps = 60;
            in attribute targetPresent :>> BlueDogAnalysisManeuverSequence::Trace::targetPresent = BlueDogRegressionManeuverFixtures::baseline.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverSequence::Trace::targetDeg = BlueDogRegressionManeuverFixtures::baseline.targetDeg;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::targetSpeedMps = BlueDogRegressionManeuverFixtures::baseline.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverSequence::Trace::intervalS = .5;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverSequence::Trace::rudderFraction = BlueDogRegressionManeuverFixtures::baseline.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverSequence::Trace::kind = BlueDogRegressionManeuverFixtures::baseline.kind;
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverSequence::Trace::maxTurnRateDegS = BlueDogRegressionManeuverFixtures::baseline.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::authoritySpeedMps = BlueDogRegressionManeuverFixtures::baseline.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::minimumSteerSpeedMps = BlueDogRegressionManeuverFixtures::baseline.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::accelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::decelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::turnSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::tackSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::gybeSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::recoverySpeedRetention = BlueDogRegressionManeuverFixtures::baseline.recoverySpeedRetention;
        }
    }
    analysis fineCompletion {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant fineCompletion: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogAnalysisManeuverSequence::Trace {
            in attribute initialHeadingDeg :>> BlueDogAnalysisManeuverSequence::Trace::initialHeadingDeg = BlueDogRegressionManeuverFixtures::baseline.headingDeg;
            in attribute initialSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::initialSpeedMps = BlueDogRegressionManeuverFixtures::baseline.speedMps;
            in attribute steps :>> BlueDogAnalysisManeuverSequence::Trace::steps = 120;
            in attribute targetPresent :>> BlueDogAnalysisManeuverSequence::Trace::targetPresent = BlueDogRegressionManeuverFixtures::baseline.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverSequence::Trace::targetDeg = BlueDogRegressionManeuverFixtures::baseline.targetDeg;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::targetSpeedMps = BlueDogRegressionManeuverFixtures::baseline.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverSequence::Trace::intervalS = .25;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverSequence::Trace::rudderFraction = BlueDogRegressionManeuverFixtures::baseline.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverSequence::Trace::kind = BlueDogRegressionManeuverFixtures::baseline.kind;
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverSequence::Trace::maxTurnRateDegS = BlueDogRegressionManeuverFixtures::baseline.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::authoritySpeedMps = BlueDogRegressionManeuverFixtures::baseline.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::minimumSteerSpeedMps = BlueDogRegressionManeuverFixtures::baseline.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::accelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::decelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::turnSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::tackSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::gybeSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::recoverySpeedRetention = BlueDogRegressionManeuverFixtures::baseline.recoverySpeedRetention;
        }
    }
    analysis unfinishedTurn {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant unfinishedTurn: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogAnalysisManeuverSequence::Trace {
            in attribute initialHeadingDeg :>> BlueDogAnalysisManeuverSequence::Trace::initialHeadingDeg = BlueDogRegressionManeuverFixtures::baseline.headingDeg;
            in attribute initialSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::initialSpeedMps = BlueDogRegressionManeuverFixtures::baseline.speedMps;
            in attribute steps :>> BlueDogAnalysisManeuverSequence::Trace::steps = 16;
            in attribute targetPresent :>> BlueDogAnalysisManeuverSequence::Trace::targetPresent = BlueDogRegressionManeuverFixtures::baseline.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverSequence::Trace::targetDeg = BlueDogRegressionManeuverFixtures::baseline.targetDeg;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::targetSpeedMps = BlueDogRegressionManeuverFixtures::baseline.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverSequence::Trace::intervalS = BlueDogRegressionManeuverFixtures::baseline.intervalS;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverSequence::Trace::rudderFraction = BlueDogRegressionManeuverFixtures::baseline.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverSequence::Trace::kind = BlueDogRegressionManeuverFixtures::baseline.kind;
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverSequence::Trace::maxTurnRateDegS = BlueDogRegressionManeuverFixtures::baseline.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::authoritySpeedMps = BlueDogRegressionManeuverFixtures::baseline.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::minimumSteerSpeedMps = BlueDogRegressionManeuverFixtures::baseline.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::accelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::decelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::turnSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::tackSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::gybeSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::recoverySpeedRetention = BlueDogRegressionManeuverFixtures::baseline.recoverySpeedRetention;
        }
    }
}
