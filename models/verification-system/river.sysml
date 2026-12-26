package BlueDogScienceSimulation {
    private import ScalarValues::*;
    doc /* SC-01 virtual controls, SI unless marked. Synthetic controller,
     * atmosphere, navigation errors and actuator proxies for matched trials.
     * Values reproduce the solver inputs at the 26 December comparison.
     * The H1 study supplies geometry, mass properties, power and reserve from
     * the selected vessel. These fixtures supply no installation or safety credit.
     * The drive is the 3268G018BX4, 108:1 comparison with V2 loss assumptions.
     * Angles in radians except degree grids. Body vectors in solver axis order. */
    part traffic {
        doc /* Synthetic five-class passage rates and speeds for AIS reception. */
        attribute arrivalsPerHour : Real [5] ordered nonunique = (0.1, 0.5, 0.5, 0.3, 0.05);
        attribute speedsMps : Real [5] ordered nonunique = (3.5, 1.5, 10, 2, 4);
    }

    analysis Controller {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute air : Real = 1.225;
        out attribute gravity : Real = 9.80665;
        out attribute slope : Real = 4;
        out attribute peak : Real = 1.2;
        out attribute cd : Real = 0.04;
        out attribute efficiency : Real = 0.8;
        out attribute broadside : Real = 1.1;
        out attribute foilLimit : Real = 0.8;
        out attribute tilt : Real = 0.15;
        out attribute vertical : Real = 1;
        out attribute plantStep : Real = 0.02;
        out attribute parity : Real = 0.0001;
        out attribute damping : Real [3] ordered nonunique = (1.4, 3.8, 0.38);
        out attribute added : Real [3] ordered nonunique = (0.06, 0.55, 0.65);
        out attribute drag : Real [3] ordered nonunique = (2.7, 16, 42);
        out attribute heaveDamping : Real = 95;
        out attribute sailRate : Real = 1.6;
        out attribute rudderRate : Real = 2;
        out attribute rangeM : Real = 60;
        out attribute latencyMs : Integer = 300;
        out attribute falseAlarm : Real = 0.002;
        out attribute visibility : Real = 0.96;
        out attribute nearM : Real = 5;
        out attribute samplePeriodS : Real = 2;
        out attribute sampleWidthM : Real = 12;
        out attribute cellM : Real = 10;
        out attribute controlMs : Integer = 100;
    }

    analysis Spectrum {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute gamma : Real = 3.3;
        out attribute exponent : Real = 4;
        out attribute lowerRatio : Real = 0.55;
        out attribute upperRatio : Real = 2.5;
        out attribute directions : Integer = 4;
        out attribute frequencies : Integer = 16;
        out attribute swellHeight : Real = 0.12;
        out attribute swellPeriod : Real = 5;
        out attribute swellDirection : Real = -0.52;
    }

    analysis Power {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute movingRadS : Real = 0.01;
        out attribute hinge : Real = 0.25;
        out attribute friction : Real = 0.02;
    }

    analysis Sensors {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute imuPeriodMs : Integer = 50;
        out attribute imuDelayMs : Integer = 30;
        out attribute gnssPeriodMs : Integer = 500;
        out attribute gnssDelayMs : Integer = 200;
        out attribute magPeriodMs : Integer = 200;
        out attribute magDelayMs : Integer = 100;
        out attribute leverM : Real [3] ordered nonunique = (0.08, 0, 0.04);
        out attribute gyroNoise : Real = 0.005;
        out attribute accelNoise : Real = 0.08;
        out attribute gyroBias : Real = 0.004;
        out attribute accelBias : Real = 0.04;
        out attribute gyroWalk : Real = 0.00015;
        out attribute accelWalk : Real = 0.002;
        out attribute gyroRange : Real = 34.906585039886586;
        out attribute accelRange : Real = 29.41995;
        out attribute magFieldUT : Real [3] ordered nonunique = (5, 18, -48);
        out attribute magNoise : Real = 0.6;
        out attribute magWalk : Real = 0.01;
        out attribute gnssNoiseM : Real [3] ordered nonunique = (0.6, 0.6, 1.2);
        out attribute gnssNoiseMps : Real [3] ordered nonunique = (0.08, 0.08, 0.16);
        out attribute imuGapStartMs : Integer = 0;
        out attribute imuGapDurationMs : Integer = 0;
    }

    analysis DriveEnergy {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute railV : Real = 12;
        out attribute driveEfficiency : Real = 0.9;
        out attribute disabledW : Real = 0.005;
        out attribute wingLocked : Boolean = true;
        out attribute wingGear : Real = 0.4;
        out attribute rudderGear : Real = 0.65;
        out attribute wingNmPerA : Real = 1.5;
        out attribute rudderNmPerA : Real = 0.55;
        out attribute wingOhm : Real = 2;
        out attribute rudderOhm : Real = 1.8;
        out attribute wingLimitA : Real = 2;
        out attribute rudderLimitA : Real = 2;
        out attribute wingFreeA : Real = 0.17;
        out attribute rudderFreeA : Real = 0.38;
        out attribute mcuAllocationW : Real = 0.4;
        out attribute gnssAllocationW : Real = 0.16666666666666666;
        out attribute windAllocationW : Real = 0.07048611111111112;
        out attribute attitudeAllocationW : Real = 0.3333333333333333;
    }

    analysis Crescent {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute pivot : Real = 0.5;
        out attribute neutralRad : Real = 1.5707963267948966;
        out attribute scale : Real = 1.5;
        out attribute thickness : Real = 2;
        out attribute edgeRadius : Real = 0.012;
        out attribute glass : Real = 0.2;
        out attribute rating : Real = 2.25;
        out attribute shaftY : Real = -0.14337720208346336;
        out attribute shift : Real = 0;
        out attribute friction : Real = 0.02;
        out attribute rate : Real = 1.45;
    }

    analysis Layout {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute highRudderRad : Real = 0.45;
    }

    analysis Section {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute referenceCamber : Real = 1.5;
        out attribute thickness : Real = 2.0;
        out attribute scales : Real [11] ordered nonunique = (0.5, 0.6, 0.7, 0.8, 0.9, 1, 1.1, 1.2, 1.3, 1.4, 1.5);
        out attribute alphaMin : Real = -4;
        out attribute alphaMax : Real = 8;
        out attribute heelLimit : Real = 20;
        out attribute cd : Real [2] ordered nonunique = (0.04, 0.06);
        out attribute lift : Real [2] ordered nonunique = (0.7, 0.55);
        out attribute drag : Real [2] ordered nonunique = (1.4, 1.6);
        out attribute limit : Real [2] ordered nonunique = (0.9, 0.8);
        out attribute moment : Real = 1.4;
        out attribute nu : Real = 0.000015;
        out attribute factor : Real = 1.5;
        out attribute friction : Real = 0.02;
        out attribute reMin : Real = 60000;
        out attribute stopRad : Real = 1.57;
        out attribute bearings : Real [3] ordered nonunique = (45, 70, 115);
        out attribute speeds : Real [2] ordered nonunique = (5, 8);
    }

    analysis PanelGrid {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute cambers : Real [3] ordered nonunique = (0.5, 1, 1.5);
        out attribute thicknesses : Real [2] ordered nonunique = (1.4, 2.0);
        out attribute edgeRadii : Real [2] ordered nonunique = (0.007, 0.012);
        out attribute pivot : Real = 0.5;
        out attribute neutralRad : Real = 1.5707963267948966;
        out attribute meshes : Integer [2] ordered nonunique = (16, 24);
        out attribute wakes : Integer [2] ordered nonunique = (5, 10);
        out attribute airspeed : Real = 5;
    }

    analysis Electronics {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute monitorMs : Integer = 20;
        out attribute breakawayMs : Integer = 100;
        out attribute monitorJ : Real = 0.000016;
        out attribute mosfetOhm : Real = 0.032;
        out attribute shuntOhm : Real = 0.01;
        out attribute switchHz : Real = 40000;
        out attribute edgeS : Real = 0.00000005;
        out attribute deadS : Real = 0.0000002;
        out attribute diodeV : Real = 0.85;
        out attribute gateChargeC : Real = 0.000000003;
        out attribute gateV : Real = 6;
        out attribute gateEfficiency : Real = 0.85;
        out attribute parasiticF : Real = 0.0000000005;
        out attribute chokeH : Real = 0.00015;
        out attribute chokeOhm : Real = 0.06;
        out attribute rippleFraction : Real = 0.25;
    }

    analysis Drive {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute railV : Real = 12;
        out attribute ratio : Real = 108.0;
        out attribute leadRad : Real = 0.029403288204005115;
        out attribute frictionCoefficient : Real = 0.05;
        out attribute staticFrictionCoefficient : Real = 0.07;
        out attribute pregearEfficiency : Real = 0.9;
        out attribute frictionNm : Real = 0.02;
        out attribute wingInertiaKgM2 : Real = 0.0154665982907804;
        out attribute backlashRad : Real = 0.003;
        out attribute sleepMs : Integer = 10;
        out attribute wakeMs : Integer = 5;
        out attribute wakeJ : Real = 0.0005;
        out attribute standbyW : Real = 0.0023;
        out attribute activeW : Real = 0.07737058823529411;
        out attribute inverterEfficiency : Real = 1;
        out attribute ambientC : Real = 25;
        out attribute maxC : Real = 125;
        out attribute loadedRateRadS : Real = 1.45;
        out attribute ratingNm : Real = 2.25;
        out attribute positionTauS : Real = 0.24;
        out attribute speedTauS : Real = 0.035;
        out attribute currentTauS : Real = 0.0005;
        out attribute holdBandRad : Real = 0.003;
        out attribute wakeBandRad : Real = 0.012;
        out attribute stallMs : Integer = 500;
        out attribute dynoMs : Integer = 2000;
        out attribute dynoRiseMs : Integer = 500;
        out attribute dynoMargin : Real = 0.9;
        out attribute innerMs : Integer = 1;
        out attribute polePairs : Integer = 2;
        out attribute torqueNmPerA : Real = 0.031094567429100738;
        out attribute resistanceOhm : Real = 0.46;
        out attribute inductanceH : Real = 0.0000338;
        out attribute currentLimitA : Real = 2.901117701852167;
        out attribute motorInertiaKgM2 : Real = 0.000006574;
        out attribute motorDragNm : Real = 0.0016;
        out attribute motorViscousNmPerRadS : Real = 0.000010504226244065093;
        out attribute thermalKW : Real = 10.5;
        out attribute heatCapacityJK : Real = 9.411764705882353;
    }
}
