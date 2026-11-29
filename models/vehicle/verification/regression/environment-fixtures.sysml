package BlueDogRegressionEnvironmentFixtures {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Independent model-validation scenarios. Synthetic observations and reference expectations do not qualify a vessel or accept physical evidence.*/
    analysis waveCache {
        subject vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute windMps : Real [*] ordered nonunique = (5,5,5,5,8,8,8,8);
        out attribute heightM : Real [*] ordered nonunique = (0,0,.04,.04,0,0,.04,.04);
        out attribute periodS : Real [*] ordered nonunique = (1..8)->ControlFunctions::collect { in i : Integer; 3 };
        out attribute directionDeg : Real [*] ordered nonunique = (0,180,0,180,0,180,0,180);
        out attribute powerW : Real [*] ordered nonunique = (1..8)->ControlFunctions::collect { in i : Integer; 10 };
        out attribute supported : Boolean [*] ordered nonunique = (1..8)->ControlFunctions::collect { in i : Integer; true };
        out attribute velocityNodeCounts : Integer [*] ordered nonunique = (1..8)->ControlFunctions::collect { in i : Integer; 5 };
        out attribute velocityXYMps : Real [*] ordered nonunique = (1..8)->ControlFunctions::collect { in i : Integer; attribute speed : Real = 1-heightM#(i)*10; (0,0,speed,speed,speed,-speed,-speed,speed,-speed,-speed) };
        out attribute scope : String = "Synthetic five-point wave cache; linear speed-height hypothesis, no measured vessel performance";
    }
    analysis unsupportedWaveCache {
        subject vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute windMps : Real [*] ordered nonunique = waveCache.windMps;
        out attribute heightM : Real [*] ordered nonunique = waveCache.heightM;
        out attribute periodS : Real [*] ordered nonunique = waveCache.periodS;
        out attribute directionDeg : Real [*] ordered nonunique = waveCache.directionDeg;
        out attribute powerW : Real [*] ordered nonunique = waveCache.powerW;
        out attribute supported : Boolean [*] ordered nonunique = heightM->ControlFunctions::collect { in h : Real; h == 0 };
        out attribute velocityNodeCounts : Integer [*] ordered nonunique = waveCache.velocityNodeCounts;
        out attribute velocityXYMps : Real [*] ordered nonunique = waveCache.velocityXYMps;
        out attribute scope : String = waveCache.scope;
    }
    analysis unsupportedWindCache {
        subject vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute windSpeedsMps : Real [*] ordered nonunique = (5,8);
        out attribute velocityNodeCounts : Integer [*] ordered nonunique = (4,4);
        out attribute velocityXYMps : Real [*] ordered nonunique = (1,1,1,-1,-1,1,-1,-1,1,1,1,-1,-1,1,-1,-1);
        out attribute validWinds : Boolean [*] ordered nonunique = (true,false);
        out attribute scope : String = "Synthetic supported/unsupported wind bracket";
    }
    analysis calmPerformance {
        subject vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute windSpeedsMps : Real [*] ordered nonunique = (5,8);
        out attribute velocityNodeCounts : Integer [*] ordered nonunique = (5,5);
        out attribute velocityXYMps : Real [*] ordered nonunique = (0,0,1,1,1,-1,-1,1,-1,-1,0,0,1,1,1,-1,-1,1,-1,-1);
        out attribute scope : String = "Synthetic calm mission envelope; no measured performance";
    }
    analysis calmQueries {
        subject vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute operation : String = "calmCache";
        out attribute cacheConfiguration : String = "BlueDogRegressionEnvironmentFixtures::unsupportedWindCache";
        out attribute queryWindMps : Real [*] ordered nonunique = (5,6,8);
        out attribute queryHeightM : Real [*] ordered nonunique = ();
        out attribute queryPeriodS : Real [*] ordered nonunique = ();
        out attribute queryDirectionDeg : Real [*] ordered nonunique = ();
        out attribute queryHeadingDeg : Real [*] ordered nonunique = (0,0,0);
    }
    analysis waveQueries {
        subject vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute operation : String = "waveCache";
        out attribute cacheConfiguration : String = "BlueDogRegressionEnvironmentFixtures::waveCache";
        out attribute queryWindMps : Real [*] ordered nonunique = (6,6,6);
        out attribute queryHeightM : Real [*] ordered nonunique = (.02,.05,.02);
        out attribute queryPeriodS : Real [*] ordered nonunique = (3,3,2.9);
        out attribute queryDirectionDeg : Real [*] ordered nonunique = (270,0,0);
        out attribute queryHeadingDeg : Real [*] ordered nonunique = (0,0,0);
    }
    analysis unsupportedQueries {
        subject vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute operation : String = "waveCache";
        out attribute cacheConfiguration : String = "BlueDogRegressionEnvironmentFixtures::unsupportedWaveCache";
        out attribute queryWindMps : Real [*] ordered nonunique = (6,6);
        out attribute queryHeightM : Real [*] ordered nonunique = (.02,0);
        out attribute queryPeriodS : Real [*] ordered nonunique = (3,3);
        out attribute queryDirectionDeg : Real [*] ordered nonunique = (0,0);
        out attribute queryHeadingDeg : Real [*] ordered nonunique = (0,0);
    }
    analysis wakeSurface {
        subject vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute seaPolicy : Real [*] ordered nonunique = (8000,2,1,.3,2,120,300);
        out attribute winds : Real [*] ordered nonunique = (5,8);
        out attribute calmResistanceN : Real [*] ordered nonunique = (10,20);
        out attribute geometry : Real [*] ordered nonunique = (1.4,.5,.2,.2,.3);
    }
    analysis motionSurface {
        subject vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute seaPolicy : Real [*] ordered nonunique = wakeSurface.seaPolicy;
        out attribute winds : Real [*] ordered nonunique = wakeSurface.winds;
        out attribute calmResistanceN : Real [*] ordered nonunique = wakeSurface.calmResistanceN;
        out attribute geometry : Real [*] ordered nonunique = wakeSurface.geometry;
        out attribute motionPolicy : Real [*] ordered nonunique = (1,1,32,.35);
    }
    analysis wakeQueries {
        subject vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute operation : String = "wakeHistory";
        out attribute surfaceConfiguration : String = "BlueDogRegressionEnvironmentFixtures::wakeSurface";
        out attribute weatherValues : Real [*] ordered nonunique = (270,0,0,0,270,0,0,0);
        out attribute trafficNames : String [*] ordered nonunique = ("recreational powerboat");
        out attribute trafficTrackSizes : Integer [*] ordered nonunique = (2);
        out attribute trafficTrackXY : Real [*] ordered nonunique = (0,0,1000,0);
        out attribute trafficKinds : String [*] ordered nonunique = ("craft");
        out attribute trafficAisEquipped : Boolean [*] ordered nonunique = (false);
        out attribute trafficStartS : Real [*] ordered nonunique = (0);
        out attribute trafficSpeedMps : Real [*] ordered nonunique = (5);
        out attribute trafficLengthM : Real [*] ordered nonunique = (7);
        out attribute trafficBeamM : Real [*] ordered nonunique = (2.5);
        out attribute trafficClearanceM : Real [*] ordered nonunique = (30);
        out attribute trafficStationaryS : Real [*] ordered nonunique = (0);
        out attribute querySeconds : Real [*] ordered nonunique = (0,121);
        out attribute positionXYM : Real [*] ordered nonunique = (0,50,500,50);
        out attribute currentXYMps : Real [*] ordered nonunique = (0,0,0,0);
        out attribute queryWindMps : Real [*] ordered nonunique = (5,5);
        out attribute queryHeadingDeg : Real [*] ordered nonunique = (90,90);
        out attribute querySpeedMps : Real [*] ordered nonunique = (1,1);
    }
    analysis zeroDiagnostics {
        doc /* Deliberate fixed-provider hypothesis: no waves, but reported zero speed retention and output speed. A wave-aware cache must supply its own speed/power without applying this second reduction. Not physical wave evidence.*/
        subject vessel = BlueDogRegressionSurfaceNumericsTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute componentValues : Real [*] ordered nonunique = ();
        out attribute seenActorIndices : Integer [*] ordered nonunique = ();
        out attribute outputSpeedMps : Real = 0;
        out attribute significantHeightM : Real = 0;
        out attribute addedResistanceN : Real = 0;
        out attribute speedRetention : Real = 0;
        out attribute contactScreen : Boolean = false;
        out attribute covered : Boolean = true;
    }
    analysis waveAdjustedInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute controlPeriodSeconds :>> BlueDogRegressionMissionTool::Inputs::controlPeriodSeconds = 10;
        out attribute gateNames :>> BlueDogRegressionMissionTool::Inputs::gateNames [*] = ("gate");
        out attribute gateDirections :>> BlueDogRegressionMissionTool::Inputs::gateDirections [*] = (1);
        out attribute gateApproachM :>> BlueDogRegressionMissionTool::Inputs::gateApproachM = 20;
        out attribute time :>> BlueDogRegressionMissionTool::Inputs::time [*] = (10,10/3600,10,20,0,1);
        out attribute energy :>> BlueDogRegressionMissionTool::Inputs::energy [*] = (100,80,10,1,0,0,.8,.9);
        out attribute dimensions :>> BlueDogRegressionMissionTool::Inputs::dimensions [*] = (1.4,.5,3);
        out attribute weather :>> BlueDogRegressionMissionTool::Inputs::weather [*] = (270,7,0,36,.2,.85,0,.15,.8,.08,0,6,18,8);
        out attribute angles :>> BlueDogRegressionMissionTool::Inputs::angles [*] = (0,180);
        out attribute speedRatios :>> BlueDogRegressionMissionTool::Inputs::speedRatios [*] = (.2,.2);
        out attribute routeXY :>> BlueDogRegressionMissionTool::Inputs::routeXY [*] = (0,0,-100,0);
        out attribute waterBoundsM :>> BlueDogRegressionMissionTool::Inputs::waterBoundsM [*] = (-200,-100,100,100);
        out attribute geometryGateNames :>> BlueDogRegressionMissionTool::Inputs::geometryGateNames [*] = ("gate");
        out attribute gateSegmentsXY :>> BlueDogRegressionMissionTool::Inputs::gateSegmentsXY [*] = (0,-100,0,100);
        out attribute saveEvery :>> BlueDogRegressionMissionTool::Inputs::saveEvery = 1;
        out attribute surfaceConfiguration :>> BlueDogRegressionMissionTool::Inputs::surfaceConfiguration = "BlueDogRegressionEnvironmentFixtures::motionSurface";
    }
    analysis waveCachedInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute controlPeriodSeconds :>> BlueDogRegressionMissionTool::Inputs::controlPeriodSeconds = 10;
        out attribute gateNames :>> BlueDogRegressionMissionTool::Inputs::gateNames [*] = ("gate");
        out attribute gateDirections :>> BlueDogRegressionMissionTool::Inputs::gateDirections [*] = (1);
        out attribute gateApproachM :>> BlueDogRegressionMissionTool::Inputs::gateApproachM = 20;
        out attribute time :>> BlueDogRegressionMissionTool::Inputs::time [*] = (10,10/3600,10,20,0,1);
        out attribute energy :>> BlueDogRegressionMissionTool::Inputs::energy [*] = (100,80,10,1,0,0,.8,1);
        out attribute dimensions :>> BlueDogRegressionMissionTool::Inputs::dimensions [*] = (1.4,.5,3);
        out attribute weather :>> BlueDogRegressionMissionTool::Inputs::weather [*] = (270,7,0,36,.2,.85,0,.15,.8,.08,0,6,18,8);
        out attribute angles :>> BlueDogRegressionMissionTool::Inputs::angles [*] = (0,180);
        out attribute speedRatios :>> BlueDogRegressionMissionTool::Inputs::speedRatios [*] = (.2,.2);
        out attribute routeXY :>> BlueDogRegressionMissionTool::Inputs::routeXY [*] = (0,0,-100,0);
        out attribute waterBoundsM :>> BlueDogRegressionMissionTool::Inputs::waterBoundsM [*] = (-200,-100,100,100);
        out attribute geometryGateNames :>> BlueDogRegressionMissionTool::Inputs::geometryGateNames [*] = ("gate");
        out attribute gateSegmentsXY :>> BlueDogRegressionMissionTool::Inputs::gateSegmentsXY [*] = (0,-100,0,100);
        out attribute saveEvery :>> BlueDogRegressionMissionTool::Inputs::saveEvery = 1;
        out attribute surfaceConfiguration :>> BlueDogRegressionMissionTool::Inputs::surfaceConfiguration = "";
        out attribute performanceConfiguration :>> BlueDogRegressionMissionTool::Inputs::performanceConfiguration = "BlueDogRegressionEnvironmentFixtures::calmPerformance";
        out attribute wavePerformanceConfiguration :>> BlueDogRegressionMissionTool::Inputs::wavePerformanceConfiguration = "BlueDogRegressionEnvironmentFixtures::waveCache";
        out attribute surfaceObservationConfiguration :>> BlueDogRegressionMissionTool::Inputs::surfaceObservationConfiguration = "BlueDogRegressionEnvironmentFixtures::zeroDiagnostics";
    }
}
