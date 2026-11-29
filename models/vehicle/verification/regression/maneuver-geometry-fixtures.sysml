package BlueDogRegressionManeuverGeometryFixtures {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Independent model-validation scenarios. Synthetic observations and reference expectations do not qualify a vessel or accept physical evidence.*/
    analysis lowWater : BlueDogRegressionManeuverGeometryTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionManeuverGeometryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute steps :>> BlueDogRegressionManeuverGeometryTool::Inputs::steps = 10;
        out attribute initialSpeedMps :>> BlueDogRegressionManeuverGeometryTool::Inputs::initialSpeedMps = 0.1;
        out attribute targetSpeedMps :>> BlueDogRegressionManeuverGeometryTool::Inputs::targetSpeedMps = 0.1;
        out attribute currentMps :>> BlueDogRegressionManeuverGeometryTool::Inputs::currentMps [*] = (1,0);
        out attribute motionScenario :>> BlueDogRegressionManeuverGeometryTool::Inputs::motionScenario = "BlueDogRegressionManeuverGeometryFixtures::lowWaterMotion";
    }
    analysis lowWaterMotion {
        subject vessel = BlueDogRegressionManeuverGeometryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action motion : BlueDogAnalysisManeuverSequence::Trace {
            in attribute initialHeadingDeg :>> BlueDogAnalysisManeuverSequence::Trace::initialHeadingDeg = BlueDogRegressionManeuverGeometryFixtures::lowWater.initialHeadingDeg;
            in attribute initialSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::initialSpeedMps = BlueDogRegressionManeuverGeometryFixtures::lowWater.initialSpeedMps;
            in attribute steps :>> BlueDogAnalysisManeuverSequence::Trace::steps = BlueDogRegressionManeuverGeometryFixtures::lowWater.steps;
            in attribute targetPresent :>> BlueDogAnalysisManeuverSequence::Trace::targetPresent = BlueDogRegressionManeuverGeometryFixtures::lowWater.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverSequence::Trace::targetDeg = BlueDogRegressionManeuverGeometryFixtures::lowWater.targetDeg;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::targetSpeedMps = BlueDogRegressionManeuverGeometryFixtures::lowWater.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverSequence::Trace::intervalS = BlueDogRegressionManeuverGeometryFixtures::lowWater.intervalS;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverSequence::Trace::rudderFraction = BlueDogRegressionManeuverGeometryFixtures::lowWater.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverSequence::Trace::kind = BlueDogRegressionManeuverGeometryFixtures::lowWater.kind;
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverSequence::Trace::maxTurnRateDegS = BlueDogRegressionManeuverGeometryFixtures::lowWater.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::authoritySpeedMps = BlueDogRegressionManeuverGeometryFixtures::lowWater.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::minimumSteerSpeedMps = BlueDogRegressionManeuverGeometryFixtures::lowWater.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::accelerationMps2 = BlueDogRegressionManeuverGeometryFixtures::lowWater.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::decelerationMps2 = BlueDogRegressionManeuverGeometryFixtures::lowWater.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::turnSpeedRetention = BlueDogRegressionManeuverGeometryFixtures::lowWater.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::tackSpeedRetention = BlueDogRegressionManeuverGeometryFixtures::lowWater.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::gybeSpeedRetention = BlueDogRegressionManeuverGeometryFixtures::lowWater.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::recoverySpeedRetention = BlueDogRegressionManeuverGeometryFixtures::lowWater.recoverySpeedRetention;
        }
        out attribute initialNormalizedHeading : Real = motion.initialNormalizedHeading;
        out attribute headingHistory : Real [*] ordered nonunique = motion.headingHistory;
        out attribute meanSpeedHistory : Real [*] ordered nonunique = motion.meanSpeedHistory;
        out attribute deltaHistory : Real [*] ordered nonunique = motion.deltaHistory;
        out attribute turnRateHistory : Real [*] ordered nonunique = motion.turnRateHistory;
        out attribute turningHistory : Boolean [*] ordered nonunique = motion.turningHistory;
        out attribute completionSeconds : Real [0..1] = motion.completionSeconds;
        objective expected {
            require constraint { motion.admitted }
        }
    }
    analysis stopped : BlueDogRegressionManeuverGeometryTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionManeuverGeometryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute steps :>> BlueDogRegressionManeuverGeometryTool::Inputs::steps = 1;
        out attribute initialHeadingDeg :>> BlueDogRegressionManeuverGeometryTool::Inputs::initialHeadingDeg = 45;
        out attribute initialSpeedMps :>> BlueDogRegressionManeuverGeometryTool::Inputs::initialSpeedMps = 0;
        out attribute targetDeg :>> BlueDogRegressionManeuverGeometryTool::Inputs::targetDeg = 180;
        out attribute targetSpeedMps :>> BlueDogRegressionManeuverGeometryTool::Inputs::targetSpeedMps = 0;
        out attribute currentMps :>> BlueDogRegressionManeuverGeometryTool::Inputs::currentMps [*] = (1,0);
        out attribute motionScenario :>> BlueDogRegressionManeuverGeometryTool::Inputs::motionScenario = "BlueDogRegressionManeuverGeometryFixtures::stoppedMotion";
    }
    analysis stoppedMotion {
        subject vessel = BlueDogRegressionManeuverGeometryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action motion : BlueDogAnalysisManeuverSequence::Trace {
            in attribute initialHeadingDeg :>> BlueDogAnalysisManeuverSequence::Trace::initialHeadingDeg = BlueDogRegressionManeuverGeometryFixtures::stopped.initialHeadingDeg;
            in attribute initialSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::initialSpeedMps = BlueDogRegressionManeuverGeometryFixtures::stopped.initialSpeedMps;
            in attribute steps :>> BlueDogAnalysisManeuverSequence::Trace::steps = BlueDogRegressionManeuverGeometryFixtures::stopped.steps;
            in attribute targetPresent :>> BlueDogAnalysisManeuverSequence::Trace::targetPresent = BlueDogRegressionManeuverGeometryFixtures::stopped.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverSequence::Trace::targetDeg = BlueDogRegressionManeuverGeometryFixtures::stopped.targetDeg;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::targetSpeedMps = BlueDogRegressionManeuverGeometryFixtures::stopped.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverSequence::Trace::intervalS = BlueDogRegressionManeuverGeometryFixtures::stopped.intervalS;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverSequence::Trace::rudderFraction = BlueDogRegressionManeuverGeometryFixtures::stopped.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverSequence::Trace::kind = BlueDogRegressionManeuverGeometryFixtures::stopped.kind;
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverSequence::Trace::maxTurnRateDegS = BlueDogRegressionManeuverGeometryFixtures::stopped.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::authoritySpeedMps = BlueDogRegressionManeuverGeometryFixtures::stopped.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::minimumSteerSpeedMps = BlueDogRegressionManeuverGeometryFixtures::stopped.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::accelerationMps2 = BlueDogRegressionManeuverGeometryFixtures::stopped.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::decelerationMps2 = BlueDogRegressionManeuverGeometryFixtures::stopped.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::turnSpeedRetention = BlueDogRegressionManeuverGeometryFixtures::stopped.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::tackSpeedRetention = BlueDogRegressionManeuverGeometryFixtures::stopped.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::gybeSpeedRetention = BlueDogRegressionManeuverGeometryFixtures::stopped.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::recoverySpeedRetention = BlueDogRegressionManeuverGeometryFixtures::stopped.recoverySpeedRetention;
        }
        out attribute initialNormalizedHeading : Real = motion.initialNormalizedHeading;
        out attribute headingHistory : Real [*] ordered nonunique = motion.headingHistory;
        out attribute meanSpeedHistory : Real [*] ordered nonunique = motion.meanSpeedHistory;
        out attribute deltaHistory : Real [*] ordered nonunique = motion.deltaHistory;
        out attribute turnRateHistory : Real [*] ordered nonunique = motion.turnRateHistory;
        out attribute turningHistory : Boolean [*] ordered nonunique = motion.turningHistory;
        out attribute completionSeconds : Real [0..1] = motion.completionSeconds;
        objective expected {
            require constraint { motion.admitted }
        }
    }
    analysis coarse : BlueDogRegressionManeuverGeometryTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionManeuverGeometryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute steps :>> BlueDogRegressionManeuverGeometryTool::Inputs::steps = 60;
        out attribute intervalS :>> BlueDogRegressionManeuverGeometryTool::Inputs::intervalS = 0.5;
        out attribute motionScenario :>> BlueDogRegressionManeuverGeometryTool::Inputs::motionScenario = "BlueDogRegressionManeuverGeometryFixtures::coarseMotion";
    }
    analysis coarseMotion {
        subject vessel = BlueDogRegressionManeuverGeometryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action motion : BlueDogAnalysisManeuverSequence::Trace {
            in attribute initialHeadingDeg :>> BlueDogAnalysisManeuverSequence::Trace::initialHeadingDeg = BlueDogRegressionManeuverGeometryFixtures::coarse.initialHeadingDeg;
            in attribute initialSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::initialSpeedMps = BlueDogRegressionManeuverGeometryFixtures::coarse.initialSpeedMps;
            in attribute steps :>> BlueDogAnalysisManeuverSequence::Trace::steps = BlueDogRegressionManeuverGeometryFixtures::coarse.steps;
            in attribute targetPresent :>> BlueDogAnalysisManeuverSequence::Trace::targetPresent = BlueDogRegressionManeuverGeometryFixtures::coarse.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverSequence::Trace::targetDeg = BlueDogRegressionManeuverGeometryFixtures::coarse.targetDeg;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::targetSpeedMps = BlueDogRegressionManeuverGeometryFixtures::coarse.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverSequence::Trace::intervalS = BlueDogRegressionManeuverGeometryFixtures::coarse.intervalS;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverSequence::Trace::rudderFraction = BlueDogRegressionManeuverGeometryFixtures::coarse.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverSequence::Trace::kind = BlueDogRegressionManeuverGeometryFixtures::coarse.kind;
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverSequence::Trace::maxTurnRateDegS = BlueDogRegressionManeuverGeometryFixtures::coarse.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::authoritySpeedMps = BlueDogRegressionManeuverGeometryFixtures::coarse.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::minimumSteerSpeedMps = BlueDogRegressionManeuverGeometryFixtures::coarse.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::accelerationMps2 = BlueDogRegressionManeuverGeometryFixtures::coarse.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::decelerationMps2 = BlueDogRegressionManeuverGeometryFixtures::coarse.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::turnSpeedRetention = BlueDogRegressionManeuverGeometryFixtures::coarse.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::tackSpeedRetention = BlueDogRegressionManeuverGeometryFixtures::coarse.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::gybeSpeedRetention = BlueDogRegressionManeuverGeometryFixtures::coarse.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::recoverySpeedRetention = BlueDogRegressionManeuverGeometryFixtures::coarse.recoverySpeedRetention;
        }
        out attribute initialNormalizedHeading : Real = motion.initialNormalizedHeading;
        out attribute headingHistory : Real [*] ordered nonunique = motion.headingHistory;
        out attribute meanSpeedHistory : Real [*] ordered nonunique = motion.meanSpeedHistory;
        out attribute deltaHistory : Real [*] ordered nonunique = motion.deltaHistory;
        out attribute turnRateHistory : Real [*] ordered nonunique = motion.turnRateHistory;
        out attribute turningHistory : Boolean [*] ordered nonunique = motion.turningHistory;
        out attribute completionSeconds : Real [0..1] = motion.completionSeconds;
        objective expected {
            require constraint { motion.admitted }
        }
    }
    analysis fine : BlueDogRegressionManeuverGeometryTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionManeuverGeometryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute steps :>> BlueDogRegressionManeuverGeometryTool::Inputs::steps = 120;
        out attribute intervalS :>> BlueDogRegressionManeuverGeometryTool::Inputs::intervalS = 0.25;
        out attribute motionScenario :>> BlueDogRegressionManeuverGeometryTool::Inputs::motionScenario = "BlueDogRegressionManeuverGeometryFixtures::fineMotion";
    }
    analysis fineMotion {
        subject vessel = BlueDogRegressionManeuverGeometryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action motion : BlueDogAnalysisManeuverSequence::Trace {
            in attribute initialHeadingDeg :>> BlueDogAnalysisManeuverSequence::Trace::initialHeadingDeg = BlueDogRegressionManeuverGeometryFixtures::fine.initialHeadingDeg;
            in attribute initialSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::initialSpeedMps = BlueDogRegressionManeuverGeometryFixtures::fine.initialSpeedMps;
            in attribute steps :>> BlueDogAnalysisManeuverSequence::Trace::steps = BlueDogRegressionManeuverGeometryFixtures::fine.steps;
            in attribute targetPresent :>> BlueDogAnalysisManeuverSequence::Trace::targetPresent = BlueDogRegressionManeuverGeometryFixtures::fine.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverSequence::Trace::targetDeg = BlueDogRegressionManeuverGeometryFixtures::fine.targetDeg;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::targetSpeedMps = BlueDogRegressionManeuverGeometryFixtures::fine.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverSequence::Trace::intervalS = BlueDogRegressionManeuverGeometryFixtures::fine.intervalS;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverSequence::Trace::rudderFraction = BlueDogRegressionManeuverGeometryFixtures::fine.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverSequence::Trace::kind = BlueDogRegressionManeuverGeometryFixtures::fine.kind;
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverSequence::Trace::maxTurnRateDegS = BlueDogRegressionManeuverGeometryFixtures::fine.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::authoritySpeedMps = BlueDogRegressionManeuverGeometryFixtures::fine.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::minimumSteerSpeedMps = BlueDogRegressionManeuverGeometryFixtures::fine.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::accelerationMps2 = BlueDogRegressionManeuverGeometryFixtures::fine.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::decelerationMps2 = BlueDogRegressionManeuverGeometryFixtures::fine.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::turnSpeedRetention = BlueDogRegressionManeuverGeometryFixtures::fine.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::tackSpeedRetention = BlueDogRegressionManeuverGeometryFixtures::fine.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::gybeSpeedRetention = BlueDogRegressionManeuverGeometryFixtures::fine.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::recoverySpeedRetention = BlueDogRegressionManeuverGeometryFixtures::fine.recoverySpeedRetention;
        }
        out attribute initialNormalizedHeading : Real = motion.initialNormalizedHeading;
        out attribute headingHistory : Real [*] ordered nonunique = motion.headingHistory;
        out attribute meanSpeedHistory : Real [*] ordered nonunique = motion.meanSpeedHistory;
        out attribute deltaHistory : Real [*] ordered nonunique = motion.deltaHistory;
        out attribute turnRateHistory : Real [*] ordered nonunique = motion.turnRateHistory;
        out attribute turningHistory : Boolean [*] ordered nonunique = motion.turningHistory;
        out attribute completionSeconds : Real [0..1] = motion.completionSeconds;
        objective expected {
            require constraint { motion.admitted }
        }
    }
    analysis lateHazard : BlueDogRegressionManeuverGeometryTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionManeuverGeometryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute steps :>> BlueDogRegressionManeuverGeometryTool::Inputs::steps = 5;
        out attribute contactRequested :>> BlueDogRegressionManeuverGeometryTool::Inputs::contactRequested = true;
        out attribute contactAnchorIndex :>> BlueDogRegressionManeuverGeometryTool::Inputs::contactAnchorIndex = 5;
        out attribute contactSegmentIndex :>> BlueDogRegressionManeuverGeometryTool::Inputs::contactSegmentIndex = 5;
        out attribute contactStartSeconds :>> BlueDogRegressionManeuverGeometryTool::Inputs::contactStartSeconds = 4;
        out attribute actorStartSeconds :>> BlueDogRegressionManeuverGeometryTool::Inputs::actorStartSeconds = 4;
        out attribute motionScenario :>> BlueDogRegressionManeuverGeometryTool::Inputs::motionScenario = "BlueDogRegressionManeuverGeometryFixtures::lateHazardMotion";
    }
    analysis lateHazardMotion {
        subject vessel = BlueDogRegressionManeuverGeometryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action motion : BlueDogAnalysisManeuverSequence::Trace {
            in attribute initialHeadingDeg :>> BlueDogAnalysisManeuverSequence::Trace::initialHeadingDeg = BlueDogRegressionManeuverGeometryFixtures::lateHazard.initialHeadingDeg;
            in attribute initialSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::initialSpeedMps = BlueDogRegressionManeuverGeometryFixtures::lateHazard.initialSpeedMps;
            in attribute steps :>> BlueDogAnalysisManeuverSequence::Trace::steps = BlueDogRegressionManeuverGeometryFixtures::lateHazard.steps;
            in attribute targetPresent :>> BlueDogAnalysisManeuverSequence::Trace::targetPresent = BlueDogRegressionManeuverGeometryFixtures::lateHazard.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverSequence::Trace::targetDeg = BlueDogRegressionManeuverGeometryFixtures::lateHazard.targetDeg;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::targetSpeedMps = BlueDogRegressionManeuverGeometryFixtures::lateHazard.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverSequence::Trace::intervalS = BlueDogRegressionManeuverGeometryFixtures::lateHazard.intervalS;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverSequence::Trace::rudderFraction = BlueDogRegressionManeuverGeometryFixtures::lateHazard.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverSequence::Trace::kind = BlueDogRegressionManeuverGeometryFixtures::lateHazard.kind;
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverSequence::Trace::maxTurnRateDegS = BlueDogRegressionManeuverGeometryFixtures::lateHazard.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::authoritySpeedMps = BlueDogRegressionManeuverGeometryFixtures::lateHazard.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::minimumSteerSpeedMps = BlueDogRegressionManeuverGeometryFixtures::lateHazard.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::accelerationMps2 = BlueDogRegressionManeuverGeometryFixtures::lateHazard.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::decelerationMps2 = BlueDogRegressionManeuverGeometryFixtures::lateHazard.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::turnSpeedRetention = BlueDogRegressionManeuverGeometryFixtures::lateHazard.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::tackSpeedRetention = BlueDogRegressionManeuverGeometryFixtures::lateHazard.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::gybeSpeedRetention = BlueDogRegressionManeuverGeometryFixtures::lateHazard.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::recoverySpeedRetention = BlueDogRegressionManeuverGeometryFixtures::lateHazard.recoverySpeedRetention;
        }
        out attribute initialNormalizedHeading : Real = motion.initialNormalizedHeading;
        out attribute headingHistory : Real [*] ordered nonunique = motion.headingHistory;
        out attribute meanSpeedHistory : Real [*] ordered nonunique = motion.meanSpeedHistory;
        out attribute deltaHistory : Real [*] ordered nonunique = motion.deltaHistory;
        out attribute turnRateHistory : Real [*] ordered nonunique = motion.turnRateHistory;
        out attribute turningHistory : Boolean [*] ordered nonunique = motion.turningHistory;
        out attribute completionSeconds : Real [0..1] = motion.completionSeconds;
        objective expected {
            require constraint { motion.admitted }
        }
    }
}
