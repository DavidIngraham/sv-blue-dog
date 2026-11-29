package BlueDogRegressionManeuverDomains {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Input variants for native-versus-adapter comparisons. Expected results come from fresh native execution; no engineering acceptance is asserted.*/
    analysis excessRetention {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant excessRetention: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogAnalysisManeuverExecution::Step {
            in attribute headingDeg :>> BlueDogAnalysisManeuverExecution::Step::headingDeg = BlueDogRegressionManeuverFixtures::baseline.headingDeg;
            in attribute targetPresent :>> BlueDogAnalysisManeuverExecution::Step::targetPresent = BlueDogRegressionManeuverFixtures::baseline.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverExecution::Step::targetDeg = BlueDogRegressionManeuverFixtures::baseline.targetDeg;
            in attribute speedMps :>> BlueDogAnalysisManeuverExecution::Step::speedMps = BlueDogRegressionManeuverFixtures::baseline.speedMps;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::targetSpeedMps = BlueDogRegressionManeuverFixtures::baseline.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverExecution::Step::intervalS = BlueDogRegressionManeuverFixtures::baseline.intervalS;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverExecution::Step::rudderFraction = BlueDogRegressionManeuverFixtures::baseline.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverExecution::Step::kind = BlueDogRegressionManeuverFixtures::baseline.kind;
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverExecution::Step::maxTurnRateDegS = BlueDogRegressionManeuverFixtures::baseline.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverExecution::Step::authoritySpeedMps = BlueDogRegressionManeuverFixtures::baseline.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::minimumSteerSpeedMps = BlueDogRegressionManeuverFixtures::baseline.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::accelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::decelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::turnSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::tackSpeedRetention = 1.1;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::gybeSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::recoverySpeedRetention = BlueDogRegressionManeuverFixtures::baseline.recoverySpeedRetention;
        }
    }
    analysis negativeRetention {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant negativeRetention: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogAnalysisManeuverExecution::Step {
            in attribute headingDeg :>> BlueDogAnalysisManeuverExecution::Step::headingDeg = BlueDogRegressionManeuverFixtures::baseline.headingDeg;
            in attribute targetPresent :>> BlueDogAnalysisManeuverExecution::Step::targetPresent = BlueDogRegressionManeuverFixtures::baseline.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverExecution::Step::targetDeg = BlueDogRegressionManeuverFixtures::baseline.targetDeg;
            in attribute speedMps :>> BlueDogAnalysisManeuverExecution::Step::speedMps = BlueDogRegressionManeuverFixtures::baseline.speedMps;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::targetSpeedMps = BlueDogRegressionManeuverFixtures::baseline.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverExecution::Step::intervalS = BlueDogRegressionManeuverFixtures::baseline.intervalS;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverExecution::Step::rudderFraction = BlueDogRegressionManeuverFixtures::baseline.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverExecution::Step::kind = BlueDogRegressionManeuverFixtures::baseline.kind;
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverExecution::Step::maxTurnRateDegS = BlueDogRegressionManeuverFixtures::baseline.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverExecution::Step::authoritySpeedMps = BlueDogRegressionManeuverFixtures::baseline.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::minimumSteerSpeedMps = BlueDogRegressionManeuverFixtures::baseline.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::accelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::decelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::turnSpeedRetention = -0.1;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::tackSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::gybeSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::recoverySpeedRetention = BlueDogRegressionManeuverFixtures::baseline.recoverySpeedRetention;
        }
    }
    analysis unorderedAuthority {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant unorderedAuthority: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogAnalysisManeuverExecution::Step {
            in attribute headingDeg :>> BlueDogAnalysisManeuverExecution::Step::headingDeg = BlueDogRegressionManeuverFixtures::baseline.headingDeg;
            in attribute targetPresent :>> BlueDogAnalysisManeuverExecution::Step::targetPresent = BlueDogRegressionManeuverFixtures::baseline.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverExecution::Step::targetDeg = BlueDogRegressionManeuverFixtures::baseline.targetDeg;
            in attribute speedMps :>> BlueDogAnalysisManeuverExecution::Step::speedMps = BlueDogRegressionManeuverFixtures::baseline.speedMps;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::targetSpeedMps = BlueDogRegressionManeuverFixtures::baseline.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverExecution::Step::intervalS = BlueDogRegressionManeuverFixtures::baseline.intervalS;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverExecution::Step::rudderFraction = BlueDogRegressionManeuverFixtures::baseline.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverExecution::Step::kind = BlueDogRegressionManeuverFixtures::baseline.kind;
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverExecution::Step::maxTurnRateDegS = BlueDogRegressionManeuverFixtures::baseline.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverExecution::Step::authoritySpeedMps = 0.1;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::minimumSteerSpeedMps = BlueDogRegressionManeuverFixtures::baseline.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::accelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::decelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::turnSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::tackSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::gybeSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::recoverySpeedRetention = BlueDogRegressionManeuverFixtures::baseline.recoverySpeedRetention;
        }
    }
    analysis zeroYawLimit {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant zeroYawLimit: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogAnalysisManeuverExecution::Step {
            in attribute headingDeg :>> BlueDogAnalysisManeuverExecution::Step::headingDeg = BlueDogRegressionManeuverFixtures::baseline.headingDeg;
            in attribute targetPresent :>> BlueDogAnalysisManeuverExecution::Step::targetPresent = BlueDogRegressionManeuverFixtures::baseline.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverExecution::Step::targetDeg = BlueDogRegressionManeuverFixtures::baseline.targetDeg;
            in attribute speedMps :>> BlueDogAnalysisManeuverExecution::Step::speedMps = BlueDogRegressionManeuverFixtures::baseline.speedMps;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::targetSpeedMps = BlueDogRegressionManeuverFixtures::baseline.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverExecution::Step::intervalS = BlueDogRegressionManeuverFixtures::baseline.intervalS;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverExecution::Step::rudderFraction = BlueDogRegressionManeuverFixtures::baseline.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverExecution::Step::kind = BlueDogRegressionManeuverFixtures::baseline.kind;
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverExecution::Step::maxTurnRateDegS = 0;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverExecution::Step::authoritySpeedMps = BlueDogRegressionManeuverFixtures::baseline.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::minimumSteerSpeedMps = BlueDogRegressionManeuverFixtures::baseline.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::accelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::decelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::turnSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::tackSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::gybeSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::recoverySpeedRetention = BlueDogRegressionManeuverFixtures::baseline.recoverySpeedRetention;
        }
    }
    analysis zeroAcceleration {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant zeroAcceleration: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogAnalysisManeuverExecution::Step {
            in attribute headingDeg :>> BlueDogAnalysisManeuverExecution::Step::headingDeg = BlueDogRegressionManeuverFixtures::baseline.headingDeg;
            in attribute targetPresent :>> BlueDogAnalysisManeuverExecution::Step::targetPresent = BlueDogRegressionManeuverFixtures::baseline.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverExecution::Step::targetDeg = BlueDogRegressionManeuverFixtures::baseline.targetDeg;
            in attribute speedMps :>> BlueDogAnalysisManeuverExecution::Step::speedMps = BlueDogRegressionManeuverFixtures::baseline.speedMps;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::targetSpeedMps = BlueDogRegressionManeuverFixtures::baseline.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverExecution::Step::intervalS = BlueDogRegressionManeuverFixtures::baseline.intervalS;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverExecution::Step::rudderFraction = BlueDogRegressionManeuverFixtures::baseline.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverExecution::Step::kind = BlueDogRegressionManeuverFixtures::baseline.kind;
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverExecution::Step::maxTurnRateDegS = BlueDogRegressionManeuverFixtures::baseline.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverExecution::Step::authoritySpeedMps = BlueDogRegressionManeuverFixtures::baseline.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::minimumSteerSpeedMps = BlueDogRegressionManeuverFixtures::baseline.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::accelerationMps2 = 0;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::decelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::turnSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::tackSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::gybeSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::recoverySpeedRetention = BlueDogRegressionManeuverFixtures::baseline.recoverySpeedRetention;
        }
    }
    analysis zeroDeceleration {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant zeroDeceleration: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogAnalysisManeuverExecution::Step {
            in attribute headingDeg :>> BlueDogAnalysisManeuverExecution::Step::headingDeg = BlueDogRegressionManeuverFixtures::baseline.headingDeg;
            in attribute targetPresent :>> BlueDogAnalysisManeuverExecution::Step::targetPresent = BlueDogRegressionManeuverFixtures::baseline.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverExecution::Step::targetDeg = BlueDogRegressionManeuverFixtures::baseline.targetDeg;
            in attribute speedMps :>> BlueDogAnalysisManeuverExecution::Step::speedMps = BlueDogRegressionManeuverFixtures::baseline.speedMps;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::targetSpeedMps = BlueDogRegressionManeuverFixtures::baseline.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverExecution::Step::intervalS = BlueDogRegressionManeuverFixtures::baseline.intervalS;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverExecution::Step::rudderFraction = BlueDogRegressionManeuverFixtures::baseline.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverExecution::Step::kind = BlueDogRegressionManeuverFixtures::baseline.kind;
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverExecution::Step::maxTurnRateDegS = BlueDogRegressionManeuverFixtures::baseline.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverExecution::Step::authoritySpeedMps = BlueDogRegressionManeuverFixtures::baseline.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::minimumSteerSpeedMps = BlueDogRegressionManeuverFixtures::baseline.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::accelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::decelerationMps2 = 0;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::turnSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::tackSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::gybeSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::recoverySpeedRetention = BlueDogRegressionManeuverFixtures::baseline.recoverySpeedRetention;
        }
    }
    analysis negativeSteerSpeed {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant negativeSteerSpeed: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogAnalysisManeuverExecution::Step {
            in attribute headingDeg :>> BlueDogAnalysisManeuverExecution::Step::headingDeg = BlueDogRegressionManeuverFixtures::baseline.headingDeg;
            in attribute targetPresent :>> BlueDogAnalysisManeuverExecution::Step::targetPresent = BlueDogRegressionManeuverFixtures::baseline.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverExecution::Step::targetDeg = BlueDogRegressionManeuverFixtures::baseline.targetDeg;
            in attribute speedMps :>> BlueDogAnalysisManeuverExecution::Step::speedMps = BlueDogRegressionManeuverFixtures::baseline.speedMps;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::targetSpeedMps = BlueDogRegressionManeuverFixtures::baseline.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverExecution::Step::intervalS = BlueDogRegressionManeuverFixtures::baseline.intervalS;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverExecution::Step::rudderFraction = BlueDogRegressionManeuverFixtures::baseline.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverExecution::Step::kind = BlueDogRegressionManeuverFixtures::baseline.kind;
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverExecution::Step::maxTurnRateDegS = BlueDogRegressionManeuverFixtures::baseline.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverExecution::Step::authoritySpeedMps = BlueDogRegressionManeuverFixtures::baseline.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::minimumSteerSpeedMps = -0.1;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::accelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::decelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::turnSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::tackSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::gybeSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::recoverySpeedRetention = BlueDogRegressionManeuverFixtures::baseline.recoverySpeedRetention;
        }
    }
    analysis negativeSpeed {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant negativeSpeed: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogAnalysisManeuverExecution::Step {
            in attribute headingDeg :>> BlueDogAnalysisManeuverExecution::Step::headingDeg = BlueDogRegressionManeuverFixtures::baseline.headingDeg;
            in attribute targetPresent :>> BlueDogAnalysisManeuverExecution::Step::targetPresent = BlueDogRegressionManeuverFixtures::baseline.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverExecution::Step::targetDeg = BlueDogRegressionManeuverFixtures::baseline.targetDeg;
            in attribute speedMps :>> BlueDogAnalysisManeuverExecution::Step::speedMps = -1;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::targetSpeedMps = BlueDogRegressionManeuverFixtures::baseline.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverExecution::Step::intervalS = BlueDogRegressionManeuverFixtures::baseline.intervalS;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverExecution::Step::rudderFraction = BlueDogRegressionManeuverFixtures::baseline.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverExecution::Step::kind = BlueDogRegressionManeuverFixtures::baseline.kind;
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverExecution::Step::maxTurnRateDegS = BlueDogRegressionManeuverFixtures::baseline.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverExecution::Step::authoritySpeedMps = BlueDogRegressionManeuverFixtures::baseline.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::minimumSteerSpeedMps = BlueDogRegressionManeuverFixtures::baseline.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::accelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::decelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::turnSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::tackSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::gybeSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::recoverySpeedRetention = BlueDogRegressionManeuverFixtures::baseline.recoverySpeedRetention;
        }
    }
    analysis negativeTargetSpeed {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant negativeTargetSpeed: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogAnalysisManeuverExecution::Step {
            in attribute headingDeg :>> BlueDogAnalysisManeuverExecution::Step::headingDeg = BlueDogRegressionManeuverFixtures::baseline.headingDeg;
            in attribute targetPresent :>> BlueDogAnalysisManeuverExecution::Step::targetPresent = BlueDogRegressionManeuverFixtures::baseline.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverExecution::Step::targetDeg = BlueDogRegressionManeuverFixtures::baseline.targetDeg;
            in attribute speedMps :>> BlueDogAnalysisManeuverExecution::Step::speedMps = BlueDogRegressionManeuverFixtures::baseline.speedMps;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::targetSpeedMps = -1;
            in attribute intervalS :>> BlueDogAnalysisManeuverExecution::Step::intervalS = BlueDogRegressionManeuverFixtures::baseline.intervalS;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverExecution::Step::rudderFraction = BlueDogRegressionManeuverFixtures::baseline.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverExecution::Step::kind = BlueDogRegressionManeuverFixtures::baseline.kind;
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverExecution::Step::maxTurnRateDegS = BlueDogRegressionManeuverFixtures::baseline.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverExecution::Step::authoritySpeedMps = BlueDogRegressionManeuverFixtures::baseline.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::minimumSteerSpeedMps = BlueDogRegressionManeuverFixtures::baseline.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::accelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::decelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::turnSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::tackSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::gybeSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::recoverySpeedRetention = BlueDogRegressionManeuverFixtures::baseline.recoverySpeedRetention;
        }
    }
    analysis zeroInterval {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant zeroInterval: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogAnalysisManeuverExecution::Step {
            in attribute headingDeg :>> BlueDogAnalysisManeuverExecution::Step::headingDeg = BlueDogRegressionManeuverFixtures::baseline.headingDeg;
            in attribute targetPresent :>> BlueDogAnalysisManeuverExecution::Step::targetPresent = BlueDogRegressionManeuverFixtures::baseline.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverExecution::Step::targetDeg = BlueDogRegressionManeuverFixtures::baseline.targetDeg;
            in attribute speedMps :>> BlueDogAnalysisManeuverExecution::Step::speedMps = BlueDogRegressionManeuverFixtures::baseline.speedMps;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::targetSpeedMps = BlueDogRegressionManeuverFixtures::baseline.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverExecution::Step::intervalS = 0;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverExecution::Step::rudderFraction = BlueDogRegressionManeuverFixtures::baseline.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverExecution::Step::kind = BlueDogRegressionManeuverFixtures::baseline.kind;
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverExecution::Step::maxTurnRateDegS = BlueDogRegressionManeuverFixtures::baseline.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverExecution::Step::authoritySpeedMps = BlueDogRegressionManeuverFixtures::baseline.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::minimumSteerSpeedMps = BlueDogRegressionManeuverFixtures::baseline.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::accelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::decelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::turnSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::tackSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::gybeSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::recoverySpeedRetention = BlueDogRegressionManeuverFixtures::baseline.recoverySpeedRetention;
        }
    }
    analysis negativeInterval {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant negativeInterval: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogAnalysisManeuverExecution::Step {
            in attribute headingDeg :>> BlueDogAnalysisManeuverExecution::Step::headingDeg = BlueDogRegressionManeuverFixtures::baseline.headingDeg;
            in attribute targetPresent :>> BlueDogAnalysisManeuverExecution::Step::targetPresent = BlueDogRegressionManeuverFixtures::baseline.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverExecution::Step::targetDeg = BlueDogRegressionManeuverFixtures::baseline.targetDeg;
            in attribute speedMps :>> BlueDogAnalysisManeuverExecution::Step::speedMps = BlueDogRegressionManeuverFixtures::baseline.speedMps;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::targetSpeedMps = BlueDogRegressionManeuverFixtures::baseline.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverExecution::Step::intervalS = -1;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverExecution::Step::rudderFraction = BlueDogRegressionManeuverFixtures::baseline.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverExecution::Step::kind = BlueDogRegressionManeuverFixtures::baseline.kind;
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverExecution::Step::maxTurnRateDegS = BlueDogRegressionManeuverFixtures::baseline.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverExecution::Step::authoritySpeedMps = BlueDogRegressionManeuverFixtures::baseline.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::minimumSteerSpeedMps = BlueDogRegressionManeuverFixtures::baseline.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::accelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::decelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::turnSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::tackSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::gybeSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::recoverySpeedRetention = BlueDogRegressionManeuverFixtures::baseline.recoverySpeedRetention;
        }
    }
    analysis negativeRudder {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant negativeRudder: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogAnalysisManeuverExecution::Step {
            in attribute headingDeg :>> BlueDogAnalysisManeuverExecution::Step::headingDeg = BlueDogRegressionManeuverFixtures::baseline.headingDeg;
            in attribute targetPresent :>> BlueDogAnalysisManeuverExecution::Step::targetPresent = BlueDogRegressionManeuverFixtures::baseline.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverExecution::Step::targetDeg = BlueDogRegressionManeuverFixtures::baseline.targetDeg;
            in attribute speedMps :>> BlueDogAnalysisManeuverExecution::Step::speedMps = BlueDogRegressionManeuverFixtures::baseline.speedMps;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::targetSpeedMps = BlueDogRegressionManeuverFixtures::baseline.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverExecution::Step::intervalS = BlueDogRegressionManeuverFixtures::baseline.intervalS;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverExecution::Step::rudderFraction = -0.1;
            in attribute kind :>> BlueDogAnalysisManeuverExecution::Step::kind = BlueDogRegressionManeuverFixtures::baseline.kind;
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverExecution::Step::maxTurnRateDegS = BlueDogRegressionManeuverFixtures::baseline.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverExecution::Step::authoritySpeedMps = BlueDogRegressionManeuverFixtures::baseline.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::minimumSteerSpeedMps = BlueDogRegressionManeuverFixtures::baseline.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::accelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::decelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::turnSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::tackSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::gybeSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::recoverySpeedRetention = BlueDogRegressionManeuverFixtures::baseline.recoverySpeedRetention;
        }
    }
    analysis excessRudder {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant excessRudder: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogAnalysisManeuverExecution::Step {
            in attribute headingDeg :>> BlueDogAnalysisManeuverExecution::Step::headingDeg = BlueDogRegressionManeuverFixtures::baseline.headingDeg;
            in attribute targetPresent :>> BlueDogAnalysisManeuverExecution::Step::targetPresent = BlueDogRegressionManeuverFixtures::baseline.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverExecution::Step::targetDeg = BlueDogRegressionManeuverFixtures::baseline.targetDeg;
            in attribute speedMps :>> BlueDogAnalysisManeuverExecution::Step::speedMps = BlueDogRegressionManeuverFixtures::baseline.speedMps;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::targetSpeedMps = BlueDogRegressionManeuverFixtures::baseline.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverExecution::Step::intervalS = BlueDogRegressionManeuverFixtures::baseline.intervalS;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverExecution::Step::rudderFraction = 1.1;
            in attribute kind :>> BlueDogAnalysisManeuverExecution::Step::kind = BlueDogRegressionManeuverFixtures::baseline.kind;
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverExecution::Step::maxTurnRateDegS = BlueDogRegressionManeuverFixtures::baseline.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverExecution::Step::authoritySpeedMps = BlueDogRegressionManeuverFixtures::baseline.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::minimumSteerSpeedMps = BlueDogRegressionManeuverFixtures::baseline.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::accelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::decelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::turnSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::tackSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::gybeSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::recoverySpeedRetention = BlueDogRegressionManeuverFixtures::baseline.recoverySpeedRetention;
        }
    }
    analysis unknownKind {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant unknownKind: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogAnalysisManeuverExecution::Step {
            in attribute headingDeg :>> BlueDogAnalysisManeuverExecution::Step::headingDeg = BlueDogRegressionManeuverFixtures::baseline.headingDeg;
            in attribute targetPresent :>> BlueDogAnalysisManeuverExecution::Step::targetPresent = BlueDogRegressionManeuverFixtures::baseline.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverExecution::Step::targetDeg = BlueDogRegressionManeuverFixtures::baseline.targetDeg;
            in attribute speedMps :>> BlueDogAnalysisManeuverExecution::Step::speedMps = BlueDogRegressionManeuverFixtures::baseline.speedMps;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::targetSpeedMps = BlueDogRegressionManeuverFixtures::baseline.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverExecution::Step::intervalS = BlueDogRegressionManeuverFixtures::baseline.intervalS;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverExecution::Step::rudderFraction = BlueDogRegressionManeuverFixtures::baseline.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverExecution::Step::kind = "unsupported";
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverExecution::Step::maxTurnRateDegS = BlueDogRegressionManeuverFixtures::baseline.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverExecution::Step::authoritySpeedMps = BlueDogRegressionManeuverFixtures::baseline.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverExecution::Step::minimumSteerSpeedMps = BlueDogRegressionManeuverFixtures::baseline.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::accelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverExecution::Step::decelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::turnSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::tackSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::gybeSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverExecution::Step::recoverySpeedRetention = BlueDogRegressionManeuverFixtures::baseline.recoverySpeedRetention;
        }
    }
}
