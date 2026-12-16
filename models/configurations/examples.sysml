package BlueDogConfigurationExamples {
    private import BlueDogConfigurations::*;

    package Energy {
        private import SI::*;
        doc /* Illustrative system budget with an explicit provisional wired wind-sensor allocation.
         * Other equipment loads remain synthetic; none are accepted measurements. A zero payload represents absent optional equipment, not an
         * unmeasured installed load. Solar resource and battery capacity are illustrative.
         * Recovery motor is excluded from qualifying sailing loads; its reserve is protected.
         */
        part sailing : BlueDogAnalysisEnergy::LoadBudget {
            part controller :> loads {
                attribute :>> label = "Guidance and mission computer";
                attribute :>> activePower default = 2 [W];
                attribute :>> idlePower default = 0.8 [W];
                attribute :>> activeFraction default = 1;
                attribute :>> conversionEfficiency default = 0.9;
                attribute :>> uncertaintyFactor default = 1.15;
            }
            part navigation :> loads {
                attribute :>> label = "Position and attitude sensors";
                attribute :>> activePower default = 0.5 [W];
                attribute :>> idlePower default = 0.1 [W];
                attribute :>> activeFraction default = 1;
                attribute :>> conversionEfficiency default = 0.9;
                attribute :>> uncertaintyFactor default = 1.15;
            }
            part wind :> loads {
                attribute :>> label = "Calypso ULP Wired Mini with interface allowance";
                attribute :>> activePower default = BlueDogConfigurationWindEquipment::challenge.busPowerW * 1 [W];
                attribute :>> idlePower default = BlueDogConfigurationWindEquipment::challenge.busPowerW * 1 [W];
                attribute :>> activeFraction default = 1;
                attribute :>> conversionEfficiency default = 1;
                attribute :>> uncertaintyFactor default = 1;
            }
            part traffic :> loads {
                attribute :>> label = "Traffic sensing";
                attribute :>> activePower default = 1 [W];
                attribute :>> idlePower default = 0.2 [W];
                attribute :>> activeFraction default = 1;
                attribute :>> conversionEfficiency default = 0.9;
                attribute :>> uncertaintyFactor default = 1.15;
            }
            part sail :> loads {
                attribute :>> label = "Sail actuator";
                attribute :>> activePower default = 8 [W];
                attribute :>> idlePower default = 0.05 [W];
                attribute :>> activeFraction default = 0.02;
                attribute :>> conversionEfficiency default = 0.9;
                attribute :>> uncertaintyFactor default = 1.15;
            }
            part steering :> loads {
                attribute :>> label = "Steering actuator";
                attribute :>> activePower default = 6 [W];
                attribute :>> idlePower default = 0.05 [W];
                attribute :>> activeFraction default = 0.05;
                attribute :>> conversionEfficiency default = 0.9;
                attribute :>> uncertaintyFactor default = 1.15;
            }
            part telemetry :> loads {
                attribute :>> label = "Telemetry radio and command gateway";
                attribute :>> activePower default = 6 [W];
                attribute :>> idlePower default = 0.1 [W];
                attribute :>> activeFraction default = 0.02;
                attribute :>> conversionEfficiency default = 0.9;
                attribute :>> uncertaintyFactor default = 1.15;
            }
            part signaling :> loads {
                attribute :>> label = "Navigation signals";
                attribute :>> activePower default = 0.6 [W];
                attribute :>> idlePower default = 0 [W];
                attribute :>> activeFraction default = 0.5;
                attribute :>> conversionEfficiency default = 0.9;
                attribute :>> uncertaintyFactor default = 1.15;
            }
            part recording :> loads {
                attribute :>> label = "Recording electronics";
                attribute :>> activePower default = 0.2 [W];
                attribute :>> idlePower default = 0.05 [W];
                attribute :>> activeFraction default = 0.5;
                attribute :>> conversionEfficiency default = 0.9;
                attribute :>> uncertaintyFactor default = 1.15;
            }
            part health :> loads {
                attribute :>> label = "Recovery controller and ingress sensing";
                attribute :>> activePower default = 0.1 [W];
                attribute :>> idlePower default = 0.05 [W];
                attribute :>> activeFraction default = 1;
                attribute :>> conversionEfficiency default = 0.9;
                attribute :>> uncertaintyFactor default = 1.15;
            }
            part housekeeping :> loads {
                attribute :>> label = "Power management quiescent demand";
                attribute :>> activePower default = 0.2 [W];
                attribute :>> idlePower default = 0.2 [W];
                attribute :>> activeFraction default = 1;
                attribute :>> conversionEfficiency default = 0.9;
                attribute :>> uncertaintyFactor default = 1.15;
            }
            part payload :> loads {
                attribute :>> label = "Optional payload absent";
                attribute :>> activePower default = 0 [W];
                attribute :>> idlePower default = 0 [W];
                attribute :>> activeFraction default = 0;
                attribute :>> conversionEfficiency default = 0.9;
                attribute :>> uncertaintyFactor default = 1.15;
            }
        }
        part def CampaignExample :> BlueDogAnalysisEnergy::Scenario {
            part redefines battery {
                attribute :>> nominalEnergy default = 900000 [J];
                attribute :>> usableFraction default = 0.8;
                attribute :>> chargeEfficiency default = 0.9;
                attribute :>> dischargeEfficiency default = 0.9;
                attribute :>> selfDischargePower default = 0.02 [W];
                attribute :>> maxChargePower default = 30 [W];
                attribute :>> maxDischargePower default = 60 [W];
            }
            attribute :>> initialEnergy default = 648000 [J];
            attribute :>> recoveryMotorPower default = 50 [W];
            attribute :>> recoveryEssentialPower default = 8 [W];
            comment recoveryExample /* Synthetic route exposure for evaluator regression, not the challenge reserve policy. */
            attribute :>> recoveryPoweredDuration default = 1800 [s];
            attribute :>> recoveryEssentialDuration default = 7200 [s];
            attribute :>> recoveryUncertaintyFactor default = 1.2;
            ref part :>> timeline default = (dark1, harvest1, dark2, harvest2, dark3, harvest3);
            attribute :>> dayCount default = 3;
            attribute :>> evidenceAccepted default = false;
            part dark1 :> intervals {
                ref part :>> budget default = sailing;
                attribute :>> duration default = 64800 [s];
                attribute :>> harvestEnabled default = false;
                attribute :>> rawHarvestPower default = 0 [W];
                attribute :>> harvestEfficiency default = 0.85;
            }
            part harvest1 :> intervals {
                ref part :>> budget default = sailing;
                attribute :>> duration default = 21600 [s];
                attribute :>> harvestEnabled default = true;
                attribute :>> rawHarvestPower default = 40 [W];
                attribute :>> harvestEfficiency default = 0.85;
            }
            part dark2 :> intervals {
                ref part :>> budget default = sailing;
                attribute :>> duration default = 64800 [s];
                attribute :>> harvestEnabled default = false;
                attribute :>> rawHarvestPower default = 0 [W];
                attribute :>> harvestEfficiency default = 0.85;
            }
            part harvest2 :> intervals {
                ref part :>> budget default = sailing;
                attribute :>> duration default = 21600 [s];
                attribute :>> harvestEnabled default = true;
                attribute :>> rawHarvestPower default = 40 [W];
                attribute :>> harvestEfficiency default = 0.85;
            }
            part dark3 :> intervals {
                ref part :>> budget default = sailing;
                attribute :>> duration default = 64800 [s];
                attribute :>> harvestEnabled default = false;
                attribute :>> rawHarvestPower default = 0 [W];
                attribute :>> harvestEfficiency default = 0.85;
            }
            part harvest3 :> intervals {
                ref part :>> budget default = sailing;
                attribute :>> duration default = 21600 [s];
                attribute :>> harvestEnabled default = true;
                attribute :>> rawHarvestPower default = 40 [W];
                attribute :>> harvestEfficiency default = 0.85;
            }
        }
        dependency controllerAllocation from sailing::controller to BlueDogArchitecture::missionContext::boat::control;
        dependency navigationAllocation from sailing::navigation to BlueDogArchitecture::missionContext::boat::navigation;
        dependency trafficAllocation from sailing::traffic to BlueDogArchitecture::missionContext::boat::navigation::traffic;
        dependency sailAllocation from sailing::sail to BlueDogArchitecture::missionContext::boat::actuation;
        dependency steeringAllocation from sailing::steering to BlueDogArchitecture::missionContext::boat::actuation;
        dependency telemetryAllocation from sailing::telemetry to BlueDogArchitecture::missionContext::boat::communications;
        dependency signalingAllocation from sailing::signaling to BlueDogArchitecture::missionContext::boat::signaling;
        dependency recordingAllocation from sailing::recording to BlueDogArchitecture::missionContext::boat::recording;
        dependency healthAllocation from sailing::health to BlueDogArchitecture::missionContext::boat::recovery;
        dependency housekeepingAllocation from sailing::housekeeping to BlueDogArchitecture::missionContext::boat::energy::powerManagement;
        dependency payloadAllocation from sailing::payload to BlueDogArchitecture::missionContext::boat::observationPayload;
        dependency campaignIntent from campaign to BlueDogRequirements::multiDayEndurance;
        part campaign : BlueDogConfigurationExamples::Energy::CampaignExample;
    }

    package Reliability {
        private import SI::*;
        part def GorgeExample :> BlueDogAnalysisReliability::VoyageProfile {
            doc /* Synthetic 100 km each-way profile; not surveyed challenge gates or a predicted polar.
             * 2.5 m/s water VMG with 20 percent loss, +/-1.5 m/s current, six hours of holds.
             * Failure-rate and test-hour inputs are illustrative, not collected evidence. */
            ref part :>> vessel = BlueDogArchitecture::missionContext.boat;
            part upstream : BlueDogAnalysisReliability::SailingLeg subsets legs {
                attribute :>> distance default = 100000 [m];
                attribute :>> waterVMG default = 2.5 [m/s];
                attribute :>> currentVMG default = -1.5 [m/s];
                attribute :>> retainedPerformance default = 0.8;
            }
            part downstream : BlueDogAnalysisReliability::SailingLeg subsets legs {
                attribute :>> distance default = 100000 [m];
                attribute :>> waterVMG default = 2.5 [m/s];
                attribute :>> currentVMG default = 1.5 [m/s];
                attribute :>> retainedPerformance default = 0.8;
            }
            attribute :>> holdTime default = 21600 [s];
            attribute :>> qualifiedDuration default = 259200 [s];
            attribute :>> criticalRatesPerHour default = (0.0002, 0.0003);
            attribute :>> commonCauseRatePerHour default = 0.0001;
            attribute :>> zeroFailureTestHours default = 2000;
            attribute :>> observedCriticalFailures default = 0;
            attribute :>> profileEvidenceAccepted default = false;
            attribute :>> rateEvidenceAccepted default = false;
            attribute :>> constantHazardAccepted default = false;
        }
        analysis gorgeAssessment : BlueDogAnalysisReliability::CruiseReliability { subject :>> profile = gorgeIllustration; }
        part gorgeIllustration : BlueDogConfigurationExamples::Reliability::GorgeExample;
    }

    package Sailing {
        private import SI::*;
        doc /* Synthetic design studies. No measured hull, polar or route is asserted.
         * Wind from west/east denotes idealized alignment with a straight river axis,
         * not a weather forecast or surveyed corridor. Length is waterline length of
         * the assembled vessel, not a printer-module dimension. gorgeWesterly is
         * the representative selected-window challenge illustration; gorgeEasterly
         * is a reversal/winter sensitivity. Neither is a probability-weighted route.
         * BlueDogAnalysisWeather::policy governs seasonal context, not these synthetic speeds.
         */
        part def UpstreamHeadwind :> BlueDogAnalysisSailing::PolarLeg {
            attribute :>> label default = "Upstream / headwind";
            attribute :>> distance default = 100000 [m];
            attribute :>> currentVMG default = -1.5 [m/s];
            attribute :>> retainedPerformance default = 0.8;
            attribute :>> trueWindSpeed default = 5 [m/s];
            attribute :>> trueWindAngle default = TrigFunctions::rad(45) * (1 [rad]);
            attribute :>> leeway default = 0 [rad];
            attribute :>> windward default = true;
            attribute :>> cleanPolarSpeed default = 4 [m/s];
            attribute :>> maneuverRetention default = 0.95;
            attribute :>> waterlineLength default = 1 [m];
            attribute :>> allocatedTime default = 201600 [s];
            attribute :>> minimumGroundVMG default = 0.5 [m/s];
            attribute :>> polarEvidenceAccepted default = false;
            attribute :>> hullEvidenceAccepted default = false;
        }
        part def UpstreamTailwind :> UpstreamHeadwind {
            attribute :>> label default = "Upstream / tailwind";
            attribute :>> trueWindAngle default = TrigFunctions::rad(140) * (1 [rad]);
            attribute :>> windward default = false;
            attribute :>> cleanPolarSpeed default = 3.6 [m/s];
        }
        part def DownstreamHeadwind :> UpstreamHeadwind {
            attribute :>> label default = "Downstream / headwind";
            attribute :>> currentVMG default = 1.5 [m/s];
            attribute :>> allocatedTime default = 36000 [s];
            attribute :>> cleanPolarSpeed default = 3 [m/s];
        }
        part def DownstreamTailwind :> DownstreamHeadwind {
            attribute :>> label default = "Downstream / tailwind";
            attribute :>> trueWindAngle default = TrigFunctions::rad(140) * (1 [rad]);
            attribute :>> windward default = false;
        }
        part upstreamHeadwind : UpstreamHeadwind;
        part upstreamTailwind : UpstreamTailwind;
        part downstreamHeadwind : DownstreamHeadwind;
        part downstreamTailwind : DownstreamTailwind;
        part def WesterlyExample :> BlueDogAnalysisSailing::PolarVoyageProfile {
            ref part :>> vessel = BlueDogArchitecture::missionContext.boat;
            part upstream : UpstreamTailwind subsets legs;
            part downstream : DownstreamHeadwind subsets legs;
            attribute :>> holdTime default = BlueDogConfigurationExamples::Reliability::gorgeIllustration.holdTime;
            attribute :>> qualifiedDuration default = BlueDogConfigurationExamples::Reliability::gorgeIllustration.qualifiedDuration;
            attribute :>> criticalRatesPerHour default = BlueDogConfigurationExamples::Reliability::gorgeIllustration.criticalRatesPerHour;
            attribute :>> commonCauseRatePerHour default = BlueDogConfigurationExamples::Reliability::gorgeIllustration.commonCauseRatePerHour;
            attribute :>> zeroFailureTestHours default = BlueDogConfigurationExamples::Reliability::gorgeIllustration.zeroFailureTestHours;
            attribute :>> observedCriticalFailures default = BlueDogConfigurationExamples::Reliability::gorgeIllustration.observedCriticalFailures;
            attribute :>> rateEvidenceAccepted default = false;
            attribute :>> constantHazardAccepted default = false;
        }
        part gorgeEasterly : WesterlyExample {
            part redefines upstream {
                attribute :>> label = upstreamHeadwind.label;
                attribute :>> trueWindAngle = upstreamHeadwind.trueWindAngle;
                attribute :>> windward = true;
                attribute :>> cleanPolarSpeed = upstreamHeadwind.cleanPolarSpeed;
            }
            part redefines downstream {
                attribute :>> label = downstreamTailwind.label;
                attribute :>> trueWindAngle = downstreamTailwind.trueWindAngle;
                attribute :>> windward = false;
                attribute :>> cleanPolarSpeed = downstreamTailwind.cleanPolarSpeed;
            }
        }
        analysis upstreamBeat : BlueDogAnalysisSailing::PolarDemandAndHullScreen { subject :>> leg = upstreamHeadwind; }
        analysis upstreamRun : BlueDogAnalysisSailing::PolarDemandAndHullScreen { subject :>> leg = upstreamTailwind; }
        analysis downstreamBeat : BlueDogAnalysisSailing::PolarDemandAndHullScreen { subject :>> leg = downstreamHeadwind; }
        analysis downstreamRun : BlueDogAnalysisSailing::PolarDemandAndHullScreen { subject :>> leg = downstreamTailwind; }
        analysis westerlyPassage : BlueDogAnalysisSailing::PolarVoyageAssessment { subject :>> profile = gorgeWesterly; }
        analysis easterlyPassage : BlueDogAnalysisSailing::PolarVoyageAssessment { subject :>> profile = gorgeEasterly; }
        part lightWind : UpstreamHeadwind { attribute :>> trueWindSpeed = 3 [m/s]; }
        part strongWind : UpstreamHeadwind { attribute :>> trueWindSpeed = 10 [m/s]; }
        part highWind : UpstreamHeadwind { attribute :>> trueWindSpeed = 15 [m/s]; }
        analysis lightWindDemand : BlueDogAnalysisSailing::PolarDemandAndHullScreen { subject :>> leg = lightWind; }
        analysis strongWindDemand : BlueDogAnalysisSailing::PolarDemandAndHullScreen { subject :>> leg = strongWind; }
        analysis highWindDemand : BlueDogAnalysisSailing::PolarDemandAndHullScreen { subject :>> leg = highWind; }
        analysis sensitivity : BlueDogAnalysisSailing::SailingSensitivity { subject :>> leg = upstreamHeadwind; }
        part oceanIllustration : UpstreamHeadwind {
            doc /* Inactive offshore sizing probe only: 4000 km in 28 moving days (30 days less 48 h holds), zero along-route current, 140-degree TWA. No current mission, route, season, wind persistence, endurance qualification or operating window is established.*/
            metadata issue : ModelingMetadata::Issue { text = "Illustrative distance and time allocation are not current Blue Dog mission parameters."; }
            attribute :>> label = "Offshore sizing probe";
            attribute :>> distance = 4000000 [m];
            attribute :>> currentVMG = 0 [m/s];
            attribute :>> allocatedTime = 2419200 [s];
            attribute :>> trueWindAngle = TrigFunctions::rad(140) * (1 [rad]);
            attribute :>> windward = false;
            attribute :>> cleanPolarSpeed = 3 [m/s];
        }
        analysis oceanDemand : BlueDogAnalysisSailing::PolarDemandAndHullScreen { subject :>> leg = oceanIllustration; }
        dependency oceanSizingBasis from oceanIllustration to BlueDogMission::Scope::retiredOcean;
        part gorgeWesterly : BlueDogConfigurationExamples::Sailing::WesterlyExample;
    }
}
