package BlueDogAnalysisAnalysisCredibility {
    private import ScalarValues::*;
    metadata def UseIntent {
        attribute category : String;
        attribute intendedUse : String;
        attribute domain : String;
        attribute excludedUses : String;
        attribute evidenceNeeded : String;
    }
    metadata def Inputs :> UseIntent {
        attribute :>> category = "Inputs";
        attribute :>> intendedUse = "Export declared parameters or provisional sensitivity assumptions for an identified caller.";
        attribute :>> domain = "The owning configuration and consumer units/vector ordering; these cases export inputs, not predicted performance.";
        attribute :>> excludedUses = "No feasibility, measured uncertainty distribution or physical capability follows from exporting values.";
        attribute :>> evidenceNeeded = "Trace each value to its owner, external-data pedigree and consuming analysis; verify conversions.";
    }
    metadata def HistoricalReview :> UseIntent {
        attribute :>> category = "HistoricalReview";
        attribute :>> intendedUse = "Inspect recorded operating screens and unaccepted evidence for the original archived candidate.";
        attribute :>> domain = "Only the original run configuration, policy, source revision and sampled scenarios.";
        attribute :>> excludedUses = "No current IC-01 design substitution, physical qualification or transfer of margins between configurations.";
        attribute :>> evidenceNeeded = "Preserve archive manifests and source hashes; assess new use separately against current configuration and policy.";
    }
    metadata def Rules :> UseIntent {
        attribute :>> category = "Rules";
        attribute :>> intendedUse = "Evaluate navigation-rule obligations or fixture consistency from supplied situation facts.";
        attribute :>> domain = "Declared rule edition, delivered tracks, vessel/status/visibility/channel facts and bounded encounter context.";
        attribute :>> excludedUses = "Supplied facts do not demonstrate perception, legal status or achieved safe maneuver; no universal compliance claim.";
        attribute :>> evidenceNeeded = "Validate actual fact acquisition, rule applicability and full encounter behavior against authoritative rules and observations.";
    }
    metadata def Readiness :> UseIntent {
        attribute :>> category = "Readiness";
        attribute :>> intendedUse = "Expose missing review/evidence preconditions in the named safety or configuration argument.";
        attribute :>> domain = "Declared review scope, configuration, contributors and supplied review assertions.";
        attribute :>> excludedUses = "A true review flag or complete register does not demonstrate control effectiveness, install hardware or accept risk.";
        attribute :>> evidenceNeeded = "Actual configuration, implementation/effectiveness records, coverage review and responsible disposition evidence.";
    }
    metadata def Trade :> UseIntent {
        attribute :>> category = "Trade";
        attribute :>> intendedUse = "Compare declared rig evidence gates or illustrate a supporting buoyancy calculation.";
        attribute :>> domain = "The named candidate and ordered evidence vector, or explicit synthetic buoyancy inputs.";
        attribute :>> excludedUses = "No invented scores, hardware downselect, accepted reliability estimate or physical qualification.";
        attribute :>> evidenceNeeded = "Comparable both-tack, energy, durability, construction, casualty and reliability-study evidence; separate mandatory criteria from studies.";
    }
    metadata def Recovery :> UseIntent {
        attribute :>> category = "Recovery";
        attribute :>> intendedUse = "Screen conditional recovery authority, exposure or energy for supplied capabilities and route.";
        attribute :>> domain = "Named configuration, current, orientation, usable reserve, approach and response assumptions.";
        attribute :>> excludedUses = "No demonstrated thrust, whole-river recoverability, physical independence, shore retention or pickup.";
        attribute :>> evidenceNeeded = "Measured installed propulsion/energy and casualty-response envelopes; route and approach evidence with uncertainty.";
    }
    metadata def Sailing :> UseIntent {
        attribute :>> category = "Sailing";
        attribute :>> intendedUse = "Estimate polar demand, conditional progress or hull/route screens under declared inputs.";
        attribute :>> domain = "Supplied polar/geometry, current, wind, leeway and bounded route assumptions.";
        attribute :>> excludedUses = "Demand ratios and solved states do not predict a measured voyage or establish performance outside the studied envelope.";
        attribute :>> evidenceNeeded = "Both-tack measured polar and mass/drag evidence; discretization, convergence and environment-domain sensitivity.";
    }
    metadata def Equipment :> UseIntent {
        attribute :>> category = "Equipment";
        attribute :>> intendedUse = "Account for candidate equipment allocations or illustrative actuator/energy loads.";
        attribute :>> domain = "Declared included/excluded components, duty assumptions, modes and accounting boundary.";
        attribute :>> excludedUses = "An allowance or arithmetic rollup is not a measured installed budget, peak capability or architecture downselect.";
        attribute :>> evidenceNeeded = "Identified component/BOM and synchronized mass, peak/average power, duty and environmental measurements.";
    }
    metadata def Encounter :> UseIntent {
        attribute :>> category = "Encounter";
        attribute :>> intendedUse = "Screen class detection, acquisition or response-distance/exposure from supplied bounds.";
        attribute :>> domain = "Specified target/class, timing, uncertainty, controller state and envelope assumptions.";
        attribute :>> excludedUses = "Allocated observation or response bounds are not demonstrated sensing coverage, maneuver completion or accepted safety margins.";
        attribute :>> evidenceNeeded = "Installed target-class detection/error/dropout and timing evidence including interacting faults and occupied maneuvers.";
    }
    metadata def Weather :> UseIntent {
        attribute :>> category = "Weather";
        attribute :>> intendedUse = "Explore environmental or passage-exposure sensitivity with declared scenario values.";
        attribute :>> domain = "Named wind/current/wave/weather assumptions, geometry and sampled domain.";
        attribute :>> excludedUses = "Scenario sweeps are not calibrated probability distributions, full-domain coverage or voyage reliability evidence.";
        attribute :>> evidenceNeeded = "Observed environmental basis, dependence and coverage review; uncertainty and sensitivity for the proposed use.";
    }
    metadata def EnergyReliability :> UseIntent {
        attribute :>> category = "EnergyReliability";
        attribute :>> intendedUse = "Evaluate conditional energy reconciliation or mission-reliability arithmetic for the named subject.";
        attribute :>> domain = "Declared load/exposure/storage boundaries or failure-rate partition, dependence and hazard assumptions.";
        attribute :>> excludedUses = "Numerical success does not establish measured load, accepted rates, independence or physical reliability/energy sufficiency.";
        attribute :>> evidenceNeeded = "Configuration-specific measurements, rate/profile justification, common-cause/dependence review and uncertainty assessment.";
    }
    metadata def Geometry :> UseIntent {
        attribute :>> category = "Geometry";
        attribute :>> intendedUse = "Inspect a geometric/course or analytic hydrostatic fixture.";
        attribute :>> domain = "Declared coordinate/geometry conventions and simplified analytic assumptions.";
        attribute :>> excludedUses = "A consistent fixture is not surveyed course truth, validated free-surface response or installed-vessel performance.";
        attribute :>> evidenceNeeded = "Independent coordinate/unit checks, geometry survey or hydrostatic comparison relevant to the proposed use.";
    }
    metadata use001 : Equipment about BlueDogConfigurationAcousticEquipment::Budget;
    metadata use002 : Inputs about BlueDogAnalysisAerodynamicPolicy::convergenceInputs;
    metadata use003 : Encounter about BlueDogAnalysisSafetyAvoidanceFailures::EvaluateExposure;
    metadata use004 : EnergyReliability about BlueDogAnalysisCandidateEnergy::Reconciliation;
    metadata use005 : Encounter about BlueDogAnalysisClassDetection::Assessment;
    metadata use006 : Encounter about BlueDogAnalysisClassDetection::Summary;
    metadata use007 : Inputs about BlueDogAnalysisSizing::Credibility::Inputs;
    metadata use008 : Inputs about BlueDogAnalysisSizing::Credibility::SensitivityInputs;
    metadata use009 : Readiness about BlueDogConfigurationManagement::AccountingReview;
    metadata use010 : Readiness about BlueDogConfigurationManagement::currentReview;
    metadata use011 : Inputs about BlueDogAnalysisOperating::Inputs;
    metadata use012 : Inputs about BlueDogAnalysisSizing::Inputs;
    metadata use013 : Inputs about BlueDogAnalysisSizing::Uncertainty::Inputs;
    metadata use014 : HistoricalReview about BlueDogEvidenceCurrentSizing::nominalReview;
    metadata use015 : HistoricalReview about BlueDogEvidenceCurrentSizing::constructionReview;
    metadata use016 : HistoricalReview about BlueDogEvidenceCurrentSizing::aerodynamicReview;
    metadata use017 : HistoricalReview about BlueDogEvidenceCurrentSizing::hydrodynamicReview;
    metadata use018 : HistoricalReview about BlueDogEvidenceCurrentSizing::energyReview;
    metadata use019 : HistoricalReview about BlueDogEvidenceCurrentSizing::combinedReview;
    metadata use020 : Encounter about BlueDogAnalysisEncounterEnvelope::Envelope;
    metadata use021 : Encounter about BlueDogAnalysisEncounterEnvelope::Summary;
    metadata use022 : Inputs about BlueDogAnalysisEncounterFeasibility::Inputs;
    metadata use023 : Encounter about BlueDogAnalysisEncounterReview::Acquisition;
    metadata use024 : EnergyReliability about BlueDogAnalysisEnergy::SustainedOperation;
    metadata use025 : EnergyReliability about BlueDogAnalysisEnergy::SustainedEnergyVerification::calculation;
    metadata use026 : Weather about BlueDogAnalysisEnvironmentReview::FetchSensitivity;
    metadata use027 : Geometry about BlueDogAnalysisHydrostatics::analyticExample;
    metadata use028 : Inputs about BlueDogAnalysisIntegratedCandidate::Inputs;
    metadata use029 : Recovery about BlueDogAnalysisIntegratedCandidate::RecoveryScreen;
    metadata use030 : Recovery about BlueDogAnalysisIntegratedCandidate::IC01RecoveryIllustration;
    metadata use031 : Recovery about BlueDogAnalysisIntegratedCandidate::IC01InvertedRecoveryIllustration;
    metadata use032 : Recovery about BlueDogAnalysisIntegratedCandidate::IC01NoRecoveryAuthority;
    metadata use033 : Weather about BlueDogAnalysisLocationTraffic::WindowAssessment;
    metadata use034 : Inputs about BlueDogAnalysisManeuverDynamics::Defaults;
    metadata use035 : Inputs about BlueDogAnalysisManeuverDynamics::StudyInputs;
    metadata use036 : Inputs about BlueDogAnalysisMissionSimulation::Inputs;
    metadata use037 : Rules about BlueDogBehavior::Navigation::Policy;
    metadata use038 : Rules about BlueDogBehavior::Navigation::Candidate;
    metadata use039 : Rules about BlueDogBehavior::Navigation::Geometry;
    metadata use040 : Rules about BlueDogBehavior::Navigation::Context;
    metadata use041 : Inputs about BlueDogConfigurationOperatingEnvironment::Inputs;
    metadata use042 : Weather about BlueDogAnalysisPassageExposure::Contours;
    metadata use043 : HistoricalReview about BlueDogEvidenceRecordedSizing::nominalReview;
    metadata use044 : HistoricalReview about BlueDogEvidenceRecordedSizing::constructionReview;
    metadata use045 : HistoricalReview about BlueDogEvidenceRecordedSizing::aerodynamicReview;
    metadata use046 : HistoricalReview about BlueDogEvidenceRecordedSizing::hydrodynamicReview;
    metadata use047 : HistoricalReview about BlueDogEvidenceRecordedSizing::energyReview;
    metadata use048 : HistoricalReview about BlueDogEvidenceRecordedSizing::combinedReview;
    metadata use049 : Recovery about BlueDogAnalysisRecoveryRisk::Sensitivity;
    metadata use050 : EnergyReliability about BlueDogAnalysisReliability::CruiseReliability;
    metadata use051 : EnergyReliability about BlueDogAnalysisReliability::VoyageReliabilityVerification::calculation;
    metadata use052 : EnergyReliability about BlueDogConfigurationExamples::Reliability::gorgeAssessment;
    metadata use053 : Readiness about BlueDogAnalysisSafety::SafetyReview;
    metadata use054 : Readiness about BlueDogAnalysisSafety::SafetyReview::failureModes;
    metadata use055 : Readiness about BlueDogAnalysisSafety::currentReview;
    metadata use056 : Trade about BlueDogAnalysisSailTrade::TradeAssessment;
    metadata use057 : Trade about BlueDogAnalysisSailTrade::tailAssessment;
    metadata use058 : Trade about BlueDogAnalysisSailTrade::camberAssessment;
    metadata use059 : Trade about BlueDogAnalysisSailTrade::softAssessment;
    metadata use060 : Trade about BlueDogAnalysisSailTrade::buoyancyIllustration;
    metadata use061 : Sailing about BlueDogAnalysisSailing::PolarDemandAndHullScreen;
    metadata use062 : Sailing about BlueDogAnalysisSailing::PolarVoyageAssessment;
    metadata use063 : Sailing about BlueDogAnalysisSailing::PolarVoyageAssessment::cruise;
    metadata use064 : Sailing about BlueDogAnalysisSailing::SailingSensitivity;
    metadata use065 : Sailing about BlueDogConfigurationExamples::Sailing::upstreamBeat;
    metadata use066 : Sailing about BlueDogConfigurationExamples::Sailing::upstreamRun;
    metadata use067 : Sailing about BlueDogConfigurationExamples::Sailing::downstreamBeat;
    metadata use068 : Sailing about BlueDogConfigurationExamples::Sailing::downstreamRun;
    metadata use069 : Sailing about BlueDogConfigurationExamples::Sailing::westerlyPassage;
    metadata use070 : Sailing about BlueDogConfigurationExamples::Sailing::easterlyPassage;
    metadata use071 : Sailing about BlueDogConfigurationExamples::Sailing::lightWindDemand;
    metadata use072 : Sailing about BlueDogConfigurationExamples::Sailing::strongWindDemand;
    metadata use073 : Sailing about BlueDogConfigurationExamples::Sailing::highWindDemand;
    metadata use074 : Sailing about BlueDogConfigurationExamples::Sailing::sensitivity;
    metadata use075 : Sailing about BlueDogConfigurationExamples::Sailing::oceanDemand;
    metadata use076 : HistoricalReview about BlueDogAnalysisSizing::Evidence::Review;
    metadata use077 : Inputs about BlueDogAnalysisStructuralBasis::Inputs;
    metadata use078 : Inputs about BlueDogRequirementsStructure::MaterialInputs;
    metadata use079 : Inputs about BlueDogRequirementsStructure::material;
    metadata use080 : Inputs about BlueDogAnalysisSurfaceEnvironment::Inputs;
    metadata use081 : Inputs about BlueDogAnalysisWavePerformance::Inputs;
    metadata use082 : Inputs about BlueDogAnalysisWeather::Inputs;
    metadata use083 : Weather about BlueDogAnalysisWeather::RegimeSensitivity;
    metadata use084 : Weather about BlueDogAnalysisWeather::primary;
    metadata use085 : Weather about BlueDogAnalysisWeather::construction;
    metadata use086 : Weather about BlueDogAnalysisWeather::aerodynamic;
    metadata use087 : Weather about BlueDogAnalysisWeather::hydrodynamic;
    metadata use088 : Weather about BlueDogAnalysisWeather::energy;
    metadata use089 : Weather about BlueDogAnalysisWeather::combined;
    metadata use090 : Equipment about BlueDogConfigurationWindEquipment::Rollup;
    metadata use091 : Equipment about BlueDogAnalysisWingActuator::accountingExample;
    metadata use092 : Inputs about BlueDogAnalysisWingHeel::sweepInputs;
    metadata use093 : Rules about InlandExtended::General;
    metadata use094 : Rules about InlandExtended::ChannelsAndTSS;
    metadata use095 : Rules about InlandExtended::RestrictedVisibility;
    metadata use096 : Rules about InlandExtended::LightsAndShapes;
    metadata use097 : Rules about InlandExtended::Signals;
    metadata use098 : Rules about InlandExtended::LightFixture;
    metadata use099 : Rules about InlandExtended::Installation;
    metadata use100 : Rules about InlandExtended::SoundAppliance;
    metadata use101 : Rules about InlandExtended::ExemptionsAndSpecialCases;
    metadata use102 : Rules about InlandExtended::CandidateAssessment;
    metadata use103 : Rules about InlandExtended::SnapshotConsistency;
    metadata use104 : Rules about InlandExtended::SpecialDisplays;
    metadata use105 : Rules about InlandExtended::PassageProtocol;
    metadata use106 : Rules about InlandExtended::DistressCatalog;
    metadata use107 : Rules about InlandNavigationExperiment::Assess;
    metadata use108 : Equipment about MarineEnergy::BudgetRollup;
    metadata use109 : Recovery about BlueDogAnalysisRecoveryPropulsionTrade::RecoverySizing;
    metadata use110 : Geometry about BlueDogMission::Course::GateGeometry;

    calc def UsePreconditions {
        doc /* Supplied review assertions for a proposed use, not an acceptance decision or a requirement that the design pass its screens. */
        in intendedUseReviewed : Boolean [1];
        in configurationApplicable : Boolean [1];
        in domainApplicable : Boolean [1];
        in inputPedigreeReviewed : Boolean [1];
        in implementationVerified : Boolean [1];
        in validationAdequateForUse : Boolean [1];
        in uncertaintyReported : Boolean [1];
        in sensitivityReviewed : Boolean [1];
        in defectsDispositioned : Boolean [1];
        in limitationsReported : Boolean [1];
        return eligible : Boolean = intendedUseReviewed and configurationApplicable and domainApplicable and inputPedigreeReviewed and implementationVerified and validationAdequateForUse and uncertaintyReported and sensitivityReviewed and defectsDispositioned and limitationsReported;
    }
    metadata accounting0 : Inputs about BlueDogAnalysisIntegratedCandidate::CandidateInputs;
    metadata accounting1 : Inputs about BlueDogAnalysisIntegratedCandidate::SolarInputs;
    metadata accounting2 : Inputs about BlueDogAnalysisIntegratedCandidate::SolarNoHarvestInputs;
    metadata accounting3 : Geometry about BlueDogAnalysisConfigurationMass::Estimate;
    metadata accounting4 : Geometry about BlueDogAnalysisConfigurationMass::IC01;
    metadata accounting5 : Geometry about BlueDogAnalysisConfigurationMass::IC03;
    metadata accounting6 : EnergyReliability about BlueDogAnalysisConfigurationEnergy::EnergyHistory;
    metadata accounting7 : EnergyReliability about BlueDogAnalysisConfigurationEnergy::IC01;
    metadata accounting8 : EnergyReliability about BlueDogAnalysisConfigurationEnergy::IC03Sun;
    metadata accounting9 : EnergyReliability about BlueDogAnalysisConfigurationEnergy::IC03NoHarvest;
    metadata nrMass : Geometry about BlueDogAnalysisConfigurationMass::NR01;
    metadata nrEnergy : EnergyReliability about BlueDogAnalysisConfigurationEnergy::NR01;
    metadata nrTargetEnergy : EnergyReliability about BlueDogAnalysisConfigurationEnergy::EfficientTarget;
    metadata allLightsEnergy : EnergyReliability about BlueDogAnalysisConfigurationEnergy::IC01AllLights;
    metadata avionicsDef : Equipment about BlueDogAnalysisAvionicsPower::PowerScreen;
    metadata avionicsNight : Equipment about BlueDogAnalysisAvionicsPower::CurrentNight;
    metadata avionicsDay : Equipment about BlueDogAnalysisAvionicsPower::CurrentDay;
    metadata avionicsTargetNight : Equipment about BlueDogAnalysisAvionicsPower::TargetNight;
    metadata avionicsTargetDay : Equipment about BlueDogAnalysisAvionicsPower::TargetDay;
    metadata avionicsBusy : Equipment about BlueDogAnalysisAvionicsPower::BusyNight;
    metadata perceptionBudget0 : Equipment about BlueDogAnalysisPerceptionArchitecture::ArchitectureScreen;
    metadata perceptionBudget1 : Equipment about BlueDogAnalysisPerceptionArchitecture::sc04;
    metadata perceptionBudget2 : Equipment about BlueDogAnalysisPerceptionArchitecture::sc05;
    metadata perceptionBudget3 : Equipment about BlueDogAnalysisPerceptionArchitecture::sc06;
    metadata perceptionBudget4 : Encounter about BlueDogAnalysisPerceptionArchitecture::Timing;
    metadata perceptionBudget5 : Encounter about BlueDogAnalysisPerceptionArchitecture::OpticsAndMotion;
    metadata perceptionBudget6 : Equipment about BlueDogAnalysisPerceptionArchitecture::Workload;
    metadata perceptionBudget7 : Equipment about BlueDogAnalysisTrafficCompute::Resources;
    metadata perceptionBudget8 : Equipment about BlueDogAnalysisTrafficCompute::Workload;
    metadata perceptionBudget9 : Equipment about BlueDogConfigurationAvoidanceBudget::Budget;
    metadata installation0 : Equipment about BlueDogAnalysisInstallationClosure::FitClosure;
    metadata installationAccount : Equipment about BlueDogAnalysisInstallationClosure::AccountClosure;
    metadata installation1 : Equipment about BlueDogAnalysisInstallationClosure::IC01;
    metadata installation2 : Equipment about BlueDogAnalysisInstallationClosure::NR01;
    metadata installation3 : Equipment about BlueDogAnalysisInstallationClosure::ReferenceLamp;
    metadata searchInstallation0 : Equipment about BlueDogAnalysisSearchInstallation::Gate;
    metadata searchInstallation1 : Equipment about BlueDogAnalysisSearchInstallation::Reference;
    metadata searchInstallation2 : Equipment about BlueDogAnalysisSearchInstallation::IC01;
    metadata searchInstallation3 : Equipment about BlueDogAnalysisSearchInstallation::NR01;
    metadata installedBudgets : Equipment about BlueDogAnalysisInstalledEquipment::Budgets;
    metadata fogEnergy : EnergyReliability about BlueDogAnalysisConfigurationEnergy::NR01RestrictedVisibility;
}
