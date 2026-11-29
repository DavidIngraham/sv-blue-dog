package BlueDogRegressionSurfaceNumericsFixtures {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Independent model-validation scenarios. Synthetic observations and reference expectations do not qualify a vessel or accept physical evidence.*/
    analysis legacyUniform : BlueDogRegressionSurfaceNumericsTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute operation :>> BlueDogRegressionSurfaceNumericsTool::Inputs::operation = "legacy";
        out attribute operatingState :>> BlueDogRegressionSurfaceNumericsTool::Inputs::operatingState [*] = (5,1,1,2,50,4,1,-2,0);
        out attribute requestedFields :>> BlueDogRegressionSurfaceNumericsTool::Inputs::requestedFields [*] = ("surgeResidual","swayResidual","yawResidual","rollResidual","wingTorque","averagePower","wingRe");
    }
    analysis stripUniform : BlueDogRegressionSurfaceNumericsTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute shear :>> BlueDogRegressionSurfaceNumericsTool::Inputs::shear = false;
        out attribute operatingState :>> BlueDogRegressionSurfaceNumericsTool::Inputs::operatingState [*] = (5,1,1,2,50,4,1,-2,0);
        out attribute requestedFields :>> BlueDogRegressionSurfaceNumericsTool::Inputs::requestedFields [*] = ("surgeResidual","swayResidual","yawResidual","rollResidual","wingTorque","averagePower","wingRe");
    }
    analysis uniformDrive : BlueDogRegressionSurfaceNumericsTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute shear :>> BlueDogRegressionSurfaceNumericsTool::Inputs::shear = false;
        out attribute requestedFields :>> BlueDogRegressionSurfaceNumericsTool::Inputs::requestedFields [*] = ("drive","windRatioMin","windRatioMax");
    }
    analysis coarseShear : BlueDogRegressionSurfaceNumericsTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute requestedFields :>> BlueDogRegressionSurfaceNumericsTool::Inputs::requestedFields [*] = ("drive","windRatioMin","windRatioMax");
    }
    analysis fineShear : BlueDogRegressionSurfaceNumericsTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute windPolicy :>> BlueDogRegressionSurfaceNumericsTool::Inputs::windPolicy [*] = (10,.0002,.05,16);
        out attribute requestedFields :>> BlueDogRegressionSurfaceNumericsTool::Inputs::requestedFields [*] = ("drive","windRatioMin","windRatioMax");
    }
    analysis steady : BlueDogRegressionSurfaceNumericsTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
    }
    analysis zeroMotion : BlueDogRegressionSurfaceNumericsTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute motion :>> BlueDogRegressionSurfaceNumericsTool::Inputs::motion [*] = (0,0,0,0,0,0);
    }
    analysis heave : BlueDogRegressionSurfaceNumericsTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute motion :>> BlueDogRegressionSurfaceNumericsTool::Inputs::motion [*] = (.2,0,0,0,0,0);
        out attribute requestedFields :>> BlueDogRegressionSurfaceNumericsTool::Inputs::requestedFields [*] = ("windRatioMin");
    }
    analysis steadyWind : BlueDogRegressionSurfaceNumericsTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute requestedFields :>> BlueDogRegressionSurfaceNumericsTool::Inputs::requestedFields [*] = ("windRatioMin");
    }
    analysis quietIncidence : BlueDogRegressionSurfaceNumericsTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute motion :>> BlueDogRegressionSurfaceNumericsTool::Inputs::motion [*] = (0,0,0,0,0,0);
        out attribute requestedFields :>> BlueDogRegressionSurfaceNumericsTool::Inputs::requestedFields [*] = ("localAlphaMin");
    }
    analysis rolling : BlueDogRegressionSurfaceNumericsTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute motion :>> BlueDogRegressionSurfaceNumericsTool::Inputs::motion [*] = (0,0,0,0,0,.1);
        out attribute requestedFields :>> BlueDogRegressionSurfaceNumericsTool::Inputs::requestedFields [*] = ("localAlphaMin");
    }
    analysis smallWaveSteady : BlueDogRegressionSurfaceNumericsTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute requestedFields :>> BlueDogRegressionSurfaceNumericsTool::Inputs::requestedFields [*] = ("surgeResidual","swayResidual","yawResidual","rollResidual","averagePower","rudderTorque");
    }
    analysis smallWave : BlueDogRegressionSurfaceNumericsTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute operation :>> BlueDogRegressionSurfaceNumericsTool::Inputs::operation = "wave";
        out attribute responseConfiguration :>> BlueDogRegressionSurfaceNumericsTool::Inputs::responseConfiguration = "BlueDogRegressionSurfaceNumericsFixtures::quietResponse";
        out attribute requestedFields :>> BlueDogRegressionSurfaceNumericsTool::Inputs::requestedFields [*] = ("surgeResidual","swayResidual","yawResidual","rollResidual","averagePower","rudderTorque");
    }
    analysis heaveFollowing : BlueDogRegressionSurfaceNumericsTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute operation :>> BlueDogRegressionSurfaceNumericsTool::Inputs::operation = "motion";
        out attribute requestedFields :>> BlueDogRegressionSurfaceNumericsTool::Inputs::requestedFields [*] = ("minimumWingClearanceM","minimumHullClearanceM");
    }
    analysis fixedVertical : BlueDogRegressionSurfaceNumericsTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute operation :>> BlueDogRegressionSurfaceNumericsTool::Inputs::operation = "motion";
        out attribute motionPolicy :>> BlueDogRegressionSurfaceNumericsTool::Inputs::motionPolicy [*] = (0,0,32,.35);
        out attribute requestedFields :>> BlueDogRegressionSurfaceNumericsTool::Inputs::requestedFields [*] = ("minimumWingClearanceM","minimumHullClearanceM");
    }
    analysis noWaves : BlueDogRegressionSurfaceNumericsTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute operation :>> BlueDogRegressionSurfaceNumericsTool::Inputs::operation = "motion";
        out attribute trains :>> BlueDogRegressionSurfaceNumericsTool::Inputs::trains [*] = ();
        out attribute requestedFields :>> BlueDogRegressionSurfaceNumericsTool::Inputs::requestedFields [*] = ("minimumWingClearanceM","minimumHullClearanceM");
    }
    analysis quietResponse {
        doc /* Fixed zero-pose synthetic response for a vanishing-wave numerical limit. Phase sampling and dispersion values are native fixture expressions. This is not a hydrodynamic solution or evidence that a real vessel has zero response.*/
        subject vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute settings : Real [*] ordered nonunique = (16,.04,.2,.05,.05,.5,25,5,.15,.02);
        out attribute speeds : Real [*] ordered nonunique = (0,3);
        out attribute cgM : Real [*] ordered nonunique = (0,0,0);
        out attribute draftM : Real = .1;
        out attribute meshError : Real = 0;
        out attribute periodS : Real = 3;
        out attribute poseValues : Real [*] ordered nonunique = (1..96)->ControlFunctions::collect { in index : Integer; 0 };
        out attribute phaseRad : Real [*] ordered nonunique = (0..15)->ControlFunctions::collect { in index : Integer; -2*TrigFunctions::pi*index/16 };
        out attribute waveNumberM : Real [*] ordered nonunique = (1..16)->ControlFunctions::collect { in index : Integer; (2*TrigFunctions::pi/periodS)*(2*TrigFunctions::pi/periodS)/9.80665 };
        out attribute encounterRadS : Real [*] ordered nonunique = (1..16)->ControlFunctions::collect { in index : Integer; 2*TrigFunctions::pi/periodS };
    }
}
