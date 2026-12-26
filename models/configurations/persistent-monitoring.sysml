package BlueDogMonitoringConfiguration {
    private import ScalarValues::*;
    part study {
        attribute intendedUse : String = "Compare mechanisms and expose coverage/energy gaps in a synthetic multiweek river reach. No physical architecture ranking or local reliability probability.";
        attribute commonBasis : String = "Shared conceptual sailing polar, weather generator, battery, payload and PV budget; modes differ only in declared propulsion/mooring capability. Equal allowances are a controlled experiment, not equal installed mass or cost.";
        attribute exclusions : String = "No calibrated river current field, traffic avoidance, waves, mooring dynamics, rig/solar shading, instrument drift/fouling, maintenance logistics, validated autopilot or measured thrust. No methane flux values are simulated.";
        attribute uncertainty : String = "Synthetic paired seeds and forced calm/cloud/current interruptions explore mechanisms, not event probabilities. Numerical step refinement is distinct from physical validation.";
        attribute reopening : String = "Replace conceptual polar and motor/solar/mooring assumptions with identified installed configurations, seasonal observations and payload requirements before choosing a design or mandatory challenge task.";
    }
    part def Modality {
        attribute label : String;
        attribute sail : Boolean;
        attribute motor : Boolean;
        attribute moored : Boolean;
        attribute limitation : String;
        attribute nextEvidence : String;
    }
    part sailOnly : Modality {
        attribute :>> label = "Sail-only propulsion, solar-powered instruments";
        attribute :>> sail = true; attribute :>> motor = false; attribute :>> moored = false;
        attribute :>> limitation = "May lose observation area during insufficient wind/current authority; flexible transect timing does not establish event coverage.";
        attribute :>> nextEvidence = "Both-tack low-wind polar, maneuver/depower authority and measured multiweek coverage.";
    }
    part hybrid : Modality {
        attribute :>> label = "Sail with solar-electric motor assistance";
        attribute :>> sail = true; attribute :>> motor = true; attribute :>> moored = false;
        attribute :>> limitation = "Motor restores only the authority and endurance explicitly afforded by speed/power/storage. Sail and motor are alternate modes, not additive thrust in this screen.";
        attribute :>> nextEvidence = "Measured installed drag/thrust/power, sail stow/depower effects, shading and assistance duty.";
    }
    part solarElectric : Modality {
        attribute :>> label = "Solar-electric mobile platform";
        attribute :>> sail = false; attribute :>> motor = true; attribute :>> moored = false;
        attribute :>> limitation = "Continuous current compensation can exceed renewable supply; equal study PV is not demonstrated packaging.";
        attribute :>> nextEvidence = "Installed PV yield, dark-spell storage, stationkeeping power and weather/current access.";
    }
    part moored : Modality {
        attribute :>> label = "Fixed moored observing station";
        attribute :>> sail = false; attribute :>> motor = false; attribute :>> moored = true;
        attribute :>> limitation = "Station observations only; no autonomous transect credit. Mooring has a bounded hypothetical current envelope and explicit failure case, not infinite holding authority.";
        attribute :>> nextEvidence = "Depth/substrate/access, anchor and line loads, watch circle, reset/servicing, flux disturbance and retrieval. A relocated or mobile moored hybrid is a separate future configuration.";
    }
    part numerical {
        attribute horizonsHours : Real [2] ordered nonunique = (336,672);
        attribute stepSeconds : Real = 60;
        attribute refinedStepSeconds : Real = 30;
        attribute seed : Integer = 20261211;
        attribute seeds : Integer [2] ordered nonunique = (20261211,20261212);
        attribute stationRadiusM : Real = 50;
        attribute transectHalfWidthM : Real = 150;
        attribute revisitSeconds : Real = 21600;
        attribute stationDwellSeconds : Real = 300;
        attribute surveySpeedMps : Real = 0.8;
        attribute hybridMinimumProgressMps : Real = 0.3;
        attribute headingStepDeg : Real = 10;
        attribute weatherStartHours : Real [2] ordered nonunique = (0,168);
        doc /* Provisional numerical sensitivity settings, not accepted scientific requirements. The second weather offset samples a later phase instead of repeatedly launching in the generator's favorable initial regime. */
    }
    part equipment {
        doc /* Independent 500 Wh monitoring sensitivity, no SC-01 installation credit. */
        attribute capacityWh : Real = 500;
        attribute initialWh : Real = capacityWh;
        attribute reserveWh : Real = 60;
        attribute baseLoadW : Real = 5 + BlueDogConfigurationWindEquipment::comparison.busPowerW;
        attribute payloadW : Real = 10;
        attribute solarPeakW : Real = 100;
        attribute chargeEfficiency : Real = 0.9;
        attribute dischargeEfficiency : Real = 0.9;
        attribute chargeLimitW : Real = 100;
        attribute selfLossW : Real = 0.1;
        attribute motorMaxSpeedMps : Real = 1.5;
        attribute motorCoefficientW : Real = 40;
        attribute mooringMaxCurrentMps : Real = 1;
        doc /* Synthetic common resource allowances. Motor bus power is coefficient times speed-through-water cubed; no installed propulsion curve is claimed. Mooring drag, rig windage and wave load are excluded and require qualification. */
    }
    analysis Inputs {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute horizonsHours : Real [*] ordered nonunique = numerical.horizonsHours;
        out attribute stepSeconds : Real = numerical.stepSeconds;
        out attribute refinedStepSeconds : Real = numerical.refinedStepSeconds;
        out attribute seeds : Integer [*] ordered nonunique = numerical.seeds;
        out attribute stationRadiusM : Real = numerical.stationRadiusM;
        out attribute transectHalfWidthM : Real = numerical.transectHalfWidthM;
        out attribute revisitSeconds : Real = numerical.revisitSeconds;
        out attribute stationDwellSeconds : Real = numerical.stationDwellSeconds;
        out attribute surveySpeedMps : Real = numerical.surveySpeedMps;
        out attribute hybridMinimumProgressMps : Real = numerical.hybridMinimumProgressMps;
        out attribute headingStepDeg : Real = numerical.headingStepDeg;
        out attribute weatherStartHours : Real [*] ordered nonunique = numerical.weatherStartHours;
        out attribute capacityWh : Real = equipment.capacityWh;
        out attribute initialWh : Real = equipment.initialWh;
        out attribute reserveWh : Real = equipment.reserveWh;
        out attribute baseLoadW : Real = equipment.baseLoadW;
        out attribute payloadW : Real = equipment.payloadW;
        out attribute solarPeakW : Real = equipment.solarPeakW;
        out attribute chargeEfficiency : Real = equipment.chargeEfficiency;
        out attribute dischargeEfficiency : Real = equipment.dischargeEfficiency;
        out attribute chargeLimitW : Real = equipment.chargeLimitW;
        out attribute selfLossW : Real = equipment.selfLossW;
        out attribute motorMaxSpeedMps : Real = equipment.motorMaxSpeedMps;
        out attribute motorCoefficientW : Real = equipment.motorCoefficientW;
        out attribute mooringMaxCurrentMps : Real = equipment.mooringMaxCurrentMps;
        out attribute routeXY : Real [4] ordered nonunique = (0,0,2000,0);
        out attribute waterBoundsM : Real [4] ordered nonunique = (-1000,-500,3000,500);
        out attribute stationXY : Real [2] ordered nonunique = (1000,0);
        out attribute transectXY : Real [4] ordered nonunique = (500,0,1500,0);
        out attribute stressStartS : Real = 3*86400;
        out attribute stressEndS : Real = 6*86400;
        out attribute stressCurrentMps : Real = 0.8;
        out attribute stressSolarFraction : Real = 0.15;
        out attribute sensorOutageStartS : Real = 8*86400;
        out attribute sensorOutageEndS : Real = 8*86400+21600;
        out attribute mooringFailureS : Real = 10*86400;
    }
    dependency need from study to BlueDogPersistentMonitoring::mission;
    dependency baseline from study to BlueDogMethaneStudy::review20261211;
    dependency enduranceEvidence from study to BlueDogMethaneEvidence::gentemann2020;
    dependency stationEvidence from study to BlueDogMethaneEvidence::yin2026;
    dependency sailResponsibility from sailOnly to BlueDogPersistentMonitoring::traverseAndLoiter;
    dependency hybridResponsibility from hybrid to BlueDogPersistentMonitoring::traverseAndLoiter;
    dependency motorResponsibility from solarElectric to BlueDogPersistentMonitoring::traverseAndLoiter;
    dependency fixedResponsibility from moored to BlueDogPersistentMonitoring::retainStation;

    analysis ReferenceConditions {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        doc /* Synthetic sensitivity for monitoring comparisons only. Wind
         * generator inputs in WeatherHistory order. Dimensions in metres
         * with the through-water speed cap last (m/s). The conceptual polar
         * maps degrees from wind to a fraction of wind speed. */
        out attribute weather : Real [14] ordered nonunique = (270, 7, 0.4, 36, 0.2, 0.85, 0.8, 0.15, 0.8, 0.08, 0.03, 6, 18, 8);
        out attribute dimensions : Real [3] ordered nonunique = (1.2, 0.5, 3);
        out attribute angles : Real [7] ordered nonunique = (0, 35, 45, 60, 90, 135, 180);
        out attribute speedRatios : Real [7] ordered nonunique = (0, 0, 0.28, 0.36, 0.45, 0.38, 0.3);
    }
}
