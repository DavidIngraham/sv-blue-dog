package BlueDogAnalysisIntegratedCandidate {
    private import ScalarValues::*;
    doc /* Current working integration candidate. A refined IC-01-scale vessel is the intended first physical build.
     * Selected fixed equipment and battery estimates are not measured performance.
     * Independent recovery includes separate power, thrust, navigation and observation paths.
     * Every capability and independence claim requires configuration-specific physical evidence. */
    alias hypothesis for BlueDogConfigurationIC01::integration;
    analysis def CandidateInputs {
        subject candidate : MarineDesign::Design;
        in attribute candidateId : String;
        in attribute electronicsW : Real;
        in attribute fixedEquipmentKg : Real;
        ref part harvestCondition : BlueDogConfigurationEnergyPolicy::HarvestCondition;
        out attribute identifier : String = candidateId;
        out attribute harvestConditionId : String = harvestCondition.identifier;
        out attribute resourceEvidenceAccepted : Boolean = harvestCondition.evidenceAccepted;
        out attribute harvestBusW : Real = MarineEnergy::PhotovoltaicBusPowerW(candidate.panel_m2,
            BlueDogConfigurationOperatingEnvironment::Inputs.peak_irradiance_W_m2,
            BlueDogConfigurationOperatingEnvironment::Inputs.panel_efficiency,
            BlueDogConfigurationOperatingEnvironment::Inputs.harvest_efficiency,
            harvestCondition.resourceFactor);
        out attribute sensingScenarioId : String = hypothesis.sensingScenario.identifier;
        out attribute sensingScenarioScope : String = hypothesis.sensingScenario.intendedUse;
        out attribute sensingCapabilityAccepted : Boolean = hypothesis.sensingScenario.acceptedCapability;
        out attribute mainReservePolicyId : String = "MAIN-PRIMARY-SAFETY-HOLD-WITH-LEGACY-FLOOR";
        out attribute mainReserveWh : Real = BlueDogConfigurationEnergyPolicy::currentMainReserveWh;
        assert constraint validHarvestContext { candidate.panel_m2 >= 0 and harvestCondition.valid }
        out attribute independentRecoveryAssumed : Boolean = hypothesis.independentRecoveryAssumed;
        out attribute parameterNames : String [3] ordered nonunique = ("electronicsW","fixedEquipmentKg","batteryWhKg");
        out attribute parameterValues : Real [3] ordered nonunique = (electronicsW,fixedEquipmentKg,BlueDogConfigurationInstalledStorage::main.specificEnergyWhKg);
        out attribute designNames : String [29] ordered nonunique = BlueDogAnalysisSizing::Inputs.designNames;
        out attribute designValues : Real [29] ordered nonunique = MarineDesign::DesignVector(candidate);
        out attribute recoveryCapability : Real [7] ordered nonunique = (hypothesis.recoverySpeedMps,hypothesis.recoveryMotorW,hypothesis.recoveryEssentialW,hypothesis.recoveryUncertainty,hypothesis.arrivalAllowanceWh,hypothesis.invertedSpeedMps,hypothesis.invertedMotorW);
        out attribute recoveryDepartureWh : Real = hypothesis.recoveryDepartureWh;
        out attribute recoveryNameplateWh : Real = hypothesis.recoveryBatteryWh;
        out attribute recoveryStandbyW : Real = hypothesis.recoveryStandbyW;
        out attribute planningHorizonSeconds : Real = hypothesis.planningHorizonS;
        out attribute controlPeriodSeconds : Real = hypothesis.assessmentS;
        out attribute commandLatencySeconds : Real = hypothesis.commandS;
        out attribute maneuverSeconds : Real = hypothesis.maneuverS;
        out attribute minimumSailingSpeedMps : Real = hypothesis.minimumSailingSpeedMps;
        out attribute depowerPenaltyM : Real = hypothesis.depowerPenaltyM;
        out attribute crossTrackWeight : Real = hypothesis.crossTrackWeight;
        out attribute maneuverPenaltyM : Real = hypothesis.maneuverPenaltyM;
        out attribute sensorRangeM : Real = hypothesis.sensorRangeM;
        out attribute weedRangeM : Real = hypothesis.weedRangeM;
        out attribute sensorLatencyS : Real = hypothesis.sensorLatencyS;
        out attribute horizonS : Real = 14400;
        out attribute seeds : Integer [2] ordered nonunique = (17,29);
        out attribute missionCaseNames : String [4] ordered = ("clear","non-AIS crossing","low target","weed patch") {
            doc /* Required synthetic campaign coverage for virtual closure; no physical qualification follows from this case inventory.*/
        }
        out attribute casualtyCaseNames : String [6] ordered = ("sensing_loss","steering_loss","power_loss","capsize","end-exposure power_loss","end-exposure capsize") {
            doc /* Required synthetic campaign coverage for virtual closure; no physical qualification follows from this case inventory.*/
        }
        out attribute refinementCaseNames : String [2] ordered = ("clear","weed patch") {
            doc /* Required synthetic campaign coverage for virtual closure; no physical qualification follows from this case inventory.*/
        }
    }
    analysis Inputs : CandidateInputs {
        subject = BlueDogConfigurationIC01::design;
        in attribute :>> candidateId = BlueDogConfigurationIC01::design.configurationId;
        in attribute :>> electronicsW = hypothesis.electronicsW;
        in attribute :>> fixedEquipmentKg = hypothesis.fixedEquipmentKg;
        ref part :>> harvestCondition = BlueDogConfigurationEnergyPolicy::noHarvest;
    }
    analysis SolarInputs : CandidateInputs {
        subject = BlueDogConfigurationIC03::design;
        in attribute :>> candidateId = BlueDogConfigurationIC03::design.configurationId;
        in attribute :>> electronicsW = BlueDogConfigurationIC03::electronicsW;
        in attribute :>> fixedEquipmentKg = BlueDogConfigurationIC03::fixedEquipmentKg;
        ref part :>> harvestCondition = BlueDogConfigurationEnergyPolicy::illustrativeSun;
    }
    analysis SolarNoHarvestInputs : CandidateInputs {
        subject = BlueDogConfigurationIC03::design;
        in attribute :>> candidateId = BlueDogConfigurationIC03::design.configurationId;
        in attribute :>> electronicsW = BlueDogConfigurationIC03::electronicsW;
        in attribute :>> fixedEquipmentKg = BlueDogConfigurationIC03::fixedEquipmentKg;
        ref part :>> harvestCondition = BlueDogConfigurationEnergyPolicy::noHarvest;
    }
    requirement def VirtualClosure {
        subject candidate;
        in attribute sizingPass : Boolean;
        in attribute nominalPass : Boolean;
        in attribute encountersPass : Boolean;
        in attribute recoveryPass : Boolean;
        in attribute energyPass : Boolean;
        in attribute timingPass : Boolean;
        in attribute assumptionsRecorded : Boolean;
        require constraint { sizingPass and nominalPass and encountersPass and recoveryPass and energyPass and timingPass and assumptionsRecorded }
    }
    calc def RecoveryBankAfterExposure {
        in exposureHours : Real;
        return remainingWh : Real = hypothesis.recoveryDepartureWh-hypothesis.recoveryStandbyW*exposureHours;
    }
    analysis def RecoveryScreen {
        subject candidate : MarineDesign::Design default = BlueDogConfigurationIC01::design;
        in attribute exposureHours : Real;
        in attribute distanceM : Real;
        in attribute alongCurrentMps : Real;
        in attribute crossCurrentMps : Real;
        in attribute inverted : Boolean;
        out attribute configurationApplicable : Boolean = candidate == BlueDogConfigurationIC01::design;
        assert constraint configurationApplicability { configurationApplicable }
        out attribute inputsValid : Boolean = exposureHours >= 0 and distanceM >= 0;
        assert constraint inputDomain { inputsValid }
        attribute speedMps : Real = if inverted ? hypothesis.invertedSpeedMps else hypothesis.recoverySpeedMps;
        attribute motorW : Real = if inverted ? hypothesis.invertedMotorW else hypothesis.recoveryMotorW;
        attribute segment : Real [4] ordered nonunique = MarineRecoveryCalculations::Segment((distanceM,speedMps,alongCurrentMps,crossCurrentMps,motorW,hypothesis.recoveryEssentialW,hypothesis.recoveryUncertainty));
        out attribute configurationId : String = hypothesis.identifier;
        out attribute mainNameplateWh : Real = BlueDogConfigurationIC01::design.battery_Wh;
        out attribute independentNameplateWh : Real = hypothesis.recoveryBatteryWh;
        out attribute remainingWh : Real = RecoveryBankAfterExposure(exposureHours);
        out attribute groundSpeedMps : Real = segment#(2);
        out attribute transitSeconds : Real = segment#(3);
        out attribute requiredWh : Real = segment#(4)+hypothesis.arrivalAllowanceWh;
        out attribute routeFeasible : Boolean = segment#(1) == 1;
        out attribute reserveFits : Boolean = configurationApplicable and routeFeasible and remainingWh >= requiredWh;
        out attribute physicalQualification : Boolean = false;
        doc /* Conditional battery-side recovery arithmetic scoped to IC-01 only.
         * The native applicability assertion rejects an alternate runtime subject.
         * It does not establish an available safe approach, shore capture, thrust,
         * casualty survivability or physical qualification. Infeasible current
         * reports routeFeasible=false, never zero-energy recovery success. */
    }
    analysis IC01RecoveryIllustration : RecoveryScreen {
        subject :>> candidate;
        in attribute :>> exposureHours = Inputs.horizonS/3600;
        in attribute :>> distanceM = 600;
        in attribute :>> alongCurrentMps = -BlueDogAnalysisMissionSimulation::weatherHypothesis.currentMps;
        in attribute :>> crossCurrentMps = 0;
        in attribute :>> inverted = false;
        doc /* Synthetic 600 m reach and four-hour exposure, matching the bounded
         * integration scenario scale; not the Gorge course or a required limit. */
    }
    analysis IC01InvertedRecoveryIllustration : RecoveryScreen {
        subject :>> candidate;
        in attribute :>> exposureHours = Inputs.horizonS/3600;
        in attribute :>> distanceM = 600;
        in attribute :>> alongCurrentMps = -BlueDogAnalysisMissionSimulation::weatherHypothesis.currentMps;
        in attribute :>> crossCurrentMps = 0;
        in attribute :>> inverted = true;
    }
    analysis IC01NoRecoveryAuthority : RecoveryScreen {
        subject :>> candidate;
        in attribute :>> exposureHours = Inputs.horizonS/3600;
        in attribute :>> distanceM = 600;
        in attribute :>> alongCurrentMps = -hypothesis.recoverySpeedMps;
        in attribute :>> crossCurrentMps = 0;
        in attribute :>> inverted = false;
        doc /* Adverse arithmetic control: opposing current equals allocated
         * through-water speed, so no upstream route is credited. */
    }
    dependency recoveryReserveBasis from RecoveryScreen to BlueDogRequirements::recoveryEnergy;
    dependency recoveryConfiguration from RecoveryScreen to BlueDogConfigurationIC01::design;
    dependency sizing from Inputs to BlueDogAnalysisSizing::Inputs;
    dependency sensing from Inputs to BlueDogRequirements::trafficSafety;
    dependency recovery from Inputs to BlueDogRequirements::autonomousShoreRecovery;
    dependency energy from Inputs to BlueDogRequirements::lowEnergyRecovery;
    attribute timingAbsoluteToleranceS : Real = 0.0000001 {
        doc /* Numerical comparison tolerance for recorded synthetic timing traces; preserves the existing integration-screen policy.*/
    }
    attribute timingRelativeTolerance : Real = 0.000000001 {
        doc /* Numerical comparison tolerance for recorded synthetic timing traces; preserves the existing integration-screen policy.*/
    }
    calc def RecordedMissionSafe {
        doc /* Screen terminal, performance-coverage and observed collision facts from a well-formed simulation record. This preserves the existing exclusion policy; it neither establishes navigation compliance nor accepts unrecognized external record schemas.*/
        in attribute outcome : String;
        in attribute termination : String;
        in attribute uncoveredSeconds : Real;
        in attribute collision : Boolean;
        in attribute clearanceViolation : Boolean;
        in attribute truthClearanceViolation : Boolean;
        return supported : Boolean = outcome != "safety_violation" and outcome != "censored" and outcome != "incomplete" and termination != "drift_censored" and termination != "recovery_censored" and termination != "shore_contact" and uncoveredSeconds == 0 and not collision and not clearanceViolation and not truthClearanceViolation;
    }
    calc def RecordedRecoverySupported {
        doc /* Require a safe recorded observation and arrival at the assessed recovery approach; arrival is not physical shore capture.*/
        in attribute safeObservation : Boolean;
        in attribute recoveryOutcome : String;
        return supported : Boolean = safeObservation and recoveryOutcome == "recovery_approach_reached";
    }
    calc def RecordedNominalSupported {
        doc /* A nominal synthetic run must complete the ordered mission safely.*/
        in attribute safeObservation : Boolean;
        in attribute missionOutcome : String;
        return supported : Boolean = safeObservation and missionOutcome == "qualified_completion";
    }
    calc def RecordedEncounterSupported {
        doc /* Encounter and refinement runs require safe mission completion or safe arrival at the assessed recovery approach.*/
        in attribute safeObservation : Boolean;
        in attribute missionOutcome : String;
        in attribute recoveryOutcome : String;
        return supported : Boolean = safeObservation and (missionOutcome == "qualified_completion" or recoveryOutcome == "recovery_approach_reached");
    }
    calc def RecordedEnergySupported {
        doc /* Both recorded storage accounts must remain strictly positive in this synthetic closure screen.*/
        in attribute mainMinimumWh : Real;
        in attribute recoveryStoredWh : Real;
        return supported : Boolean = mainMinimumWh > 0 and recoveryStoredWh > 0;
    }
    calc def TimingDifferenceSupported {
        doc /* Numerical trace comparison preserving the existing absolute and relative tolerances.*/
        in attribute actualSeconds : Real;
        in attribute expectedSeconds : Real;
        return supported : Boolean = RealFunctions::abs(actualSeconds-expectedSeconds) <= timingAbsoluteToleranceS or RealFunctions::abs(actualSeconds-expectedSeconds) <= timingRelativeTolerance*NumericalFunctions::max(RealFunctions::abs(actualSeconds),RealFunctions::abs(expectedSeconds));
    }
    calc def RecordedTimingSupported {
        doc /* Compare recorded command delivery and maneuver completion with the identified candidate allocation.*/
        in attribute selectedSeconds : Real;
        in attribute appliedSeconds : Real;
        in attribute maneuverCompleteSeconds : Real;
        in attribute commandLatencySeconds : Real;
        in attribute maneuverSeconds : Real;
        in attribute turn : Boolean;
        return supported : Boolean = TimingDifferenceSupported(appliedSeconds-selectedSeconds,commandLatencySeconds) and TimingDifferenceSupported(maneuverCompleteSeconds-appliedSeconds,if turn ? maneuverSeconds else 0);
    }
    calc def RecordedTimingsSupported {
        doc /* Evaluate a complete recorded timing trace natively in one call. Parallel sequences have identical nonzero lengths; empty or misaligned observations cannot establish timing support.*/
        in attribute selectedSeconds : Real [*] ordered nonunique;
        in attribute appliedSeconds : Real [*] ordered nonunique;
        in attribute maneuverCompleteSeconds : Real [*] ordered nonunique;
        in attribute turns : Boolean [*] ordered nonunique;
        in attribute commandLatencySeconds : Real;
        in attribute maneuverSeconds : Real;
        attribute count : Integer = SequenceFunctions::size(selectedSeconds);
        attribute aligned : Boolean = count > 0 and SequenceFunctions::size(appliedSeconds) == count and SequenceFunctions::size(maneuverCompleteSeconds) == count and SequenceFunctions::size(turns) == count;
        return supported : Boolean = if aligned ? (1..count)->ControlFunctions::forAll { in i : Integer; RecordedTimingSupported(selectedSeconds#(i),appliedSeconds#(i),maneuverCompleteSeconds#(i),commandLatencySeconds,maneuverSeconds,turns#(i)) == true } else false;
    }
}
