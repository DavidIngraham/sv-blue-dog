package BlueDogDockDocuments {
    private import DocumentQueries::*;
    part def Concepts :> Document {
        attribute redefines title = "Dock-supported monitoring concepts";
        part entries : Table { calc rows : BlueDogDockVerification::Concepts; }
    }
}

package BlueDogMonitoringDocuments {
    private import DocumentQueries::*;
    part def Modalities :> Document {
        attribute redefines title = "Persistent river monitoring concepts";
        part entries : Table { calc rows : BlueDogMonitoringQueries::Comparison; }
    }
}

package BlueDogMethaneDocuments {
    private import DocumentQueries::*;
    part def Comparison :> Document {
        attribute redefines title = "Methane observation approaches";
        part entries : Table { calc rows : BlueDogMethaneQueries::ConceptRegister; }
    }
    part def Feasibility :> Document {
        attribute redefines title = "Contribution, resources and validation";
        part entries : Table { calc rows : BlueDogMethaneQueries::FeasibilityRegister; }
    }
    part def Measurements :> Document {
        attribute redefines title = "Distinct gas and flux products";
        part entries : Table { calc rows : BlueDogMethaneQueries::AcquisitionRegister; }
    }
    part def Gaps :> Document {
        attribute redefines title = "Scoped methane gaps";
        part entries : Table { calc rows : BlueDogMethaneQueries::GapRegister; }
    }
    part def Sources :> Document {
        attribute redefines title = "Methane literature access";
        part entries : Table { calc rows : BlueDogMethaneQueries::SourceRegister; }
    }
}

package BlueDogHABDocuments {
    private import DocumentQueries::*;
    part def Measurements :> Document {
        attribute redefines title = "Observation products and acquisition methods";
        part entries : Table { calc rows : BlueDogHABQueries::AcquisitionRegister; }
    }
    part def Gaps :> Document {
        attribute redefines title = "Scoped research data gaps";
        part entries : Table { calc rows : BlueDogHABQueries::GapRegister; }
    }
    part def Recommendations :> Document {
        attribute redefines title = "Proposed Gorge Challenge science tasks";
        part entries : Table { calc rows : BlueDogHABQueries::RecommendationRegister; }
    }
    part def Sources :> Document {
        attribute redefines title = "Literature and dataset access register";
        part entries : Table { calc rows : BlueDogHABQueries::SourceRegister; }
    }
}

package BlueDogPlanningDocuments {
    private import DocumentQueries::*;
    calc def PopulatedCandidates :> Query {
        WhereText(source = BlueDogPlanningVerification::AlgorithmCandidates(),
            columns = ("Candidate"), operator = "matches", value = "[^[:space:]]")
    }
    part def AlgorithmCandidates :> Document {
        attribute redefines title = "Planning and control candidates";
        part entries : Table { calc rows : PopulatedCandidates; }
    }
}

package BlueDogSimulationDocuments {
    private import DocumentQueries::*;
    part def RequirementsRegister :> Document {
        attribute redefines title = "Simulation-system requirements";
        part entries : Table { calc rows : BlueDogSimulationQueries::Register; }
    }
    part def TechnologyCriteria :> Document {
        attribute redefines title = "Simulator trade criteria";
        part entries : Table { calc rows : BlueDogSimulationTradeQueries::Criteria; }
    }
    part def TechnologyAlternatives :> Document {
        attribute redefines title = "Simulator architecture alternatives";
        part entries : Table { calc rows : BlueDogSimulationTradeQueries::Alternatives; }
    }
    part def TechnologyExperiments :> Document {
        attribute redefines title = "Simulator risk-retirement experiments";
        part entries : Table { calc rows : BlueDogSimulationTradeQueries::Experiments; }
    }
}

package BlueDogWindDocuments {
    private import DocumentQueries::*;
    calc def Configurations :> Query {
        Project(source = Named(qualifiedName = ("BlueDogConfigurationWindEquipment::testbed", "BlueDogConfigurationWindEquipment::challenge")), columns = (
            Column(name = "Configuration", path = "name"),
            Column(name = "Sensor", path = "product"),
            Column(name = "Interface", path = "dataInterface"),
            Column(name = "Installed mass kg", path = "installedMassKg"),
            Column(name = "Vessel bus W", path = "busPowerW"),
            Column(name = "Internal battery hours (supplier)", path = "internalBatteryRuntimeHours")))
    }
    part def WindEquipment :> Document {
        attribute redefines title = "Wind-sensing configurations";
        part configurations : Table { calc rows : Configurations; }
    }
}

package BlueDogDocuments {
    private import DocumentQueries::*;
    calc def ModelElements specializes DocumentQueries::Query { BlueDogAudit::GoverningElements() }
    calc def Requirements :> DocumentQueries::Query { BlueDogRequirementDocuments::Requirements() }
    calc def DeferredRequirements :> Query {
        Project(source = WhereMetadata(source = WhereType(source = ModelElements(), type = "RequirementDefinition"), 'metadata' = "BlueDogMission::Scope::Applicability"),
            columns = (Column(name = "ID", path = "shortName"), Column(name = "Requirement", path = "name")))
    }
    part def FutureMissionRequirements :> Document {
        attribute redefines title = "Deferred mission requirements";
        part entries : Table { calc rows : DeferredRequirements; }
    }
    // Metadata belongs to authored end features, not resolved connector endpoints.
    calc def Derivations :> DocumentQueries::Query { BlueDogRequirementDocuments::Derivations() }
    calc def UseCaseLinks :> DocumentQueries::Query { BlueDogRequirementDocuments::UseCaseLinks() }

    calc def SatisfactionLinks :> DocumentQueries::Query { BlueDogRequirementDocuments::SatisfactionLinks() }
    part def Traceability :> Document {
        attribute redefines title = "Use-case and architecture traceability";
        part caution : Paragraph { attribute redefines text = "Use-case objectives subset the referenced requirements. Satisfy relationships express candidate engineering assertions, not responsibility allocations or verified compliance; their criteria and evidence remain open."; }
        part useCases : Section {
            attribute redefines title = "Use-case objectives";
            part entries : Table { calc rows : UseCaseLinks; }
        }
        part satisfaction : Section {
            attribute redefines title = "Candidate architecture satisfaction assertions";
            part entries : Table { calc rows : SatisfactionLinks; }
        }
    }
    part def RequirementsRegister :> Document {
        attribute redefines title = "Requirement derivation register";
        part context : Paragraph {
            part link : Link { attribute redefines text = "Qualification conditions, rationale, open issues and verification specifications"; attribute redefines target = "methods/modeling.md"; }
        }
        part intro : Paragraph {
            attribute redefines text = "Generated natively by OpenSysML from the project models. Status describes model work, not verification. Original satisfaction implies its derived obligations under their stated conditions; passing children alone does not prove a parent. Refinements add precision, including selected allocations with independent justification. Supporting dependencies and evidence claims remain distinct.";
        }
        part requirements : Section {
            attribute redefines title = "Requirements";
            part entries : Table { calc rows : Requirements; }
        }
        part derivations : Section {
            attribute redefines title = "Derivations";
            part entries : Table { calc rows : Derivations; }
        }
    }

    calc def EnergyLoads :> Query {
        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogConfigurationExamples::Energy::sailing"), maxDepth = 1), type = "PartUsage"),
            columns = (Column(name = "Load", path = "label"),
            Column(name = "Active power", path = "activePower"), Column(name = "Idle power", path = "idlePower"),
            Column(name = "Active fraction", path = "activeFraction"), Column(name = "Conversion efficiency", path = "conversionEfficiency"),
            Column(name = "Uncertainty factor", path = "uncertaintyFactor"),
            Column(name = "Average bus power", path = "averagePower"), Column(name = "Peak bus power", path = "peakPower")))
    }
    calc def EnergyTotals :> Query {
        Project(source = Named(qualifiedName = "BlueDogConfigurationExamples::Energy::sailing"),
            columns = (Column(name = "Budget", path = "name"), Column(name = "Average demand", path = "averagePower"), Column(name = "Coincident peak", path = "peakPower")))
    }
    part def EnergyBudget :> Document {
        attribute redefines title = "Sustained-operation energy roll-up";
        part caution : Paragraph {
            attribute redefines text = "Generated natively from the synthetic example. These are illustrative inputs, not measurements or hardware selections. Conversion losses and uncertainty factors are included per load; peak powers are conservatively coincident. See the energy article for configuration boundaries, the perception trade and evidence limitations.";
        }
        part loads : Table { calc rows : EnergyLoads; }
        part totals : Table { calc rows : EnergyTotals; }
    }

    calc def RequirementDefinitions :> DocumentQueries::Query { BlueDogRequirementDocuments::RequirementDefinitions() }
    calc def Conditions :> DocumentQueries::Query { BlueDogRequirementDocuments::Conditions() }
    calc def Notes :> DocumentQueries::Query { BlueDogRequirementDocuments::Notes() }
    calc def RationaleRows :> DocumentQueries::Query { BlueDogRequirementDocuments::RationaleRows() }
    calc def IssueRows :> DocumentQueries::Query { BlueDogRequirementDocuments::IssueRows() }
    calc def VerificationSpecifications :> DocumentQueries::Query { BlueDogRequirementDocuments::VerificationSpecifications() }
    part def RequirementContext :> Document {
        attribute redefines title = "Requirement context and verification specifications";
        part intro : Paragraph { attribute redefines text = "Requirement statements are in the register and focused views. Qualification conditions below are normative definitions and test applicability; they are not optional rationale. Notes and rationale explain scope and decisions. Verification specifications describe planned evidence collection and return inconclusive until implemented with accepted evidence. No physical compliance is asserted."; }
        part conditions : Section {
            attribute redefines title = "Qualification conditions (normative)";
            part entries : Table { calc rows : Conditions; }
        }
        part rationale : Section {
            attribute redefines title = "Rationale";
            part entries : Table { calc rows : RationaleRows; }
        }
        part notes : Section {
            attribute redefines title = "Explanatory notes";
            part entries : Table { calc rows : Notes; }
        }
        part issues : Section {
            attribute redefines title = "Open issues";
            part entries : Table { calc rows : IssueRows; }
        }
        part verificationSpecifications : Section {
            attribute redefines title = "Verification specifications";
            part entries : Table { calc rows : VerificationSpecifications; }
        }
    }
    calc def ChallengeStatements :> Query {
        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = "GorgeChallenge")), type = "RequirementDefinition"),
            columns = (Column(name = "ID", path = "shortName"), Column(name = "Rule", path = "name"), Column(name = "Statement", path = "documentation")))
    }
    part def ChallengeBrief :> Document {
        attribute redefines title = "Trans-Gorge challenge";
        part intro : Paragraph { attribute redefines text = "The archived challenge is defined independently of any vehicle in archive/gorge/gorge-challenge.sysml under GorgeChallenge. Blue Dog references these rules. The statements below are generated from that model. Read the linked qualification conditions and open issues with these rules; a statement or model check is not proof of completion."; }
        part rules : Table { calc rows : ChallengeStatements; }
        part context : Paragraph { part link : Link { attribute redefines text = "Qualification conditions and open issues"; attribute redefines target = "methods/modeling.md"; } }
        part derivation : Paragraph { part link : Link { attribute redefines text = "Challenge derivations"; attribute redefines target = "requirements/requirements-c-000.md"; } }
        part process : Paragraph { part link : Link { attribute redefines text = "Design process and model sources"; attribute redefines target = "index.md"; } }
    }

    calc def RefinementDependencies specializes DocumentQueries::Query { BlueDogAudit::GoverningRefinements() }
    calc def RefinementLinks :> Query {
        Project(source = RefinementDependencies(), columns = (
            Column(name = "Refining element", cell = { in row : KerML::Root::Dependency; row.client }),
            Column(name = "Refined element", cell = { in row : KerML::Root::Dependency; row.supplier }),
            Column(name = "Rationale", path = "rationale.text")))
    }
    calc def DesignBasisLinks specializes DocumentQueries::Query { DocumentQueries::Project(source = BlueDogAudit::GoverningDesignBasis(), columns = (DocumentQueries::Column(name = "Dependent requirement", cell = { in row : KerML::Root::Dependency; row.client }), DocumentQueries::Column(name = "Design basis", cell = { in row : KerML::Root::Dependency; row.supplier }), DocumentQueries::Column(name = "Rationale", path = "rationale.text"))) }
    part def RelationshipRegister :> Document {
        attribute redefines title = "Refinements and design-basis dependencies";
        part meaning : Paragraph { attribute redefines text = "Refinement points from a more precise representation to the element it clarifies. Plain dependency points from a dependent design obligation to its basis; it makes no satisfaction implication. These are model relationships, not completed evidence."; }
        part refinements : Section { attribute redefines title = "Refinement"; part entries : Table { calc rows : RefinementLinks; } }
        part designBasis : Section { attribute redefines title = "Plain dependency"; part entries : Table { calc rows : DesignBasisLinks; } }
    }
    calc def RequirementLabels :> Query {
        Project(source = WhereType(source = ModelElements(), type = "RequirementUsage"), columns = (
            Column(name = "ID", cell = { in row : SysML::RequirementUsage;
                RelatedElements(source = row, relationshipKind = "typing", direction = "outgoing", maxDepth = 1)->ControlFunctions::collect { in t : KerML::Root::Element; t.declaredShortName } })))
    }

}

package BlueDogEvidenceDocuments {
    private import DocumentQueries::*;
    calc def Cases :> Query {
        Named(qualifiedName = ("BlueDogEvidenceCurrentSizing::nominal", "BlueDogEvidenceCurrentSizing::construction", "BlueDogEvidenceCurrentSizing::aerodynamic", "BlueDogEvidenceCurrentSizing::hydrodynamic", "BlueDogEvidenceCurrentSizing::energy", "BlueDogEvidenceCurrentSizing::combined"))
    }
    calc def Outcomes :> Query {
        Project(source = Cases(), columns = (
            Column(name = "Scenario", path = "label"),
            Column(name = "Sailing, structure and route", path = "operatingScreensPass"),
            Column(name = "Lowest replay margins", path = "limitingScreens"),
            Column(name = "Sampled roll positive", path = "sampledRollPositive"),
            Column(name = "Unstable pitch samples", path = "pitchUnstableSamples"),
            Column(name = "Peak-power diagnostic cases", path = "diagnosticControlCases"),
            Column(name = "Evidence accepted", path = "evidenceAccepted")))
    }
    calc def Dimensions :> Query {
        Project(source = Named(qualifiedName = "BlueDogEvidenceCurrentSizing::candidate"), columns = (
            Column(name = "Length (m)", path = "length_m"),
            Column(name = "Beam (m)", path = "beam_m"),
            Column(name = "Wing area (m2)", path = "sail_m2"),
            Column(name = "Ballast (kg)", path = "ballast_kg"),
            Column(name = "Battery (Wh)", path = "battery_Wh")))
    }
    calc def Search :> Query {
        Project(source = Named(qualifiedName = "BlueDogEvidenceCurrentSizing::searchAssessment"), columns = (
            Column(name = "Search status", path = "solverStatus"),
            Column(name = "Coarse feasible", path = "coarseFeasible"),
            Column(name = "Mass (kg)", path = "massKg"),
            Column(name = "Max equilibrium residual", path = "maximumResidual"),
            Column(name = "Minimum screen margin", path = "minimumMargin"),
            Column(name = "Qualified", path = "qualified")))
    }
    calc def Passage :> Query {
        Project(source = Cases(), columns = (Column(name = "Scenario", path = "label"),
            Column(name = "Westerly round trip (h, conditional)", path = "westerlyTimeLabel"),
            Column(name = "Easterly round trip (h, conditional)", path = "easterlyTimeLabel"),
            Column(name = "Mass (kg)", path = "massKg")))
    }
    calc def LimitingScreens :> Query {
        Project(source = Named(qualifiedName = ("BlueDogEvidenceCurrentSizing::searchConstraint0", "BlueDogEvidenceCurrentSizing::searchConstraint1", "BlueDogEvidenceCurrentSizing::searchConstraint2", "BlueDogEvidenceCurrentSizing::searchConstraint3", "BlueDogEvidenceCurrentSizing::searchConstraint4", "BlueDogEvidenceCurrentSizing::searchConstraint5")), columns = (
            Column(name = "Lowest search screens", path = "label"), Column(name = "Normalized margin", path = "margin")))
    }
    calc def ActiveBounds :> Query {
        Project(source = Named(qualifiedName = "BlueDogEvidenceCurrentSizing::searchAssessment"), columns = (
            Column(name = "Active design brackets (not frozen variables)", path = "activeBounds")))
    }
    calc def Convergence :> Query {
        Project(source = Named(qualifiedName = ("BlueDogEvidenceCurrentSizing::convergence0", "BlueDogEvidenceCurrentSizing::convergence1", "BlueDogEvidenceCurrentSizing::convergence2", "BlueDogEvidenceCurrentSizing::convergence3", "BlueDogEvidenceCurrentSizing::convergence4", "BlueDogEvidenceCurrentSizing::convergence5")), columns = (
            Column(name = "Numerical increment", path = "label"),
            Column(name = "Max change CL", path = "CLtot"),
            Column(name = "Max change CDi", path = "CDi"),
            Column(name = "Max change CMy", path = "CMytot"),
            Column(name = "Screen passes", path = "passesScreen")))
    }
    part def AerodynamicChecks :> Document {
        attribute redefines title = "Representative numerical sensitivity";
        part checks : Table { calc rows : Convergence; }
        part coarse : Table { calc rows : CoarseGrid; }
    }
    calc def CoarseGrid :> Query {
        Project(source = Named(qualifiedName = ("BlueDogEvidenceCurrentSizing::coarseGrid0", "BlueDogEvidenceCurrentSizing::coarseGrid1", "BlueDogEvidenceCurrentSizing::coarseGrid2")), columns = (
            Column(name = "Coarse grid versus finest case", path = "label"),
            Column(name = "Max change CL", path = "CLtot"),
            Column(name = "Max change CDi", path = "CDi"),
            Column(name = "Max change CMy", path = "CMytot")))
    }
    calc def Ingress :> Query {
        Project(source = Named(qualifiedName = ("BlueDogEvidenceCurrentSizing::ingress0", "BlueDogEvidenceCurrentSizing::ingress1", "BlueDogEvidenceCurrentSizing::ingress2", "BlueDogEvidenceCurrentSizing::ingress3", "BlueDogEvidenceCurrentSizing::ingress4", "BlueDogEvidenceCurrentSizing::ingress5")), columns = (
            Column(name = "Wing state and water density", path = "label"),
            Column(name = "Min sampled restoring (Nm)", path = "minimumRestoringNm"),
            Column(name = "Missing pitch roots", path = "missingPitchRoots"),
            Column(name = "Unstable pitch samples", path = "unstablePitchSamples"),
            Column(name = "Retained water (kg)", path = "retainedWaterKg")))
    }
    part def Recovery :> Document {
        attribute redefines title = "Archived 2.009 m reference: static ingress sensitivity";
        part cases : Table { calc rows : Ingress; }
    }
    part def CandidateBrief :> Document {
        attribute redefines title = "The trial geometry";
        part candidate : Table { calc rows : Dimensions; }
    }
    part def Summary :> Document {
        attribute redefines title = "Conservative sizing and refined replay";
        part search : Table { calc rows : Search; }
        part candidate : Table { calc rows : Dimensions; }
        part passage : Table { calc rows : Passage; }
        part cases : Table { calc rows : Outcomes; }
        part limiting : Table { calc rows : LimitingScreens; }
        part bounds : Table { calc rows : ActiveBounds; }
    }
}

package BlueDogSailTradeDocuments {
    private import DocumentQueries::*;
    calc def Candidates :> Query { Named(qualifiedName = ("BlueDogAnalysisSailTrade::tailWing", "BlueDogAnalysisSailTrade::camberedWing", "BlueDogAnalysisSailTrade::softSail")) }
    calc def Concepts :> Query { Project(source = Candidates(), columns = (Column(name = "Candidate", path = "label"), Column(name = "Definition", path = "concept"))) }
    calc def Durability :> Query { Project(source = Candidates(), columns = (Column(name = "Candidate", path = "label"), Column(name = "Durability and reliability", path = "durability"), Column(name = "Energy", path = "energy"))) }
    calc def Recovery :> Query { Project(source = Candidates(), columns = (Column(name = "Candidate", path = "label"), Column(name = "Sailing performance", path = "sailing"), Column(name = "Recovery geometry", path = "recovery"))) }
    calc def Manufacturing :> Query { Project(source = Candidates(), columns = (Column(name = "Candidate", path = "label"), Column(name = "Construction", path = "manufacturing"), Column(name = "Next evidence", path = "nextEvidence"))) }
    calc def Results :> Query { Project(source = Named(qualifiedName = ("BlueDogAnalysisSailTrade::tailAssessment", "BlueDogAnalysisSailTrade::camberAssessment", "BlueDogAnalysisSailTrade::softAssessment")), columns = (Column(name = "Candidate", path = "candidateName"), Column(name = "Development decision", path = "developmentDecision"), Column(name = "Declared mandatory evidence", path = "requirementVerdict"), Column(name = "Provisional reliability study", path = "reliabilityStudyDisposition"))) }
    calc def Traces :> Query { Project(source = WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogAnalysisSailTrade")), type = "Dependency"), columns = (Column(name = "Analysis element", cell = { in row : KerML::Root::Dependency; row.client }), Column(name = "Requirement / architecture", cell = { in row : KerML::Root::Dependency; row.supplier }))) }
    part def Report :> Document {
        attribute redefines title = "Sail architecture trade study";
        part scope : Paragraph { attribute redefines text = "Equal comparison of three rig concepts for the finite Gorge mission. All candidate evidence remains unknown. Six declared mandatory groups and a separate provisional reliability study organize this comparison; they are not a complete system acceptance argument. No numeric reliability rates or arbitrary weighted scores are assigned. No rig is selected or mission-qualified. Sources and decision rationale are linked in BlueDogEvidenceSources and BlueDogDecisions::Design."; }
        part decision : Section { attribute redefines title = "Native analysis conclusion"; part rows : Table { calc rows : Results; } }
        part concepts : Section { attribute redefines title = "Candidate definitions"; part rows : Table { calc rows : Concepts; } }
        part durability : Section { attribute redefines title = "Durability and energy"; part rows : Table { calc rows : Durability; } }
        part recovery : Section { attribute redefines title = "Performance and capsize"; part rows : Table { calc rows : Recovery; } }
        part construction : Section { attribute redefines title = "Manufacturing and evidence"; part rows : Table { calc rows : Manufacturing; } }
        part trace : Section { attribute redefines title = "Requirement and architecture links"; part rows : Table { calc rows : Traces; } }
    }
    part def Conclusion :> Document {
        attribute redefines title = "Current trade disposition";
        part decision : Table { calc rows : Results; }
    }
}

package BlueDogReliabilityDocuments {
    private import DocumentQueries::*;
    calc def Modes :> Query {
        WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogAnalysisSafetyDFMEA::starter")),
            type = "FailureAnalysis::ReviewRow")
    }
    calc def Functions :> Query {
        Project(source = Modes(), columns = (Column(name = "ID", path = "identifier"),
            Column(name = "Model element", path = "name"), Column(name = "Function", path = "intendedFunction"), Column(name = "Failure mode", path = "failureModeText")))
    }
    calc def Effects :> Query {
        Project(source = Modes(), columns = (Column(name = "ID", path = "identifier"),
            Column(name = "Cause", path = "causeText"), Column(name = "Local effect", path = "localEffectText"), Column(name = "Mission effect", path = "missionEffectText")))
    }
    calc def Actions :> Query {
        Project(source = Modes(), columns = (Column(name = "ID", path = "identifier"),
            Column(name = "Proposed detection", path = "proposedDetection"), Column(name = "Recommended action", path = "recommendedAction"), Column(name = "Owner role", path = "ownerRole")))
    }
    calc def Dispositions :> Query {
        Project(source = Modes(), columns = (Column(name = "ID", path = "identifier"),
            Column(name = "Safety-critical", path = "safetyCritical"), Column(name = "Disposition accepted", path = "dispositionAccepted"),
            Column(name = "Action evidence accepted", path = "actionEvidenceAccepted"), Column(name = "Evidence", path = "evidenceReference")))
    }
    calc def Traces :> Query {
        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogAnalysisSafetyDFMEA")), type = "Dependency"),
            columns = (Column(name = "From", cell = { in row : KerML::Root::Dependency; row.client }),
            Column(name = "To", cell = { in row : KerML::Root::Dependency; row.supplier })))
    }
    part def DFMEA :> Document {
        attribute redefines title = "Initial architecture DFMEA";
        part intro : Paragraph { attribute redefines text = "Initial hypotheses for the logical architecture. Detection and prevention actions are proposed, not implemented controls. Risks are unassessed; no probabilities or RPNs are assigned. Scope completeness and every disposition remain open. Read reliability.md for the exposure model."; }
        part functions : Section { attribute redefines title = "Functions and failure modes"; part rows : Table { calc rows : Functions; } }
        part guide : Paragraph { part link : Link { attribute redefines text = "Cruise and reliability analysis guide"; attribute redefines target = "reliability.md"; } }
        part effects : Section { attribute redefines title = "Causes and effects"; part rows : Table { calc rows : Effects; } }
        part actions : Section { attribute redefines title = "Detection, actions and evidence"; part rows : Table { calc rows : Actions; } }
        part dispositions : Section { attribute redefines title = "Disposition and evidence"; part rows : Table { calc rows : Dispositions; } }
        part traces : Section { attribute redefines title = "Architecture and requirement links"; part rows : Table { calc rows : Traces; } }
    }
}

package BlueDogWeatherDocuments {
    private import DocumentQueries::*;
    calc def Cases :> Query {
        Named(qualifiedName = ("BlueDogEvidenceWindObservations::KDLS_warm", "BlueDogEvidenceWindObservations::KDLS_winter", "BlueDogEvidenceWindObservations::KTTD_warm", "BlueDogEvidenceWindObservations::KTTD_winter"))
    }
    calc def Counts :> Query {
        Project(source = Cases(), columns = (
            Column(name = "Station", path = "station"), Column(name = "Season", path = "season"),
            Column(name = "Calendar hours", path = "expectedHours"),
            Column(name = "West", path = "westHours"), Column(name = "East", path = "eastHours"),
            Column(name = "Light", path = "lightHours"), Column(name = "Other", path = "otherHours"),
            Column(name = "Unknown / absent", path = "unknownHours")))
    }
    calc def Windows :> Query {
        Project(source = Cases(), columns = (
            Column(name = "Station", path = "station"), Column(name = "Season", path = "season"),
            Column(name = "Complete windows", path = "selectedWindows"),
            Column(name = "East encounters", path = "windowsWithEast"),
            Column(name = "Incomplete windows", path = "incompleteWindows"),
            Column(name = "Missing-data lower %", path = "encounterLowerPercent"),
            Column(name = "Missing-data upper %", path = "encounterUpperPercent"),
            Column(name = "Status", path = "eastEncounterLabel")))
    }
    part def Observations :> Document {
        attribute redefines title = "Gorge station observations: 2015–2024";
        part counts : Section { attribute redefines title = "Hourly bins"; part rows : Table { calc rows : Counts; } }
        part windows : Section { attribute redefines title = "72-hour window probe, not mission probability"; part rows : Table { calc rows : Windows; } }
    }
}

package BlueDogContinuationDocuments {
    private import DocumentQueries::*;
    calc def Stages :> Query {
        Project(source = Named(qualifiedName = ("BlueDogEvidenceSizingContinuation::stage0", "BlueDogEvidenceSizingContinuation::stage1", "BlueDogEvidenceSizingContinuation::stage2", "BlueDogEvidenceSizingContinuation::stage3", "BlueDogEvidenceSizingContinuation::stage4")), columns = (
            Column(name = "Hull length (m)", path = "lengthM"),
            Column(name = "Coarse feasible", path = "feasible"),
            Column(name = "Max equilibrium residual", path = "maximumResidual"),
            Column(name = "Lowest margin", path = "minimumMargin")))
    }
    calc def Dimensions :> Query {
        Project(source = Named(qualifiedName = "BlueDogEvidenceSizingContinuation::candidate"), columns = (
            Column(name = "Length (m)", path = "length_m"),
            Column(name = "Beam (m)", path = "beam_m"),
            Column(name = "Wing area (m2)", path = "sail_m2"),
            Column(name = "Ballast (kg)", path = "ballast_kg"),
            Column(name = "Battery (Wh)", path = "battery_Wh")))
    }
    calc def Assessment :> Query {
        Project(source = Named(qualifiedName = "BlueDogEvidenceSizingContinuation::assessment"), columns = (
            Column(name = "Mass (kg)", path = "massKg"),
            Column(name = "Coarse westerly time (h)", path = "westerlyHours"),
            Column(name = "Rudder chord (m)", path = "rudderChordM"),
            Column(name = "Rudder aspect ratio", path = "rudderAspectRatio"),
            Column(name = "Hull + neutral rudder extent (m)", path = "neutralHullRudderLengthM"),
            Column(name = "Qualified", path = "qualified")))
    }
    part def Summary :> Document {
        attribute redefines title = "Continuation toward 1.2 m";
        part stages : Table { calc rows : Stages; }
        part dimensions : Table { calc rows : Dimensions; }
        part assessment : Table { calc rows : Assessment; }
    }
}

package BlueDogFinitePassageDocuments {
    private import DocumentQueries::*;
    calc def Stages :> Query {
        Project(source = Named(qualifiedName = ("BlueDogEvidenceFinitePassageSizing::stage0", "BlueDogEvidenceFinitePassageSizing::stage1", "BlueDogEvidenceFinitePassageSizing::stage2", "BlueDogEvidenceFinitePassageSizing::stage3")), columns = (
            Column(name = "Hull length (m)", path = "lengthM"),
            Column(name = "Mass (kg)", path = "massKg"),
            Column(name = "Battery (Wh)", path = "batteryWh"),
            Column(name = "Swept length (m)", path = "sweptLengthM"),
            Column(name = "Nominal coarse pass", path = "feasible")))
    }
    part def Summary :> Document {
        attribute redefines title = "Finite-passage sizing stages";
        part stages : Table { calc rows : Stages; }
    }
}

package BlueDogSRRDocuments {
    private import DocumentQueries::*;
    calc def EnvironmentProposalRows :> Query {
        Project(source = Named(qualifiedName = ("BlueDogAnalysisEnvironmentReview::proposed")), columns = (
            Column(name = "Wind upper m/s", path = "operationalWindUpperMps"),
            Column(name = "Gust upper m/s", path = "operationalGustUpperMps"),
            Column(name = "Significant wave height m", path = "operationalWaveHeightM"),
            Column(name = "Peak periods s", path = "operationalPeriodSeconds"),
            Column(name = "Current sensitivity m/s", path = "currentSensitivityUpperMps")))
    }
    part def EnvironmentProposal :> Document {
        attribute redefines title = "Provisional environmental design allocations";
        part allocations : Table { calc rows : EnvironmentProposalRows; }
    }
}

package BlueDogRecoverySiteDocuments {
    private import DocumentQueries::*;
    calc def Candidates :> Query {
        Project(source = Named(qualifiedName = ("BlueDogAnalysisRecoverySiteReview::bingen", "BlueDogAnalysisRecoverySiteReview::stevenson", "BlueDogAnalysisRecoverySiteReview::springCreek", "BlueDogAnalysisRecoverySiteReview::viento", "BlueDogAnalysisRecoverySiteReview::homeValley", "BlueDogAnalysisRecoverySiteReview::drano")), columns = (
            Column(name = "Candidate", path = "site"),
            Column(name = "Access evidence", path = "evidence"),
            Column(name = "Before routing", path = "outstanding"),
            Column(name = "Desktop decision", path = "desktopDisposition"),
            Column(name = "Accepted", path = "acceptedForRouting")))
    }
    part def Shortlist :> Document {
        attribute redefines title = "Recovery-site assessment shortlist";
        part candidates : Table { calc rows : Candidates; }
    }
}

package BlueDogSRRFrontierDocuments {
    private import DocumentQueries::*;
    calc def Alternatives :> Query {
        Project(source = Named(qualifiedName = ("BlueDogEvidenceSRRFrontier::point0", "BlueDogEvidenceSRRFrontier::point1", "BlueDogEvidenceSRRFrontier::point2", "BlueDogEvidenceSRRFrontier::point3", "BlueDogEvidenceSRRFrontier::point4", "BlueDogEvidenceSRRFrontier::point5")), columns = (
            Column(name = "Length cap (m)", path = "capM"),
            Column(name = "Objective", path = "optimizationObjective"),
            Column(name = "Coarse feasible", path = "feasible"),
            Column(name = "Mass (kg)", path = "massKg"),
            Column(name = "Conditional passage (h)", path = "conditionalPassageHours"),
            Column(name = "Overall length (m)", path = "overallLengthM")))
    }
    part def Summary :> Document {
        attribute redefines title = "Bounded local sizing alternatives";
        part alternatives : Table { calc rows : Alternatives; }
    }
    calc def Replay :> Query {
        Project(source = Named(qualifiedName = "BlueDogEvidenceSRRFrontier::retainedSeedReplay"), columns = (
            Column(name = "Mass (kg)", path = "massKg"),
            Column(name = "Westerly passage (h)", path = "westerlyHours"),
            Column(name = "Voyage energy margin", path = "voyageEnergyMargin"),
            Column(name = "Refined screens pass", path = "profileScreensPass"),
            Column(name = "Qualified", path = "qualified")))
    }
    part def SeedReplay :> Document {
        attribute redefines title = "Refined replay of the retained seed";
        part replay : Table { calc rows : Replay; }
    }
}

package BlueDogSRRReadinessDocuments {
    private import DocumentQueries::*;
    calc def EncounterRows :> Query {
        Project(source = Named(qualifiedName = "BlueDogAnalysisEncounterReview::criteria"), columns = (
            Column(name = "Acquisition range m", path = "rangeAllocationM"),
            Column(name = "Acquisition s", path = "acquisitionSeconds"),
            Column(name = "Assessment s", path = "assessmentSeconds"),
            Column(name = "Command s", path = "commandSeconds"),
            Column(name = "Maneuver s", path = "maneuverSeconds"),
            Column(name = "Contingency s", path = "reserveSeconds")))
    }
    part def Encounters :> Document {
        attribute redefines title = "Historical six-class traffic allocation";
        part budget : Table { calc rows : EncounterRows; }
    }
    calc def SiteDecisionRows :> Query {
        Project(source = Named(qualifiedName = "BlueDogAnalysisRecoverySiteReview::selection"), columns = (
            Column(name = "Endpoints", path = "primarySites"),
            Column(name = "Intermediate coverage", path = "intermediateSites"),
            Column(name = "Coverage acceptance", path = "coverageDecision")))
    }
    part def SiteDecision :> Document {
        attribute redefines title = "Recovery architecture decision";
        part selection : Table { calc rows : SiteDecisionRows; }
    }
}

package BlueDogSRRCurrentDocuments {
    private import DocumentQueries::*;
    calc def CandidateRows :> Query {
        Project(source = Named(qualifiedName = "BlueDogEvidenceSRRCurrent::candidate"), columns = (
            Column(name = "Battery Wh", path = "batteryWh"),
            Column(name = "Mass kg", path = "massKg"),
            Column(name = "Passage h", path = "westerlyPassageHours"),
            Column(name = "Energy headroom Wh", path = "energyHeadroomWh"),
            Column(name = "Refined static screens pass", path = "staticScreensPass"),
            Column(name = "Physically qualified", path = "physicallyQualified")))
    }
    part def Summary :> Document {
        attribute redefines title = "Gorge sizing candidate";
        part result : Table { calc rows : CandidateRows; }
    }
}

package BlueDogRequirementBasisDocuments {
    private import DocumentQueries::*;
    calc def Decisions :> Query {
        Project(source = Named(qualifiedName = ("BlueDogRequirementsBasis::materials", "BlueDogRequirementsBasis::structuralScreens", "BlueDogRequirementsBasis::manufactureAndSites", "BlueDogRequirementsBasis::aging", "BlueDogRequirementsBasis::retainedAllocations", "BlueDogRequirementsBasis::recoveryStrategy")), columns = (
            Column(name = "Current design basis", path = "disposition"),
            Column(name = "Evidence needed", path = "evidenceNeeded")))
    }
    part def Summary :> Document {
        attribute redefines title = "Requirements and provisional design basis";
        part decisions : Table { calc rows : Decisions; }
    }
    calc def AllocationClosureRows :> DocumentQueries::Query { BlueDogDecisionQueries::AllocationReviews() }
    calc def ProcessRows :> Query {
        Project(source = WhereType(source = WhereType(source = Descendants(source = Named(qualifiedName = ("BlueDogRequirementsBasis", "BlueDogOperationalAllocations", "BlueDogEnvironmentalAllocations"))), type = "MetadataUsage"), type = "BlueDogRequirementsBasis::ProcessObligation"), columns = (
            Column(name = "Record", path = "name"), Column(name = "Responsible role", path = "responsibleRole"),
            Column(name = "Output", path = "output"), Column(name = "Acceptance", path = "acceptance")))
    }
    calc def EngineeringDecisionRows :> Query {
        Project(source = WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogDecisions::OpenQuestions")), type = "EngineeringDecisions::DecisionRecord"), columns = (
            Column(name = "ID", path = "shortName"), Column(name = "Question", path = "question"),
            Column(name = "Evidence needed", path = "evidenceNeeded"), Column(name = "Owner", path = "owner"), Column(name = "Accepted", path = "accepted")))
    }
    part def ClosurePlans :> Document {
        attribute redefines title = "Allocation justification and assessment responsibilities";
        part allocations : Section {
            attribute redefines title = "Allocation and procedure justification";
            part records : Table { calc rows : AllocationClosureRows; }
        }
        part processes : Section {
            attribute redefines title = "Process responsibilities and outputs";
            part records : Table { calc rows : ProcessRows; }
        }
        part decisions : Section {
            attribute redefines title = "Open engineering decisions";
            part records : Table { calc rows : EngineeringDecisionRows; }
        }
    }

}

package BlueDogRiskDocuments {
    private import DocumentQueries::*;
    calc def PrioritiesRows :> Query {
        Project(source = Named(qualifiedName = ("BlueDogAnalysisDevelopmentRisks::traffic", "BlueDogAnalysisDevelopmentRisks::recovery", "BlueDogAnalysisDevelopmentRisks::structure", "BlueDogAnalysisDevelopmentRisks::wing", "BlueDogAnalysisDevelopmentRisks::energy", "BlueDogAnalysisDevelopmentRisks::mission")), columns = (
            Column(name = "ID", path = "risk.identifier"),
            Column(name = "Risk kind", path = "risk.riskKind"),
            Column(name = "Work priority", path = "risk.priority"),
            Column(name = "Risk event", path = "risk.statement"),
            Column(name = "Consequence", path = "risk.consequence"),
            Column(name = "Why investigate now", path = "risk.priorityRationale")))
    }
    part def Priorities :> Document {
        attribute redefines title = "Current investigation priorities";
        part rows : Table { calc values : PrioritiesRows; }
    }
    calc def AssessmentRows :> Query {
        Project(source = Named(qualifiedName = ("BlueDogAnalysisDevelopmentRisks::traffic", "BlueDogAnalysisDevelopmentRisks::recovery", "BlueDogAnalysisDevelopmentRisks::structure", "BlueDogAnalysisDevelopmentRisks::wing", "BlueDogAnalysisDevelopmentRisks::energy", "BlueDogAnalysisDevelopmentRisks::mission")), columns = (
            Column(name = "ID", path = "risk.identifier"),
            Column(name = "Risk kind", path = "risk.riskKind"),
            Column(name = "Likelihood class", path = "risk.likelihoodClass"),
            Column(name = "Consequence class", path = "risk.consequenceClass"),
            Column(name = "Confidence", path = "risk.confidence"),
            Column(name = "Assessment basis", path = "risk.assessmentBasis"),
            Column(name = "Evidence references", path = "risk.evidenceReference")))
    }
    part def Assessments :> Document {
        attribute redefines title = "Qualitative technical risk assessments";
        part rows : Table { calc values : AssessmentRows; }
    }
    calc def ActionsRows :> Query {
        Project(source = Named(qualifiedName = ("BlueDogAnalysisDevelopmentRisks::traffic", "BlueDogAnalysisDevelopmentRisks::recovery", "BlueDogAnalysisDevelopmentRisks::structure", "BlueDogAnalysisDevelopmentRisks::wing", "BlueDogAnalysisDevelopmentRisks::energy", "BlueDogAnalysisDevelopmentRisks::mission")), columns = (
            Column(name = "ID", path = "risk.identifier"),
            Column(name = "Risk kind", path = "risk.riskKind"),
            Column(name = "Evidence gap", path = "risk.uncertainty"),
            Column(name = "Reduction action", path = "risk.reductionAction"),
            Column(name = "Closure evidence", path = "risk.closureEvidence"),
            Column(name = "Disposition", path = "risk.residualDisposition"),
            Column(name = "Owner", path = "workStatus.owner")))
    }
    part def Actions :> Document {
        attribute redefines title = "Investigation actions";
        part rows : Table { calc values : ActionsRows; }
    }
}

package BlueDogRiskPlot {
    private import DocumentQueries::*;
    calc def Rows :> Query {
        Project(source = WhereMetadata(source = Descendants(source = Named(qualifiedName = "BlueDogAnalysisDevelopmentRisks")), 'metadata' = "RiskMetadata::Risk"), columns = (
            Column(name = "ID", path = "risk.identifier"),
            Column(name = "Risk kind", path = "risk.riskKind"),
            Column(name = "Area", path = "name"),
            Column(name = "Likelihood class", path = "risk.likelihoodClass"),
            Column(name = "Consequence class", path = "risk.consequenceClass"),
            Column(name = "status", path = "workStatus.status"),
            Column(name = "statement", path = "risk.statement"),
            Column(name = "effect", path = "risk.consequence"),
            Column(name = "uncertainty", path = "risk.uncertainty"),
            Column(name = "priority", path = "risk.priority"),
            Column(name = "priorityRationale", path = "risk.priorityRationale"),
            Column(name = "reductionAction", path = "risk.reductionAction"),
            Column(name = "closureEvidence", path = "risk.closureEvidence"),
            Column(name = "confidence", path = "risk.confidence"),
            Column(name = "assessedOn", path = "risk.assessedOn"),
            Column(name = "assessor", path = "risk.assessor"),
            Column(name = "scope", path = "risk.assessmentScope"),
            Column(name = "basis", path = "risk.assessmentBasis"),
            Column(name = "evidence", path = "risk.evidenceReference"),
            Column(name = "disposition", path = "risk.residualDisposition"),
            Column(name = "owner", path = "workStatus.owner")))
    }
    part def Data :> Document {
        attribute redefines title = "Qualitative development risk coordinates";
        part data : Table { calc rows : Rows; }
    }
}

package BlueDogCandidateEnergyDocuments {
    private import DocumentQueries::*;
    calc def Loads :> Query {
        Project(source = Named(qualifiedName = ("BlueDogAnalysisCandidateEnergy::electronics", "BlueDogAnalysisCandidateEnergy::wind", "BlueDogAnalysisCandidateEnergy::wing", "BlueDogAnalysisCandidateEnergy::rudder", "BlueDogAnalysisCandidateEnergy::totals")), columns = (
            Column(name = "Load", path = "label"), Column(name = "Average bus W", path = "averageBusW"),
            Column(name = "Peak bus W", path = "peakBusW"), Column(name = "Bus Wh", path = "busWh"),
            Column(name = "Battery Wh", path = "batteryWh")))
    }
    calc def Storage :> Query {
        Project(source = Named(qualifiedName = ("BlueDogAnalysisCandidateEnergy::nominal", "BlueDogAnalysisCandidateEnergy::usable", "BlueDogAnalysisCandidateEnergy::departure")), columns = (
            Column(name = "Storage", path = "label"), Column(name = "Wh", path = "energyWh"), Column(name = "Basis", path = "basis")))
    }
    calc def Ledger :> Query {
        Project(source = Named(qualifiedName = ("BlueDogAnalysisCandidateEnergy::sailing", "BlueDogAnalysisCandidateEnergy::losses", "BlueDogAnalysisCandidateEnergy::selfDischarge", "BlueDogAnalysisCandidateEnergy::reserve", "BlueDogAnalysisCandidateEnergy::required", "BlueDogAnalysisCandidateEnergy::headroom")), columns = (
            Column(name = "Energy account", path = "label"), Column(name = "Wh", path = "energyWh"), Column(name = "Basis", path = "basis")))
    }
    calc def Gaps :> Query {
        Project(source = Named(qualifiedName = ("BlueDogAnalysisCandidateEnergy::compute", "BlueDogAnalysisCandidateEnergy::navigation", "BlueDogAnalysisCandidateEnergy::traffic", "BlueDogAnalysisCandidateEnergy::communications", "BlueDogAnalysisCandidateEnergy::housekeeping", "BlueDogAnalysisCandidateEnergy::recoveryHardware")), columns = (
            Column(name = "Function", path = "function"), Column(name = "Current accounting", path = "allowance"), Column(name = "Needed to establish installed budget", path = "evidenceNeeded")))
    }
    part def Budget :> Document {
        attribute redefines title = "Retained candidate: sailing power and passage energy";
        part loads : Table { calc rows : Loads; }
        part storage : Table { calc rows : Storage; }
        part ledger : Table { calc rows : Ledger; }
    }
    part def MissingAllocations :> Document {
        attribute redefines title = "Unresolved equipment allocations";
        part gaps : Table { calc rows : Gaps; }
    }
}

package BlueDogEncounterStudyDocuments {
    private import DocumentQueries::*;
    calc def Ranges :> Query {
        Project(source = Named(qualifiedName = ("BlueDogAnalysisEncounterFeasibility::target1", "BlueDogAnalysisEncounterFeasibility::target2", "BlueDogAnalysisEncounterFeasibility::target3", "BlueDogAnalysisEncounterFeasibility::target4", "BlueDogAnalysisEncounterFeasibility::target5", "BlueDogAnalysisEncounterFeasibility::target6")), columns = (
            Column(name = "Target", path = "target"), Column(name = "15 s maneuver: required m", path = "baselineM"), Column(name = "30 s maneuver: required m", path = "slowerM")))
    }
    calc def Stacks :> Query {
        Project(source = Named(qualifiedName = ("BlueDogAnalysisEncounterFeasibility::stack1", "BlueDogAnalysisEncounterFeasibility::stack2", "BlueDogAnalysisEncounterFeasibility::stack3", "BlueDogAnalysisEncounterFeasibility::stack4")), columns = (
            Column(name = "Hypothesis", path = "label"), Column(name = "Craft m", path = "craftM"), Column(name = "Low target m", path = "lowM"), Column(name = "Weeds m", path = "weedM"), Column(name = "Extra bus W", path = "additionalW"), Column(name = "Remaining Wh", path = "headroomWh")))
    }
    part def Detection :> Document {
        attribute redefines title = "Closing distance and maneuver allowance";
        part ranges : Table { calc rows : Ranges; }
    }
    part def Energy :> Document {
        attribute redefines title = "Hypothetical sensing envelopes and fixed-candidate energy screen";
        part stacks : Table { calc rows : Stacks; }
    }
}

package BlueDogClassDetectionDocuments {
    doc /* Historical nine-row sensitivity; current policy also includes three wind-sport classes without inherited numerical allocations.*/
    private import DocumentQueries::*;
    calc def Rows :> Query { Project(source=Named(qualifiedName=("BlueDogAnalysisClassDetection::classRow1","BlueDogAnalysisClassDetection::classRow2","BlueDogAnalysisClassDetection::classRow3","BlueDogAnalysisClassDetection::classRow4","BlueDogAnalysisClassDetection::classRow5","BlueDogAnalysisClassDetection::classRow6","BlueDogAnalysisClassDetection::classRow7","BlueDogAnalysisClassDetection::classRow8","BlueDogAnalysisClassDetection::classRow9")),columns=(Column(name="Target",path="target"),Column(name="Illustrative target speed (m/s)",path="targetSpeedMps"),Column(name="Illustrative head-on distance (m)",path="illustrativeDistanceM"),Column(name="Allocation accepted",path="allocationAccepted"))) }
    part def Summary :> Document { attribute redefines title="Class-specific response sensitivity: unaccepted illustrative inputs"; part cases : Table { calc rows : Rows; } }
}

package BlueDogLocationTrafficDocuments {
    private import DocumentQueries::*;
    calc def Sectors :> Query { Project(source=Named(qualifiedName=("BlueDogAnalysisLocationTraffic::bingen","BlueDogAnalysisLocationTraffic::bridge","BlueDogAnalysisLocationTraffic::hoodRiver","BlueDogAnalysisLocationTraffic::hatchery","BlueDogAnalysisLocationTraffic::viento","BlueDogAnalysisLocationTraffic::homeValley","BlueDogAnalysisLocationTraffic::stevenson","BlueDogAnalysisLocationTraffic::connecting")),columns=(Column(name="Location",path="location"),Column(name="Conflict to assess",path="hazards"),Column(name="Next investigation",path="nextInvestigation"))) }
    part def Locations :> Document { attribute redefines title="Traffic assessment sectors: survey priorities, not accepted windows"; part sectors : Table { calc rows : Sectors; } }
    calc def Hazards :> Query { Project(source=Named(qualifiedName=("BlueDogAnalysisLocationTraffic::windsurfCrossing","BlueDogAnalysisLocationTraffic::wingfoilTurn","BlueDogAnalysisLocationTraffic::kiteSweep","BlueDogAnalysisLocationTraffic::fallenRider","BlueDogAnalysisLocationTraffic::groupEncounter","BlueDogAnalysisLocationTraffic::windowOverrun")),columns=(Column(name="Case",path="scenario"),Column(name="Occupied extent",path="extent"),Column(name="Required challenge",path="criterion"))) }
    part def Cases :> Document { attribute redefines title="Wind-sport and traffic-window hazard cases"; part hazards : Table { calc rows : Hazards; } }
}

package BlueDogAvoidanceDocuments { private import DocumentQueries::*;
    calc def functionalRows :> FailureAnalysisViews::ReviewRows {
        in :>> reviewName = "BlueDogAnalysisSafetyAvoidanceFailures::functional";
    }
    part def functional :> Document { attribute redefines title = ""; part rows : Table { calc rows : functionalRows; } }
    calc def conceptsRows :> FailureAnalysisViews::ReviewRows {
        in :>> reviewName = "BlueDogAnalysisSafetyAvoidanceFailures::concepts";
    }
    part def concepts :> Document { attribute redefines title = ""; part rows : Table { calc rows : conceptsRows; } }
}

package BlueDogFailureViews { private import FailureAnalysisDiagrams::*; private import DocumentQueries::*;
    view SystemTreeView : FaultTreeView {
        expose BlueDogAnalysisSafetyAvoidanceFailures::Exposure::encounterDemand;
        expose BlueDogAnalysisSafetyAvoidanceFailures::Exposure::OR_primaryUnavailable;
        expose BlueDogAnalysisSafetyAvoidanceFailures::Exposure::OR_recoveryUnavailable;
        expose BlueDogAnalysisSafetyAvoidanceFailures::Exposure::AND_safeSeparationUnsupported;
        expose BlueDogAnalysisSafetyAvoidanceFailures::Exposure::sharedPowerLoss;
        expose BlueDogAnalysisSafetyAvoidanceFailures::Exposure::sharedComputeLoss;
        expose BlueDogAnalysisSafetyAvoidanceFailures::Exposure::AND_safeSeparationUnsupported_0;
        expose BlueDogAnalysisSafetyAvoidanceFailures::Exposure::AND_safeSeparationUnsupported_1;
        expose BlueDogAnalysisSafetyAvoidanceFailures::Exposure::AND_safeSeparationUnsupported_2;
        expose BlueDogAnalysisSafetyAvoidanceFailures::Exposure::OR_primaryUnavailable_4;
        expose BlueDogAnalysisSafetyAvoidanceFailures::Exposure::OR_primaryUnavailable_5;
        expose BlueDogAnalysisSafetyAvoidanceFailures::Exposure::OR_recoveryUnavailable_4;
        expose BlueDogAnalysisSafetyAvoidanceFailures::Exposure::OR_recoveryUnavailable_5;
    }
    part def SystemTree :> Document { attribute redefines title = ""; part diagram : Image { attribute redefines location = "failure-analysis:BlueDogFailureViews::SystemTreeView"; } }
    view PrimaryTreeView : FaultTreeView {
        expose BlueDogAnalysisSafetyAvoidanceFailures::Exposure::OR_observationUnavailable;
        expose BlueDogAnalysisSafetyAvoidanceFailures::Exposure::OR_assessmentWrong;
        expose BlueDogAnalysisSafetyAvoidanceFailures::Exposure::OR_commandUnsafe;
        expose BlueDogAnalysisSafetyAvoidanceFailures::Exposure::OR_maneuverUnavailable;
        expose BlueDogAnalysisSafetyAvoidanceFailures::Exposure::OR_primaryUnavailable;
        expose BlueDogAnalysisSafetyAvoidanceFailures::Exposure::OR_primaryUnavailable_0;
        expose BlueDogAnalysisSafetyAvoidanceFailures::Exposure::OR_primaryUnavailable_1;
        expose BlueDogAnalysisSafetyAvoidanceFailures::Exposure::OR_primaryUnavailable_2;
        expose BlueDogAnalysisSafetyAvoidanceFailures::Exposure::OR_primaryUnavailable_3;
    }
    part def PrimaryTree :> Document { attribute redefines title = ""; part diagram : Image { attribute redefines location = "failure-analysis:BlueDogFailureViews::PrimaryTreeView"; } }
    view ScannerTreeView : FaultTreeView {
        expose BlueDogAnalysisSafetyAvoidanceFailures::scannerJam;
        expose BlueDogAnalysisSafetyAvoidanceFailures::scannerRevisit;
        expose BlueDogAnalysisSafetyAvoidanceFailures::scannerCable;
        expose BlueDogAnalysisSafetyAvoidanceFailures::wetOptics;
        expose BlueDogAnalysisSafetyAvoidanceFailures::sharedHub;
        expose BlueDogAnalysisSafetyAvoidanceFailures::OR_scannerObservationUnavailable;
        expose BlueDogAnalysisSafetyAvoidanceFailures::OR_scannerObservationUnavailable_0;
        expose BlueDogAnalysisSafetyAvoidanceFailures::OR_scannerObservationUnavailable_1;
        expose BlueDogAnalysisSafetyAvoidanceFailures::OR_scannerObservationUnavailable_2;
        expose BlueDogAnalysisSafetyAvoidanceFailures::OR_scannerObservationUnavailable_3;
        expose BlueDogAnalysisSafetyAvoidanceFailures::OR_scannerObservationUnavailable_4;
    }
    part def ScannerTree :> Document { attribute redefines title = ""; part diagram : Image { attribute redefines location = "failure-analysis:BlueDogFailureViews::ScannerTreeView"; } }
}

package BlueDogArchitectureDocuments {
    private import DocumentQueries::*;
    part def ResponsibilityRegister :> Document {
        attribute redefines title = "Logical responsibilities and IC-01 implementation contributions";
        part responsibilities : Table { calc rows : BlueDogArchitectureAudit::Responsibilities; }
    }
    part def ExchangeRegister :> Document {
        attribute redefines title = "Logical exchanges and candidate implementation paths";
        part exchanges : Table { calc rows : BlueDogArchitectureAudit::LogicalExchanges; }
    }
}

package BlueDogVerificationDocuments {
    private import DocumentQueries::*;
    calc def Plans specializes DocumentQueries::Query { in attribute roots : ScalarValues::String [1..*] ordered default = ("BlueDogVerificationRequirements", "BlueDogVerificationChallenge", "BlueDogVerificationPlanning", "BlueDogAnalysisEnergy", "BlueDogAnalysisReliability"); BlueDogVerificationQueries::Plans(roots = roots) }
    calc def PlannedVerdicts specializes DocumentQueries::Query { BlueDogVerificationQueries::PlannedVerdicts() }
    calc def IntegrationConfigurations specializes DocumentQueries::Query { BlueDogVerificationQueries::IntegrationConfigurations() }
    part def MethodRegister :> Document {
        attribute redefines title = "Planned verification methods and objectives";
        part context : Paragraph { attribute redefines text = "Methods identify planned assessment work. This register executes no verification and accepts no evidence. Numerical verification definitions require an identified subject and inputs before producing results."; }
        part plans : Table { calc rows : Plans; }
    }
    part def IntegrationRegister :> Document {
        attribute redefines title = "Planned IC-01 integration and recovery-use configurations";
        part configurations : Table { calc rows : IntegrationConfigurations; }
    }
}





package BlueDogAnalysisDocuments {
    private import DocumentQueries::*;
    calc def Uses :> Query {
        in packageNames : ScalarValues::String[1..*];
        BlueDogAnalysisQueries::Uses(packageNames = packageNames)
    }
    part def UseRegister :> Document {
        attribute redefines title = "Analysis purposes, domains and limitations";
        part uses : Table { calc rows : Uses { in packageNames = ("BlueDog", "BlueDogMission", "BlueDogRequirements", "BlueDogArchitecture", "BlueDogBehavior", "BlueDogConfigurations", "BlueDogDecisions", "BlueDogMethod", "BlueDogGoals", "BlueDogArchitectureContracts", "BlueDogArchitectureCorrespondence", "BlueDogArchitectureInterfaces", "BlueDogArchitectureLogical", "BlueDogArchitecturePhysical", "BlueDogAnalysisAerodynamicPolicy", "BlueDogAnalysisAnalysisCredibility", "BlueDogAnalysisCandidateEnergy", "BlueDogAnalysisClassDetection", "BlueDogAnalysisDevelopmentRisks", "BlueDogAnalysisEncounterEnvelope", "BlueDogAnalysisEncounterFeasibility", "BlueDogAnalysisEncounterReview", "BlueDogAnalysisEnergy", "BlueDogAnalysisEnvironmentReview", "BlueDogAnalysisHydrostatics", "BlueDogAnalysisIntegratedCandidate", "BlueDogAnalysisLocationTraffic", "BlueDogAnalysisManeuverDynamics", "BlueDogAnalysisMissionSimulation", "BlueDogAnalysisOperating", "BlueDogAnalysisPassageExposure", "BlueDogAnalysisRecoveryPropulsionTrade", "BlueDogAnalysisRecoveryRisk", "BlueDogAnalysisRecoverySiteReview", "BlueDogAnalysisReliability", "BlueDogAnalysisSafety", "BlueDogAnalysisSailTrade", "BlueDogAnalysisSailing", "BlueDogAnalysisSizing", "BlueDogAnalysisStructuralBasis", "BlueDogAnalysisSurfaceEnvironment", "BlueDogAnalysisWavePerformance", "BlueDogAnalysisWeather", "BlueDogAnalysisWingActuator", "BlueDogAnalysisWingHeel", "BlueDogAnalysisAppendages", "BlueDogConfigurationAcousticEquipment", "BlueDogConfigurationExamples", "BlueDogConfigurationIC01", "BlueDogConfigurationManagement", "BlueDogConfigurationOperatingEnvironment", "BlueDogConfigurationSensingEquipment", "BlueDogConfigurationStudyPlan", "BlueDogConfigurationWindEquipment", "BlueDogVerificationChallenge", "BlueDogVerificationPlanning", "BlueDogVerificationRequirements", "BlueDogVerificationSatisfaction", "BlueDogEvidenceCurrentSizing", "BlueDogEvidenceFinitePassageSizing", "BlueDogEvidenceRecordedSizing", "BlueDogEvidenceSRRCurrent", "BlueDogEvidenceSRRFrontier", "BlueDogEvidenceSizingContinuation", "BlueDogEvidenceSources", "BlueDogEvidenceWindObservations", "BlueDogAnalysisSafetyAvoidanceFailures", "BlueDogAnalysisSafetyDFMEA", "BlueDogRequirementsStructure", "BlueDogRequirementsBasis", "BlueDogRequirementsEnvironment", "BlueDogRequirementsOperation", "BlueDogRequirementsHandling", "BlueDogRequirementsSafety", "BlueDogRequirementsCommunications", "BlueDogRequirementsSurvival", "BlueDogRequirementsEnergy", "BlueDogRequirementsPerformance", "BlueDogRequirementsWind", "BlueDogOperationalAllocations", "BlueDogEnvironmentalAllocations", "MarineEnergy", "InlandExtended", "InlandNavigationExperiment"); } }
    }
}

package BlueDogDecisionDocuments {
    private import DocumentQueries::*;
    calc def BasisRecords :> DocumentQueries::Query { BlueDogDecisionQueries::BasisRecords() }
    calc def RecordStates :> DocumentQueries::Query { BlueDogDecisionQueries::RecordStates() }
    calc def WorkingRecords :> DocumentQueries::Query { BlueDogDecisionQueries::WorkingRecords() }
    calc def OpenRecords :> DocumentQueries::Query { BlueDogDecisionQueries::OpenRecords() }
    calc def Criteria :> DocumentQueries::Query { BlueDogDecisionQueries::Criteria() }
    calc def Basis :> DocumentQueries::Query { BlueDogDecisionQueries::Basis() }


    calc def DesignBasis :> DocumentQueries::Query { BlueDogDecisionQueries::DesignBasis() }
    part def DecisionRegister :> Document {
        attribute redefines title = "Decision questions, dispositions and reopening conditions";
        part interpretation : Paragraph {
            attribute redefines text = "Engineering information records use a shared item definition. Working disposition records preserve existing baselines, policies, preferences and mixed design-basis statements; they do not establish formal approval, hardware selection or accepted evidence. Open questions remain unresolved. Requirement/procedure allocation reviews remain metadata attached to their subjects. Mixed assumptions and constraints are retained pending a separate content review.";
        }
        part states : Table { calc rows : RecordStates; }
        part working : Table { calc rows : WorkingRecords; }
        part open : Table { calc rows : OpenRecords; }
        part designBasis : Table { calc rows : BasisRecords; }
    }
    part def CriterionRegister :> Document {
        attribute redefines title = "Declared rig evidence groups and requirement basis";
        part criteria : Table { calc rows : Criteria; }
        part basis : Table { calc rows : Basis; }
    }
}
