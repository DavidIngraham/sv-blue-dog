package BlueDogAnalysisReliability {
    private import ScalarValues::*;
    private import ISQ::*;
    private import SI::*;
    doc /* Conditional constant-hazard exposure model, not a sailing simulator.
     * Water VMG already includes heading/tacking; current is signed along route.
     * Rates must be mission-critical, non-overlapping and confidence-qualified.
     * No repair, independence of random modes and constant hazard are assumptions.
     * Common-cause exposure is explicit. DFMEA rankings are not failure rates.
     * Each profile is conditional on its declared weather trajectory. Integrate
     * route success and survival over trajectories, not hazard at mean successful
     * duration. BlueDogAnalysisWeather::policy separates challenge and winter exposure.
     */
    part def SailingLeg {
        attribute distance : LengthValue;
        attribute waterVMG : SpeedValue;
        attribute currentVMG : SpeedValue;
        attribute retainedPerformance : Real;
        attribute groundVMG : SpeedValue = waterVMG * retainedPerformance + currentVMG;
        attribute valid : Boolean = distance > 0 [m] and waterVMG > 0 [m/s] and
            retainedPerformance > 0 and retainedPerformance <= 1 and groundVMG > 0 [m/s];
        attribute travelTime : TimeValue = if valid ? distance / groundVMG else 0 [s];
    }
    part def VoyageProfile {
        ref part vessel : BlueDogArchitecture::Boat;
        part legs : SailingLeg [1..*] ordered;
        attribute holdTime : TimeValue;
        attribute qualifiedDuration : TimeValue;
        attribute criticalRatesPerHour : Real [1..*] ordered nonunique;
        attribute commonCauseRatePerHour : Real;
        attribute zeroFailureTestHours : Real;
        attribute observedCriticalFailures : Integer;
        attribute profileEvidenceAccepted : Boolean;
        attribute rateEvidenceAccepted : Boolean;
        attribute constantHazardAccepted : Boolean;
        attribute criticalFunctionPartitionAccepted : Boolean default = false;
        attribute dependenceTreatmentAccepted : Boolean default = false;
        attribute commonCauseCoverageAccepted : Boolean default = false;
        comment rateBasis /* Review assertions, not measured rates or proof of independence.
         * Establish non-overlapping critical-function loss terms, dependence treatment
         * and common-cause coverage for this configuration/profile before crediting
         * the study evidence. A primary component fault need not be function loss.
         * NIST Handbook 8.1.8 and defense R&M BoK 2025 section 3.2.4 inform this basis. */
        attribute totalRatePerHour : Real = NumericalFunctions::sum(criticalRatesPerHour) + commonCauseRatePerHour;
        attribute voyageDuration : TimeValue = NumericalFunctions::sum(legs.travelTime) + holdTime;
        attribute valid : Boolean = SequenceFunctions::size(legs) > 0 and
            legs->ControlFunctions::forAll { in leg : SailingLeg; leg.valid } and
            holdTime >= 0 [s] and qualifiedDuration > 0 [s] and
            SequenceFunctions::size(criticalRatesPerHour) > 0 and
            criticalRatesPerHour->ControlFunctions::forAll { in rate : Real; rate >= 0 } and
            commonCauseRatePerHour >= 0 and zeroFailureTestHours > 0 and observedCriticalFailures >= 0;
    }
    analysis def CruiseReliability {
        subject profile : VoyageProfile;
        out attribute inputsValid : Boolean = profile.valid;
        assert constraint validInputs { inputsValid }
        out attribute groundSpeeds : SpeedValue [*] ordered nonunique = profile.legs.groundVMG;
        out attribute voyageHours : Real = profile.voyageDuration / (3600 [s]);
        out attribute minimumProgressMet : Boolean = BlueDogRequirementsPerformance::LegProgressCriterion(groundSpeeds);
        out attribute durationMet : Boolean = BlueDogRequirementsPerformance::PassageDurationCriterion(profile.voyageDuration, profile.qualifiedDuration);
        out attribute allowableRatePerHour : Real = if inputsValid ? ReliabilityCalculations::EqualSurvivalRate(0.90, voyageHours) else 0;
        out attribute modeledReliability : Real = if inputsValid ? ReliabilityCalculations::ConstantHazardSurvival(profile.totalRatePerHour, voyageHours) else 0;
        out attribute rateBudgetMet : Boolean = inputsValid and BlueDogRequirementsPerformance::FailureRateCriterion(profile.totalRatePerHour, voyageHours);
        out attribute requiredZeroFailureHours : Real = if inputsValid ? -OpenSysMLMathFunctions::ln(0.05) / allowableRatePerHour else 0;
        out attribute demonstrationApplicable : Boolean = inputsValid and profile.observedCriticalFailures == 0;
        out attribute zeroFailureUpperRate : Real = if demonstrationApplicable ? -OpenSysMLMathFunctions::ln(0.05) / profile.zeroFailureTestHours else 0;
        out attribute demonstratedReliabilityLowerBound : Real = if demonstrationApplicable ? OpenSysMLMathFunctions::exp(-zeroFailureUpperRate * voyageHours) else 0;
        out attribute demonstrationMet : Boolean = demonstrationApplicable and BlueDogRequirementsPerformance::MissionReliabilityCriterion(demonstratedReliabilityLowerBound, 0.95);
        out attribute evidenceReady : Boolean = profile.profileEvidenceAccepted and profile.rateEvidenceAccepted and profile.constantHazardAccepted
            and profile.criticalFunctionPartitionAccepted and profile.dependenceTreatmentAccepted and profile.commonCauseCoverageAccepted;
        comment provisionalScreens /* minimumProgressMet is a legacy comparison and rateBudgetMet evaluates a provisional objective; neither constrains mission feasibility. */
        return modeledFeasible : Boolean = inputsValid and durationMet;
        out attribute reliabilitySupported : Boolean = modeledFeasible and rateBudgetMet and demonstrationMet and evidenceReady;
        objective feasibility { require constraint { modeledFeasible } }
    }
    verification def VoyageReliabilityVerification {
        metadata plannedAnalyze : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::analyze; }
        doc /*
         *  Study assessment of provisional L-101 and L-102 only. A failed numerical study target does not fail a binding product or evidence-process requirement. L-103, Q-101 and Q-103 retain their independent planned review objectives. */
        subject profile : VoyageProfile;
        analysis calculation : CruiseReliability { subject = profile; }
        objective reliabilityAcceptance {
            verify BlueDogRequirementsPerformance::missionSuccessProbability;
            verify BlueDogRequirementsPerformance::failureRateBudget;
            require constraint { calculation.reliabilitySupported }
        }
        return verdict : VerificationCases::VerdictKind =
            if not calculation.evidenceReady ? VerificationCases::VerdictKind::inconclusive
            else VerificationCases::PassIf(calculation.reliabilitySupported);
    }
    dependency progressCriterion from CruiseReliability to BlueDogRequirementsPerformance::legProgress;
    dependency durationCriterion from CruiseReliability to BlueDogRequirementsPerformance::passageDuration;
    dependency reliabilityCriterion from CruiseReliability to BlueDogRequirementsPerformance::missionSuccessProbability;
    dependency budgetCriterion from CruiseReliability to BlueDogRequirementsPerformance::failureRateBudget;
    dependency evidenceCriterion from CruiseReliability to BlueDogRequirementsPerformance::reliabilityEvidence;
    dependency cruiseEvidenceCriterion from CruiseReliability to BlueDogRequirementsPerformance::cruiseEvidence;
    dependency durationEnergyCoupling from CruiseReliability to BlueDogAnalysisEnergy::SustainedOperation;
    dependency currentContext from CruiseReliability to BlueDogRequirementsEnvironment::gorgeCurrent;
    dependency weedContext from CruiseReliability to BlueDogRequirementsEnvironment::submergedWeedPassage;
    verification def PassageDurationVerification {
        metadata plannedAnalyze : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::analyze; }
        doc /* Evaluate Q-102 independently of the provisional reliability target and demonstration duration. This checks the supplied profile only; whole-route ensemble completeness and installed qualification evidence remain separate review objectives. */
        subject profile : VoyageProfile;
        attribute profileValid : Boolean = SequenceFunctions::size(profile.legs) > 0 and
            profile.legs->ControlFunctions::forAll { in leg : SailingLeg; leg.valid } and
            profile.holdTime >= 0 [s] and profile.qualifiedDuration > 0 [s];
        attribute durationMet : Boolean = BlueDogRequirementsPerformance::PassageDurationCriterion(profile.voyageDuration, profile.qualifiedDuration);
        objective durationAcceptance {
            verify BlueDogRequirementsPerformance::passageDuration;
            require constraint { profileValid and durationMet }
        }
        return verdict : VerificationCases::VerdictKind =
            if not profile.profileEvidenceAccepted ? VerificationCases::VerdictKind::inconclusive
            else VerificationCases::PassIf(profileValid and durationMet);
    }

}
