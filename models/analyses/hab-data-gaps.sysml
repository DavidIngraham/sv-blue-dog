package BlueDogHABGaps {
    private import ScalarValues::*;
    doc /* Qualitative synthesis under BlueDogHABStudy::review20261210. A gap is
     * a missing measurement or unresolved inference in a stated scope. Supporting
     * dependencies do not assert causation, requirement derivation or acceptance. */
    part def Gap {
        attribute identifier : String;
        attribute missingData : String;
        attribute evidenceStatus : String;
        attribute consequence : String;
        attribute closureEvidence : String;
    }
    part pairedChemistry : Gap {
        attribute :>> identifier = "HAB-G01";
        attribute :>> missingData = "Co-located optical/pigment signals, organism identity and fraction-specific measured toxins, including low-bloom conditions.";
        attribute :>> evidenceStatus = "Literature-supported inference limitation; local matched-data sufficiency unverified.";
        attribute :>> consequence = "A map of biomass or learned toxin risk cannot establish the measured chemical state of a new reach.";
        attribute :>> closureEvidence = "Local paired reference dataset with sample/scene alignment and held-out dates/sites; separate calibration from validation.";
    }
    part benthicSources : Gap {
        attribute :>> identifier = "HAB-G02";
        attribute :>> missingData = "Comparable mat, transported-particle and water observations with toxin and identity assays.";
        attribute :>> evidenceStatus = "Regional literature limitation; Klamath findings are analog evidence, not local incidence.";
        attribute :>> consequence = "Surface bloom and water-grab surveys can underrepresent attached and detached benthic sources.";
        attribute :>> closureEvidence = "Paired habitat, mat/particle/water samples with normalized area or biomass, chemistry and uncertainty.";
    }
    part verticalAndLateral : Gap {
        attribute :>> identifier = "HAB-G03";
        attribute :>> missingData = "Matched depth profiles and cross-channel/shore-to-channel samples at selected reaches.";
        attribute :>> evidenceStatus = "Depth limitation supported by reservoir method study; proposed river sampling design requires local variance study.";
        attribute :>> consequence = "A surface pixel or fixed-point observation cannot establish a depth-resolved, reach-wide condition.";
        attribute :>> closureEvidence = "Pilot profiles/transects quantify representativeness, depth accuracy and optical sampling support before fixing spacing.";
    }
    part temporalCoverage : Gap {
        attribute :>> identifier = "HAB-G04";
        attribute :>> missingData = "Repeated baseline, onset, peak and decline observations paired with high-frequency fixed-station records and event context.";
        attribute :>> evidenceStatus = "Temporal undersampling demonstrated in Charles River analog; local cadence adequacy unknown.";
        attribute :>> consequence = "One race-day transect cannot characterize seasonal dynamics or distinguish a moving patch from temporal change.";
        attribute :>> closureEvidence = "Repeated visits and sensor/reference comparisons spanning events and non-bloom periods; choose interval from observed variability.";
    }
    part productionAndTransport : Gap {
        attribute :>> identifier = "HAB-G05";
        attribute :>> missingData = "Quantitative toxin fractions, nutrient conditions, discharge/current and upstream/downstream time alignment.";
        attribute :>> evidenceStatus = "Production, release and transport explicitly unresolved in Oregon study; design proposal for Columbia follow-up.";
        attribute :>> consequence = "Occurrence records do not distinguish local production from transported material or determine flux.";
        attribute :>> closureEvidence = "Scientist-designed repeated reach study with travel-time/flow support; independent biological work before causal conclusions.";
    }
    part comparability : Gap {
        attribute :>> identifier = "HAB-G06";
        attribute :>> missingData = "Matrix, amount, fraction, assay specificity, detection limits and shared QA needed to compare toxin observations.";
        attribute :>> evidenceStatus = "Explicit regional assay and normalization limitations; not a claim that existing data lack all metadata.";
        attribute :>> consequence = "Combining extract, passive-sampler and ambient-water results as equivalent concentrations gives an invalid training or ecological dataset.";
        attribute :>> closureEvidence = "Traceable sample/assay records and reference comparisons; report congener coverage and censoring; never silently convert SPATT extracts to water concentration.";
    }
    part localPairing : Gap {
        attribute :>> identifier = "HAB-G07";
        attribute :>> missingData = "Matching toxin measurement for the lower Columbia taxonomy observation in inspected release P1WVUCGF; wider Gorge coverage inventory.";
        attribute :>> evidenceStatus = "Observed release-specific pairing gap at site 453321122201100; regional inventory remains incomplete and location metadata needs reconciliation.";
        attribute :>> consequence = "The inspected taxonomy row cannot supply a local toxin-to-organism or optical-to-toxin calibration pair.";
        attribute :>> closureEvidence = "Resolve station metadata and query other agency/tribal/utility holdings by site/time/matrix; fill only confirmed missing products.";
    }
    dependency g01paper from pairedChemistry to BlueDogHABEvidence::stumpf2016;
    dependency g01recent from pairedChemistry to BlueDogHABEvidence::karunakaran2026;
    dependency g01optical from pairedChemistry to BlueDogHABScience::optical;
    dependency g01chemical from pairedChemistry to BlueDogHABScience::chemistry;
    dependency g01identity from pairedChemistry to BlueDogHABScience::organisms;
    dependency g02regional from benthicSources to BlueDogHABEvidence::carpenter2025;
    dependency g02analog from benthicSources to BlueDogHABEvidence::genzoli2024;
    dependency g02datum from benthicSources to BlueDogHABScience::benthic;
    dependency g03paper from verticalAndLateral to BlueDogHABEvidence::kwon2020;
    dependency g03review from verticalAndLateral to BlueDogHABEvidence::wu2025;
    dependency g03datum from verticalAndLateral to BlueDogHABScience::profiles;
    dependency g04paper from temporalCoverage to BlueDogHABEvidence::rome2021;
    dependency g04datum from temporalCoverage to BlueDogHABScience::profiles;
    dependency g05paper from productionAndTransport to BlueDogHABEvidence::carpenter2025;
    dependency g05datum from productionAndTransport to BlueDogHABScience::transport;
    dependency g05chemistry from productionAndTransport to BlueDogHABScience::chemistry;
    dependency g06paper from comparability to BlueDogHABEvidence::carpenter2025;
    dependency g06datum from comparability to BlueDogHABScience::chemistry;
    dependency g07release from localPairing to BlueDogHABEvidence::regionalData2026;
    dependency g07program from localPairing to BlueDogHABEvidence::triCities;
    dependency g07datum from localPairing to BlueDogHABScience::chemistry;
    dependency configuredStudy from pairedChemistry to BlueDogHABStudy::review20261210;

    part def Recommendation {
        attribute proposal : String;
        attribute priority : String;
        attribute rationale : String;
        attribute nextEvidence : String;
        attribute status : String default "Proposed research direction; not a mandatory challenge rule or payload selection.";
    }
    part commonSamplingTask : Recommendation {
        attribute :>> proposal = "Make a paired water-sample and calibrated in-situ record the first scientific demonstration product; share specimen IDs, UTC position/depth, protocol, QA and assay results.";
        attribute :>> priority = "First pilot after science-user and local inventory review.";
        attribute :>> rationale = "Adds chemical/biological reference observations that remote optics cannot directly supply; common outputs enable comparison across affordable platforms.";
        attribute :>> nextEvidence = "Lab partner selects matrices, analytes, handling, blanks/replicates and acceptance tolerances; side-by-side reference collection establishes contamination and preservation performance.";
    }
    part repeatableCoverage : Recommendation {
        attribute :>> proposal = "Reward repeatable depth/time/position coverage and paired satellite/fixed-station observations; evaluate repeat campaigns as well as a transect.";
        attribute :>> priority = "Pilot design; cadence and geometry remain open.";
        attribute :>> rationale = "Useful sampling depends on where and when the measurement is made; passage speed alone does not establish representativeness.";
        attribute :>> nextEvidence = "Local variance and access study; sampling while moving, motion/lag bias, achievable depth and revisit accuracy under sailing constraints.";
    }
    part benthicPartnership : Recommendation {
        attribute :>> proposal = "Add an optional mat/particle investigation with a shore or benthic team and laboratory; keep bed sampling a distinct capability.";
        attribute :>> priority = "Complementary study after local source assessment.";
        attribute :>> rationale = "An affordable surface craft can support water and suspended-material observations without claiming it characterizes attached mats.";
        attribute :>> nextEvidence = "Local habitat survey, paired sampling design, substrate disturbance assessment and feasible collection method before allocating a bottom-contact device.";
    }
    part scientificUtility : Recommendation {
        attribute :>> proposal = "Compare full campaign cost per quality-accepted matched observation and achieved coverage against conventional collection; retain failed samples and staff effort.";
        attribute :>> priority = "Common evaluation basis for pilot.";
        attribute :>> rationale = "Cheap hardware is insufficient if samples are contaminated, mistimed, unpaired or costly to service and assay.";
        attribute :>> nextEvidence = "Agreed usable-record definition and comparator; measured acquisition, maintenance, deployment, recovery, labor and laboratory costs; no weights or dollar target yet.";
    }
    part localAudit : Recommendation {
        attribute :>> proposal = "Agree one Columbia ecological question with data users and audit existing site/time/depth/matrix holdings before setting a challenge sampling target.";
        attribute :>> priority = "Immediate prerequisite to specification.";
        attribute :>> rationale = "Observed release gaps and transferable method limitations do not establish the size or location of the basin-wide data deficit.";
        attribute :>> nextEvidence = "Station reconciliation and agency/tribal/utility dataset inventory; permissions and data stewardship; representative lab cost and sample logistics.";
    }
    dependency taskGap from commonSamplingTask to pairedChemistry;
    dependency taskQuality from commonSamplingTask to comparability;
    dependency coverageDepth from repeatableCoverage to verticalAndLateral;
    dependency coverageTime from repeatableCoverage to temporalCoverage;
    dependency coverageTransport from repeatableCoverage to productionAndTransport;
    dependency bedGap from benthicPartnership to benthicSources;
    dependency utilityGap from scientificUtility to comparability;
    dependency auditGap from localAudit to localPairing;
    dependency taskOwner from commonSamplingTask to BlueDogHABScience::collectWaterAndProfiles;
    dependency taskLab from commonSamplingTask to BlueDogHABScience::assayMaterial;
    dependency coverageOwner from repeatableCoverage to BlueDogHABScience::defineStudy;
    dependency bedOwner from benthicPartnership to BlueDogHABScience::collectBedAndParticles;
    dependency utilityOwner from scientificUtility to BlueDogHABScience::reconcileAndPublish;
    dependency auditOwner from localAudit to BlueDogHABScience::defineStudy;
    dependency goalContribution from commonSamplingTask to BlueDogGoals::environmentalSampling;
    part challengeBoundary {
        attribute disposition : String = "Recommend a complementary science demonstration with common data products and repeated pilot campaigns. Current scored sailing, safety, intervention and anchoring rules remain authoritative.";
        attribute scheduling : String = "Begin with separate pre/post-race sampling trials or a demonstrably compatible optional module. No assumption that station holding, stopping, bottom contact or motor use is permitted during qualification.";
        attribute allocationGap : String = "No payload selected or allocated to IC-01/NR-01. Intake, bottle retention, cleaning, preservation, depth control, mass/drag/power, safety and recovery effects require configuration-specific integration.";
        attribute qualification : String = "Scientific usability and affordable operation need independent reference trials; a qualifying sailing passage does not close these objectives.";
        attribute ecologicalBoundary : String = "Occurrence and exposure observations can support ecology; causal biological effects require a separate endpoint-driven study beyond this first sampling task.";
    }
    dependency challengeContext from challengeBoundary to GorgeChallenge::transGorgeChallenge;
    dependency scienceArchitecture from challengeBoundary to BlueDogHABScience::observingSystem;
    dependency studyScope from challengeBoundary to BlueDogHABStudy::review20261210;
}
