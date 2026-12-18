package BlueDogDecisions {

    package Context {
        private import ScalarValues::*;
        metadata def Context {
            attribute kind : String [1];
            attribute decisionQuestion : String [0..1];
            attribute scope : String [1];
            attribute ownerRole : String [0..1];
            attribute criteriaBasis : String [1];
            attribute comparisonBasis : String [1];
            attribute reopenTrigger : String [1];
            attribute dispositionRecord : String [0..1];
            attribute authorityIdentity : String [0..1];
            attribute decisionDate : String [0..1];
            attribute implementationEvidence : String [0..1];
        }
        metadata sizingBaseline : Context about BlueDogDecisions::Design::sizingBaseline {
            kind = "Numerical baseline";
            decisionQuestion = "Which available geometry supports the first coupled sizing calculation?";
            scope = "Finite Gorge sizing/reference CAD; no hardware rig downselect.";
            criteriaBasis = "Applicable mission and safety obligations remain mandatory.";
            comparisonBasis = "Compare all three rigs using measured performance, durability, energy and recovery on common cases.";
            reopenTrigger = "New comparable rig evidence, changed geometry/domain or a proposed hardware selection.";
            ownerRole = "Project owner";
        }
        metadata holdingDrive : Context about BlueDogDecisions::Design::holdingDrive {
            kind = "Option investigation";
            decisionQuestion = "Should non-backdrivable gearing remain an actuator option?";
            scope = "Finite Gorge move/hold/standby energy, shock/jam and recovery; future endurance separate.";
            criteriaBasis = "Launch/recovery energy, controllability and casualty response cannot be traded away.";
            comparisonBasis = "Compare complete drive mass, efficiency, idle/move/hold energy, wear, depower and construction effort.";
            reopenTrigger = "Measured holding/efficiency/failure behavior or changed actuator/energy/safety assumptions.";
            ownerRole = "Project owner";
        }
        metadata aerodynamicScope : Context about BlueDogDecisions::Design::aerodynamicScope {
            kind = "Analysis-use policy";
            decisionQuestion = "What can the provisional VSPAERO response support?";
            scope = "Restricted attached-flow sizing of the reference section, not a measured candidate polar.";
            criteriaBasis = "Respect declared analysis domain and mission-evidence obligations.";
            comparisonBasis = "Convergence and domain sensitivity inform use; additional calculations do not prefer the rig.";
            reopenTrigger = "New measurements, solver/domain changes or a use beyond the declared polar envelope.";
            ownerRole = "Project owner";
        }
        metadata structuralScope : Context about BlueDogDecisions::Design::structuralScope {
            kind = "Analysis credit policy";
            decisionQuestion = "Which structural contributions receive preliminary bending credit?";
            scope = "Current hybrid printed/composite sizing; production joints and wet/aged properties unaccepted.";
            criteriaBasis = "Applicable structural integrity, manufacturing boundary and verification requirements.";
            comparisonBasis = "Compare complete mass, section behavior, constructability and test-supported material/joint alternatives.";
            reopenTrigger = "New wet/joint/fatigue/buckling data, changed construction or load envelope.";
            ownerRole = "Project owner";
        }
        metadata recoveryScope : Context about BlueDogDecisions::Design::recoveryScope {
            kind = "Analysis-use policy";
            decisionQuestion = "What recovery claim can static restoring curves support?";
            scope = "Static full-roll sensitivities for identified geometries; dynamic self-righting separate.";
            criteriaBasis = "Self-righting, safe casualty control, independent recovery and retrieval obligations.";
            comparisonBasis = "Compare geometry, pitch stability, water state, control restoration and dynamic trajectories.";
            reopenTrigger = "New dynamic releases, water-state geometry, failures or changed recovery use.";
            ownerRole = "Project owner";
        }
        metadata energyEvidenceAcceptance : Context about BlueDogDecisions::Design::energyEvidenceAcceptance {
            kind = "Evidence-acceptance policy";
            decisionQuestion = "What evidence would support setting energy evidenceAccepted?";
            scope = "Same installed configuration and declared sustained-operation use; finite Gorge energy remains separately scoped.";
            criteriaBasis = "Required functions, non-overlapping accounts and actual evidence/readiness obligations.";
            comparisonBasis = "Compare bound adequacy and uncertainty; a review Boolean is not an automatic evidence audit.";
            reopenTrigger = "Changed installation, duty, temperature/service age, usable storage, harvester or required functions.";
            ownerRole = "Project owner";
        }
        metadata uncertaintyPolicy : Context about BlueDogDecisions::Design::uncertaintyPolicy {
            kind = "Interpretation policy";
            decisionQuestion = "How should nominal solutions, adverse sensitivities and qualification be interpreted?";
            scope = "Local sizing/search and declared environmental/construction sensitivities.";
            criteriaBasis = "Preserve mission requirements and report calculation/domain limitations.";
            comparisonBasis = "Compare robust margins and consequential sensitivities; brackets/reserves are not accepted safety factors or probabilities.";
            reopenTrigger = "Measured bounds, new adverse cases, solver/domain changes or proposed qualification use.";
            ownerRole = "Project owner";
        }
        metadata trafficCourtesy : Context about BlueDogDecisions::Design::trafficCourtesy {
            kind = "Operational design preference";
            decisionQuestion = "How should alternatives reduce the burden on crewed traffic while meeting navigation duties?";
            scope = "Common finite Gorge traffic scenarios; planner preference not yet implemented or validated.";
            criteriaBasis = "Navigation duties, predictable required behavior, collision safety and permitted interventions.";
            comparisonBasis = "Compare close encounters, predicted other-vessel action and mission delay; no inference about another skipper's motives.";
            reopenTrigger = "Changed traffic/rule context, sensing/planning capability or contrary encounter evidence.";
            ownerRole = "Project owner";
        }
        metadata simulatorRenderer : Context about BlueDogAnalysisSimulatorTrade::recommendation {
            kind = "Open simulator trade";
            scope = "Sensor rendering adapter for the shared Rust simulation core.";
            criteriaBasis = "Closed-loop controls, rendered perception, numerical portability and unattended campaign execution.";
            comparisonBasis = "Compare renderer effort, replay repeatability and parity on the same wave, control and sensor fixtures.";
            reopenTrigger = "Backend comparison results, changed interface requirements or new source and license evidence.";
        }
        metadata trafficAcceptance : Context about BlueDogDecisions::OpenQuestions::trafficAcceptance {
            kind = "Open acceptance question";
            scope = "Current Gorge class-specific traffic/rule applicability and installed response evidence.";
            criteriaBasis = "Applicable supporting requirements and the evidence named by this open question; unaccepted criteria remain open.";
            comparisonBasis = "Evidence sufficiency and applicability review; no hardware ranking or invented utility score.";
            reopenTrigger = "Observation/response errors, changed class/context/rules or new installed evidence.";
        }
        metadata recoveryAcceptance : Context about BlueDogDecisions::OpenQuestions::recoveryAcceptance {
            kind = "Open acceptance question";
            scope = "Current Gorge course-wide powered recovery, capture/retention and human retrieval.";
            criteriaBasis = "Applicable supporting requirements and the evidence named by this open question; unaccepted criteria remain open.";
            comparisonBasis = "Evidence sufficiency and applicability review; no hardware ranking or invented utility score.";
            reopenTrigger = "Changed shores/current/casualty envelope, supplies or recovery/retrieval capability.";
        }
        metadata structuralQualification : Context about BlueDogDecisions::OpenQuestions::structuralQualification {
            kind = "Open acceptance question";
            scope = "Current production materials/joints and combined structural/environmental loads.";
            criteriaBasis = "Applicable supporting requirements and the evidence named by this open question; unaccepted criteria remain open.";
            comparisonBasis = "Evidence sufficiency and applicability review; no hardware ranking or invented utility score.";
            reopenTrigger = "Changed production process, material/joint aging, loads or functional installation.";
        }
        metadata installedControlEvidence : Context about BlueDogDecisions::OpenQuestions::installedControlEvidence {
            kind = "Open acceptance question";
            scope = "Current onboard observations, command delivery and achieved motion for the actual installation.";
            criteriaBasis = "Applicable supporting requirements and the evidence named by this open question; unaccepted criteria remain open.";
            comparisonBasis = "Evidence sufficiency and applicability review; no hardware ranking or invented utility score.";
            reopenTrigger = "Changed sensing/frame/time/control path, software/calibration or fault behavior.";
        }
        metadata integrationCoverage : Context about BlueDogDecisions::OpenQuestions::integrationCoverage {
            kind = "Open acceptance question";
            scope = "Current whole-route mission/safety/energy/structure/casualty acceptance argument.";
            criteriaBasis = "Applicable supporting requirements and the evidence named by this open question; unaccepted criteria remain open.";
            comparisonBasis = "Evidence sufficiency and applicability review; no hardware ranking or invented utility score.";
            reopenTrigger = "Changed configuration, mission case, interacting fault or excluded domain.";
        }
        metadata futureMissionAcceptance : Context about BlueDogDecisions::OpenQuestions::futureMissionAcceptance {
            kind = "Open acceptance question";
            scope = "Future Columbia River in-situ environmental sampling; no implied payload requirement for the current Gorge challenge.";
            criteriaBasis = "Applicable supporting requirements and the evidence named by this open question; unaccepted criteria remain open.";
            comparisonBasis = "Evidence sufficiency and applicability review; no hardware ranking or invented utility score.";
            reopenTrigger = "New ecological question, scientific user, sampling method, cost basis or campaign conditions.";
        }
    }

    package Design {
        private import ScalarValues::*;
        item sizingBaseline : EngineeringDecisions::DecisionRecord {
            attribute :>> recordState = EngineeringDecisions::RecordState::workingDisposition;
            attribute :>> disposition = "Use the fixed-camber rotating-mast wing as the first numerical sizing baseline; no final sail downselect.";
            attribute :>> evidenceNeeded = "Comparable both-tack polars, wet-cycle durability, actuator energy, mass/CG and dynamic recovery evidence for the alternatives.";
            metadata rationale : ModelingMetadata::Rationale {
                text = "The existing manufacturing CAD supplies a measured section and a practical starting geometry. This enables coupled sizing while preserving the tail-controlled wing and soft sail as equal development contenders for the finite Gorge mission. Availability of CAD is not proof of superior sailing performance.";
            }
            metadata issue : ModelingMetadata::Issue {
                text = "The source CAD is a manufacturing prototype, not the challenge vessel; the rectangular VSP wing uses its complete midspan section rather than reproducing its swept planform.";
            }
        }
        dependency baselineCandidate from sizingBaseline to BlueDogAnalysisSailTrade::camberedWing;
        dependency retainedAlternative from sizingBaseline to BlueDogAnalysisSailTrade::tailWing;
        dependency softSailAlternative from sizingBaseline to BlueDogAnalysisSailTrade::softSail;
        dependency baselinePurpose from sizingBaseline to BlueDogRequirementsPerformance::cruiseEvidence;

        item holdingDrive : EngineeringDecisions::DecisionRecord {
            attribute :>> recordState = EngineeringDecisions::RecordState::workingDisposition;
            attribute :>> disposition = "Evaluate non-backdrivable gearing as an option, not a selected or qualified component.";
            attribute :>> evidenceNeeded = "Motor-off holding under shock, wear, temperature and lubrication changes; moving efficiency, controller demand, jam and power-loss recovery tests.";
            metadata rationale : ModelingMetadata::Rationale {
                text = "Zero motor holding current can reduce finite mission energy consumption, but gear friction and trim movement still consume energy. A locked gearbox retains the last mast angle and requires explicit storm and capsize assessment.";
            }
        }
        dependency holdingEnergy from holdingDrive to BlueDogRequirements::multiDayEndurance {
            metadata rationale : ModelingMetadata::Rationale {
                text = "Additional future endurance relevance; this is not the finite Gorge energy basis or a component selection.";
            }
        }
        dependency holdingFiniteAdmission from holdingDrive to BlueDogRequirementsOperation::launchEnergyAdmission;
        dependency holdingFiniteReserve from holdingDrive to BlueDogRequirements::recoveryEnergy;
        dependency holdingRecovery from holdingDrive to BlueDogRequirementsEnvironment::capsizeControlRecovery;
        dependency holdingCalculation from holdingDrive to EnergyActuationCalculations::DrivePower;

        item aerodynamicScope : EngineeringDecisions::DecisionRecord {
            attribute :>> recordState = EngineeringDecisions::RecordState::workingDisposition;
            attribute :>> disposition = "Use restricted attached-flow VSPAERO sensitivity evidence with conservative sizing assumptions and separate actuator-moment uncertainty; no measured polar is available for this CAD.";
            attribute :>> evidenceNeeded = "Low-Reynolds-number viscous drag, stall, broadside response, thickness sensitivity and both-tack moment measurements; converged heel/wind/trim response across the sizing grid.";
            metadata rationale : ModelingMetadata::Rationale {
                text = "Potential-flow interpolation is suitable for a provisional force-balance model. Mesh convergence and direct candidate checks establish numerical consistency only. Rounded section ends and assumed wake attachment require physical validation; square-sail/downwind performance is not established by VLM.";
            }
        }
        dependency heelSensitivityEvidence from aerodynamicScope to BlueDogAnalysisWingHeel::sweepInputs;
        dependency sizingAerodynamicPolicy from aerodynamicScope to BlueDogAnalysisAerodynamicPolicy::sizing;
        dependency polarPurpose from aerodynamicScope to BlueDogRequirementsPerformance::cruiseEvidence;
        dependency polarCalculation from aerodynamicScope to MarineSailingCalculations::Evaluate;

        item structuralScope : EngineeringDecisions::DecisionRecord {
            attribute :>> recordState = EngineeringDecisions::RecordState::workingDisposition;
            attribute :>> disposition = "Credit finite glass/epoxy laminate sections for bending; give printed substrate no bending-strength credit.";
            attribute :>> evidenceNeeded = "Wet/jointed coupon strength and stiffness, glass-to-print bonds, ribs, attachments, fatigue, buckling and impact tests.";
            metadata rationale : ModelingMetadata::Rationale {
                text = "Thin-wall inertia exceeded the solid-section bound in an earlier sizing trial. Polygon offsets now define finite-thickness section properties. Printed walls/ribs, seams and finish still contribute mass; preliminary material targets are not measured properties.";
            }
        }
        dependency structureChoice from structuralScope to BlueDogRequirementsStructure::hybridConstruction;
        dependency structureCriteria from structuralScope to BlueDogRequirementsStructure::structuralIntegrity;
        dependency structureCalculation from structuralScope to MechanicsStructuresCalculations::DesignMargins;

        item recoveryScope : EngineeringDecisions::DecisionRecord {
            attribute :>> recordState = EngineeringDecisions::RecordState::workingDisposition;
            attribute :>> disposition = "Treat static full-roll restoring curves as screening evidence, separate from dynamic self-righting.";
            attribute :>> evidenceNeeded = "Dynamic releases, pitch stability, ingress/drainage, control restoration and credible failure-state geometry.";
            metadata rationale : ModelingMetadata::Rationale {
                text = "Positive sampled roll moments on a pitch-unstable equilibrium branch do not establish a recovery trajectory. Freely flooded material and fully retained water are distinct static sensitivities, not leakage or slosh predictions.";
            }
        }
        dependency recoveryCriteria from recoveryScope to BlueDogRequirementsEnvironment::selfRighting;
        dependency recoveryCalculation from recoveryScope to MarineHydrostaticsCalculations::Balance;

        item energyEvidenceAcceptance : EngineeringDecisions::DecisionRecord {
            attribute :>> recordState = EngineeringDecisions::RecordState::workingDisposition;
            attribute :>> disposition = "Set evidenceAccepted only after review of evidence for the same installed configuration.";
            attribute :>> evidenceNeeded = "Non-overlapping installed-load coverage; measured power and duty bounds that preserve required functions; installed harvester route/season bounds including outages; temperature/end-of-service battery limits; conservative initial energy; consistent stored-energy and bus boundaries; interval resolution, uncertainty, repeat-cycle phase, source identifiers, configuration revision and review disposition.";
            metadata rationale : ModelingMetadata::Rationale {
                text = "A review Boolean does not automatically audit the records. Recovery demand is a battery withdrawal rate and its reserve stays inside usable capacity. Saving power by violating navigation, collision assessment, signaling, logging or communications does not establish sustained operation. A finite synthetic campaign cannot establish indefinite service.";
            }
        }
        dependency energyAcceptance from energyEvidenceAcceptance to BlueDogRequirementsEnergy::energyEvidenceReadiness;
        dependency energyVerification from energyEvidenceAcceptance to BlueDogAnalysisEnergy::SustainedEnergyVerification;

        item uncertaintyPolicy : EngineeringDecisions::DecisionRecord {
            attribute :>> recordState = EngineeringDecisions::RecordState::workingDisposition;
            attribute :>> disposition = "Separate nominal feasibility, adverse engineering sensitivities and physical qualification.";
            attribute :>> evidenceNeeded = "Measured uncertainty bounds and environmental exposure; hardware packaging/CG; robust feasibility with sufficient mission margins.";
            metadata rationale : ModelingMetadata::Rationale {
                text = "The size search is local and its variable brackets are numerical or model-domain limits. Mesh reserves are numerical allowances, not engineering safety factors. Sensitivity cases are not probabilities. Failed local operating solves do not prove physical impossibility or global infeasibility.";
            }
        }
        dependency uncertaintyCases from uncertaintyPolicy to BlueDogAnalysisSizing::Uncertainty::Inputs;
        dependency missionEvidence from uncertaintyPolicy to BlueDogRequirements::missionEvidence;
        item trafficCourtesy : EngineeringDecisions::DecisionRecord {
            attribute :>> recordState = EngineeringDecisions::RecordState::workingDisposition;
            attribute disposition :>> disposition = "Prefer safe, rule-consistent routes, operating windows and trajectories that reduce the likelihood of crewed vessels needing to maneuver. Accept delay or reduced mission progress to avoid developing encounters. Once encounter duties apply, preserve required predictable behavior and act when permitted or necessary; this is not an always-yield policy.";
            attribute evidenceNeeded :>> evidenceNeeded = "Compare alternatives against the same traffic scenarios using close-encounter exposure, predicted need for other-vessel action and mission delay, with explicit behavior and sensing assumptions. These are comparative design measures, not evidence of why another skipper acted or challenge pass/fail criteria. The preference is not yet implemented as a planner objective or validated by the existing replay.";
        }
        dependency courtesyWithinNavigationDuties from trafficCourtesy to GorgeChallenge::navigationRules;
        dependency courtesyCollisionSafety from trafficCourtesy to GorgeChallenge::trafficCoexistence;
    }

    package OpenQuestions {
        private import ScalarValues::*;
        item <'U01'> trafficAcceptance : EngineeringDecisions::DecisionRecord {
            attribute :>> recordState = EngineeringDecisions::RecordState::openQuestion;
            attribute :>> owner = "Project owner";
            attribute :>> accepted = false;
            attribute :>> question = "Accept class-specific observation, response, clearance and reliability/confidence criteria and the deployment applicability matrix.";
            attribute :>> evidenceNeeded = "Installed class-specific observations and achieved responses; configuration-specific rule review and recorded authority.";
        }
        dependency trafficAcceptanceBasis1 from trafficAcceptance to BlueDogRequirements::trafficSafety;
        dependency trafficAcceptanceBasis2 from trafficAcceptance to BlueDogRequirements::regulatoryClassification;
        dependency trafficAcceptanceBasis3 from trafficAcceptance to GorgeChallenge::navigationRuleApplicability;
        item <'U02'> recoveryAcceptance : EngineeringDecisions::DecisionRecord {
            attribute :>> recordState = EngineeringDecisions::RecordState::openQuestion;
            attribute :>> owner = "Project owner";
            attribute :>> accepted = false;
            attribute :>> question = "Establish independent course-wide recovery and physical retrieval.";
            attribute :>> evidenceNeeded = "Surveyed accessible shores, final capture/retention, casualty propulsion, onboard observations/control and protected power under no-contact faults.";
        }
        dependency recoveryAcceptanceBasis1 from recoveryAcceptance to BlueDogRequirements::recoveryPropulsion;
        dependency recoveryAcceptanceBasis2 from recoveryAcceptance to BlueDogRequirements::recoveryEnergy;
        dependency recoveryAcceptanceBasis3 from recoveryAcceptance to GorgeChallenge::capsizeRecovery;
        item <'U03'> structuralQualification : EngineeringDecisions::DecisionRecord {
            attribute :>> recordState = EngineeringDecisions::RecordState::openQuestion;
            attribute :>> owner = "Project owner";
            attribute :>> accepted = false;
            attribute :>> question = "Accept actual structural loads and installed functional limits.";
            attribute :>> evidenceNeeded = "Wet and aged production materials/joints, impact/fatigue/buckling and combined environmental load evidence.";
        }
        dependency structuralQualificationBasis1 from structuralQualification to BlueDogRequirementsStructure::structuralIntegrity;
        item <'U04'> installedControlEvidence : EngineeringDecisions::DecisionRecord {
            attribute :>> recordState = EngineeringDecisions::RecordState::openQuestion;
            attribute :>> owner = "Project owner";
            attribute :>> accepted = false;
            attribute :>> question = "Connect supplied observations and commands to installed sensing and achieved motion.";
            attribute :>> evidenceNeeded = "Correlated apparent and 10 m true wind, navigation/traffic observations, maneuver response and interacting faults.";
        }
        dependency installedControlEvidenceBasis1 from installedControlEvidence to BlueDogRequirementsWind::windObservation;
        dependency installedControlEvidenceBasis2 from installedControlEvidence to BlueDogRequirements::navigationAndControl;
        item <'U05'> integrationCoverage : EngineeringDecisions::DecisionRecord {
            attribute :>> recordState = EngineeringDecisions::RecordState::openQuestion;
            attribute :>> owner = "Project owner";
            attribute :>> accepted = false;
            attribute :>> question = "Establish an integrated acceptance argument beyond sampled predicates and supplied Booleans.";
            attribute :>> evidenceNeeded = "Compatible configuration-specific whole-route, safety, energy, structural and casualty evidence with justified coverage and exclusions.";
        }
        dependency integrationCoverageBasis1 from integrationCoverage to BlueDogRequirementsPerformance::missionReliability;
        dependency integrationCoverageBasis2 from integrationCoverage to BlueDogRequirementsPerformance::cruisePerformance;
        item <'U06'> futureMissionAcceptance : EngineeringDecisions::DecisionRecord {
            attribute :>> recordState = EngineeringDecisions::RecordState::openQuestion;
            attribute :>> owner = "Project owner";
            attribute :>> accepted = false;
            attribute :>> question = "Define a Columbia River ecological sampling mission, prioritizing harmful algal blooms, with scientific usefulness and affordability criteria.";
            attribute :>> evidenceNeeded = "Prospective data users and ecological question; measurements unavailable remotely; sampling protocol and quality/reference evidence; payload mass/power/interfaces; operating/recovery plan; full cost comparison and affordability target.";
        }
        dependency futureMissionAcceptanceBasis1 from futureMissionAcceptance to BlueDogMission::Scope::future;
    }

    package TradeCriteria {
        private import ScalarValues::*;
        enum def Kind {
            mandatory;
            comparativeStudy;
        }
        part def Criterion {
            attribute position : Integer [1];
            attribute label : String [1];
            attribute kind : Kind [1];
            attribute scope : String [1];
            attribute evidenceNeeded : String [1];
        }
        ref part criteria : Criterion [1..*] ordered =
            (durability, energy, progress, recovery, manufacturing, handling, reliabilityStudy);
        part durability : Criterion {
            attribute :>> position = 1;
            attribute :>> label = "Wet and survival durability";
            attribute :>> kind = Kind::mandatory;
            attribute :>> scope = "Complete proposed rig installation under applicable wet and Gorge survival conditions.";
            attribute :>> evidenceNeeded = "Comparable wet-cycle, wear, joint, storm and faulted-rig evidence for the intended exposure.";
        }
        part energy : Criterion {
            attribute :>> position = 2;
            attribute :>> label = "Finite mission energy and recovery reserve";
            attribute :>> kind = Kind::mandatory;
            attribute :>> scope = "Installed move/hold/idle and controller demand, main account and protected recovery account; future sustained energy separate.";
            attribute :>> evidenceNeeded = "Measured installed loads and duty bounds, stored-energy boundaries, route/exposure and casualty reserve.";
        }
        part progress : Criterion {
            attribute :>> position = 3;
            attribute :>> label = "Passage duration and representative cruise evidence";
            attribute :>> kind = Kind::mandatory;
            attribute :>> scope = "Current Gorge passage-duration obligation and both-tack representative evidence; legacy leg-progress ratio is a study comparison.";
            attribute :>> evidenceNeeded = "Comparable installed polars, loading, current/wind cases, passage limits and uncertainty.";
        }
        part recovery : Criterion {
            attribute :>> position = 4;
            attribute :>> label = "Capsize and control recovery";
            attribute :>> kind = Kind::mandatory;
            attribute :>> scope = "Candidate rig in actual casualty geometry, trim/jam/water states and restored control; static screens alone insufficient.";
            attribute :>> evidenceNeeded = "Dynamic righting, ingress/drainage, depower, observation/control restoration and fault evidence.";
        }
        part manufacturing : Criterion {
            attribute :>> position = 5;
            attribute :>> label = "Manufacturing compatibility";
            attribute :>> kind = Kind::mandatory;
            attribute :>> scope = "Applicable desktop-manufactured hull/structure obligation and compatible rig installation; sailcloth need not be printed.";
            attribute :>> evidenceNeeded = "Manufacturing/process and installation evidence; compare rig construction effort separately without inventing cost scores.";
        }
        part handling : Criterion {
            attribute :>> position = 6;
            attribute :>> label = "Lift and handling mass";
            attribute :>> kind = Kind::mandatory;
            attribute :>> scope = "Complete boat and applicable lift/handling configuration; compare total installed rig mass and CG consistently.";
            attribute :>> evidenceNeeded = "Identified configuration mass and handling/structural evidence, including wet and retained-water states as applicable.";
        }
        part reliabilityStudy : Criterion {
            attribute :>> position = 7;
            attribute :>> label = "Provisional voyage reliability study";
            attribute :>> kind = Kind::comparativeStudy;
            attribute :>> scope = "Unaccepted L-101 study objective; an unknown or missed study target is not a mandatory selection veto. Required functions still apply.";
            attribute :>> evidenceNeeded = "Representative failure/dependence/common-cause/exposure evidence and uncertainty before comparing reliability; supplied states do not accept rates.";
        }
        dependency durabilityWet from durability to BlueDogRequirementsEnvironment::wetMechanicalIntegrity;
        dependency durabilityStorm from durability to BlueDogRequirementsEnvironment::gorgeSurvivalWind;
        dependency energyAdmission from energy to BlueDogRequirementsOperation::launchEnergyAdmission;
        dependency energyReserve from energy to BlueDogRequirements::recoveryEnergy;
        dependency progressDuration from progress to BlueDogRequirementsPerformance::passageDuration;
        dependency progressEvidence from progress to BlueDogRequirementsPerformance::cruiseEvidence;
        dependency recoveryRighting from recovery to BlueDogRequirementsEnvironment::selfRighting;
        dependency recoveryControl from recovery to BlueDogRequirementsEnvironment::capsizeControlRecovery;
        dependency manufacturingScope from manufacturing to BlueDogRequirements::desktopManufacture;
        dependency handlingMass from handling to BlueDogRequirementsHandling::liftMass;
        dependency studyObjective from reliabilityStudy to BlueDogRequirementsPerformance::missionSuccessProbability;
        dependency studyEvidence from reliabilityStudy to BlueDogRequirementsPerformance::reliabilityEvidence;
        dependency requiredFunctionContinuity from reliabilityStudy to BlueDogRequirementsPerformance::missionReliability {
            metadata rationale : ModelingMetadata::Rationale {
                text = "Functional continuity remains mandatory; classifying the provisional probability target as comparative does not waive required functions.";
            }
        }
    }
}
