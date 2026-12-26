package BlueDogDockConfiguration {
    private import ScalarValues::*;
    part study {
        attribute purpose : String = "Compare dock-supported electric and simultaneous motor-sailing for repeated scientific sorties over 14/28 days, including mean directional wave resistance, capture and charging downtime.";
        attribute basis : String = "Synthetic equal battery/PV/payload allowances inherited from the persistent-monitoring screen; not equal installed mass, cost or installed SC-01 hardware. Shore power supplies a sheltered floating dock; no offshore solar dock energy claim.";
        attribute limits : String = "Polar-derived longitudinal sail force and quadratic hull resistance are hypotheses. No apparent-wind re-solve under motor assistance, leeway, acceleration, six-DOF motion, surfing, slamming, propeller ventilation, traffic, water-level geometry, latch dynamics, fouling or accepted data-quality model.";
        attribute waveBasis : String = "Reuse persistent directional SeaHistory and MarineSurfaceCalculations::WaveScreen. Mean added resistance coefficient is uncalibrated. Apply no artificial current-transition shoaling to locally generated wind seas; current still affects ground motion and encounter frequency. Breaking/steepness outside wave coverage terminates the screen explicitly.";
        attribute comparison : String = "Compare both directions, station dwell and repeat transects; report motor/grid energy, useful opportunities, gaps, failed captures and charge downtime. Neither propulsion nor dock design is selected.";
    }
    part def Concept {
        attribute label : String;
        attribute sail : Boolean;
        attribute rigDragFactor : Real;
    }
    part electric : Concept {
        attribute :>> label = "Dock-supported electric";
        attribute :>> sail = false;
        attribute :>> rigDragFactor = 1;
    }
    part motorSailing : Concept {
        attribute :>> label = "Dock-supported simultaneous motor-sailing";
        attribute :>> sail = true;
        attribute :>> rigDragFactor = 1.15;
    }
    analysis Inputs {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute dockXY : Real [2] ordered nonunique = (250,-200);
        out attribute stepSeconds : Real = 30;
        out attribute refinedStepSeconds : Real = 15;
        out attribute resistanceNPerMps2 : Real = 20;
        out attribute motorMaxThrustN : Real = 45;
        out attribute hullLengthM : Real = 1.2;
        out attribute hullBeamM : Real = 0.5;
        out attribute freeboardM : Real = 0.25;
        out attribute wingRootM : Real = 0.4;
        out attribute appendageImmersionM : Real = 0.3;
        out attribute waveResistanceCoefficient : Real = 0.08;
        out attribute fetchM : Real = 2000;
        out attribute seaGrowthHours : Real = 2;
        out attribute turnRateDegS : Real = 3;
        out attribute captureRadiusM : Real = 2;
        out attribute approachRadiusM : Real = 40;
        out attribute captureDwellS : Real = 60;
        out attribute captureTimeoutS : Real = 600;
        out attribute retryDelayS : Real = 120;
        out attribute maximumAttempts : Integer = 3;
        out attribute dockMaxCurrentMps : Real = 0.6;
        out attribute dockMaxWindMps : Real = 12;
        out attribute dockMaxWaveM : Real = 0.2;
        out attribute dockMaxSpeedMps : Real = 0.15;
        out attribute dockCurrentFactor : Real = 0.25;
        out attribute dockWaveFactor : Real = 0.25;
        out attribute dockShelterRadiusM : Real = 100;
        out attribute chargerW : Real = 150;
        out attribute chargerEfficiency : Real = 0.9;
        out attribute dockIdleW : Real = 3;
        out attribute releaseWh : Real = 450;
        out attribute maximumSortieS : Real = 7200;
        out attribute returnMarginWh : Real = 30;
        out attribute returnSpeedMps : Real = 0.4;
        out attribute outageStartS : Real = 3*86400;
        out attribute outageEndS : Real = 6*86400;
        out attribute failedCaptureStartS : Real = 86400+3600;
        out attribute failedCaptureEndS : Real = 2*86400;
        out attribute adverseWaveHeightM : Real = 0.5;
        out attribute adverseWavePeriodS : Real = 3;
        out attribute adverseWaveToDeg : Real = 90;
        out attribute adverseStartS : Real = 3*86400;
        out attribute adverseEndS : Real = 6*86400;
        out attribute observationMaxWaveM : Real = 0.6;
        doc /* All dimensions, envelopes, shelter factors and return allowances are provisional sensitivity inputs, not qualified docking or scientific requirements. East is +x; river current is westward in this extension. Adverse waves propagate east, upriver. */
    }
    dependency mission from study to BlueDogPersistentMonitoring::mission;
    dependency baseline from study to BlueDogMonitoringConfiguration::study;
    dependency waves from study to MarineSurfaceCalculations::WaveScreen;
    dependency dockingPrecedent from study to BlueDogDockEvidence::roboat2023;
    dependency assistancePrecedent from study to BlueDogDockEvidence::zhang2018;
}
