package BlueDogWingFeedback {
    private import ScalarValues::*;
    private alias hull for BlueDogSailingLoop::Inputs;
    private alias layout for BlueDogSailingLoop::RigTrial;
    private alias wing for BlueDogWingSearch::Inputs;
    private alias power for BlueDogUpwind::Power;
    private alias screen for BlueDogActuatorEnergy::Screen;
    private alias budget for BlueDogAnalysisConfigurationEnergy::profile;

    doc /* A matched experiment on short synthetic science transects. NR-01
     * supplies hull, services, observation transport and team recovery. The
     * trial changes rig, mass properties and loaded speed. No change to the
     * design baseline, installed equipment, science acceptance or reserve.
     * tools/boat_analysis/wing_feedback.py binds the candidate and submits
     * observations. See projects/sailing/analysis/wing_feedback.md for replay. */

    part trial105 {
        ref part baseline = BlueDogConfigurationNR01::design;
        ref part controller : BlueDogFirmwareArchitecture::VesselControlRust;
        attribute selection : String = "projects/sailing/analysis/predictive-selection.json";
        attribute number : Integer = 105;
        // Preserve selected values when a search grid changes order.
        attribute mastFraction : Real = 0.15;
        attribute armFraction : Real = 0.34;
        attribute keelFraction : Real = 0;
        attribute camberScale : Real = 1.5;
        attribute thicknessScale : Real = 2;
        attribute edgeFraction : Real = 0.012;
        attribute glassKgM2 : Real = 0.2;
        attribute torqueNm : Real = 2.25;
        attribute loadedRadS : Real = 1.45;
        attribute panelHash : String = "8c6a13e3e1962b16cc401ea809ad66f6466487a27d464f73bda5ae446d44a03e";
        doc /* Frozen numerical installation from both nominal and adverse
         * section tables of trial 105. Mass in kg and CG in hull x,y,z metres
         * forward, port, up. shaftY is the mean ordinate at midchord in chord
         * units. Recheck these estimates against the signed selection and
         * its OpenVSP provenance before running. Fit, strength, motor response
         * and weighed mass properties still require separate evidence. */
        attribute massKg : Real = 20.366231732335613;
        attribute cgM : Real [3] ordered nonunique =
            (0.006638297364287734,0.0010813388074127227,-0.03760433349815269);
        attribute shaftY : Real = -0.14337720208346336;
    }
    part context105 : BlueDogConfigurationManagement::ContextRecord {
        attribute :>> identifier = "NR-01-W105";
        attribute :>> role = "Experimental reversible crescent on NR-01";
        attribute :>> intendedUse = "Screen electrical demand and observation coverage with predictive steering and energy-aware actuation on matched synthetic runs.";
        attribute :>> revisionBasis = "Identify each run by the model and wing selection hashes, firmware source and build, job manifest and native runtime revision.";
        ref part :>> representedSubject = trial105;
    }

    calc def Contexts :> DocumentQueries::Query {
        private import DocumentQueries::*;
        doc /* Extend the existing register without reclassifying historical
         * subjects or changing its signed source. */
        Union(source = BlueDogConfigurationDocuments::Contexts(),
            other = Project(source = Named(qualifiedName = "BlueDogWingFeedback::context105"), columns = (
            Column(name = "ID", path = "identifier"), Column(name = "Role", path = "role"),
            Column(name = "Represented subject", path = "representedSubject"),
            Column(name = "Intended use", path = "intendedUse"), Column(name = "Revision basis", path = "revisionBasis"))))
    }

    analysis Candidate {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        doc /* Station forward and rudder arm aft of midships in metres.
         * Edge radius and pivot are fractions of chord. Angle in radians,
         * glass in kg/m², torque and bearing friction in N m. The selected
         * 1.45 rad/s under load supersedes the selection's original speed
         * only in this experiment. The transmission and idle demand remain
         * hypotheses. Use the complete Power export, with solar disabled. */
        out attribute identity : String = hull.identity;
        out attribute candidateId : String = context105.identifier;
        out attribute trial : Integer = trial105.number;
        out attribute panelHash : String = trial105.panelHash;
        out attribute mast : Real = trial105.mastFraction*hull.length;
        out attribute arm : Real = trial105.armFraction*hull.length;
        out attribute keelX : Real = trial105.keelFraction*hull.length;
        out attribute pivot : Real = wing.pivot;
        out attribute neutralRad : Real = wing.neutralRad;
        out attribute scale : Real = trial105.camberScale;
        out attribute thickness : Real = trial105.thicknessScale;
        out attribute edgeRadius : Real = trial105.edgeFraction;
        out attribute glass : Real = trial105.glassKgM2;
        out attribute rating : Real = trial105.torqueNm;
        out attribute shaftY : Real = trial105.shaftY;
        out attribute shift : Real = 0;
        out attribute friction : Real = power.friction;
        out attribute mass : Real = trial105.massKg;
        out attribute cg : Real [3] ordered nonunique = trial105.cgM;
        out attribute rate : Real = trial105.loadedRadS;
        out attribute policy : String = "economy";
        out attribute reference : String = "predictive";
        out attribute controlMs : Integer = hull.controlMs;
        out attribute stepMs : Integer = 10;
        out attribute powerSource : String = "BlueDogUpwind::Power";
        out attribute driverW : Real = power.driverW;
        out attribute noLoadW : Real = power.noLoadW;
        out attribute transmission : Real = power.transmission;
        out attribute solar : Boolean = false;
        objective scope {
            require constraint { hull.team and mast > 0 and pivot == 0.5 and mass > 0 and rate > 0 }
            require constraint { SequenceFunctions::includes(layout.mastGrid,trial105.mastFraction) and
                SequenceFunctions::includes(layout.armGrid,trial105.armFraction) and
                SequenceFunctions::includes(layout.keelGrid,trial105.keelFraction) }
            require constraint { SequenceFunctions::includes(wing.cambers,scale) and
                SequenceFunctions::includes(wing.thicknesses,thickness) and
                SequenceFunctions::includes(wing.edgeRadii,edgeRadius) and
                SequenceFunctions::includes(wing.glassKgM2,glass) and
                SequenceFunctions::includes(wing.ratingsNm,rating) and
                SequenceFunctions::includes(BlueDogUpwind::Rates.grid,rate) }
        }
    }

    requirement virtualBlock {
        doc /* Screen one identified set of paired simulated attempts against
         * the existing actuator comparison. Report navigation and traffic
         * separately. Check induced loss of coverage and new hazards per
         * pair. In the distinct fault set require a retrieval request on
         * each injected fault including a jam. Record torque exceedances
         * against the trial rating. This is an experimental diagnostic,
         * with no new installed fault policy or physical verification. */
    }
    verification def Assessment {
        subject experiment = trial105;
        metadata virtualAnalysis : VerificationCases::VerificationMethod {
            kind = VerificationCases::VerificationMethodKind::analyze;
        }
        doc /* Total time in seconds and actuator bus Wh for each arm, over
         * all attempts including failures. Counts are numbers of jobs, not
         * ticks or cell totals. complete requires matching subjects and
         * draws, full recorded outcomes and valid provenance. supported
         * concerns the virtual experiment only. Report aerodynamic
         * extrapolation separately. Missing inputs cannot be replaced with
         * successful outcomes. Incomplete or unsupported blocks are
         * inconclusive. No field-reliability inference. */
        in attribute candidateId : String;
        in attribute block : String;
        in attribute complete : Boolean;
        in attribute supported : Boolean;
        in attribute attempts : Integer;
        in attribute upwindAttempts : Integer;
        in attribute upwindFinishes : Integer;
        in attribute lostLocations : Integer;
        in attribute newHazards : Integer;
        in attribute torqueViolations : Integer;
        in attribute retrievalExpected : Integer;
        in attribute retrievalPreserved : Integer;
        in attribute stuckAttempts : Integer;
        in attribute stuckWithoutRetrieval : Integer;
        in attribute elapsedS : Real;
        in attribute wingWh : Real;
        in attribute rudderWh : Real;
        in attribute upwindElapsedS : Real;
        in attribute upwindWingWh : Real;
        in attribute upwindRudderWh : Real;
        in attribute referenceS : Real;
        in attribute referenceWingWh : Real;
        in attribute referenceRudderWh : Real;

        attribute route : Boolean = block == "ordinary" or block == "traffic";
        attribute faults : Boolean = block == "fault";
        attribute countsValid : Boolean = attempts > 0 and
            upwindFinishes >= 0 and upwindFinishes <= upwindAttempts and upwindAttempts <= attempts and
            lostLocations >= 0 and lostLocations <= attempts and
            newHazards >= 0 and newHazards <= attempts and
            torqueViolations >= 0 and torqueViolations <= attempts and
            retrievalPreserved >= 0 and retrievalPreserved <= retrievalExpected and
            stuckWithoutRetrieval >= 0 and stuckWithoutRetrieval <= stuckAttempts and
            ((route and upwindAttempts > 0 and retrievalExpected == 0 and stuckAttempts == 0) or
             (faults and upwindAttempts == 0 and retrievalExpected > 0 and stuckAttempts > 0 and
              retrievalExpected+stuckAttempts == attempts));
        attribute energyValid : Boolean = elapsedS > 0 and referenceS > 0 and
            wingWh >= 0 and rudderWh >= 0 and referenceWingWh >= 0 and referenceRudderWh >= 0 and
            upwindElapsedS <= elapsedS and upwindWingWh >= 0 and upwindWingWh <= wingWh and
            upwindRudderWh >= 0 and upwindRudderWh <= rudderWh and
            ((route and upwindElapsedS > 0) or
             (faults and upwindElapsedS == 0 and upwindWingWh == 0 and upwindRudderWh == 0));
        out attribute admissible : Boolean = candidateId == context105.identifier and
            complete and supported and countsValid and energyValid;
        doc /* Zero for undefined quantities is a transport placeholder.
         * Use the associated applicability flag before interpreting a value. */
        out attribute combinedW : Real = if admissible ? (wingWh+rudderWh)*3600/elapsedS else 0;
        out attribute referenceW : Real = if admissible ? (referenceWingWh+referenceRudderWh)*3600/referenceS else 0;
        out attribute powerApplicable : Boolean = admissible and route;
        out attribute completionApplicable : Boolean = admissible and route;
        out attribute coverageApplicable : Boolean = admissible and route;
        out attribute upwindFraction : Real = if completionApplicable ? 1.0*upwindFinishes/upwindAttempts else 0;
        out attribute powerOK : Boolean = powerApplicable and combinedW < screen.combinedBusW;
        out attribute upwindW : Real = if powerApplicable ? (upwindWingWh+upwindRudderWh)*3600/upwindElapsedS else 0;
        out attribute upwindPowerOK : Boolean = powerApplicable and upwindW < screen.combinedBusW;
        out attribute completionOK : Boolean = completionApplicable and upwindFraction >= screen.finishFraction;
        out attribute coverageOK : Boolean = coverageApplicable and lostLocations == 0;
        out attribute hazardsOK : Boolean = admissible and newHazards == 0;
        out attribute torqueOK : Boolean = admissible and torqueViolations == 0;
        out attribute recoveryOK : Boolean = admissible and faults and
            retrievalExpected == retrievalPreserved and stuckWithoutRetrieval == 0;
        out attribute passes : Boolean = hazardsOK and torqueOK and
            ((route and powerOK and upwindPowerOK and completionOK and coverageOK) or recoveryOK);
        out attribute physicalEvidenceAccepted : Boolean = false;

        doc /* What if this operating mix persisted? Change in drive energy
         * at the equipment bus over one day and over the accounting profile
         * at fixed duration. Exclude deliberate faults and any credit for
         * generation. Neither a forecast nor a replacement for the existing
         * allowance. Instrument current, angle and load by mode before
         * transferring a duty cycle into a mission budget. */
        out attribute sensitivityApplicable : Boolean = powerApplicable;
        out attribute allowanceW : Real = budget.actuatorBusW;
        out attribute sensitivityHours : Real = NumericalFunctions::sum(budget.hours);
        out attribute deltaBusWh : Real = if sensitivityApplicable ?
            EnergyActuationCalculations::DailyEnergy(combinedW-allowanceW,sensitivityHours) else 0;
        out attribute dailyDeltaBusWh : Real = if sensitivityApplicable ?
            EnergyActuationCalculations::DailyEnergy(combinedW-allowanceW,24) else 0;
        objective virtualResult { verify virtualBlock; }
        return blockVerdict : VerificationCases::VerdictKind =
            if not admissible ? VerificationCases::VerdictKind::inconclusive
            else VerificationCases::PassIf(passes);
    }

    dependency basis from context105 to BlueDogConfigurationManagement::noRecoveryComparison;
    dependency installation from Candidate to trial105;
    dependency reversible from Candidate to BlueDogWingSearch::reversibleCrescent;
    dependency powerBoundary from Candidate to BlueDogUpwind::Power;
    dependency navigation from trial105 to BlueDogPredictivePassing::trial;
    dependency actuator from trial105 to BlueDogActuatorEnergy::experiment;
    dependency study from virtualBlock to BlueDogActuatorEnergy::energyComparison;
    dependency retrieval from virtualBlock to BlueDogUpwindVerification::pairedStudy;
    dependency applicability from Assessment to Candidate;
    dependency sensitivity from Assessment to BlueDogAnalysisConfigurationEnergy::profile;
    dependency limitation from Assessment to BlueDogRequirementsEnergy::energyEvidenceReadiness;
    dependency configuration from Candidate to BlueDogSimulationRequirements::configurationAuthority;
    dependency snapshotBinding from Candidate to BlueDogSimulationInterfaces::ModelSnapshot;
    dependency runIdentity from trial105 to BlueDogSimulationInterfaces::RunManifest;
    dependency recordedObservations from Assessment to BlueDogSimulationInterfaces::EvidenceManifest;
    dependency nativeOperation from Assessment to BlueDogSimulationInterfaces::NativeRequest;
    dependency result from Assessment to BlueDogSimulationInterfaces::NativeResponse;
    dependency evidence from Assessment to BlueDogSimulationRequirements::reproducibleEvidence;
    dependency reporting from Assessment to BlueDogSimulationRequirements::outcomeAccounting;
    dependency evaluation from Assessment to BlueDogSimulationRequirements::nativeAssessment;
    dependency scope from Assessment to BlueDogSimulationRequirements::statisticalClaims;
    dependency credibility from Assessment to BlueDogSimulationRequirements::simulatorCredibility;
}
